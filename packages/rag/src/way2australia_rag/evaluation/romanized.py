"""Informational romanized-LOTE answer markers (Spec 017 R5).

Reads `evaluation/romanized_markers.json` — the only place marker tokens
live, keyed by LOTE code — and counts them in answered romanized golden
rows. The result is strictly informational: no gate, threshold or switch
condition ever reads it, and this module names no language.
"""

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from way2australia_rag.evaluation.errors import EvaluationConfigurationError
from way2australia_rag.evaluation.slices import active_registry_languages
from way2australia_rag.evaluation.suite import inside, read_json
from way2australia_rag.retrieval.applicability import ResolvedLote

MARKERS_FILE = "evaluation/romanized_markers.json"
MARKERS_SCHEMA_VERSION = "1.0"
_BASE_LANGUAGE = "en"

_TOKEN = re.compile(r"[a-z]+")


def load_markers(repo_root: Path) -> dict[str, list[str]]:
    """The `LOTE code -> marker tokens` table, or a configuration error."""
    raw = read_json(inside(repo_root, MARKERS_FILE))
    if not isinstance(raw, dict) or raw.get("schema_version") != (
        MARKERS_SCHEMA_VERSION
    ):
        raise EvaluationConfigurationError(
            f"'{Path(MARKERS_FILE).name}' is not a {MARKERS_SCHEMA_VERSION} "
            "romanized markers file."
        )
    table = raw.get("markers")
    if not isinstance(table, dict):
        raise EvaluationConfigurationError(
            f"'{Path(MARKERS_FILE).name}' has no 'markers' object."
        )
    parsed: dict[str, list[str]] = {}
    for code, tokens in table.items():
        if (
            not isinstance(code, str)
            or not isinstance(tokens, list)
            or not all(isinstance(token, str) for token in tokens)
        ):
            raise EvaluationConfigurationError(
                f"'{Path(MARKERS_FILE).name}' has a malformed marker list."
            )
        parsed[code] = tokens
    return parsed


def _resolve_lote_code(
    repo_root: Path, lote: ResolvedLote | None
) -> tuple[str | None, str | None]:
    """`(code, skipped_reason)`: an explicit `lote` wins; `None` uses the
    registry's single active non-English language, else it skips."""
    if lote is not None:
        return lote.code, None
    non_english = sorted(set(active_registry_languages(repo_root)) - {_BASE_LANGUAGE})
    if len(non_english) == 1:
        return non_english[0], None
    if non_english:
        return None, "multiple_active_lotes"
    return None, "no_active_lote"


def marker_report(
    answered_rows: Sequence[Mapping[str, Any]],
    *,
    repo_root: Path,
    lote: ResolvedLote | None,
) -> dict[str, Any]:
    """The `markers_informational` block for result 1.3.

    `answered_rows` are the run's answered romanized golden rows. When no
    single LOTE can be resolved the markers are skipped instead of guessing
    or failing (`skipped_reason`, `answers_with_marker_hits: None`).
    """
    code, skipped_reason = _resolve_lote_code(repo_root, lote)
    report: dict[str, Any] = {
        "informational": True,
        "markers_file": MARKERS_FILE,
        "lote_code": code,
    }
    if skipped_reason is not None:
        report["skipped_reason"] = skipped_reason
        report["answers_with_marker_hits"] = None
        report["hits_by_case_id"] = {}
        return report
    markers = set(load_markers(repo_root).get(code or "", []))
    hits: dict[str, int] = {}
    for row in answered_rows:
        tokens = set(_TOKEN.findall(str(row.get("answer") or "").lower()))
        count = len(tokens & markers)
        if count:
            hits[str(row["case_id"])] = count
    report["answers_with_marker_hits"] = len(hits)
    report["hits_by_case_id"] = dict(sorted(hits.items()))
    return report
