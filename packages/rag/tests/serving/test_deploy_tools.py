"""`fetch-models` and `check-index` (Spec 018 R2, R9)."""

import subprocess
import sys
from pathlib import Path
from typing import Any

import huggingface_hub
import pytest
import yaml
from conftest import REPO_ROOT, KeepOpenClient
from huggingface_hub.errors import LocalEntryNotFoundError
from qdrant_client import QdrantClient
from retrieval.test_fallback import client_at, closed_port
from way2australia_rag.ingestion import bge_m3
from way2australia_rag.ingestion.cli import build_embedder
from way2australia_rag.ingestion.config import load_ingestion_config
from way2australia_rag.retrieval.strategy import load_retrieval_config
from way2australia_rag.serving import deploy_tools
from way2australia_rag.serving.deploy_tools import ModelFetchError

from serving.deploy_support import (
    build_dense,
    build_lexical,
    copy_repo,
    index_env,
    run_check,
)

pytestmark = pytest.mark.filterwarnings(
    "ignore:Payload indexes have no effect:UserWarning"
)

INGESTION = load_ingestion_config(REPO_ROOT / "config/ingestion.yaml")
RETRIEVAL = load_retrieval_config(REPO_ROOT / "config/retrieval.yaml")
EMBEDDER = (INGESTION.embedder.model_id, INGESTION.embedder.revision)
RERANKER = (RETRIEVAL.rerank.model_id, RETRIEVAL.rerank.revision)
SNAPSHOT_FILES = (
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "modules.json",
    "sentence_bert_config.json",
    "1_Pooling/config.json",
    "pytorch_model.bin",
)


class FakeHub:
    def __init__(self, cache: Path, files: tuple[str, ...] = SNAPSHOT_FILES) -> None:
        self.cache = cache
        self.files = files
        self.downloads: list[tuple[str, str]] = []
        self.error: Exception | None = None

    def fill(self, model_id: str, revision: str, files: tuple[str, ...]) -> Path:
        snapshot = self.cache / model_id.replace("/", "--") / revision
        for name in files:
            target = snapshot / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x", encoding="utf-8")
        return snapshot

    def __call__(
        self, model_id: str, revision: str, *, local_files_only: bool
    ) -> Path | None:
        if local_files_only:
            snapshot = self.cache / model_id.replace("/", "--") / revision
            return snapshot if snapshot.is_dir() else None
        if self.error is not None:
            raise self.error
        self.downloads.append((model_id, revision))
        return self.fill(model_id, revision, self.files)


def _with_rerank(root: Path, **changes: Any) -> Path:
    path = root / "config/retrieval.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    raw["rerank"].update(changes)
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    return root


def _fetch(root: Path, hub: FakeHub, *, offline: bool = False) -> int:
    return deploy_tools.main(
        ["fetch-models", "--repo-root", str(root)],
        download=hub,
        offline=lambda: offline,
    )


@pytest.fixture
def hub(tmp_path: Path) -> FakeHub:
    return FakeHub(tmp_path / "hub")


def test_committed_config_fetches_only_the_embedder(
    hub: FakeHub, capsys: pytest.CaptureFixture[str]
) -> None:
    assert RETRIEVAL.rerank.enabled is False
    assert _fetch(REPO_ROOT, hub) == 0
    assert hub.downloads == [EMBEDDER]
    out = capsys.readouterr().out
    assert f"embedder: {EMBEDDER[0]} @ {EMBEDDER[1]} fetched" in out
    assert "reranker: skipped" in out


def test_enabled_reranker_is_fetched_at_its_pinned_revision(
    hub: FakeHub, tmp_path: Path
) -> None:
    root = _with_rerank(copy_repo(tmp_path / "repo"), enabled=True)
    assert _fetch(root, hub) == 0
    assert hub.downloads == [EMBEDDER, RERANKER]


def test_present_files_download_nothing(
    hub: FakeHub, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _fetch(REPO_ROOT, hub) == 0
    hub.downloads.clear()
    assert _fetch(REPO_ROOT, hub) == 0
    assert _fetch(REPO_ROOT, hub, offline=True) == 0
    assert hub.downloads == []
    assert "cached" in capsys.readouterr().out


def test_partial_cache_is_completed(hub: FakeHub) -> None:
    hub.fill(*EMBEDDER, ("tokenizer.json", "sentence_bert_config.json"))
    assert _fetch(REPO_ROOT, hub) == 0
    assert hub.downloads == [EMBEDDER]


def test_missing_model_offline_fails_with_advice(
    hub: FakeHub, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _fetch(REPO_ROOT, hub, offline=True) == 2
    assert hub.downloads == []
    assert "HF_HUB_OFFLINE=0" in capsys.readouterr().err


def test_download_failure_hides_the_hub_message(
    hub: FakeHub, capsys: pytest.CaptureFixture[str]
) -> None:
    hub.error = OSError("https://example.invalid/secret")
    assert _fetch(REPO_ROOT, hub) == 2
    err = capsys.readouterr().err
    assert "OSError" in err
    assert "example.invalid" not in err


def test_incomplete_download_fails(tmp_path: Path) -> None:
    hub = FakeHub(tmp_path / "hub", files=("config.json",))
    assert _fetch(REPO_ROOT, hub) == 2


def test_snapshot_of_another_revision_is_refused(tmp_path: Path) -> None:
    hub = FakeHub(tmp_path / "hub")
    other = hub.fill(EMBEDDER[0], "0" * 40, SNAPSHOT_FILES)
    with pytest.raises(ModelFetchError):
        deploy_tools.fetch_models(
            deploy_tools.pinned_models(INGESTION, RETRIEVAL),
            lambda *_a, **_k: other,
            lambda: False,
        )


@pytest.mark.parametrize(
    "changes",
    [{"revision": "v1.0"}, {"provider": "fake"}, {"model_id": "other/model"}],
)
def test_unpinned_or_unsupported_reranker_is_refused(
    hub: FakeHub, tmp_path: Path, changes: dict[str, str]
) -> None:
    root = _with_rerank(copy_repo(tmp_path / "repo"), enabled=True, **changes)
    assert _fetch(root, hub) == 2
    assert hub.downloads == []


def test_hub_snapshot_skips_onnx_and_pins_the_revision(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: list[dict[str, Any]] = []

    def fake(model_id: str, **kwargs: Any) -> str:
        calls.append({"model_id": model_id, **kwargs})
        if kwargs["local_files_only"]:
            raise LocalEntryNotFoundError("missing")
        return str(tmp_path)

    monkeypatch.setattr(huggingface_hub, "snapshot_download", fake)
    assert deploy_tools.hub_snapshot(*EMBEDDER, local_files_only=True) is None
    assert deploy_tools.hub_snapshot(*EMBEDDER, local_files_only=False) == tmp_path
    assert calls[1] == {
        "model_id": EMBEDDER[0],
        "revision": EMBEDDER[1],
        "ignore_patterns": ["onnx/*"],
        "local_files_only": False,
    }


def test_repo_root_comes_from_the_environment(
    hub: FakeHub, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("REPO_ROOT", str(REPO_ROOT))
    assert deploy_tools.main(["fetch-models"], download=hub, offline=bool) == 0


# --- check-index -----------------------------------------------------------


@pytest.fixture
def lexical_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    return index_env(monkeypatch, tmp_path, "w2a-deploy", "http://127.0.0.1:9")


@pytest.fixture
def client() -> Any:
    return KeepOpenClient(QdrantClient(":memory:"))


def test_compatible_index(
    lexical_file: Path, client: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    build_dense(REPO_ROOT, client)
    build_lexical(REPO_ROOT)
    assert run_check(REPO_ROOT, client) == 0
    assert f"compatible: {lexical_file.stem}" in capsys.readouterr().out


def test_missing_index_is_incompatible(lexical_file: Path, client: Any) -> None:
    assert run_check(REPO_ROOT, client) == 3


def test_missing_collection_is_incompatible(lexical_file: Path, client: Any) -> None:
    build_lexical(REPO_ROOT)
    assert run_check(REPO_ROOT, client) == 3


def test_stale_index_is_incompatible(
    lexical_file: Path, client: Any, tmp_path: Path
) -> None:
    old = copy_repo(tmp_path / "old", drop_first_document=True)
    build_dense(old, client)
    build_lexical(old)
    assert run_check(old, client) == 0
    assert run_check(REPO_ROOT, client) == 3


def test_unbound_pair_is_incompatible(
    lexical_file: Path, client: Any, tmp_path: Path
) -> None:
    """Fresh lexical file beside a stale collection: only the binding fails."""
    build_dense(copy_repo(tmp_path / "old", drop_first_document=True), client)
    build_lexical(REPO_ROOT)
    assert run_check(REPO_ROOT, client) == 3


def test_corrupt_lexical_file_is_incompatible(lexical_file: Path, client: Any) -> None:
    build_dense(REPO_ROOT, client)
    lexical_file.parent.mkdir(parents=True)
    lexical_file.write_bytes(b"not a database")
    assert run_check(REPO_ROOT, client) == 3


def test_other_embedder_is_incompatible(lexical_file: Path, client: Any) -> None:
    build_dense(REPO_ROOT, client)
    build_lexical(REPO_ROOT)
    code = deploy_tools.main(
        ["check-index", "--repo-root", str(REPO_ROOT)],
        client_factory=lambda _s: client,
    )
    assert code == 3


@pytest.mark.parametrize("with_lexical", [False, True])
def test_unreachable_qdrant_is_an_error(
    lexical_file: Path, with_lexical: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    if with_lexical:
        build_lexical(REPO_ROOT)
    code = deploy_tools.main(
        ["check-index", "--repo-root", str(REPO_ROOT)],
        client_factory=client_at(closed_port()),
        provider="fake",
    )
    assert code == 2
    assert "qdrant_unavailable" in capsys.readouterr().err


def test_other_errors_exit_2(
    lexical_file: Path, client: Any, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_check(tmp_path / "nowhere", client) == 2

    broken = copy_repo(tmp_path / "broken")
    (broken / "knowledge/manifest/document_manifest.jsonl").write_text("{")
    build_lexical(REPO_ROOT)
    assert run_check(broken, client) == 2

    def explode(_settings: object) -> Any:
        raise RuntimeError("http://secret.invalid")

    code = deploy_tools.main(
        ["check-index", "--repo-root", str(REPO_ROOT)], client_factory=explode
    )
    assert code == 2
    assert "secret.invalid" not in capsys.readouterr().err


def test_expected_info_matches_the_real_embedder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(bge_m3, "_group_installed", lambda: True)
    for provider in ("bge_m3", "fake"):
        assert (
            deploy_tools.expected_embedder_info(INGESTION, provider)
            == build_embedder(INGESTION, provider).info
        )


def test_check_index_builds_no_embedder(
    lexical_file: Path, client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("embedder built")

    monkeypatch.setattr(bge_m3.BgeM3Embedder, "__init__", refuse)
    code = deploy_tools.main(
        ["check-index", "--repo-root", str(REPO_ROOT)],
        client_factory=lambda _s: client,
    )
    assert code == 3


def test_command_line_has_no_fake_switch() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "way2australia_rag.serving.deploy_tools",
            "check-index",
            "--embedder",
            "fake",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "unrecognized arguments" in result.stderr
