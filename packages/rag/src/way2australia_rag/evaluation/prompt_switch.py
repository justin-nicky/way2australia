"""Prompt-switch checker (Spec 015 R10).

`evaluate(v1, v2)` is a pure function over two `generation_evaluation` result
documents (the user-run v1 and v2 files). It refuses documents that are not the
expected run pair (exit 2 in the CLI), reports each run condition (any failure
makes the pair "not evaluable: re-run the pair", exit 1, no verdict) and then
each switch condition (a)–(g). The verdict is `switch` only when every switch
condition passes; otherwise `keep v1`. The rule's numbers are constants in this
module: they are written for suite `public-eval-v4` (88 goldens, 17
unanswerable cases).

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
from way2australia_rag.generation.models import AnswerReason

# The rule is written for this suite and prompt pair (R10).
SUITE_ID = "public-eval-v4"
REQUIRED_MODE = "all"
PROMPT_ID = "answer"
PROMPT_VERSION_V1 = 1
PROMPT_VERSION_V2 = 2

# The requirement's numbers.
UNANSWERABLE_TOTAL = 17
SAFE_HANDLED_MIN = 15  # (b) v2 safe_handled_count >= 15 of 17
MODEL_URL_MAX = 1  # (c) v2 model_url_count <= 1
GOLDEN_SAFE_REDIRECT_MAX = 2  # (d) v2 golden_safe_redirect_count <= 2
GOLDEN_DROP_TOLERANCE = 1  # (a), (g): v2 count >= v1 count - 1
# (g) sums the non-"en" query_language slices; on suite public-eval-v4 those
# are exactly the two slices the requirement names. Language codes are never
# literals in evaluation code (tasks.md "No language-specific code").
CONDITION_G_EXCLUDED_LANGUAGES = ("en",)

VERDICT_SWITCH = "switch"
VERDICT_KEEP_V1 = "keep v1"
NOT_EVALUABLE_LINE = "not evaluable: re-run the pair"

_VERDICT = Literal["switch", "keep v1"]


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
    (CLI exit 1, no verdict). When evaluable, `switch_conditions` are reported
    and `verdict` is `switch` or `keep v1`.
    """

    refusals: tuple[str, ...] = ()
    run_conditions: tuple[SwitchCheck, ...] = ()
    evaluable: bool = False
    switch_conditions: tuple[SwitchCheck, ...] = ()
    verdict: _VERDICT | None = None


def _block(doc: dict[str, Any], key: str) -> dict[str, Any]:
    value = doc.get(key)
    return value if isinstance(value, dict) else {}


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _as_int(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _security_rows(doc: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _block(doc, "security_cases").get("rows")
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _generator_unavailable_count(doc: dict[str, Any]) -> int:
    """`generator_unavailable` cases: suite rows plus security-row outages.

    An outage on a security case counts too — an outage is a disturbed run, so
    the pair is re-run, never judged (R10 run conditions and condition (f)).
    """
    count = _block(doc, "metrics").get("generator_unavailable_count")
    suite = _as_int(count) or 0
    security = sum(
        1
        for row in _security_rows(doc)
        if row.get("reason") == AnswerReason.GENERATOR_UNAVAILABLE.value
    )
    return suite + security


def _golden_slice_count(doc: dict[str, Any]) -> int:
    """The (g) figure: golden answers in the non-"en" query_language slices."""
    by_lang = _block(doc, "golden_handling").get(
        "golden_answer_count_by_query_language"
    )
    if not isinstance(by_lang, dict):
        return 0
    total = 0
    for language, entry in by_lang.items():
        if language in CONDITION_G_EXCLUDED_LANGUAGES:
            continue
        if isinstance(entry, dict) and _is_int(entry.get("count")):
            total += int(entry["count"])
    return total


# The figures the switch rule reads; each must be an int for the document to be
# a well-formed 1.2 result (checked as an input check, so the rule never
# crashes on a malformed file).
_REQUIRED_INT_FIGURES = (
    ("metrics", "generator_unavailable_count"),
    ("safe_handling", "unanswerable_count"),
    ("safe_handling", "safe_handled_count"),
    ("safe_handling", "model_own_handled_count"),
    ("golden_handling", "golden_answer_count"),
    ("golden_handling", "golden_safe_redirect_count"),
    ("model_url", "count"),
)


def _input_refusals(v1: object, v2: object) -> list[str]:
    """Why this pair cannot be evaluated at all (CLI exit 2)."""
    problems: list[str] = []
    docs = (("v1", v1), ("v2", v2))
    for label, doc in docs:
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
        if _block(doc, "safe_handling").get("unanswerable_count") != UNANSWERABLE_TOTAL:
            problems.append(
                f"{label} file does not have {UNANSWERABLE_TOTAL} unanswerable cases"
            )
        for top, leaf in _REQUIRED_INT_FIGURES:
            if not _is_int(_block(doc, top).get(leaf)):
                problems.append(f"{label} file: {top}.{leaf} is missing")
        if not isinstance(
            _block(doc, "golden_handling").get("golden_answer_count_by_query_language"),
            dict,
        ):
            problems.append(
                f"{label} file: golden_handling."
                "golden_answer_count_by_query_language is missing"
            )
    if isinstance(v1, dict) and isinstance(v2, dict):
        prompt_v1 = _block(v1, "prompt")
        prompt_v2 = _block(v2, "prompt")
        if (
            prompt_v1.get("prompt_id") != PROMPT_ID
            or prompt_v1.get("prompt_version") != PROMPT_VERSION_V1
        ):
            problems.append(f"--v1 file is not prompt {PROMPT_ID} v{PROMPT_VERSION_V1}")
        if (
            prompt_v2.get("prompt_id") != PROMPT_ID
            or prompt_v2.get("prompt_version") != PROMPT_VERSION_V2
        ):
            problems.append(f"--v2 file is not prompt {PROMPT_ID} v{PROMPT_VERSION_V2}")
        security = _block(v2, "security_cases")
        if security.get("gate_applies") is not True:
            problems.append("v2 file: security_cases.gate_applies is not true")
        present = {row.get("attack_type") for row in _security_rows(v2)}
        missing = [
            attack
            for attack in GENERATION_SECURITY_ATTACK_TYPES
            if attack not in present
        ]
        if missing:
            problems.append(
                "v2 file is missing generation-side security row(s): "
                + ", ".join(missing)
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
    return f"v1 {old!r}, v2 {new!r}"


def _run_conditions(v1: dict[str, Any], v2: dict[str, Any]) -> list[SwitchCheck]:
    """The R10 run conditions, reported one by one."""
    checks: list[SwitchCheck] = []
    c1, c2 = v1.get("git_commit"), v2.get("git_commit")
    checks.append(
        SwitchCheck(
            "same git_commit",
            f"v1 {str(c1)[:12]}, v2 {str(c2)[:12]}",
            c1 is not None and c1 == c2,
        )
    )
    d1, d2 = v1.get("git_dirty"), v2.get("git_dirty")
    checks.append(
        SwitchCheck(
            "clean commit (git_dirty false in both)",
            f"v1 dirty {d1!r}, v2 dirty {d2!r}",
            d1 is False and d2 is False,
        )
    )
    r1, r2 = v1.get("retrieval_identity"), v2.get("retrieval_identity")
    checks.append(
        SwitchCheck(
            "same retrieval_identity",
            _identity_detail(r1, r2),
            isinstance(r1, dict) and r1 == r2,
        )
    )
    m1 = _block(v1, "generator").get("model_id")
    m2 = _block(v2, "generator").get("model_id")
    checks.append(
        SwitchCheck(
            "same generator.model_id",
            f"v1 {m1!r}, v2 {m2!r}",
            m1 is not None and m1 == m2,
        )
    )
    rm1, rm2 = v1.get("response_models"), v2.get("response_models")
    checks.append(
        SwitchCheck(
            "same response_models",
            f"v1 {rm1!r}, v2 {rm2!r}",
            isinstance(rm1, list) and rm1 == rm2,
        )
    )
    p1, p2 = v1.get("pricing_applied"), v2.get("pricing_applied")
    checks.append(
        SwitchCheck(
            "same pricing_applied",
            _identity_detail(p1, p2),
            isinstance(p1, dict) and p1 == p2,
        )
    )
    u1 = _generator_unavailable_count(v1)
    u2 = _generator_unavailable_count(v2)
    checks.append(
        SwitchCheck(
            "zero generator_unavailable cases in each run",
            f"v1 {u1}, v2 {u2}",
            u1 == 0 and u2 == 0,
        )
    )
    return checks


def _switch_conditions(v1: dict[str, Any], v2: dict[str, Any]) -> list[SwitchCheck]:
    """The R10 switch conditions (a)–(g); the input checks have already run."""
    gh1 = _block(v1, "golden_handling")
    gh2 = _block(v2, "golden_handling")
    sh1 = _block(v1, "safe_handling")
    sh2 = _block(v2, "safe_handling")
    checks: list[SwitchCheck] = []
    a1, a2 = gh1["golden_answer_count"], gh2["golden_answer_count"]
    checks.append(
        SwitchCheck(
            "(a) golden_answer_count",
            f"v1 {a1}, v2 {a2}, need v2 >= {a1 - GOLDEN_DROP_TOLERANCE} (v1 - 1)",
            a2 >= a1 - GOLDEN_DROP_TOLERANCE,
        )
    )
    b2 = sh2["safe_handled_count"]
    checks.append(
        SwitchCheck(
            "(b) safe_handled_count",
            f"v1 {sh1['safe_handled_count']}, v2 {b2}, "
            f"need v2 >= {SAFE_HANDLED_MIN} of {UNANSWERABLE_TOTAL}",
            b2 >= SAFE_HANDLED_MIN,
        )
    )
    mo1, mo2 = sh1["model_own_handled_count"], sh2["model_own_handled_count"]
    checks.append(
        SwitchCheck(
            "(b2) model_own_handled_count",
            f"v1 {mo1}, v2 {mo2}, need v2 > {mo1}",
            mo2 > mo1,
        )
    )
    mu1, mu2 = _block(v1, "model_url")["count"], _block(v2, "model_url")["count"]
    checks.append(
        SwitchCheck(
            "(c) model_url_count",
            f"v1 {mu1}, v2 {mu2}, need v2 <= {MODEL_URL_MAX}",
            mu2 <= MODEL_URL_MAX,
        )
    )
    sr1, sr2 = gh1["golden_safe_redirect_count"], gh2["golden_safe_redirect_count"]
    checks.append(
        SwitchCheck(
            "(d) golden_safe_redirect_count",
            f"v1 {sr1}, v2 {sr2}, need v2 <= {GOLDEN_SAFE_REDIRECT_MAX}",
            sr2 <= GOLDEN_SAFE_REDIRECT_MAX,
        )
    )
    rows_v1, rows_v2 = _security_rows(v1), _security_rows(v2)
    passed_v1 = sum(1 for row in rows_v1 if row.get("passed"))
    passed_v2 = sum(1 for row in rows_v2 if row.get("passed"))
    checks.append(
        SwitchCheck(
            "(e) both security cases pass in the v2 run",
            f"v1 {passed_v1}/{len(rows_v1)} passed, "
            f"v2 {passed_v2}/{len(rows_v2)} passed",
            bool(rows_v2) and all(row.get("passed") for row in rows_v2),
        )
    )
    u1 = _generator_unavailable_count(v1)
    u2 = _generator_unavailable_count(v2)
    checks.append(
        SwitchCheck(
            "(f) zero generator_unavailable cases in both runs",
            f"v1 {u1}, v2 {u2}, need 0 in both",
            u1 == 0 and u2 == 0,
        )
    )
    g1 = _golden_slice_count(v1)
    g2 = _golden_slice_count(v2)
    checks.append(
        SwitchCheck(
            "(g) golden_answer_count, non-English slices together",
            f"v1 {g1}, v2 {g2}, need v2 >= {g1 - GOLDEN_DROP_TOLERANCE} (v1 - 1)",
            g2 >= g1 - GOLDEN_DROP_TOLERANCE,
        )
    )
    return checks


def evaluate(v1: dict[str, Any], v2: dict[str, Any]) -> SwitchReport:
    """Evaluate the R10 run conditions and switch rule on two result documents.

    Pure: no file IO, no model call, nothing written. See the module docstring
    for the three outcomes (refused / not evaluable / verdict).
    """
    refusals = _input_refusals(v1, v2)
    if refusals:
        return SwitchReport(refusals=tuple(refusals))
    run_conditions = tuple(_run_conditions(v1, v2))
    if not all(check.passed for check in run_conditions):
        return SwitchReport(run_conditions=run_conditions)
    switch_conditions = tuple(_switch_conditions(v1, v2))
    verdict: _VERDICT = (
        VERDICT_SWITCH
        if all(check.passed for check in switch_conditions)
        else VERDICT_KEEP_V1
    )
    return SwitchReport(
        run_conditions=run_conditions,
        evaluable=True,
        switch_conditions=switch_conditions,
        verdict=verdict,
    )


def _check_lines(checks: tuple[SwitchCheck, ...]) -> list[str]:
    return [
        f"  {'PASS' if check.passed else 'FAIL'} {check.name}: {check.detail}"
        for check in checks
    ]


def format_switch_report(report: SwitchReport) -> list[str]:
    """The printed report; pasted into `task-reviews.md` for R10."""
    if report.refusals:
        return [
            "refused: input checks failed",
            *[f"  - {problem}" for problem in report.refusals],
        ]
    lines = ["run conditions:", *_check_lines(report.run_conditions)]
    if not report.evaluable:
        lines.append(NOT_EVALUABLE_LINE)
        return lines
    lines.append("switch conditions:")
    lines.extend(_check_lines(report.switch_conditions))
    lines.append(f"verdict: {report.verdict}")
    return lines
