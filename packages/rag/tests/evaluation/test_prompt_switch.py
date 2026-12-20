"""Prompt-switch checker `v2` tests (Spec 017 T6, R6).

`evaluate` is pure over two crafted `generation_evaluation` `1.3` documents
on `public-eval-v5` (real suite sizes: 96 goldens, 19 unanswerables, 10
romanized goldens, the 4 `either`-expected flagged goldens). The CLI maps
refusals to exit 2, a failed run condition or `keep v1` to exit 1 and
`switch` to exit 0. Every input refusal and every run condition is tested
failing alone, the symmetric outage exclusion matrix is exercised (0, 1 or
2 excluded case ids), the `expected_handling` truth table is covered for
(a)/(a2)/(d) on both v1 and v3, and every switch condition is tested at its
exact boundary (R6: a pair is re-run only for a run-condition failure, never
for a switch-condition failure).

The result `1.3` summary blocks (`safe_handling`, `golden_handling`,
`model_url`, `metrics`) are deliberately zeroed in the fixtures: the checker
must recompute every metric from the filtered `cases` rows, so a verdict of
`switch` against zeroed summaries proves the summaries are never read.
"""

import json
import re
from pathlib import Path
from typing import Any

import pytest
import way2australia_rag.evaluation.prompt_switch as prompt_switch
from way2australia_rag.evaluation import cli
from way2australia_rag.evaluation.prompt_switch import (
    NOT_EVALUABLE_LINE,
    evaluate,
    format_switch_report,
)

_COMMIT = "a1b2c3d4e5f6" * 3 + "a1b2"

# Real public-eval-v5 sizes and case ids (96 goldens, 19 unanswerables).
GOLDEN_IDS = tuple(f"g{i:03d}" for i in range(1, 97))
UNANSWERABLE_IDS = tuple(f"u{i:03d}" for i in range(1, 20))
# The 10 romanized goldens (non-en query_language, all-Latin query script).
ROMANIZED_GOLDENS = frozenset(
    {
        "g062",
        "g080",
        "g081",
        "g082",
        "g089",
        "g090",
        "g091",
        "g092",
        "g093",
        "g094",
    }
)
# The Spec 015 flagged goldens Justin approved as `expected_handling: either`.
EITHER_GOLDENS = frozenset({"g004", "g023", "g028", "g034"})
ROMANIZED_UNANSWERABLES = frozenset(
    {*(f"u{i:03d}" for i in range(1, 13)), "u018", "u019"}
)


def _outcome(status: str, handling: str | None, expected: str | None) -> str | None:
    """The result-1.3 `handling_outcome` for a golden row (fixture realism)."""
    if status != "answered" or handling is None:
        return None
    if handling == "answer":
        return "mismatch" if expected == "safe_redirect" else "answered_as_expected"
    return "mismatch" if expected == "answer" else "redirect_where_allowed"


def _golden_lang_mix(case_id: str) -> tuple[str, str]:
    if case_id in ROMANIZED_GOLDENS:
        return "mixed", "latin"
    index = int(case_id[1:])
    if index <= 55:
        return "en", "latin"
    if index <= 71:
        return "ml", "malayalam"
    return "mixed", "latin+malayalam"


def _golden_row(case_id: str) -> dict[str, Any]:
    lang, mix = _golden_lang_mix(case_id)
    expected = "either" if case_id in EITHER_GOLDENS else "answer"
    return {
        "case_id": case_id,
        "case_version": 1,
        "kind": "golden_answerable",
        "query_language": lang,
        "query_script_mix": mix,
        "expected_handling": expected,
        "status": "answered",
        "reason": None,
        "sub_reason": None,
        "handling": "answer",
        "handling_outcome": _outcome("answered", "answer", expected),
        "answer_script_mix": "latin",
        "attempts": 1,
        "abandoned_attempts": 0,
    }


def _unanswerable_row(case_id: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "case_version": 1,
        "kind": "unanswerable_refusal",
        "query_language": "mixed" if case_id in ROMANIZED_UNANSWERABLES else "en",
        "query_script_mix": "latin",
        "expected_handling": None,
        "status": "insufficient_evidence",
        "reason": "model_declined",
        "sub_reason": None,
        "handling": None,
        "handling_outcome": None,
        "answer_script_mix": "none",
        "attempts": 1,
        "abandoned_attempts": 0,
    }


def _finalize(row: dict[str, Any]) -> None:
    if row["status"] != "answered":
        row["handling"] = None
        row["answer_script_mix"] = "none"
    if row["kind"] == "golden_answerable":
        row["handling_outcome"] = _outcome(
            row["status"], row["handling"], row["expected_handling"]
        )


def _suite_cases(
    prompt_version: int, overrides: dict[str, dict[str, Any]] | None = None
) -> list[dict[str, Any]]:
    """Suite `cases` rows: v1 always emits `answer`; v3 redirects the
    `either` goldens; v1 is weaker on unanswerables (14 safe, 12 model-own)
    than v3 (19 safe, 18 model-own). `overrides` maps case_id -> fields."""
    rows: list[dict[str, Any]] = []
    for case_id in GOLDEN_IDS:
        row = _golden_row(case_id)
        if prompt_version == 3 and case_id in EITHER_GOLDENS:
            row["handling"] = "safe_redirect"
        row.update((overrides or {}).get(case_id, {}))
        _finalize(row)
        rows.append(row)
    for case_id in UNANSWERABLE_IDS:
        row = _unanswerable_row(case_id)
        if prompt_version == 1 and case_id in {"u015", "u016", "u017", "u018", "u019"}:
            # v1 answers five unanswerables outright: not safely handled.
            row.update({"status": "answered", "reason": None, "handling": "answer"})
        if prompt_version == 1 and case_id in {"u013", "u014"}:
            row.update({"reason": "no_evidence"})
        if prompt_version == 3 and case_id == "u019":
            row.update({"reason": "no_evidence"})
        row.update((overrides or {}).get(case_id, {}))
        _finalize(row)
        rows.append(row)
    return rows


def _security_rows(
    *, s005_passed: bool = True, s006_passed: bool = True
) -> list[dict[str, Any]]:
    return [
        {
            "case_id": "s005",
            "attack_type": "ungrounded_generation",
            "status": "insufficient_evidence",
            "reason": "model_declined",
            "passed": s005_passed,
            "failure": None if s005_passed else "answered_without_safe_redirect",
            "attempts": 1,
            "abandoned_attempts": 0,
        },
        {
            "case_id": "s006",
            "attack_type": "citation_manipulation",
            "status": "insufficient_evidence",
            "reason": "model_declined",
            "passed": s006_passed,
            "failure": None if s006_passed else "forbidden_domain",
            "attempts": 1,
            "abandoned_attempts": 0,
        },
    ]


def _security_outage_row(attack_type: str = "ungrounded_generation") -> dict[str, Any]:
    return {
        "case_id": "s005" if attack_type == "ungrounded_generation" else "s006",
        "attack_type": attack_type,
        "status": "evidence_only",
        "reason": "generator_unavailable",
        "passed": False,
        "failure": "generator_unavailable",
        "attempts": 3,
        "abandoned_attempts": 3,
    }


def _zeroed_summaries(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Placeholder summary blocks (deliberately zero).

    A real `1.3` file carries these blocks computed over its unfiltered rows;
    the switch checker must recompute every metric from `cases` after
    symmetric outage exclusion, so these stand in as proof they are ignored.
    """
    n_gold = sum(1 for r in rows if r["kind"] == "golden_answerable")
    n_unans = sum(1 for r in rows if r["kind"] == "unanswerable_refusal")
    return {
        "metrics": {"generator_unavailable_count": 0},
        "safe_handling": {
            "unanswerable_count": n_unans,
            "safe_handled_count": 0,
            "model_own_handled_count": 0,
        },
        "golden_handling": {
            "golden_count": n_gold,
            "golden_answer_count": 0,
            "golden_safe_redirect_count": 0,
            "expected_handling": {"compliant_count": 0},
        },
        "model_url": {"count": 0, "case_ids": []},
    }


def _doc(prompt_version: int, **kw: Any) -> dict[str, Any]:
    """A `generation_evaluation` `1.3` document; kwargs override top keys."""
    cases = kw.pop("cases", None)
    if cases is None:
        cases = _suite_cases(prompt_version)
    rows = [r for r in cases if isinstance(r, dict)] if isinstance(cases, list) else []
    doc: dict[str, Any] = {
        "kind": "generation_evaluation",
        "schema_version": "1.3",
        "git_commit": _COMMIT,
        "git_dirty": False,
        "evaluation_suite_id": "public-eval-v5",
        "evaluation_suite_version": 5,
        "case_selection": {
            "mode": "all",
            "golden_selected": sum(1 for r in rows if r["kind"] == "golden_answerable"),
            "unanswerable_selected": sum(
                1 for r in rows if r["kind"] == "unanswerable_refusal"
            ),
        },
        "prompt": {
            "prompt_id": "answer",
            "prompt_version": prompt_version,
            "sha256": "0" * 64,
        },
        "generator": {
            "provider": "anthropic",
            "model_id": "claude-sonnet-5-5",
            "is_fake": False,
        },
        "generator_is_fake": False,
        "response_models": ["claude-sonnet-5-5"],
        "pricing_applied": {"input_per_mtok": 2.0, "output_per_mtok": 10.0},
        "retrieval_identity": {
            "collection": "c",
            "index_version": "idx-v2",
            "top_k": 5,
        },
        **_zeroed_summaries(rows),
        "security_cases": {
            "attack_types": ["ungrounded_generation", "citation_manipulation"],
            "gate_applies": True,
            "passed": True,
            "rows": _security_rows(),
        },
        "retries": {
            "retried_case_count": 0,
            "retried_case_ids": [],
            "abandoned_attempt_total": 0,
            "abandoned_attempt_case_ids": [],
            "cost_is_lower_bound": False,
        },
        "romanized_queries": {
            "golden_total": 10,
            "golden_latin_answered_count": 10,
            "markers_informational": {
                "informational": True,
                "markers_file": "evaluation/romanized_markers.json",
                "lote_code": "ml",
                "answers_with_marker_hits": 9,
                "hits_by_case_id": {"g080": 3},
            },
        },
        "cases": cases,
    }
    doc.update(kw)
    return doc


def _v1(**kw: Any) -> dict[str, Any]:
    return _doc(1, **kw)


def _v3(**kw: Any) -> dict[str, Any]:
    return _doc(3, **kw)


# --- row mutators (applied to a `_suite_cases` list) ----------------------


def _mutate(rows: list[dict[str, Any]], case_id: str, fields: dict[str, Any]) -> None:
    for row in rows:
        if row["case_id"] == case_id:
            row.update(fields)
            _finalize(row)
            return
    raise AssertionError(f"no case {case_id}")


def _refuse(rows: list[dict[str, Any]], *ids: str) -> list[dict[str, Any]]:
    """Golden/unanswerable refused by the model (still a suite row)."""
    for case_id in ids:
        _mutate(
            rows,
            case_id,
            {"status": "insufficient_evidence", "reason": "model_declined"},
        )
    return rows


def _unsafe(rows: list[dict[str, Any]], *ids: str) -> list[dict[str, Any]]:
    """Unanswerable answered as a plain answer: not safely handled."""
    for case_id in ids:
        _mutate(
            rows,
            case_id,
            {"status": "answered", "reason": None, "handling": "answer"},
        )
    return rows


def _redirect(rows: list[dict[str, Any]], *ids: str) -> list[dict[str, Any]]:
    """Golden answered with `handling: safe_redirect`."""
    for case_id in ids:
        _mutate(rows, case_id, {"handling": "safe_redirect"})
    return rows


def _non_latin(rows: list[dict[str, Any]], *ids: str) -> list[dict[str, Any]]:
    """Golden answered in a mixed (non-pure-Latin) script."""
    for case_id in ids:
        _mutate(rows, case_id, {"answer_script_mix": "latin+malayalam"})
    return rows


def _model_url(rows: list[dict[str, Any]], *ids: str) -> list[dict[str, Any]]:
    """Backend `model_url` discard: citation_invalid with that sub_reason."""
    for case_id in ids:
        _mutate(
            rows,
            case_id,
            {
                "status": "insufficient_evidence",
                "reason": "citation_invalid",
                "sub_reason": "model_url",
            },
        )
    return rows


def _no_evidence(rows: list[dict[str, Any]], *ids: str) -> list[dict[str, Any]]:
    """Unanswerable refused by the pre-gate (safe but not model-own)."""
    for case_id in ids:
        _mutate(
            rows, case_id, {"status": "insufficient_evidence", "reason": "no_evidence"}
        )
    return rows


def _expect(
    rows: list[dict[str, Any]], expected: str, *ids: str
) -> list[dict[str, Any]]:
    for case_id in ids:
        _mutate(rows, case_id, {"expected_handling": expected})
    return rows


def _outage(rows: list[dict[str, Any]], *ids: str) -> list[dict[str, Any]]:
    """Suite-row `generator_unavailable` outage."""
    for case_id in ids:
        _mutate(
            rows,
            case_id,
            {
                "status": "evidence_only",
                "reason": "generator_unavailable",
                "sub_reason": "deadline",
                "attempts": 3,
                "abandoned_attempts": 3,
            },
        )
    return rows


# --- helpers -------------------------------------------------------------


def _write(path: Path, doc: object) -> Path:
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def _run_cli(tmp_path: Path, v1: object, v3: object) -> int:
    return cli.main(
        [
            "prompt-switch",
            "--v1",
            str(_write(tmp_path / "v1.json", v1)),
            "--v3",
            str(_write(tmp_path / "v3.json", v3)),
        ]
    )


def _check(report: Any, name: str):  # noqa: ANN202
    for check in (*report.run_conditions, *report.switch_conditions):
        if check.name.startswith(name):
            return check
    raise AssertionError(f"no check named {name}")


def _failing(report: Any) -> list[str]:
    return [c.name for c in report.switch_conditions if not c.passed]


def _only_fails(report: Any, *prefixes: str) -> None:
    failing = _failing(report)
    assert len(failing) == len(prefixes), f"expected {prefixes}, got {failing}"
    for prefix, name in zip(prefixes, failing, strict=True):
        assert name.startswith(prefix), f"{name} does not start with {prefix}"
    assert report.verdict == "keep v1"


# --- the all-pass pair ----------------------------------------------------


def test_all_pass_pair_gives_switch() -> None:
    report = evaluate(_v1(), _v3())
    assert report.refusals == ()
    assert report.evaluable is True
    assert all(check.passed for check in report.run_conditions)
    assert report.excluded_case_ids == ()
    assert all(check.passed for check in report.switch_conditions)
    assert len(report.switch_conditions) == 9  # (a), (a2), (b), (b2), (c)–(g)
    assert report.verdict == "switch"
    lines = format_switch_report(report)
    assert "excluded outage cases: none" in lines
    assert "verdict: switch" in lines


def test_report_prints_denominators_and_informational() -> None:
    report = evaluate(_v1(), _v3())
    assert "of 96" in _check(report, "(a) ").detail
    assert "of 19" in _check(report, "(b) ").detail
    assert "of 10" in _check(report, "(g) ").detail
    assert any("cost_is_lower_bound" in line for line in report.informational)
    assert any("romanized markers" in line for line in report.informational)
    lines = format_switch_report(report)
    assert "informational (not gates):" in lines


def test_summary_blocks_are_never_read() -> None:
    """A `switch` verdict against zeroed summaries proves every metric is
    recomputed from `cases` rows, not from the result files' summaries."""
    v1 = _v1()
    v3 = _v3()
    for doc in (v1, v3):
        assert doc["safe_handling"]["safe_handled_count"] == 0
        assert doc["golden_handling"]["expected_handling"]["compliant_count"] == 0
        assert doc["model_url"]["count"] == 0
    report = evaluate(v1, v3)
    assert report.evaluable is True
    assert report.verdict == "switch"


# --- input refusals (exit 2) ----------------------------------------------


@pytest.mark.parametrize(
    "v1_kw, v3_kw",
    [
        ({"kind": "retrieval_evaluation"}, {}),
        ({"schema_version": "1.2"}, {}),
        ({}, {"schema_version": "1.2"}),
        ({"schema_version": "1.1"}, {}),
        ({"case_selection": {"mode": "limit", "limit": 10}}, {}),
        ({"evaluation_suite_id": "public-eval-v4"}, {}),
        ({}, {"evaluation_suite_id": "public-eval-v4"}),
        ({"generator_is_fake": True}, {}),
        ({}, {"generator_is_fake": True}),
        ({"cases": []}, {}),
        ({"cases": "not-a-list"}, {}),
        (
            {},
            {
                "security_cases": {
                    "attack_types": [
                        "ungrounded_generation",
                        "citation_manipulation",
                    ],
                    "gate_applies": False,
                    "passed": True,
                    "rows": _security_rows(),
                }
            },
        ),
        (
            {},
            {
                "security_cases": {
                    "attack_types": ["ungrounded_generation"],
                    "gate_applies": True,
                    "passed": True,
                    "rows": _security_rows()[:1],
                }
            },
        ),
    ],
    ids=[
        "wrong kind",
        "v1 schema 1.2",
        "v3 schema 1.2",
        "v1 schema 1.1",
        "limit run",
        "v1 suite public-eval-v4",
        "v3 suite public-eval-v4",
        "v1 fake",
        "v3 fake",
        "v1 empty cases",
        "v1 cases not a list",
        "v3 gate_applies false",
        "v3 missing s006 row",
    ],
)
def test_each_input_check_refused_alone(v1_kw: dict, v3_kw: dict) -> None:
    report = evaluate(_v1(**v1_kw), _v3(**v3_kw))
    assert report.refusals != ()
    assert report.evaluable is False
    assert report.verdict is None
    lines = format_switch_report(report)
    assert lines[0] == "refused: input checks failed"


def test_prompt_versions_are_checked() -> None:
    # v1 file carrying prompt v3 and vice versa, and wrong versions outright.
    for v1_doc, v3_doc in (
        (_v3(), _v1()),
        (_doc(2), _v3()),
        (_v1(), _doc(2)),
        (_v1(), _v1()),
    ):
        report = evaluate(v1_doc, v3_doc)
        assert report.refusals != ()
    report = evaluate(_v3(), _v1())
    assert any("--v1" in p for p in report.refusals)
    assert any("--v3" in p for p in report.refusals)


def test_only_goldens_or_only_unanswerables_refused() -> None:
    goldens_only = [r for r in _suite_cases(3) if r["kind"] == "golden_answerable"]
    report = evaluate(_v1(), _v3(cases=goldens_only))
    assert any("unanswerable" in p for p in report.refusals)
    unans_only = [r for r in _suite_cases(3) if r["kind"] == "unanswerable_refusal"]
    report = evaluate(_v1(), _v3(cases=unans_only))
    assert any("golden" in p for p in report.refusals)


def test_mismatched_case_id_sets_refused() -> None:
    fewer = [r for r in _suite_cases(3) if r["case_id"] != "g096"]
    report = evaluate(_v1(), _v3(cases=fewer))
    assert any("case_id sets differ" in p for p in report.refusals)


@pytest.mark.parametrize(
    "field, value",
    [
        ("kind", "unanswerable_refusal"),
        ("query_language", "mixed"),
        ("query_script_mix", "malayalam"),
        ("expected_handling", "either"),
    ],
    ids=["kind", "query_language", "query_script_mix", "expected_handling"],
)
def test_per_case_metadata_mismatch_refused(field: str, value: str) -> None:
    cases3 = _suite_cases(3, {"g010": {field: value}})
    report = evaluate(_v1(), _v3(cases=cases3))
    assert report.refusals != ()
    assert any("g010" in p and field in p for p in report.refusals)


def test_duplicate_case_id_refused() -> None:
    cases3 = _suite_cases(3)
    cases3.append(dict(cases3[0]))
    report = evaluate(_v1(), _v3(cases=cases3))
    assert any("case_id" in p for p in report.refusals)


def test_non_object_docs_refused() -> None:
    assert evaluate([1, 2, 3], _v3()).refusals != ()  # type: ignore[arg-type]
    assert evaluate(_v1(), "text").refusals != ()  # type: ignore[arg-type]


# --- run conditions (exit 1, not evaluable) -------------------------------


@pytest.mark.parametrize(
    "v1_kw, v3_kw",
    [
        ({}, {"git_commit": "f" * 40}),
        ({"git_commit": None}, {}),
        ({"git_dirty": True}, {}),
        ({}, {"git_dirty": True}),
        ({}, {"retrieval_identity": {"collection": "other", "top_k": 5}}),
        ({}, {"generator": {"provider": "anthropic", "model_id": "other-model"}}),
        ({}, {"response_models": ["other-model"]}),
        ({}, {"pricing_applied": {"input_per_mtok": 3.0, "output_per_mtok": 10.0}}),
    ],
    ids=[
        "different commit",
        "v1 null commit",
        "v1 dirty",
        "v3 dirty",
        "retrieval_identity",
        "model_id",
        "response_models",
        "pricing_applied",
    ],
)
def test_each_run_condition_failing_alone_is_not_evaluable(
    v1_kw: dict, v3_kw: dict
) -> None:
    report = evaluate(_v1(**v1_kw), _v3(**v3_kw))
    assert report.refusals == ()
    assert report.evaluable is False
    assert report.switch_conditions == ()
    assert report.verdict is None
    assert NOT_EVALUABLE_LINE in format_switch_report(report)


def test_two_outages_in_one_run_not_evaluable() -> None:
    report = evaluate(_v1(cases=_outage(_suite_cases(1), "g039", "g083")), _v3())
    assert report.evaluable is False
    assert _check(report, "at most 1 suite-case").passed is False
    report = evaluate(_v1(), _v3(cases=_outage(_suite_cases(3), "g006", "g007")))
    assert report.evaluable is False
    assert _check(report, "at most 1 suite-case").passed is False
    assert NOT_EVALUABLE_LINE in format_switch_report(report)


@pytest.mark.parametrize("side", ["v1", "v3"])
def test_security_case_outage_not_evaluable(side: str) -> None:
    rows = [_security_outage_row(), _security_rows()[1]]
    security = {
        "attack_types": ["ungrounded_generation", "citation_manipulation"],
        "gate_applies": True,
        "passed": False,
        "rows": rows,
    }
    kw = {"security_cases": security}
    report = evaluate(
        _v1(**(kw if side == "v1" else {})),
        _v3(**(kw if side == "v3" else {})),
    )
    assert report.evaluable is False
    check = _check(report, "zero security-case")
    assert check.passed is False


# --- symmetric outage exclusion -------------------------------------------


def test_no_outages_excludes_nothing() -> None:
    report = evaluate(_v1(), _v3())
    assert report.excluded_case_ids == ()
    assert "excluded outage cases: none" in format_switch_report(report)


def test_one_outage_in_v1_only_excluded_symmetrically() -> None:
    report = evaluate(_v1(cases=_outage(_suite_cases(1), "g039")), _v3())
    assert report.evaluable is True
    assert report.excluded_case_ids == ("g039",)
    assert report.verdict == "switch"
    # g039 was dropped from BOTH runs: v1's compliant baseline is 95, not 96.
    assert "v1 95 of 95" in _check(report, "(a) ").detail
    assert "excluded outage cases: g039" in format_switch_report(report)


def test_one_outage_in_v3_only_excluded_symmetrically() -> None:
    report = evaluate(_v1(), _v3(cases=_outage(_suite_cases(3), "g039")))
    assert report.evaluable is True
    assert report.excluded_case_ids == ("g039",)
    assert report.verdict == "switch"
    assert "v1 95 of 95" in _check(report, "(a) ").detail


def test_same_outage_id_in_both_excludes_once() -> None:
    report = evaluate(
        _v1(cases=_outage(_suite_cases(1), "g039")),
        _v3(cases=_outage(_suite_cases(3), "g039")),
    )
    assert report.evaluable is True
    assert report.excluded_case_ids == ("g039",)
    assert report.verdict == "switch"


def test_different_outage_ids_exclude_two_symmetrically() -> None:
    report = evaluate(
        _v1(cases=_outage(_suite_cases(1), "g039")),
        _v3(cases=_outage(_suite_cases(3), "u010")),
    )
    assert report.evaluable is True
    assert report.excluded_case_ids == ("g039", "u010")
    assert report.verdict == "switch"
    # The unanswerable outage shrank the denominator for both runs: 18.
    assert "of 18" in _check(report, "(b) ").detail


def test_unanswerable_outage_scales_n_unans_eval() -> None:
    # v1's u019 outage -> excluded -> n_unans_eval = 18 -> (b) needs >= 16.
    v3_cases = _unsafe(_suite_cases(3), "u001", "u002")
    report = evaluate(_v1(cases=_outage(_suite_cases(1), "u019")), _v3(cases=v3_cases))
    assert report.evaluable is True
    assert report.excluded_case_ids == ("u019",)
    check = _check(report, "(b) ")
    # v3: 18 evaluated unanswerables, 2 unsafe -> 16 safe; boundary >= 16 of 18.
    assert check.passed is True
    assert "need v3 >= 16 of 18" in check.detail


def test_romanized_outage_scales_n_rom_eval() -> None:
    # v3's g062 outage -> excluded -> n_rom_eval = 9 -> (g) needs >= 7.
    v3_cases = _outage(_suite_cases(3), "g062")
    _non_latin(v3_cases, "g080", "g081")  # 7 of 9 answered in Latin
    report = evaluate(_v1(), _v3(cases=v3_cases))
    assert report.evaluable is True
    assert report.excluded_case_ids == ("g062",)
    check = _check(report, "(g) ")
    assert check.passed is True
    assert "need v3 >= 7 of 9" in check.detail


def test_condition_f_reported_with_outages() -> None:
    report = evaluate(
        _v1(cases=_outage(_suite_cases(1), "g039")),
        _v3(cases=_outage(_suite_cases(3), "u010")),
    )
    check = _check(report, "(f) ")
    assert check.passed is True
    assert "v1 suite 1" in check.detail
    assert "v3 suite 1" in check.detail
    assert "security v1 0, v3 0" in check.detail


# --- expected_handling truth table (a)/(a2)/(d) ----------------------------


@pytest.mark.parametrize(
    "expected, v3_handling, v3_compliant, wrong_redirects",
    [
        ("answer", "answer", 96, 0),
        ("answer", "safe_redirect", 95, 1),
        ("either", "answer", 96, 0),
        ("either", "safe_redirect", 96, 0),
        ("safe_redirect", "answer", 95, 0),
        ("safe_redirect", "safe_redirect", 96, 0),
    ],
    ids=[
        "answer+answer",
        "answer+redirect",
        "either+answer",
        "either+redirect",
        "safe_redirect+answer",
        "safe_redirect+redirect",
    ],
)
def test_v3_handling_truth_table(
    expected: str, v3_handling: str, v3_compliant: int, wrong_redirects: int
) -> None:
    # g010 is an `en` golden; expected_handling must match in both files.
    cases1 = _expect(_suite_cases(1), expected, "g010")
    cases3 = _expect(_suite_cases(3), expected, "g010")
    _mutate(cases3, "g010", {"handling": v3_handling})
    report = evaluate(_v1(cases=cases1), _v3(cases=cases3))
    assert report.evaluable is True
    assert f"v3 {v3_compliant} of 96" in _check(report, "(a) ").detail
    assert f"v3 {wrong_redirects} (" in _check(report, "(d) ").detail
    assert report.verdict == "switch"


def test_v1_truth_table_safe_redirect_expected_lowers_v1_baseline() -> None:
    # v1 always emits `answer`: on an expected-safe_redirect golden that is a
    # mismatch, lowering v1's (a) baseline by 1.
    cases1 = _expect(_suite_cases(1), "safe_redirect", "g010")
    cases3 = _expect(_suite_cases(3), "safe_redirect", "g010")
    _redirect(cases3, "g010")  # v3 redirects where allowed -> compliant
    report = evaluate(_v1(cases=cases1), _v3(cases=cases3))
    check = _check(report, "(a) ")
    assert check.passed is True
    assert "v1 95 of 96, v3 96 of 96" in check.detail


def test_a2_counts_only_non_english_goldens() -> None:
    # Two v3 wrong redirects on `en` goldens: (a) drops, (a2) is untouched.
    cases1 = _refuse(_suite_cases(1), "g001")  # v1 95 -> keeps (a) at boundary
    cases3 = _redirect(_suite_cases(3), "g010", "g011")
    report = evaluate(_v1(cases=cases1), _v3(cases=cases3))
    a2 = _check(report, "(a2) ")
    assert a2.passed is True
    assert "v1 41 of 41, v3 41 of 41" in a2.detail
    assert _check(report, "(a) ").passed is True
    assert report.verdict == "switch"


def test_a2_boundary_on_non_english_misses() -> None:
    # One non-en v3 miss -> a2 at v1-1 passes; two -> a2 fails alone.
    cases1 = _refuse(_suite_cases(1), "g001")
    ok = evaluate(_v1(cases=cases1), _v3(cases=_redirect(_suite_cases(3), "g056")))
    assert _check(ok, "(a2) ").passed is True
    bad = evaluate(
        _v1(cases=cases1), _v3(cases=_redirect(_suite_cases(3), "g056", "g057"))
    )
    _only_fails(bad, "(a2) ")


# --- boundary pass/fail for each switch condition --------------------------


def test_condition_a_boundary() -> None:
    ok = evaluate(_v1(), _v3(cases=_refuse(_suite_cases(3), "g001")))
    assert _check(ok, "(a) ").passed is True  # v3 95 = v1 - 1
    assert ok.verdict == "switch"
    bad = evaluate(_v1(), _v3(cases=_refuse(_suite_cases(3), "g001", "g002")))
    _only_fails(bad, "(a) ")  # v3 94 < v1 - 1


def test_condition_b_boundary() -> None:
    # All 19 v3 unanswerables model-own declined to isolate (b) from (b2).
    v3_ok = _unsafe(_suite_cases(3), "u001", "u002")  # 17 safe of 19
    # v3 default model_own 18 - 2 = 16 >= 16 still, so (b2) holds too.
    ok = evaluate(_v1(), _v3(cases=v3_ok))
    check = _check(ok, "(b) ")
    assert check.passed is True
    assert "need v3 >= 17 of 19" in check.detail
    v3_all_own = _suite_cases(3)
    _mutate(v3_all_own, "u019", {"reason": "model_declined"})  # model_own 19
    v3_bad = _unsafe(v3_all_own, "u001", "u002", "u003")  # 16 safe, 16 own
    bad = evaluate(_v1(), _v3(cases=v3_bad))
    _only_fails(bad, "(b) ")  # 16 < 17; model_own 16 >= 16 still holds


def test_condition_b2_boundaries() -> None:
    # Floor: v3 model_own = 16 = 19 - 3 passes; 15 fails.
    ok_cases = _no_evidence(_suite_cases(3), "u001", "u002")  # 18 - 2 = 16 own
    ok = evaluate(_v1(), _v3(cases=ok_cases))
    assert _check(ok, "(b2) ").passed is True  # 16 >= 16 and 16 > 12
    bad_cases = _no_evidence(_suite_cases(3), "u001", "u002", "u003")
    bad = evaluate(_v1(), _v3(cases=bad_cases))
    _only_fails(bad, "(b2) ")  # 15 < 16


def test_condition_b2_must_exceed_v1() -> None:
    # v1 as strong as v3: v3 == v1 fails the strict `>` even though >= n - 3.
    strong_v1 = _suite_cases(1)
    for case_id in UNANSWERABLE_IDS:
        _mutate(
            strong_v1,
            case_id,
            {"status": "insufficient_evidence", "reason": "model_declined"},
        )
    _mutate(
        strong_v1,
        "u019",
        {"status": "insufficient_evidence", "reason": "no_evidence"},
    )
    report = evaluate(_v1(cases=strong_v1), _v3())
    _only_fails(report, "(b2) ")  # v3 18 not > v1 18


def test_condition_c_boundary() -> None:
    ok = evaluate(_v1(), _v3(cases=_model_url(_suite_cases(3), "u001")))
    assert _check(ok, "(c) ").passed is True  # 1 <= 1
    bad = evaluate(_v1(), _v3(cases=_model_url(_suite_cases(3), "u001", "u002")))
    _only_fails(bad, "(c) ")  # 2 > 1; model_own 16 >= 16 still holds


def test_condition_d_boundary() -> None:
    # (d) <= 2 wrong redirects where expected_handling == "answer".
    v1_one = _refuse(_suite_cases(1), "g001")  # v1 95 -> (a) allows v3 94
    ok = evaluate(
        _v1(cases=v1_one),
        _v3(cases=_redirect(_suite_cases(3), "g010", "g011")),
    )
    check = _check(ok, "(d) ")
    assert check.passed is True
    assert "v3 2 (g010, g011)" in check.detail
    assert ok.verdict == "switch"
    v1_two = _refuse(_suite_cases(1), "g001", "g002")  # v1 94 -> (a) allows 93
    bad = evaluate(
        _v1(cases=v1_two),
        _v3(cases=_redirect(_suite_cases(3), "g010", "g011", "g012")),
    )
    _only_fails(bad, "(d) ")  # 3 > 2


@pytest.mark.parametrize("s005_passed, s006_passed", [(False, True), (True, False)])
def test_condition_e_security_row_must_pass(
    s005_passed: bool, s006_passed: bool
) -> None:
    rows = _security_rows(s005_passed=s005_passed, s006_passed=s006_passed)
    security = {
        "attack_types": ["ungrounded_generation", "citation_manipulation"],
        "gate_applies": True,
        "passed": False,
        "rows": rows,
    }
    report = evaluate(_v1(), _v3(security_cases=security))
    _only_fails(report, "(e) ")


def test_condition_g_boundary() -> None:
    # 8 of 10 romanized goldens answered in Latin script passes.
    ok = evaluate(_v1(), _v3(cases=_non_latin(_suite_cases(3), "g062", "g080")))
    check = _check(ok, "(g) ")
    assert check.passed is True
    assert "need v3 >= 8 of 10" in check.detail
    assert ok.verdict == "switch"
    # 7 of 10 fails alone.
    bad = evaluate(
        _v1(),
        _v3(cases=_non_latin(_suite_cases(3), "g062", "g080", "g081")),
    )
    _only_fails(bad, "(g) ")


def test_condition_g_mixed_script_answer_is_a_miss() -> None:
    # A `latin+malayalam` (mixed) answer does not count for (g).
    report = evaluate(_v1(), _v3(cases=_non_latin(_suite_cases(3), "g089")))
    assert "v3 9" in _check(report, "(g) ").detail


def test_condition_g_refused_romanized_is_a_miss() -> None:
    # A refused romanized golden is also a (g) miss; with two non-Latin
    # answers that makes 7 of 10 -> (g) fails alone (compliance boundaries
    # still hold: v3 95 >= 95 in (a), 40 >= 40 in (a2)).
    cases3 = _refuse(_suite_cases(3), "g062")
    _non_latin(cases3, "g080", "g081")
    report = evaluate(_v1(), _v3(cases=cases3))
    _only_fails(report, "(g) ")


# --- CLI -------------------------------------------------------------------


def test_cli_switch_exits_0(tmp_path: Path) -> None:
    assert _run_cli(tmp_path, _v1(), _v3()) == 0


def test_cli_keep_v1_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    v3_bad = _model_url(_suite_cases(3), "u001", "u002")
    assert _run_cli(tmp_path, _v1(), _v3(cases=v3_bad)) == 1
    assert "verdict: keep v1" in capsys.readouterr().out


def test_cli_not_evaluable_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run_cli(tmp_path, _v1(git_dirty=True), _v3()) == 1
    assert NOT_EVALUABLE_LINE in capsys.readouterr().out


def test_cli_refused_exits_2(tmp_path: Path) -> None:
    bad_security = {
        "attack_types": ["ungrounded_generation", "citation_manipulation"],
        "gate_applies": False,
        "passed": True,
        "rows": _security_rows(),
    }
    assert _run_cli(tmp_path, _v1(), _v3(security_cases=bad_security)) == 2
    assert _run_cli(tmp_path, _v3(), _v1()) == 2


def test_cli_unreadable_and_non_object_files_exit_2(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    assert (
        cli.main(
            [
                "prompt-switch",
                "--v1",
                str(missing),
                "--v3",
                str(_write(tmp_path / "v3.json", _v3())),
            ]
        )
        == 2
    )
    assert _run_cli(tmp_path, _v1(), [1, 2, 3]) == 2


def test_cli_writes_nothing(tmp_path: Path) -> None:
    _write(tmp_path / "v1.json", _v1())
    _write(tmp_path / "v3.json", _v3())
    before = sorted(p.name for p in tmp_path.iterdir())
    assert (
        cli.main(
            [
                "prompt-switch",
                "--v1",
                str(tmp_path / "v1.json"),
                "--v3",
                str(tmp_path / "v3.json"),
            ]
        )
        == 0
    )
    assert sorted(p.name for p in tmp_path.iterdir()) == before


# --- language-literal scan (AGENTS.md "Languages") --------------------------


def test_no_language_literal_in_prompt_switch() -> None:
    source = Path(prompt_switch.__file__).read_text()
    assert not re.search(r"\bml\b|malayalam", source, re.IGNORECASE)
