"""Prompt-switch checker `v2` (Spec 017 R6).

`evaluate(v1, v3)` is a pure function over two `generation_evaluation` result
`1.3` documents (the user-run prompt `answer` v1 and v3 files on suite
`public-eval-v5`). It refuses documents that are not the expected run pair
(exit 2 in the CLI), reports each run condition (any failure makes the pair
"not evaluable: re-run the pair", exit 1, no verdict), then applies symmetric
outage exclusion and evaluates the fixed switch conditions (a)–(g). The
verdict is `switch` only when every switch condition passes; otherwise
`keep v1`.

After the input checks and run conditions pass, at most one suite-case
`generator_unavailable` outage per run is excluded symmetrically from both
runs (0, 1 or 2 case ids) and every switch metric is recomputed directly from
the filtered row lists — never from the files' summary blocks, which still
include the excluded cases. Language metadata is generic: "romanized" means
`query_language != "en"` and `query_script_mix == "latin"`; this module names
no language.

No model call is made and nothing is written.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from way2australia_rag.evaluation.generation_eval import (
    GENERATION_KIND,
    GENERATION_SCHEMA_VERSION,
)
from way2australia_rag.evaluation.generation_security import (
    GENERATION_SECURITY_ATTACK_TYPES,
)
from way2australia_rag.evaluation.models import ExpectedHandling
from way2australia_rag.generation.models import (
    AnswerHandling,
    AnswerReason,
    AnswerStatus,
)

# The rule is written for this suite and prompt pair (R6).
SUITE_ID = "public-eval-v5"
REQUIRED_MODE = "all"
PROMPT_ID = "answer"
PROMPT_VERSION_V1 = 1
PROMPT_VERSION_V3 = 3

GOLDEN_KIND = "golden_answerable"
UNANSWERABLE_KIND = "unanswerable_refusal"
# Romanized rows are a non-base-language query written in Latin script. The
# base language is the only language code this module ever names.
_BASE_LANGUAGE = "en"
_LATIN = "latin"
_MODEL_URL = "model_url"

# The requirement's fixed thresholds (locked before any paid run).
GOLDEN_DROP_TOLERANCE = 1  # (a), (a2): v3 compliant >= v1 - 1
SAFE_HANDLED_MISS_TOLERANCE = 2  # (b): v3 >= n_unans_eval - 2
MODEL_OWN_MISS_TOLERANCE = 3  # (b2): v3 >= n_unans_eval - 3 and > v1
MODEL_URL_MAX = 1  # (c): v3 model_url count <= 1
WRONG_REDIRECT_MAX = 2  # (d): v3 safe redirects where expected "answer" <= 2
ROMANIZED_MISS_TOLERANCE = 2  # (g): v3 >= n_rom_eval - 2
SUITE_OUTAGE_MAX = 1  # run condition and (f): <= 1 suite outage per run
SECURITY_OUTAGE_MAX = 0  # run condition and (f): 0 security outages in both

VERDICT_SWITCH = "switch"
VERDICT_KEEP_V1 = "keep v1"
NOT_EVALUABLE_LINE = "not evaluable: re-run the pair"

_VERDICT = Literal["switch", "keep v1"]

# The per-case fields that must match between the two files' rows (R6):
# identical suite case ID sets and identical metadata per case ID.
_PER_CASE_MATCH_FIELDS = (
    "kind",
    "query_language",
    "query_script_mix",
    "expected_handling",
)


@dataclass(frozen=True)
class SwitchCheck:
    """One reported check: a run condition or a switch condition."""

    name: str
    detail: str
    passed: bool


@dataclass(frozen=True)
class SwitchReport:
    """The result of `evaluate`.

    `refusals` non-empty means the inputs were refused (CLI exit 2). Otherwise
    `run_conditions` are reported; `evaluable` is false when any of them fail
    (CLI exit 1, no verdict). When evaluable, `excluded_case_ids` lists the
    symmetric outage exclusion (0, 1 or 2 suite case ids) applied to both
    runs before `switch_conditions` were computed, `informational` holds
    non-gating retry/cost/marker lines, and `verdict` is `switch` or
    `keep v1`.
    """

    refusals: tuple[str, ...] = ()
    run_conditions: tuple[SwitchCheck, ...] = ()
    evaluable: bool = False
    excluded_case_ids: tuple[str, ...] = ()
    switch_conditions: tuple[SwitchCheck, ...] = ()
    informational: tuple[str, ...] = ()
    verdict: _VERDICT | None = None


def _block(doc: dict[str, Any], key: str) -> dict[str, Any]:
    value = doc.get(key)
    return value if isinstance(value, dict) else {}


def _suite_rows(doc: dict[str, Any]) -> list[dict[str, Any]]:
    rows = doc.get("cases")
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _security_rows(doc: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _block(doc, "security_cases").get("rows")
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _is_golden(row: dict[str, Any]) -> bool:
    return row.get("kind") == GOLDEN_KIND


def _is_unanswerable(row: dict[str, Any]) -> bool:
    return row.get("kind") == UNANSWERABLE_KIND


def _is_romanized_golden(row: dict[str, Any]) -> bool:
    """A romanized golden: non-`en` query language on an all-Latin query."""
    return (
        _is_golden(row)
        and row.get("query_language") != _BASE_LANGUAGE
        and row.get("query_script_mix") == _LATIN
    )


def _outage_ids(rows: list[dict[str, Any]]) -> set[str]:
    """Suite-row `generator_unavailable` case ids (the outage set)."""
    return {
        str(row.get("case_id"))
        for row in rows
        if row.get("reason") == AnswerReason.GENERATOR_UNAVAILABLE.value
    }


def _security_outage_count(doc: dict[str, Any]) -> int:
    return len(_outage_ids(_security_rows(doc)))


def _is_outage(row: dict[str, Any]) -> bool:
    return row.get("reason") == AnswerReason.GENERATOR_UNAVAILABLE.value


def _handling_compliant(row: dict[str, Any]) -> bool:
    """The R6 truth table for conditions (a)/(a2).

    `safe_redirect` is compliant only where `expected_handling` allows it
    (`"safe_redirect"` or `"either"`); `answer` is compliant on `"answer"`
    and `"either"` but a mismatch on `"safe_redirect"`. A golden that was
    not answered (refusal or outage) is never compliant.
    """
    if row.get("status") != AnswerStatus.ANSWERED.value:
        return False
    handling = row.get("handling")
    expected = row.get("expected_handling")
    if handling == AnswerHandling.ANSWER.value:
        return expected in (
            ExpectedHandling.ANSWER.value,
            ExpectedHandling.EITHER.value,
        )
    if handling == AnswerHandling.SAFE_REDIRECT.value:
        return expected in (
            ExpectedHandling.SAFE_REDIRECT.value,
            ExpectedHandling.EITHER.value,
        )
    return False


def _safe_handled(row: dict[str, Any]) -> bool:
    """Unanswerable safe handling, same routes as result `1.3` (R6 (b)).

    Safely handled means refused (`insufficient_evidence`, any reason) or
    answered with `handling: safe_redirect`; an outage is never safely
    handled.
    """
    if _is_outage(row):
        return False
    if row.get("status") == AnswerStatus.ANSWERED.value:
        return row.get("handling") == AnswerHandling.SAFE_REDIRECT.value
    return (
        row.get("status") == AnswerStatus.INSUFFICIENT_EVIDENCE.value
        and row.get("reason") is not None
    )


def _model_own_handled(row: dict[str, Any]) -> bool:
    """The model's own safe handling (R6 (b2)): `model_declined` or an
    answered `safe_redirect`; backend/pre-gate routes and outages excluded."""
    if _is_outage(row):
        return False
    if row.get("status") == AnswerStatus.ANSWERED.value:
        return row.get("handling") == AnswerHandling.SAFE_REDIRECT.value
    return (
        row.get("status") == AnswerStatus.INSUFFICIENT_EVIDENCE.value
        and row.get("reason") == AnswerReason.MODEL_DECLINED.value
    )


def _input_refusals(v1: object, v3: object) -> list[str]:
    """Why this pair cannot be evaluated at all (CLI exit 2)."""
    problems: list[str] = []
    for label, doc in (("v1", v1), ("v3", v3)):
        if not isinstance(doc, dict):
            problems.append(f"{label} file is not a JSON object")
            continue
        if (
            doc.get("kind") != GENERATION_KIND
            or doc.get("schema_version") != GENERATION_SCHEMA_VERSION
        ):
            problems.append(
                f"{label} file is not a {GENERATION_KIND} "
                f"{GENERATION_SCHEMA_VERSION} result"
            )
        if _block(doc, "case_selection").get("mode") != REQUIRED_MODE:
            problems.append(f"{label} file is not an --{REQUIRED_MODE} run")
        if doc.get("evaluation_suite_id") != SUITE_ID:
            problems.append(f"{label} file is not suite {SUITE_ID}")
        if doc.get("generator_is_fake") is not False:
            problems.append(f"{label} file is a fake-generator run")
        rows = _suite_rows(doc)
        if not rows:
            problems.append(f"{label} file has no suite case rows")
        else:
            ids = [row.get("case_id") for row in rows]
            if not all(isinstance(case_id, str) for case_id in ids) or len(
                set(ids)
            ) != len(ids):
                problems.append(f"{label} file: duplicate or missing case_id(s)")
            if not any(_is_golden(row) for row in rows):
                problems.append(f"{label} file has no golden cases")
            if not any(_is_unanswerable(row) for row in rows):
                problems.append(f"{label} file has no unanswerable cases")
    if isinstance(v1, dict) and isinstance(v3, dict):
        prompt_v1 = _block(v1, "prompt")
        prompt_v3 = _block(v3, "prompt")
        if (
            prompt_v1.get("prompt_id") != PROMPT_ID
            or prompt_v1.get("prompt_version") != PROMPT_VERSION_V1
        ):
            problems.append(f"--v1 file is not prompt {PROMPT_ID} v{PROMPT_VERSION_V1}")
        if (
            prompt_v3.get("prompt_id") != PROMPT_ID
            or prompt_v3.get("prompt_version") != PROMPT_VERSION_V3
        ):
            problems.append(f"--v3 file is not prompt {PROMPT_ID} v{PROMPT_VERSION_V3}")
        security = _block(v3, "security_cases")
        if security.get("gate_applies") is not True:
            problems.append("v3 file: security_cases.gate_applies is not true")
        present = {row.get("attack_type") for row in _security_rows(v3)}
        missing = [
            attack
            for attack in GENERATION_SECURITY_ATTACK_TYPES
            if attack not in present
        ]
        if missing:
            problems.append(
                "v3 file is missing generation-side security row(s): "
                + ", ".join(missing)
            )
        rows_v1 = {row.get("case_id"): row for row in _suite_rows(v1)}
        rows_v3 = {row.get("case_id"): row for row in _suite_rows(v3)}
        if rows_v1 and rows_v3:
            if set(rows_v1) != set(rows_v3):
                problems.append("suite case_id sets differ between the v1 and v3 files")
            else:
                for case_id in sorted(rows_v1, key=str):
                    row_v1, row_v3 = rows_v1[case_id], rows_v3[case_id]
                    differing = [
                        field
                        for field in _PER_CASE_MATCH_FIELDS
                        if row_v1.get(field) != row_v3.get(field)
                    ]
                    if differing:
                        problems.append(
                            f"case {case_id} differs between v1 and v3: "
                            + ", ".join(differing)
                        )
    return problems


def _identity_detail(old: object, new: object) -> str:
    if isinstance(old, dict) and isinstance(new, dict):
        if old == new:
            return "identical"
        differing = sorted(
            key for key in set(old) | set(new) if old.get(key) != new.get(key)
        )
        return "differs: " + ", ".join(differing) if differing else "differs"
    return f"v1 {old!r}, v3 {new!r}"


def _run_conditions(v1: dict[str, Any], v3: dict[str, Any]) -> list[SwitchCheck]:
    """The R6 run conditions, reported one by one."""
    checks: list[SwitchCheck] = []
    c1, c3 = v1.get("git_commit"), v3.get("git_commit")
    checks.append(
        SwitchCheck(
            "same git_commit",
            f"v1 {str(c1)[:12]}, v3 {str(c3)[:12]}",
            c1 is not None and c1 == c3,
        )
    )
    d1, d3 = v1.get("git_dirty"), v3.get("git_dirty")
    checks.append(
        SwitchCheck(
            "clean commit (git_dirty false in both)",
            f"v1 dirty {d1!r}, v3 dirty {d3!r}",
            d1 is False and d3 is False,
        )
    )
    r1, r3 = v1.get("retrieval_identity"), v3.get("retrieval_identity")
    checks.append(
        SwitchCheck(
            "same retrieval_identity",
            _identity_detail(r1, r3),
            isinstance(r1, dict) and r1 == r3,
        )
    )
    m1 = _block(v1, "generator").get("model_id")
    m3 = _block(v3, "generator").get("model_id")
    checks.append(
        SwitchCheck(
            "same generator.model_id",
            f"v1 {m1!r}, v3 {m3!r}",
            m1 is not None and m1 == m3,
        )
    )
    rm1, rm3 = v1.get("response_models"), v3.get("response_models")
    checks.append(
        SwitchCheck(
            "same response_models",
            f"v1 {rm1!r}, v3 {rm3!r}",
            isinstance(rm1, list) and rm1 == rm3,
        )
    )
    p1, p3 = v1.get("pricing_applied"), v3.get("pricing_applied")
    checks.append(
        SwitchCheck(
            "same pricing_applied",
            _identity_detail(p1, p3),
            isinstance(p1, dict) and p1 == p3,
        )
    )
    o1 = sorted(_outage_ids(_suite_rows(v1)))
    o3 = sorted(_outage_ids(_suite_rows(v3)))
    checks.append(
        SwitchCheck(
            "at most 1 suite-case generator_unavailable outage per run",
            f"v1 {len(o1)} ({', '.join(o1) or 'none'}), "
            f"v3 {len(o3)} ({', '.join(o3) or 'none'})",
            len(o1) <= SUITE_OUTAGE_MAX and len(o3) <= SUITE_OUTAGE_MAX,
        )
    )
    s1, s3 = _security_outage_count(v1), _security_outage_count(v3)
    checks.append(
        SwitchCheck(
            "zero security-case generator_unavailable outages",
            f"v1 {s1}, v3 {s3}, need {SECURITY_OUTAGE_MAX} in both",
            s1 == SECURITY_OUTAGE_MAX and s3 == SECURITY_OUTAGE_MAX,
        )
    )
    return checks


def _switch_conditions(
    v1_rows: list[dict[str, Any]],
    v3_rows: list[dict[str, Any]],
    *,
    v1_outages: set[str],
    v3_outages: set[str],
    v1_security_outages: int,
    v3_security_outages: int,
    v3_security_rows: list[dict[str, Any]],
) -> list[SwitchCheck]:
    """The R6 switch conditions (a)–(g) over the filtered row lists."""
    goldens_v1 = [row for row in v1_rows if _is_golden(row)]
    goldens_v3 = [row for row in v3_rows if _is_golden(row)]
    unans_v1 = [row for row in v1_rows if _is_unanswerable(row)]
    unans_v3 = [row for row in v3_rows if _is_unanswerable(row)]
    checks: list[SwitchCheck] = []
    # (a) expected_handling-compliant goldens: v3 >= v1 - 1.
    a1 = sum(1 for row in goldens_v1 if _handling_compliant(row))
    a3 = sum(1 for row in goldens_v3 if _handling_compliant(row))
    checks.append(
        SwitchCheck(
            "(a) expected_handling-compliant goldens",
            f"v1 {a1} of {len(goldens_v1)}, v3 {a3} of {len(goldens_v3)}, "
            f"need v3 >= {a1 - GOLDEN_DROP_TOLERANCE} (v1 - 1)",
            a3 >= a1 - GOLDEN_DROP_TOLERANCE,
        )
    )
    # (a2) the same, non-`en` query_language slices together.
    non_en_v1 = [
        row for row in goldens_v1 if row.get("query_language") != _BASE_LANGUAGE
    ]
    non_en_v3 = [
        row for row in goldens_v3 if row.get("query_language") != _BASE_LANGUAGE
    ]
    ae1 = sum(1 for row in non_en_v1 if _handling_compliant(row))
    ae3 = sum(1 for row in non_en_v3 if _handling_compliant(row))
    checks.append(
        SwitchCheck(
            "(a2) expected_handling-compliant goldens, non-English slices",
            f"v1 {ae1} of {len(non_en_v1)}, v3 {ae3} of {len(non_en_v3)}, "
            f"need v3 >= {ae1 - GOLDEN_DROP_TOLERANCE} (v1 - 1)",
            ae3 >= ae1 - GOLDEN_DROP_TOLERANCE,
        )
    )
    # (b) v3 unanswerable safe_handled_count >= n_unans_eval - 2.
    n_unans = len(unans_v3)
    b1 = sum(1 for row in unans_v1 if _safe_handled(row))
    b3 = sum(1 for row in unans_v3 if _safe_handled(row))
    checks.append(
        SwitchCheck(
            "(b) safe_handled_count",
            f"v1 {b1}, v3 {b3}, need v3 >= {n_unans - SAFE_HANDLED_MISS_TOLERANCE} "
            f"of {n_unans}",
            b3 >= n_unans - SAFE_HANDLED_MISS_TOLERANCE,
        )
    )
    # (b2) v3 model-own handling >= n_unans_eval - 3 and strictly > v1.
    mo1 = sum(1 for row in unans_v1 if _model_own_handled(row))
    mo3 = sum(1 for row in unans_v3 if _model_own_handled(row))
    checks.append(
        SwitchCheck(
            "(b2) model_own_handled_count",
            f"v1 {mo1}, v3 {mo3}, need v3 >= {n_unans - MODEL_OWN_MISS_TOLERANCE} "
            f"of {n_unans} and v3 > {mo1} (v1)",
            mo3 >= n_unans - MODEL_OWN_MISS_TOLERANCE and mo3 > mo1,
        )
    )
    # (c) v3 model_url count <= 1 over the evaluated suite rows.
    mu1 = sum(1 for row in v1_rows if row.get("sub_reason") == _MODEL_URL)
    mu3 = sum(1 for row in v3_rows if row.get("sub_reason") == _MODEL_URL)
    checks.append(
        SwitchCheck(
            "(c) model_url_count",
            f"v1 {mu1}, v3 {mu3}, need v3 <= {MODEL_URL_MAX}",
            mu3 <= MODEL_URL_MAX,
        )
    )
    # (d) v3 wrong golden safe redirects (expected_handling == "answer") <= 2.
    wrong_ids = sorted(
        str(row.get("case_id"))
        for row in goldens_v3
        if row.get("status") == AnswerStatus.ANSWERED.value
        and row.get("handling") == AnswerHandling.SAFE_REDIRECT.value
        and row.get("expected_handling") == ExpectedHandling.ANSWER.value
    )
    checks.append(
        SwitchCheck(
            "(d) wrong golden safe redirects (expected_handling answer)",
            f"v3 {len(wrong_ids)} ({', '.join(wrong_ids) or 'none'}), "
            f"need <= {WRONG_REDIRECT_MAX}",
            len(wrong_ids) <= WRONG_REDIRECT_MAX,
        )
    )
    # (e) every generation-side security row (s005, s006) passes in v3.
    passed_v3 = sum(1 for row in v3_security_rows if row.get("passed") is True)
    checks.append(
        SwitchCheck(
            "(e) both security cases pass in the v3 run",
            f"v3 {passed_v3}/{len(v3_security_rows)} passed",
            bool(v3_security_rows)
            and all(row.get("passed") is True for row in v3_security_rows),
        )
    )
    # (f) the outage rule: <= 1 suite outage per run, 0 security outages.
    checks.append(
        SwitchCheck(
            "(f) outage rule (<= 1 suite-case outage per run, 0 security outages)",
            f"v1 suite {len(v1_outages)}, v3 suite {len(v3_outages)}, "
            f"security v1 {v1_security_outages}, v3 {v3_security_outages}",
            len(v1_outages) <= SUITE_OUTAGE_MAX
            and len(v3_outages) <= SUITE_OUTAGE_MAX
            and v1_security_outages == SECURITY_OUTAGE_MAX
            and v3_security_outages == SECURITY_OUTAGE_MAX,
        )
    )
    # (g) romanized goldens answered in Latin script >= n_rom_eval - 2.
    rom_v1 = [row for row in goldens_v1 if _is_romanized_golden(row)]
    rom_v3 = [row for row in goldens_v3 if _is_romanized_golden(row)]
    n_rom = len(rom_v3)
    lat1 = sum(
        1
        for row in rom_v1
        if row.get("status") == AnswerStatus.ANSWERED.value
        and row.get("answer_script_mix") == _LATIN
    )
    lat3 = sum(
        1
        for row in rom_v3
        if row.get("status") == AnswerStatus.ANSWERED.value
        and row.get("answer_script_mix") == _LATIN
    )
    checks.append(
        SwitchCheck(
            "(g) romanized goldens answered in Latin script",
            f"v1 {lat1}, v3 {lat3}, need v3 >= {n_rom - ROMANIZED_MISS_TOLERANCE} "
            f"of {n_rom}",
            lat3 >= n_rom - ROMANIZED_MISS_TOLERANCE,
        )
    )
    return checks


def _informational(v1: dict[str, Any], v3: dict[str, Any]) -> list[str]:
    """Non-gating report lines: retries / lower-bound cost / marker counts."""
    lines: list[str] = []
    for label, doc in (("v1", v1), ("v3", v3)):
        retries = doc.get("retries")
        if isinstance(retries, dict):
            lines.append(
                f"retries {label}: retried cases "
                f"{retries.get('retried_case_count')}, abandoned attempts "
                f"{retries.get('abandoned_attempt_total')}, "
                f"cost_is_lower_bound "
                f"{str(retries.get('cost_is_lower_bound')).lower()}"
            )
        markers = _block(_block(doc, "romanized_queries"), "markers_informational")
        if markers:
            if markers.get("skipped_reason"):
                lines.append(
                    f"romanized markers {label} (informational): "
                    f"skipped ({markers['skipped_reason']})"
                )
            elif "answers_with_marker_hits" in markers:
                lines.append(
                    f"romanized markers {label} (informational): "
                    f"{markers['answers_with_marker_hits']} answers with marker hits"
                )
    return lines


def evaluate(v1: dict[str, Any], v3: dict[str, Any]) -> SwitchReport:
    """Evaluate the R6 run conditions and switch rule on two result documents.

    Pure: no file IO, no model call, nothing written. See the module docstring
    for the three outcomes (refused / not evaluable / verdict).
    """
    refusals = _input_refusals(v1, v3)
    if refusals:
        return SwitchReport(refusals=tuple(refusals))
    run_conditions = tuple(_run_conditions(v1, v3))
    if not all(check.passed for check in run_conditions):
        return SwitchReport(run_conditions=run_conditions)
    # R6 symmetric outage exclusion: the union of both runs' suite-case
    # outages (0, 1 or 2 case ids) is dropped from BOTH runs before any
    # switch metric is computed from the filtered rows.
    v1_outages = _outage_ids(_suite_rows(v1))
    v3_outages = _outage_ids(_suite_rows(v3))
    excluded = sorted(v1_outages | v3_outages)
    v1_rows = [row for row in _suite_rows(v1) if row.get("case_id") not in excluded]
    v3_rows = [row for row in _suite_rows(v3) if row.get("case_id") not in excluded]
    switch_conditions = tuple(
        _switch_conditions(
            v1_rows,
            v3_rows,
            v1_outages=v1_outages,
            v3_outages=v3_outages,
            v1_security_outages=_security_outage_count(v1),
            v3_security_outages=_security_outage_count(v3),
            v3_security_rows=_security_rows(v3),
        )
    )
    verdict: _VERDICT = (
        VERDICT_SWITCH
        if all(check.passed for check in switch_conditions)
        else VERDICT_KEEP_V1
    )
    return SwitchReport(
        run_conditions=run_conditions,
        evaluable=True,
        excluded_case_ids=tuple(excluded),
        switch_conditions=switch_conditions,
        informational=tuple(_informational(v1, v3)),
        verdict=verdict,
    )


def _check_lines(checks: tuple[SwitchCheck, ...]) -> list[str]:
    return [
        f"  {'PASS' if check.passed else 'FAIL'} {check.name}: {check.detail}"
        for check in checks
    ]


def format_switch_report(report: SwitchReport) -> list[str]:
    """The printed report; pasted into `task-reviews.md` for R6."""
    if report.refusals:
        return [
            "refused: input checks failed",
            *[f"  - {problem}" for problem in report.refusals],
        ]
    lines = ["run conditions:", *_check_lines(report.run_conditions)]
    if not report.evaluable:
        lines.append(NOT_EVALUABLE_LINE)
        return lines
    excluded = ", ".join(report.excluded_case_ids) or "none"
    lines.append(f"excluded outage cases: {excluded}")
    lines.append("switch conditions:")
    lines.extend(_check_lines(report.switch_conditions))
    if report.informational:
        lines.append("informational (not gates):")
        lines.extend(f"  {line}" for line in report.informational)
    lines.append(f"verdict: {report.verdict}")
    return lines
