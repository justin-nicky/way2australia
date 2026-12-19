"""Informational romanized-LOTE marker report (Spec 017 R5).

`marker_report` is data-driven: a crafted `language_registry.json` and
`romanized_markers.json` under `tmp_path` exercise every resolution branch
without naming a language in the source.
"""

import json
from pathlib import Path

import pytest
from way2australia_rag.evaluation.errors import EvaluationConfigurationError
from way2australia_rag.evaluation.romanized import load_markers, marker_report
from way2australia_rag.retrieval.applicability import ResolvedLote

_LOTE_A = "zz"
_LOTE_B = "yy"


def _repo(
    tmp_path: Path,
    *,
    product_support: dict[str, dict[str, object]],
    markers: dict[str, object] | None = None,
) -> Path:
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "language_registry.json").write_text(
        json.dumps({"schema_version": "1.0", "product_support": product_support}),
        encoding="utf-8",
    )
    if markers is not None:
        (tmp_path / "evaluation").mkdir(exist_ok=True)
        (tmp_path / "evaluation" / "romanized_markers.json").write_text(
            json.dumps(markers), encoding="utf-8"
        )
    return tmp_path


def _support(*codes: str) -> dict[str, dict[str, object]]:
    return {
        f"lang-{code}": {"internal_code": code, "status": "active"} for code in codes
    }


_MARKERS = {"schema_version": "1.0", "markers": {_LOTE_A: ["kazhiyum", "venam"]}}


def test_single_active_lote_resolves_and_counts_hits(tmp_path: Path) -> None:
    repo = _repo(tmp_path, product_support=_support(_LOTE_A), markers=_MARKERS)
    report = marker_report(
        [
            {"case_id": "g_one", "answer": "Ithu kazhiyum venam [S1]"},
            {"case_id": "g_two", "answer": "plain words only [S1]"},
            {"case_id": "g_none", "answer": None},
        ],
        repo_root=repo,
        lote=None,
    )
    assert report == {
        "informational": True,
        "markers_file": "evaluation/romanized_markers.json",
        "lote_code": _LOTE_A,
        "answers_with_marker_hits": 1,
        "hits_by_case_id": {"g_one": 2},
    }
    # Wrong-value controls: distinct tokens, and a miss is not counted.
    assert report["answers_with_marker_hits"] != 2
    assert report["hits_by_case_id"] != {"g_one": 3}


def test_marker_hits_count_distinct_tokens(tmp_path: Path) -> None:
    """A marker repeated three times in one answer counts once."""
    repo = _repo(tmp_path, product_support=_support(_LOTE_A), markers=_MARKERS)
    report = marker_report(
        [{"case_id": "g_rep", "answer": "venam venam venam kazhiyum"}],
        repo_root=repo,
        lote=None,
    )
    assert report["hits_by_case_id"] == {"g_rep": 2}
    assert report["hits_by_case_id"] != {"g_rep": 4}


def test_marker_matching_is_case_insensitive_and_word_based(
    tmp_path: Path,
) -> None:
    """`VENAM` hits; a substring (`venamo`) does not — tokens are whole words."""
    repo = _repo(tmp_path, product_support=_support(_LOTE_A), markers=_MARKERS)
    report = marker_report(
        [
            {"case_id": "g_upper", "answer": "VENAM ok"},
            {"case_id": "g_sub", "answer": "venamo ok"},
        ],
        repo_root=repo,
        lote=None,
    )
    assert report["hits_by_case_id"] == {"g_upper": 1}
    assert "g_sub" not in report["hits_by_case_id"]


def test_multiple_active_lotes_skip_the_markers(tmp_path: Path) -> None:
    """R5: more than one active non-English LOTE skips instead of guessing."""
    repo = _repo(
        tmp_path,
        product_support=_support(_LOTE_A, _LOTE_B),
        # No markers file at all: the skip happens before any load.
    )
    report = marker_report(
        [{"case_id": "g_one", "answer": "kazhiyum"}],
        repo_root=repo,
        lote=None,
    )
    assert report == {
        "informational": True,
        "markers_file": "evaluation/romanized_markers.json",
        "lote_code": None,
        "skipped_reason": "multiple_active_lotes",
        "answers_with_marker_hits": None,
        "hits_by_case_id": {},
    }
    assert report["skipped_reason"] != "no_active_lote"
    assert report["answers_with_marker_hits"] != 1


def test_no_active_lote_skips_the_markers(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        product_support={"lang-x": {"internal_code": "xx", "status": "proposed"}},
    )
    report = marker_report(
        [{"case_id": "g_one", "answer": "kazhiyum"}],
        repo_root=repo,
        lote=None,
    )
    assert report["skipped_reason"] == "no_active_lote"
    assert report["lote_code"] is None
    assert report["answers_with_marker_hits"] is None
    assert report["skipped_reason"] != "multiple_active_lotes"


def test_explicit_lote_wins_over_the_registry(tmp_path: Path) -> None:
    """`--lote` resolves the code even when several LOTEs are active."""
    repo = _repo(
        tmp_path,
        product_support=_support(_LOTE_A, _LOTE_B),
        markers=_MARKERS,
    )
    report = marker_report(
        [{"case_id": "g_one", "answer": "venam"}],
        repo_root=repo,
        lote=ResolvedLote(code=_LOTE_A),
    )
    assert report["lote_code"] == _LOTE_A
    assert "skipped_reason" not in report
    assert report["hits_by_case_id"] == {"g_one": 1}


def test_explicit_lote_without_markers_counts_nothing(tmp_path: Path) -> None:
    """A LOTE with no marker list reports zero hits, not a failure."""
    repo = _repo(tmp_path, product_support=_support(_LOTE_A), markers=_MARKERS)
    report = marker_report(
        [{"case_id": "g_one", "answer": "kazhiyum"}],
        repo_root=repo,
        lote=ResolvedLote(code=_LOTE_B),
    )
    assert report["lote_code"] == _LOTE_B
    assert report["answers_with_marker_hits"] == 0
    assert report["hits_by_case_id"] == {}


def test_malformed_markers_file_is_a_configuration_error(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        product_support=_support(_LOTE_A),
        markers={"schema_version": "9.9", "markers": {}},
    )
    with pytest.raises(EvaluationConfigurationError):
        marker_report(
            [{"case_id": "g_one", "answer": "venam"}],
            repo_root=repo,
            lote=ResolvedLote(code=_LOTE_A),
        )


def test_load_markers_rejects_a_malformed_table(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        product_support=_support(_LOTE_A),
        markers={"schema_version": "1.0", "markers": {_LOTE_A: "venam"}},
    )
    with pytest.raises(EvaluationConfigurationError):
        load_markers(repo)
