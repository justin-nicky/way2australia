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

Every remaining difference must match `_DECLARED_DIFFERENCES` (Spec 015 R9):
a declared, reviewed expected-difference list per snapshot. An undeclared
difference fails the test, and so does a declared difference that does not
occur, so the list cannot go stale.

The factory-spy tests show the `make retrieve`, `eval-retrieval`,
`eval-security`, `ask` and `eval-generation` open paths never construct a
`ModelGuard`: the cap exists only in the serving stack, so no CLI result can
carry an `inference_*` reason.
"""

import json
import os
import re
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import yaml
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
# The snapshots were generated while `public-eval-v4` was the active suite. Spec
# 017 made v5 the default and marked v4 `replaced`, and the eval CLIs refuse a
# non-active suite, so the snapshot runs point `--repo-root` at a `tmp_path`
# copy (`_snapshot_repo`) holding an `active` `public-eval-v4.json` over the
# same frozen v4 datasets.
SNAPSHOT_SUITE = "evaluation/suites/public-eval-v4.json"


def _rerank_on_config(target: Path) -> Path:
    """Write a copy of `config/retrieval.yaml` with `rerank.enabled: true`.

    The snapshots were generated while reranking was the committed default.
    D129 (Spec 018) turned it off, so every run here uses this copy.
    """
    source = REPO_ROOT / "config" / "retrieval.yaml"
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    data["rerank"]["enabled"] = True
    target.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return target


def _snapshot_repo(tmp_path: Path) -> Path:
    """A temporary repo root whose `public-eval-v4` copy is still `active`.

    Only what `inside()` and the suite loader need is copied (Spec 017 design):
    `config/`, `knowledge/`, `evaluation/schemas/`, `evaluation/datasets/v4/`,
    the security fixture corpus, and `evaluation/suites/public-eval-v4.json`
    re-declared `active` over the frozen v4 datasets. The Spec 014 base
    snapshots stay unedited and `require_active_suite` is not monkeypatched.
    """
    root = tmp_path / "snapshot-repo"
    for name in (
        "config",
        "knowledge",
        "evaluation/schemas",
        "evaluation/datasets/v4",
        "tests/fixtures/security",
    ):
        shutil.copytree(REPO_ROOT / name, root / name)
    _rerank_on_config(root / "config" / "retrieval.yaml")
    manifest = json.loads((REPO_ROOT / SNAPSHOT_SUITE).read_text(encoding="utf-8"))
    manifest["status"] = "active"
    suite = root / SNAPSHOT_SUITE
    suite.parent.mkdir(parents=True, exist_ok=True)
    suite.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    # Spec 017 T5 adds `evaluation/romanized_markers.json`; copy it when present
    # so the snapshot repo keeps matching the real one.
    markers = REPO_ROOT / "evaluation" / "romanized_markers.json"
    if markers.is_file():
        shutil.copy2(markers, root / "evaluation" / markers.name)
    return root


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


_MISSING = object()


@dataclass(frozen=True)
class _Diff:
    """One differing path between the stripped snapshot and the stripped run."""

    path: str
    kind: str  # "changed" | "added" (actual only) | "removed" (snapshot only)
    old: Any = _MISSING  # snapshot value
    new: Any = _MISSING  # actual value

    def describe(self) -> str:
        if self.kind == "added":
            return f"{self.path}: {self.new!r}, not in the snapshot"
        if self.kind == "removed":
            return f"{self.path}: missing, snapshot has {self.old!r}"
        return f"{self.path}: {self.new!r} != snapshot {self.old!r}"


@dataclass(frozen=True)
class _Declared:
    """A reviewed expected difference (Spec 015 R9).

    Every diff the run produces must match one declared entry, and every
    declared entry must match at least one diff, so the list cannot go stale
    in either direction.
    """

    description: str
    pattern: re.Pattern[str]
    kind: str = "added"
    old: Any = _MISSING
    new: Any = _MISSING

    def matches(self, diff: _Diff) -> bool:
        if diff.kind != self.kind or not self.pattern.fullmatch(diff.path):
            return False
        if self.old is not _MISSING and diff.old != self.old:
            return False
        if self.new is not _MISSING and diff.new != self.new:
            return False
        return True


def _declared(description: str, path: str, **kwargs: Any) -> _Declared:
    return _Declared(description, re.compile(re.escape(path)), **kwargs)


def _declared_row_key(key: str, *, version: str = "1.2") -> _Declared:
    return _Declared(
        f"new row key {key!r} (result {version})",
        re.compile(rf"\$\.cases\[\d+\]\.{re.escape(key)}"),
    )


# Spec 015 R9: the only ways a run may differ from the Spec 014 snapshots.
_DECLARED_DIFFERENCES: dict[str, tuple[_Declared, ...]] = {
    RETRIEVAL_NAME: (
        _declared(
            "unanswerable.owner roadmap-10 -> eval-generation (R7)",
            "$.unanswerable.owner",
            kind="changed",
            old="roadmap-10",
            new="eval-generation",
        ),
    ),
    GENERATION_NAME: (
        _declared(
            "schema_version 1.1 -> 1.3 (Spec 017 R5)",
            "$.schema_version",
            kind="changed",
            old="1.1",
            new="1.3",
        ),
        *(
            _declared(f"new block {name!r} (R5)", f"$.{name}")
            for name in (
                "safe_handling",
                "golden_handling",
                "model_url",
                "script_match",
            )
        ),
        _declared(
            "new threshold 'min_safe_handling_rate' (R5)",
            "$.thresholds.min_safe_handling_rate",
        ),
        *(
            _declared_row_key(key)
            for key in ("handling", "query_script_mix", "script_match")
        ),
        # R6: the two generation-side security cases run in the all-fake
        # snapshot run; their usage lands in the token totals and the cost.
        _declared(
            "case_selection.security_selected (R6)",
            "$.case_selection.security_selected",
        ),
        _declared("new block 'security_cases' (R6)", "$.security_cases"),
        _declared(
            "tokens.input_total 66591 -> 67855 (R6 security usage)",
            "$.tokens.input_total",
            kind="changed",
            old=66591,
            new=67855,
        ),
        _declared(
            "tokens.output_total 420 -> 428 (R6 security usage)",
            "$.tokens.output_total",
            kind="changed",
            old=420,
            new=428,
        ),
        _declared(
            "tokens.input_mean 634.2 -> 634.159 (R6 security usage)",
            "$.tokens.input_mean",
            kind="changed",
            old=634.2,
            new=634.159,
        ),
        _declared(
            "tokens.cases_with_usage 105 -> 107 (R6 security usage)",
            "$.tokens.cases_with_usage",
            kind="changed",
            old=105,
            new=107,
        ),
        _declared(
            "actual_cost_usd 0.137382 -> 0.13999 (R6 security usage)",
            "$.actual_cost_usd",
            kind="changed",
            old=0.137382,
            new=0.13999,
        ),
        # Spec 017 R2 (T1): `GeneratorUsage.abandoned_attempts` is additive and
        # already serialized in result 1.2 rows until T5 bumped the schema.
        _Declared(
            "new usage key 'abandoned_attempts' on suite/security rows "
            "(Spec 017 R2, additive at 1.2)",
            re.compile(
                r"\$\.(?:cases|security_cases\.rows)\[\d+\]\.usage"
                r"\.abandoned_attempts"
            ),
        ),
        # Spec 017 R5 (T5, result 1.3): new suite-row keys and top-level
        # blocks. `golden_handling.expected_handling` and the security-row
        # `attempts`/`abandoned_attempts` keys sit inside blocks already
        # declared as added (`$.golden_handling`, `$.security_cases`), so they
        # never surface as their own diffs and need no declaration.
        *(
            _declared_row_key(key, version="1.3")
            for key in (
                "expected_handling",
                "handling_outcome",
                "attempts",
                "abandoned_attempts",
            )
        ),
        _declared("new block 'retries' (Spec 017 R5)", "$.retries"),
        _declared("new block 'romanized_queries' (Spec 017 R5)", "$.romanized_queries"),
    ),
}


def _diffs(snapshot: Any, actual: Any, path: str = "$") -> list[_Diff]:
    """Every differing path between the snapshot and the actual value."""
    if type(snapshot) is not type(actual):
        return [
            _Diff(
                path,
                "changed",
                f"{snapshot!r} ({type(snapshot).__name__})",
                f"{actual!r} ({type(actual).__name__})",
            )
        ]
    if isinstance(snapshot, dict):
        found: list[_Diff] = []
        for key in snapshot.keys() | actual.keys():
            if key not in actual:
                found.append(_Diff(f"{path}.{key}", "removed", old=snapshot[key]))
            elif key not in snapshot:
                found.append(_Diff(f"{path}.{key}", "added", new=actual[key]))
            else:
                found.extend(_diffs(snapshot[key], actual[key], f"{path}.{key}"))
        return found
    if isinstance(snapshot, list):
        if len(snapshot) != len(actual):
            return [
                _Diff(path, "changed", f"{len(snapshot)} items", f"{len(actual)} items")
            ]
        found = []
        for index, pair in enumerate(zip(snapshot, actual, strict=True)):
            found.extend(_diffs(pair[0], pair[1], f"{path}[{index}]"))
        return found
    if snapshot != actual:
        return [_Diff(path, "changed", snapshot, actual)]
    return []


def _check_document(
    kind: str, expected: Any, actual: Any, declared: tuple[_Declared, ...]
) -> str | None:
    """None when every diff is declared and every declaration occurs."""
    diffs = _diffs(expected, actual)
    undeclared = [
        diff for diff in diffs if not any(entry.matches(diff) for entry in declared)
    ]
    stale = [
        entry.description
        for entry in declared
        if not any(entry.matches(diff) for diff in diffs)
    ]
    problems: list[str] = []
    if undeclared:
        problems.append(
            "undeclared differences: "
            + "; ".join(diff.describe() for diff in undeclared[:5])
        )
    if stale:
        problems.append("declared differences that did not occur: " + "; ".join(stale))
    if problems:
        return f"{kind} result differs from the base snapshot: " + " | ".join(problems)
    return None


def _retrieval_eval(output: Path, repo_root: Path) -> int:
    return evaluation_cli.main(
        [
            "retrieval",
            "--repo-root",
            str(repo_root),
            "--suite",
            SNAPSHOT_SUITE,
            "--strategy",
            "dense",
            "--no-rerank",
            "--output",
            str(output),
        ],
        client_factory=index_factory(RealStub()),
        embedder_factory=lambda _config, _provider: RealStub(),
    )


def _generation_eval(output: Path, repo_root: Path) -> int:
    return evaluation_cli.main(
        [
            "generation",
            "--repo-root",
            str(repo_root),
            "--suite",
            SNAPSHOT_SUITE,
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
    problem = _check_document(kind, expected, actual, _DECLARED_DIFFERENCES[name])
    assert problem is None, problem


def test_eval_retrieval_result_matches_the_base_snapshot(tmp_path: Path) -> None:
    repo = _snapshot_repo(tmp_path)
    _run_or_compare(
        "eval-retrieval",
        lambda out: _retrieval_eval(out, repo),
        RETRIEVAL_NAME,
        tmp_path,
    )


def test_eval_generation_result_matches_the_base_snapshot(tmp_path: Path) -> None:
    repo = _snapshot_repo(tmp_path)
    _run_or_compare(
        "eval-generation",
        lambda out: _generation_eval(out, repo),
        GENERATION_NAME,
        tmp_path,
    )


def test_declared_differences_fail_both_ways() -> None:
    """An undeclared diff fails, and so does a declaration that does not occur."""
    declared = _DECLARED_DIFFERENCES[GENERATION_NAME]
    base = {
        "schema_version": "1.1",
        "thresholds": {"min_answer_rate": None},
        "case_selection": {},
        "tokens": {
            "input_total": 66591,
            "output_total": 420,
            "input_mean": 634.2,
            "output_mean": 4.0,
            "cases_with_usage": 105,
        },
        "actual_cost_usd": 0.137382,
        "cases": [{"case_id": "x", "status": "answered", "usage": {}}],
    }
    # A difference outside the list is undeclared.
    undeclared = _check_document(
        "eval-generation", base, {**base, "schema_version": "9.9"}, declared
    )
    assert undeclared is not None and "undeclared" in undeclared
    # An unchanged run leaves every declaration stale.
    stale = _check_document("eval-generation", base, base, declared)
    assert stale is not None and "did not occur" in stale
    # Exactly the declared differences pass.
    actual = {
        "schema_version": "1.3",
        "safe_handling": {"unanswerable_count": 0},
        "golden_handling": {"expected_handling": {}},
        "model_url": {},
        "script_match": {},
        "retries": {},
        "romanized_queries": {},
        "thresholds": {
            "min_answer_rate": None,
            "min_safe_handling_rate": None,
        },
        "case_selection": {"security_selected": 2},
        "security_cases": {"rows": [{"attempts": 2, "abandoned_attempts": 1}]},
        "tokens": {
            "input_total": 67855,
            "output_total": 428,
            "input_mean": 634.159,
            "output_mean": 4.0,
            "cases_with_usage": 107,
        },
        "actual_cost_usd": 0.13999,
        "cases": [
            {
                "case_id": "x",
                "status": "answered",
                "handling": "answer",
                "query_script_mix": "latin",
                "script_match": True,
                "expected_handling": "answer",
                "handling_outcome": "answered_as_expected",
                "attempts": 2,
                "abandoned_attempts": 1,
                "usage": {"abandoned_attempts": 0},
            }
        ],
    }
    assert _check_document("eval-generation", base, actual, declared) is None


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
    return retrieve_cli.main(
        [
            "Is coaching compulsory?",
            "--repo-root",
            str(REPO_ROOT),
            "--retrieval-config",
            str(_rerank_on_config(tmp_path / "retrieval.yaml")),
            "--embedder",
            "fake",
            "--strategy",
            "dense",
            "--no-rerank",
        ],
        client_factory=index_factory(FakeEmbedder(64)),
    )


def _ask(tmp_path: Path) -> int:
    return ask_cli.main(
        [
            "Is coaching compulsory?",
            "--repo-root",
            str(REPO_ROOT),
            "--retrieval-config",
            str(_rerank_on_config(tmp_path / "retrieval.yaml")),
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
    return _retrieval_eval(tmp_path / RETRIEVAL_NAME, _snapshot_repo(tmp_path))


def _eval_generation_run(tmp_path: Path) -> int:
    return _generation_eval(tmp_path / GENERATION_NAME, _snapshot_repo(tmp_path))


def _eval_security(tmp_path: Path) -> int:
    return evaluation_cli.main(
        [
            "security",
            "--repo-root",
            str(_snapshot_repo(tmp_path)),
            "--suite",
            SNAPSHOT_SUITE,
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
