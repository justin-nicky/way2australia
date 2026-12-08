"""The CLIs are unchanged by the server time bound (Spec 014 R7).

Compare mode (the default, which `make verify` runs): the two in-process CLI
runs — `eval-retrieval` dense over a real-stub embedder and `eval-generation`
all-fake — are compared field by field with the snapshots committed in
`fixtures/cli_unchanged/`, generated once at the spec/014 base commit. With
`W2A_WRITE_CLI_SNAPSHOTS=<dir>` the runs write the snapshots there instead of
comparing; snapshot files are never edited afterwards.

Before comparing, `created_at`, `git_commit`, `git_dirty` and every key ending
in `_ms` (`latency_ms`, `warmup_ms`, `duration_ms`, `retrieval_ms`,
`context_ms`, `generation_ms`, `total_ms`, `warmup_rerank_load_ms`, ...) are
removed at any depth. No document field holds an absolute output or temporary
path (`ingestion_config.path` is the repo-relative `config/ingestion.yaml`),
so nothing else is dropped.

The factory-spy tests show the `make retrieve`, `eval-retrieval`,
`eval-security`, `ask` and `eval-generation` open paths never construct a
`ModelGuard`: the cap exists only in the serving stack, so no CLI result can
carry an `inference_*` reason.
"""

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from evaluation.test_cli import index_factory
from evaluation.test_retrieval_eval import RealStub
from way2australia_rag.evaluation import cli as evaluation_cli
from way2australia_rag.generation import cli as ask_cli
from way2australia_rag.ingestion.embedding import FakeEmbedder
from way2australia_rag.retrieval import cli as retrieve_cli

pytestmark = pytest.mark.filterwarnings(
    "ignore:Payload indexes have no effect:UserWarning"
)

SNAPSHOT_ENV = "W2A_WRITE_CLI_SNAPSHOTS"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "cli_unchanged"
RETRIEVAL_NAME = "retrieval_eval.json"
GENERATION_NAME = "generation_eval.json"

# Exact keys dropped at any depth, plus every key ending in `_ms`.
_DROP_EXACT = frozenset({"created_at", "git_commit", "git_dirty"})
_DROP_SUFFIX = "_ms"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in (
        "QDRANT_URL",
        "QDRANT_API_KEY",
        "QDRANT_COLLECTION_BASE",
        "W2A_TENANT_ID",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)


def _stripped(value: Any) -> Any:
    """The value without timestamps, git state and every `*_ms` latency."""
    if isinstance(value, dict):
        return {
            key: _stripped(item)
            for key, item in value.items()
            if key not in _DROP_EXACT and not key.endswith(_DROP_SUFFIX)
        }
    if isinstance(value, list):
        return [_stripped(item) for item in value]
    return value


def _first_diff(snapshot: Any, actual: Any, path: str = "$") -> str | None:
    """The first differing path, or `None` when the values are equal."""
    if type(snapshot) is not type(actual):
        return (
            f"{path}: {actual!r} ({type(actual).__name__}) "
            f"!= snapshot {snapshot!r} ({type(snapshot).__name__})"
        )
    if isinstance(snapshot, dict):
        for key in snapshot.keys() | actual.keys():
            if key not in actual:
                return f"{path}.{key}: missing, snapshot has {snapshot[key]!r}"
            if key not in snapshot:
                return f"{path}.{key}: {actual[key]!r}, not in the snapshot"
            diff = _first_diff(snapshot[key], actual[key], f"{path}.{key}")
            if diff is not None:
                return diff
        return None
    if isinstance(snapshot, list):
        if len(snapshot) != len(actual):
            return f"{path}: {len(actual)} items != snapshot {len(snapshot)}"
        for index, pair in enumerate(zip(snapshot, actual, strict=True)):
            diff = _first_diff(pair[0], pair[1], f"{path}[{index}]")
            if diff is not None:
                return diff
        return None
    if snapshot != actual:
        return f"{path}: {actual!r} != snapshot {snapshot!r}"
    return None


def _retrieval_eval(output: Path) -> int:
    return evaluation_cli.main(
        [
            "retrieval",
            "--repo-root",
            str(REPO_ROOT),
            "--strategy",
            "dense",
            "--no-rerank",
            "--output",
            str(output),
        ],
        client_factory=index_factory(RealStub()),
        embedder_factory=lambda _config, _provider: RealStub(),
    )


def _generation_eval(output: Path) -> int:
    return evaluation_cli.main(
        [
            "generation",
            "--repo-root",
            str(REPO_ROOT),
            "--generator",
            "fake",
            "--allow-fake",
            "--embedder",
            "fake",
            "--strategy",
            "dense",
            "--no-rerank",
            "--all",
            "--output",
            str(output),
        ],
        client_factory=index_factory(FakeEmbedder(64)),
        embedder_factory=lambda _config, _provider: FakeEmbedder(64),
    )


def _snapshot_dir() -> Path | None:
    raw = os.environ.get(SNAPSHOT_ENV)
    if not raw:
        return None
    target = Path(raw)
    target.mkdir(parents=True, exist_ok=True)
    return target


def _run_or_compare(
    kind: str, run: Callable[[Path], int], name: str, tmp_path: Path
) -> None:
    snapshot_dir = _snapshot_dir()
    if snapshot_dir is not None:
        assert run(snapshot_dir / name) == 0
        return
    output = tmp_path / name
    assert run(output) == 0
    snapshot = FIXTURES / name
    assert snapshot.is_file(), (
        f"the {kind} snapshot {snapshot} is missing; generate it at the "
        f"spec/014 base commit with {SNAPSHOT_ENV}=<dir> set"
    )
    expected = _stripped(json.loads(snapshot.read_text(encoding="utf-8")))
    actual = _stripped(json.loads(output.read_text(encoding="utf-8")))
    diff = _first_diff(expected, actual)
    assert diff is None, f"{kind} result differs from the base snapshot: {diff}"


def test_eval_retrieval_result_matches_the_base_snapshot(tmp_path: Path) -> None:
    _run_or_compare("eval-retrieval", _retrieval_eval, RETRIEVAL_NAME, tmp_path)


def test_eval_generation_result_matches_the_base_snapshot(tmp_path: Path) -> None:
    _run_or_compare("eval-generation", _generation_eval, GENERATION_NAME, tmp_path)


# --- R7: no CLI open path constructs a ModelGuard -----------------------------


def _guard_spy(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Count `ModelGuard` constructions wherever the name is bound.

    `serving.guard` does not exist at the snapshot base commit, so the spy
    tests skip there; on the spec/014 code they run and must see zero.
    """
    guard = pytest.importorskip(
        "way2australia_rag.serving.guard",
        reason="ModelGuard does not exist at the snapshot base commit",
    )
    locks = pytest.importorskip("way2australia_rag.serving.locks")
    stack = pytest.importorskip("way2australia_rag.serving.stack")
    built: list[str] = []
    real = guard.ModelGuard

    def spy(name: str, cap_s: float | None = None, **kwargs: Any) -> Any:
        built.append(name)
        return real(name, cap_s, **kwargs)

    monkeypatch.setattr(guard, "ModelGuard", spy)
    monkeypatch.setattr(locks, "ModelGuard", spy)
    monkeypatch.setattr(stack, "ModelGuard", spy, raising=False)
    return built


def _retrieve(tmp_path: Path) -> int:
    del tmp_path
    return retrieve_cli.main(
        [
            "Is coaching compulsory?",
            "--repo-root",
            str(REPO_ROOT),
            "--embedder",
            "fake",
            "--strategy",
            "dense",
            "--no-rerank",
        ],
        client_factory=index_factory(FakeEmbedder(64)),
    )


def _ask(tmp_path: Path) -> int:
    del tmp_path
    return ask_cli.main(
        [
            "Is coaching compulsory?",
            "--repo-root",
            str(REPO_ROOT),
            "--embedder",
            "fake",
            "--strategy",
            "dense",
            "--no-rerank",
            "--generator",
            "fake",
        ],
        client_factory=index_factory(FakeEmbedder(64)),
    )


def _eval_retrieval_run(tmp_path: Path) -> int:
    return _retrieval_eval(tmp_path / RETRIEVAL_NAME)


def _eval_generation_run(tmp_path: Path) -> int:
    return _generation_eval(tmp_path / GENERATION_NAME)


def _eval_security(tmp_path: Path) -> int:
    return evaluation_cli.main(
        [
            "security",
            "--repo-root",
            str(REPO_ROOT),
            "--output",
            str(tmp_path / "security_eval.json"),
        ]
    )


_OPEN_PATHS: dict[str, Callable[[Path], int]] = {
    "retrieve": _retrieve,
    "eval-retrieval": _eval_retrieval_run,
    "eval-security": _eval_security,
    "ask": _ask,
    "eval-generation": _eval_generation_run,
}


@pytest.mark.parametrize(
    "entry",
    ["retrieve", "eval-retrieval", "eval-security", "ask", "eval-generation"],
)
def test_cli_open_path_builds_no_model_guard(
    entry: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    built = _guard_spy(monkeypatch)
    assert _OPEN_PATHS[entry](tmp_path) == 0
    assert built == []
