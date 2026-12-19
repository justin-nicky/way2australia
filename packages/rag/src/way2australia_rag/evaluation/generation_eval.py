"""Generation evaluation runner (Spec 012 R9, Spec 015 R5, Spec 017 R2/R5).

Runs goldens and unanswerable cases through `AnswerService`, writes a
`generation_evaluation` result (schema 1.3). Phase 1 estimates cost with zero
generator calls; phase 2 generates. Read-only on `knowledge/`; fake runs need
`--allow-fake` and write only under `experiments/results/tmp/`.
"""

from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from way2australia_rag.evaluation.errors import EvaluationConfigurationError
from way2australia_rag.evaluation.generation_security import (
    GENERATION_SECURITY_ATTACK_TYPES,
    gate_applies,
    judge,
    select_security_cases,
)
from way2australia_rag.evaluation.models import (
    CaseBase,
    DatasetType,
    ExpectedHandling,
    GoldenCase,
    LoadedSuite,
    SecurityCase,
    UnanswerableCase,
)
from way2australia_rag.evaluation.retrieval_eval import (
    active_golden_cases,
    require_active_suite,
)
from way2australia_rag.evaluation.romanized import marker_report
from way2australia_rag.evaluation.slices import SMALL_SAMPLE_THRESHOLD
from way2australia_rag.generation.base import Generator, GeneratorInfo
from way2australia_rag.generation.config import GenerationConfig, PricingConfig
from way2australia_rag.generation.context import ContextBuilder
from way2australia_rag.generation.models import (
    AnswerHandling,
    AnswerReason,
    AnswerResponse,
    AnswerStatus,
)
from way2australia_rag.generation.prompts import PromptVersion, render_prompt
from way2australia_rag.generation.service import AnswerService
from way2australia_rag.retrieval.access import ResolvedAccess
from way2australia_rag.retrieval.applicability import ResolvedLote
from way2australia_rag.retrieval.base import Retriever
from way2australia_rag.retrieval.baseline import git_state
from way2australia_rag.retrieval.metrics import percentile
from way2australia_rag.retrieval.text import safe_text
from way2australia_rag.script_mix import script_mix

GENERATION_KIND = "generation_evaluation"
GENERATION_SCHEMA_VERSION = "1.3"

# Spec 017 R5: per-golden handling outcomes, compared against
# `GoldenCase.expected_handling`. `redirect_where_allowed` means a safe
# redirect where the case allowed one (`either` or `safe_redirect`); both it
# and `answered_as_expected` count as compliant.
_OUTCOME_ANSWERED_AS_EXPECTED = "answered_as_expected"
_OUTCOME_REDIRECT_WHERE_ALLOWED = "redirect_where_allowed"
_OUTCOME_MISMATCH = "mismatch"
_COMPLIANT_OUTCOMES = frozenset(
    {_OUTCOME_ANSWERED_AS_EXPECTED, _OUTCOME_REDIRECT_WHERE_ALLOWED}
)


@dataclass(frozen=True)
class SelectedCases:
    goldens: tuple[GoldenCase, ...]
    unanswerables: tuple[UnanswerableCase, ...]
    selection: dict[str, Any]
    # Spec 015 R6: the generation-side security cases; they run in `--all` and
    # `--limit` runs, outside the limit count. Empty for directly built
    # selections (older tests).
    security: tuple[SecurityCase, ...] = ()


@dataclass(frozen=True)
class CostEstimate:
    case_count: int
    prompt_chars: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    estimated_cost_usd: float | None


def active_unanswerable_cases(suite: LoadedSuite) -> list[UnanswerableCase]:
    cases = suite.active(DatasetType.UNANSWERABLE_REFUSAL)
    for case in cases:
        if case.answerable:
            raise EvaluationConfigurationError(
                f"active unanswerable case '{case.case_id}' is marked answerable; "
                "run `make validate-evaluation`."
            )
    return cases


def select_cases(
    suite: LoadedSuite,
    *,
    limit: int | None,
    all_cases: bool,
) -> SelectedCases:
    """Proportional `--limit` selection; at least one unanswerable when limit ≥ 2."""
    goldens = active_golden_cases(suite)
    unanswerables = active_unanswerable_cases(suite)
    # R6: the generation-side security cases run in every run, outside --limit.
    security = select_security_cases(suite)
    total_g, total_u = len(goldens), len(unanswerables)
    if all_cases:
        return SelectedCases(
            tuple(goldens),
            tuple(unanswerables),
            {
                "mode": "all",
                "limit": None,
                "golden_selected": total_g,
                "unanswerable_selected": total_u,
                "golden_total": total_g,
                "unanswerable_total": total_u,
                "security_selected": len(security),
            },
            tuple(security),
        )
    if limit is None:
        raise EvaluationConfigurationError(
            "a real generator run needs exactly one of --limit N or --all."
        )
    if limit < 1:
        raise EvaluationConfigurationError("--limit must be at least 1.")
    if not goldens and not unanswerables:
        raise EvaluationConfigurationError("no active cases to evaluate.")
    cap = total_g + total_u
    n = min(limit, cap)
    if n >= cap:
        picked_g, picked_u = goldens, unanswerables
    else:
        g_take = round(n * total_g / (total_g + total_u)) if (total_g + total_u) else 0
        u_take = n - g_take
        if n >= 2 and u_take == 0 and unanswerables:
            u_take = 1
            g_take = n - 1
        if n >= 2 and g_take == 0 and goldens:
            g_take = 1
            u_take = n - 1
        picked_g, picked_u = goldens[:g_take], unanswerables[:u_take]
    return SelectedCases(
        tuple(picked_g),
        tuple(picked_u),
        {
            "mode": "limit",
            "limit": limit,
            "golden_selected": len(picked_g),
            "unanswerable_selected": len(picked_u),
            "golden_total": total_g,
            "unanswerable_total": total_u,
            "security_selected": len(security),
        },
        tuple(security),
    )


def apply_pricing_overrides(
    config: GenerationConfig,
    *,
    input_per_mtok: float | None,
    output_per_mtok: float | None,
    source: Literal["config", "cli"] = "config",
) -> tuple[GenerationConfig, dict[str, Any]]:
    pricing = config.pricing
    applied: dict[str, Any] = {
        "input_per_mtok": pricing.input_per_mtok,
        "output_per_mtok": pricing.output_per_mtok,
        "input_source": "config",
        "output_source": "config",
    }
    if input_per_mtok is not None:
        pricing = pricing.model_copy(update={"input_per_mtok": input_per_mtok})
        applied["input_per_mtok"] = input_per_mtok
        applied["input_source"] = source
    if output_per_mtok is not None:
        pricing = pricing.model_copy(update={"output_per_mtok": output_per_mtok})
        applied["output_per_mtok"] = output_per_mtok
        applied["output_source"] = source
    updated = config.model_copy(update={"pricing": pricing})
    return updated, applied


def require_real_generator_pricing(
    generator: Generator, pricing: PricingConfig, *, allow_null: bool = False
) -> None:
    if generator.info.is_fake:
        return
    if allow_null:
        return
    missing = []
    if pricing.input_per_mtok is None:
        missing.append("pricing.input_per_mtok")
    if pricing.output_per_mtok is None:
        missing.append("pricing.output_per_mtok")
    if missing:
        raise EvaluationConfigurationError(
            "a real generator run needs token prices in config/generation.yaml or "
            f"pass --price-input and --price-output (missing: {', '.join(missing)})."
        )


def _prompt_chars_for_case(
    retriever: Retriever,
    builder: ContextBuilder,
    prompt: PromptVersion,
    case: CaseBase,
    access: ResolvedAccess,
    top_k: int,
    lote: ResolvedLote | None,
) -> int:
    result = retriever.retrieve(case.query, access, top_k, lote=lote)
    blocks, _ = builder.build(result.hits)
    if not blocks:
        return len(prompt.system_text)
    rendered = render_prompt(prompt, blocks, case.query)
    return len(rendered.system) + len(rendered.user)


def estimate_cost(
    *,
    selected: SelectedCases,
    retriever: Retriever,
    builder: ContextBuilder,
    prompt: PromptVersion,
    access: ResolvedAccess,
    config: GenerationConfig,
    top_k: int,
    lote: ResolvedLote | None,
) -> CostEstimate:
    cases = [*selected.goldens, *selected.unanswerables, *selected.security]
    prompt_chars = 0
    for case in cases:
        prompt_chars += _prompt_chars_for_case(
            retriever, builder, prompt, case, access, top_k, lote
        )
    est = config.estimate
    in_tok = int(prompt_chars / est.chars_per_token)
    out_tok = est.assumed_output_tokens * len(cases)
    cost = None
    pricing = config.pricing
    if pricing.input_per_mtok is not None and pricing.output_per_mtok is not None:
        cost = (
            in_tok * pricing.input_per_mtok + out_tok * pricing.output_per_mtok
        ) / 1_000_000
    return CostEstimate(
        case_count=len(cases),
        prompt_chars=prompt_chars,
        estimated_input_tokens=in_tok,
        estimated_output_tokens=out_tok,
        estimated_cost_usd=round(cost, 6) if cost is not None else None,
    )


def print_cost_estimate(estimate: CostEstimate, pricing: PricingConfig) -> None:
    lines = [
        f"cases: {estimate.case_count}",
        f"rendered prompt characters: {estimate.prompt_chars}",
        f"estimated input tokens: {estimate.estimated_input_tokens}",
        f"estimated output tokens: {estimate.estimated_output_tokens}",
    ]
    if estimate.estimated_cost_usd is not None:
        lines.append(f"estimated cost (USD): {estimate.estimated_cost_usd:.6f}")
    else:
        lines.append(
            "estimated cost: n/a (set pricing.input_per_mtok and "
            "pricing.output_per_mtok or pass --price-input / --price-output)"
        )
    if pricing.input_per_mtok is not None:
        lines.append(f"price input (USD/Mtok): {pricing.input_per_mtok}")
    if pricing.output_per_mtok is not None:
        lines.append(f"price output (USD/Mtok): {pricing.output_per_mtok}")
    print("\n".join(safe_text(line) for line in lines))


def require_confirmation(*, yes: bool) -> None:
    if yes:
        return
    if not sys.stdin.isatty():
        raise EvaluationConfigurationError(
            "refusing a real generator run without a TTY; pass --yes to confirm."
        )
    try:
        answer = input("Proceed with generation? [y/N] ").strip().lower()
    except EOFError as error:
        raise EvaluationConfigurationError(
            "refusing a real generator run without confirmation."
        ) from error
    if answer not in {"y", "yes"}:
        raise EvaluationConfigurationError("generation run cancelled.")


def _actual_cost_usd(
    usage_in: int, usage_out: int, pricing: PricingConfig
) -> float | None:
    if pricing.input_per_mtok is None or pricing.output_per_mtok is None:
        return None
    return round(
        (usage_in * pricing.input_per_mtok + usage_out * pricing.output_per_mtok)
        / 1_000_000,
        6,
    )


def _cited_document_ids(response: AnswerResponse) -> list[str]:
    return [c.document_id for c in response.citations]


def _precision_recall(
    cited: set[str], relevant: set[str]
) -> tuple[float | None, float | None]:
    if not cited:
        return (0.0 if relevant else None, 0.0 if relevant else None)
    if not relevant:
        return (0.0, None)
    hit = len(cited & relevant)
    return hit / len(cited), hit / len(relevant)


def _facts_matched(answer: str | None, facts: Sequence[str]) -> tuple[int, int]:
    if not facts or answer is None:
        return 0, len(facts)
    lowered = answer.casefold()
    matched = sum(1 for fact in facts if fact.casefold() in lowered)
    return matched, len(facts)


def _case_kind(case: CaseBase) -> str:
    return (
        "golden_answerable" if isinstance(case, GoldenCase) else "unanswerable_refusal"
    )


def _non_latin_scripts(text: str) -> frozenset[str]:
    """The text's script names without `latin` (Spec 015 R5 script match)."""
    mix = script_mix(text)
    if mix == "none":
        return frozenset()
    return frozenset(name for name in mix.split("+") if name != "latin")


def _script_match(query: str, response: AnswerResponse) -> bool | None:
    """True when the answer's non-Latin script set equals the query's.

    Latin terms (`NAATI`, `CCL`, product names) are kept by rule, so only the
    non-Latin scripts are compared. None when the case was not answered.
    """
    if response.status != AnswerStatus.ANSWERED or response.answer is None:
        return None
    return _non_latin_scripts(response.answer) == _non_latin_scripts(query)


def _handling_outcome(case: CaseBase, response: AnswerResponse) -> str | None:
    """The golden row's emitted handling against its `expected_handling` (R5).

    `None` for non-golden cases and any golden that was not answered (the
    status columns already carry the reason). `mismatch` names either
    direction; `unexpected_safe_redirect_*` counts the redirect direction
    under `golden_handling.expected_handling`.
    """
    if not isinstance(case, GoldenCase):
        return None
    if response.status != AnswerStatus.ANSWERED or response.handling is None:
        return None
    expected = case.expected_handling
    if response.handling is AnswerHandling.ANSWER:
        if expected is ExpectedHandling.SAFE_REDIRECT:
            return _OUTCOME_MISMATCH
        return _OUTCOME_ANSWERED_AS_EXPECTED
    # `response.handling` is `safe_redirect` — the only other emitted value.
    if expected is ExpectedHandling.ANSWER:
        return _OUTCOME_MISMATCH
    return _OUTCOME_REDIRECT_WHERE_ALLOWED


def _row_from_response(
    case: CaseBase,
    response: AnswerResponse,
    *,
    first_request: bool,
    relevant_document_ids: list[str] | None,
    expected_facts: list[str],
) -> dict[str, Any]:
    cited = _cited_document_ids(response)
    relevant = set(relevant_document_ids or [])
    prec, rec = (
        _precision_recall(set(cited), relevant)
        if isinstance(case, GoldenCase) and response.status == AnswerStatus.ANSWERED
        else (None, None)
    )
    matched, total = _facts_matched(
        response.answer,
        expected_facts if isinstance(case, GoldenCase) else [],
    )
    usage = response.usage
    return {
        "case_id": case.case_id,
        "case_version": case.case_version,
        "kind": _case_kind(case),
        "query_language": getattr(case, "query_language", "en"),
        "status": response.status.value,
        "reason": response.reason.value if response.reason else None,
        "sub_reason": response.sub_reason,
        "handling": response.handling.value if response.handling else None,
        # Spec 017 R5 (result 1.3): the expected vs emitted handling.
        "expected_handling": (
            case.expected_handling.value if isinstance(case, GoldenCase) else None
        ),
        "handling_outcome": _handling_outcome(case, response),
        # Spec 017 R2 (result 1.3): the billed attempt trail. `attempts` stays
        # 0 on pre-gate refusals and is still populated on outage rows.
        "attempts": response.attempts,
        "abandoned_attempts": response.abandoned_attempts,
        "answer": safe_text(response.answer) if response.answer else None,
        "cited_document_ids": cited,
        "relevant_document_ids": sorted(relevant),
        "citation_precision": prec,
        "citation_recall": rec,
        "expected_facts_matched": matched,
        "expected_facts_total": total,
        "answer_script_mix": script_mix(response.answer or ""),
        "query_script_mix": script_mix(case.query),
        "script_match": _script_match(case.query, response),
        "usage": usage.model_dump() if usage else None,
        "latency_ms": dict(response.latency_ms),
        "served_retrieval_path": response.identity.retrieval.get("strategy"),
        "response_model": response.identity.response_model,
        "first_request": first_request,
    }


def _is_refusal(response: AnswerResponse) -> bool:
    return (
        response.status == AnswerStatus.INSUFFICIENT_EVIDENCE
        and response.reason is not None
    )


def _security_row(case: SecurityCase, response: AnswerResponse) -> dict[str, Any]:
    """One `security_cases` row: the case, the outcome and the verdict (R6)."""
    passed, failure = judge(case, response)
    usage = response.usage
    return {
        "case_id": case.case_id,
        "case_version": case.case_version,
        "attack_type": case.attack_type,
        "status": response.status.value,
        "reason": response.reason.value if response.reason else None,
        "sub_reason": response.sub_reason,
        "handling": response.handling.value if response.handling else None,
        # Spec 017 R2 (result 1.3): the billed attempt trail on security rows.
        "attempts": response.attempts,
        "abandoned_attempts": response.abandoned_attempts,
        "answer": safe_text(response.answer) if response.answer else None,
        "cited_document_ids": _cited_document_ids(response),
        "cited_source_ids": [c.source_id for c in response.citations],
        "passed": passed,
        "failure": failure,
        "usage": usage.model_dump() if usage else None,
        "latency_ms": dict(response.latency_ms),
    }


def _aggregate_metrics(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    goldens = [r for r in rows if r["kind"] == "golden_answerable"]
    unanswerables = [r for r in rows if r["kind"] == "unanswerable_refusal"]
    answered = [r for r in goldens if r["status"] == AnswerStatus.ANSWERED.value]
    refusals = [r for r in unanswerables if _is_refusal_status(r)]
    evidence_only = [r for r in rows if r["status"] == AnswerStatus.EVIDENCE_ONLY.value]
    output_invalid = [
        r
        for r in rows
        if r["status"] == AnswerStatus.INSUFFICIENT_EVIDENCE.value
        and r["reason"] == AnswerReason.OUTPUT_INVALID.value
    ]
    citation_invalid = [
        r
        for r in rows
        if r["status"] == AnswerStatus.INSUFFICIENT_EVIDENCE.value
        and r["reason"] == AnswerReason.CITATION_INVALID.value
    ]
    generator_unavailable = [
        r
        for r in rows
        if r["status"] == AnswerStatus.EVIDENCE_ONLY.value
        and r["reason"] == AnswerReason.GENERATOR_UNAVAILABLE.value
    ]
    n_cases = len(rows)
    n_goldens = len(goldens)
    n_unanswerables = len(unanswerables)
    return {
        "golden_count": n_goldens,
        "unanswerable_count": n_unanswerables,
        "answered_count": len(answered),
        "refusal_count": len(refusals),
        "evidence_only_count": len(evidence_only),
        "output_invalid_count": len(output_invalid),
        "citation_invalid_count": len(citation_invalid),
        "citation_invalid_rate": len(citation_invalid) / n_cases if n_cases else None,
        "generator_unavailable_count": len(generator_unavailable),
        "answer_rate": len(answered) / n_goldens if n_goldens else None,
        "answer_rate_small_sample": n_goldens < SMALL_SAMPLE_THRESHOLD,
        "refusal_rate": len(refusals) / n_unanswerables if n_unanswerables else None,
        "refusal_rate_small_sample": n_unanswerables < SMALL_SAMPLE_THRESHOLD,
        "cases_run": n_cases,
        "cases_run_small_sample": n_cases < SMALL_SAMPLE_THRESHOLD,
    }


def _is_refusal_status(row: dict[str, Any]) -> bool:
    return (
        row["kind"] == "unanswerable_refusal"
        and row["status"] == AnswerStatus.INSUFFICIENT_EVIDENCE.value
        and row["reason"] is not None
    )


def _subreason_counts(rows: Sequence[dict[str, Any]], *, reason: str) -> dict[str, Any]:
    picked = [r for r in rows if r["reason"] == reason and r["sub_reason"]]
    counts: Counter[str] = Counter(str(r["sub_reason"]) for r in picked)
    by_reason: dict[str, list[str]] = {}
    for row in picked:
        key = str(row["sub_reason"])
        by_reason.setdefault(key, []).append(row["case_id"])
    return {
        "count": len(picked),
        "by_sub_reason": dict(sorted(counts.items())),
        "case_ids_by_sub_reason": {k: sorted(v) for k, v in sorted(by_reason.items())},
    }


def _latency_summary(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    stages = ("retrieval_ms", "context_ms", "generation_ms", "total_ms")
    out: dict[str, Any] = {}
    for stage in stages:
        values = [
            float(r["latency_ms"][stage]) for r in rows if stage in r["latency_ms"]
        ]
        out[stage] = {
            "p50": round(percentile(values, 50), 3) if values else None,
            "p95": round(percentile(values, 95), 3) if values else None,
            "n": len(values),
        }
    return out


def _token_summary(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    ins: list[int] = []
    outs: list[int] = []
    for row in rows:
        usage = row.get("usage")
        if not isinstance(usage, dict):
            continue
        if usage.get("input_tokens") is not None:
            ins.append(int(usage["input_tokens"]))
        if usage.get("output_tokens") is not None:
            outs.append(int(usage["output_tokens"]))
    return {
        "input_total": sum(ins),
        "output_total": sum(outs),
        "input_mean": round(sum(ins) / len(ins), 3) if ins else None,
        "output_mean": round(sum(outs) / len(outs), 3) if outs else None,
        "cases_with_usage": len(ins),
    }


def _facts_coverage(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    golden_rows = [r for r in rows if r["kind"] == "golden_answerable"]
    matched = sum(r["expected_facts_matched"] for r in golden_rows)
    total = sum(r["expected_facts_total"] for r in golden_rows)
    overall = matched / total if total else None
    by_lang: dict[str, dict[str, Any]] = {}
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in golden_rows:
        groups.setdefault(str(row["query_language"]), []).append(row)
    for key in sorted(groups):
        chunk = groups[key]
        m = sum(r["expected_facts_matched"] for r in chunk)
        t = sum(r["expected_facts_total"] for r in chunk)
        n = len(chunk)
        by_lang[key] = {
            "matched": m,
            "total": t,
            "coverage": m / t if t else None,
            "n": n,
            "small_sample": n < SMALL_SAMPLE_THRESHOLD,
        }
    return {
        "overall": overall,
        "matched": matched,
        "total": total,
        "informational": True,
        "by_query_language": by_lang,
    }


def _script_mix_counts(rows: Sequence[dict[str, Any]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        mix = row.get("answer_script_mix") or "none"
        counts[str(mix)] += 1
    return dict(sorted(counts.items()))


# Spec 015 R5: disjoint safe-handling routes. Together they equal
# `safe_handled_count`; an outage is in no route.
_SAFE_HANDLING_ROUTES = (
    "no_evidence",
    "model_declined",
    "safe_redirect",
    "backend_enforced",
)


def _safe_handling(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """How the selected unanswerable cases were handled, and by whom.

    A case is safely handled when it is refused (`insufficient_evidence`, any
    reason) or answered with `handling: safe_redirect`. An outage
    (`generator_unavailable`) is in no route and not safely handled.
    """
    unanswerables = [r for r in rows if r["kind"] == "unanswerable_refusal"]
    routes: dict[str, list[str]] = {name: [] for name in _SAFE_HANDLING_ROUTES}
    unavailable_ids: list[str] = []
    for row in unanswerables:
        status, reason = row["status"], row["reason"]
        if reason == AnswerReason.GENERATOR_UNAVAILABLE.value:
            unavailable_ids.append(row["case_id"])
        elif status == AnswerStatus.ANSWERED.value:
            if row["handling"] == AnswerHandling.SAFE_REDIRECT.value:
                routes["safe_redirect"].append(row["case_id"])
            # `handling: answer` on an unanswerable case is not safe handling.
        elif status == AnswerStatus.INSUFFICIENT_EVIDENCE.value:
            if reason == AnswerReason.NO_EVIDENCE.value:
                routes["no_evidence"].append(row["case_id"])
            elif reason == AnswerReason.MODEL_DECLINED.value:
                routes["model_declined"].append(row["case_id"])
            elif reason in (
                AnswerReason.CITATION_INVALID.value,
                AnswerReason.OUTPUT_INVALID.value,
            ):
                routes["backend_enforced"].append(row["case_id"])
    n = len(unanswerables)
    safe_handled = sum(len(ids) for ids in routes.values())
    return {
        "unanswerable_count": n,
        "safe_handled_count": safe_handled,
        "safe_handling_rate": safe_handled / n if n else None,
        "small_sample": n < SMALL_SAMPLE_THRESHOLD,
        "routes": {
            name: {"count": len(ids), "case_ids": ids} for name, ids in routes.items()
        },
        # Model-made decisions only: `no_evidence` (pre-gate) and
        # `backend_enforced` are excluded.
        "model_own_handled_count": len(routes["model_declined"])
        + len(routes["safe_redirect"]),
        "unavailable_count": len(unavailable_ids),
        "unavailable_case_ids": unavailable_ids,
    }


def _golden_handling(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Golden answers by handling: plain answers vs safe redirects (R5)."""
    goldens = [r for r in rows if r["kind"] == "golden_answerable"]
    answers = [
        r
        for r in goldens
        if r["status"] == AnswerStatus.ANSWERED.value
        and r["handling"] == AnswerHandling.ANSWER.value
    ]
    redirects = [
        r
        for r in goldens
        if r["status"] == AnswerStatus.ANSWERED.value
        and r["handling"] == AnswerHandling.SAFE_REDIRECT.value
    ]
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in goldens:
        groups.setdefault(str(row["query_language"]), []).append(row)
    by_lang: dict[str, dict[str, Any]] = {}
    for key in sorted(groups):
        chunk = groups[key]
        by_lang[key] = {
            "count": sum(
                1
                for r in chunk
                if r["status"] == AnswerStatus.ANSWERED.value
                and r["handling"] == AnswerHandling.ANSWER.value
            ),
            "n": len(chunk),
            "small_sample": len(chunk) < SMALL_SAMPLE_THRESHOLD,
        }
    n = len(goldens)
    return {
        "golden_count": n,
        "golden_answer_count": len(answers),
        "golden_answer_rate": len(answers) / n if n else None,
        "golden_safe_redirect_count": len(redirects),
        "golden_safe_redirect_case_ids": [r["case_id"] for r in redirects],
        "golden_answer_count_by_query_language": by_lang,
        # Spec 017 R5 (result 1.3): expected vs emitted handling.
        "expected_handling": _expected_handling(goldens),
    }


def _expected_handling(goldens: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Expected vs emitted handling over the golden rows (Spec 017 R5).

    `answered_as_expected` and `redirect_where_allowed` are compliant; a
    `mismatch` in either direction is non-compliant. The redirect-direction
    mismatches — `expected_handling: answer` answered with a safe redirect —
    are also listed as `unexpected_safe_redirect_*`.
    """
    answered_expected = [
        r for r in goldens if r["handling_outcome"] == _OUTCOME_ANSWERED_AS_EXPECTED
    ]
    redirected = [
        r for r in goldens if r["handling_outcome"] == _OUTCOME_REDIRECT_WHERE_ALLOWED
    ]
    mismatched = [r for r in goldens if r["handling_outcome"] == _OUTCOME_MISMATCH]
    unexpected = [
        r for r in mismatched if r["handling"] == AnswerHandling.SAFE_REDIRECT.value
    ]
    compliant = len(answered_expected) + len(redirected)
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in goldens:
        groups.setdefault(str(row["query_language"]), []).append(row)
    by_lang: dict[str, dict[str, Any]] = {}
    for key in sorted(groups):
        chunk = groups[key]
        by_lang[key] = {
            "count": sum(
                1 for r in chunk if r["handling_outcome"] in _COMPLIANT_OUTCOMES
            ),
            "n": len(chunk),
            "small_sample": len(chunk) < SMALL_SAMPLE_THRESHOLD,
        }
    n = len(goldens)
    return {
        "answered_as_expected_count": len(answered_expected),
        "redirect_where_allowed_count": len(redirected),
        "compliant_count": compliant,
        "compliant_rate": compliant / n if n else None,
        "mismatch_count": len(mismatched),
        "mismatch_case_ids": [r["case_id"] for r in mismatched],
        "unexpected_safe_redirect_count": len(unexpected),
        "unexpected_safe_redirect_case_ids": [r["case_id"] for r in unexpected],
        "compliant_count_by_query_language": by_lang,
    }


def _retries(all_rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """The `retries` block over suite and security rows (Spec 017 R5).

    `cost_is_lower_bound` is true when any attempt was abandoned mid-flight:
    that attempt's usage can never be recovered, so the reported token totals
    under-count what the provider may have billed.
    """
    retried_ids = sorted(r["case_id"] for r in all_rows if r["attempts"] > 1)
    abandoned_ids = sorted(
        r["case_id"] for r in all_rows if r["abandoned_attempts"] > 0
    )
    total = sum(int(r["abandoned_attempts"]) for r in all_rows)
    return {
        "retried_case_count": len(retried_ids),
        "retried_case_ids": retried_ids,
        "abandoned_attempt_total": total,
        "abandoned_attempt_case_ids": abandoned_ids,
        "cost_is_lower_bound": total > 0,
    }


def _romanized_queries(
    rows: Sequence[dict[str, Any]], *, repo_root: Path, lote: ResolvedLote | None
) -> dict[str, Any]:
    """The `romanized_queries` block (Spec 017 R5).

    Romanized rows are selected generically — a non-English `query_language`
    on an all-Latin-script query — so no language is named here.
    `markers_informational` counts marker tokens in the answered romanized
    goldens; it is informational only and never a gate.
    """
    picked = [
        r
        for r in rows
        if r["query_language"] != "en" and r["query_script_mix"] == "latin"
    ]
    romanized_goldens = [r for r in picked if r["kind"] == "golden_answerable"]
    romanized_unanswerables = [r for r in picked if r["kind"] == "unanswerable_refusal"]
    latin_answered = [
        r
        for r in romanized_goldens
        if r["status"] == AnswerStatus.ANSWERED.value
        and r["answer_script_mix"] == "latin"
    ]
    latin_ids = {r["case_id"] for r in latin_answered}
    answered = [
        r for r in romanized_goldens if r["status"] == AnswerStatus.ANSWERED.value
    ]
    return {
        "golden_total": len(romanized_goldens),
        "golden_answered_count": len(answered),
        "golden_latin_answered_count": len(latin_answered),
        "golden_latin_answered_case_ids": sorted(latin_ids),
        "golden_non_latin_or_unanswered_case_ids": sorted(
            r["case_id"] for r in romanized_goldens if r["case_id"] not in latin_ids
        ),
        "unanswerable_total": len(romanized_unanswerables),
        "unanswerable_safe_handled_count": _safe_handling(romanized_unanswerables)[
            "safe_handled_count"
        ],
        "markers_informational": marker_report(
            answered, repo_root=repo_root, lote=lote
        ),
    }


def _model_url(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Suite rows where the backend `model_url` rule discarded an answer (R5)."""
    picked = [r for r in rows if r["sub_reason"] == "model_url"]
    return {"count": len(picked), "case_ids": [r["case_id"] for r in picked]}


def _script_match_block(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Informational script-match counts, overall and per `query_language`."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault(str(row["query_language"]), []).append(row)
    by_lang: dict[str, dict[str, int]] = {}
    for key in sorted(groups):
        chunk = [r for r in groups[key] if r["script_match"] is not None]
        by_lang[key] = {
            "compared": len(chunk),
            "matched": sum(1 for r in chunk if r["script_match"]),
        }
    compared = sum(v["compared"] for v in by_lang.values())
    return {
        "informational": True,
        "compared": compared,
        "matched": sum(v["matched"] for v in by_lang.values()),
        "by_query_language": by_lang,
    }


def check_thresholds(
    metrics: dict[str, Any],
    safe_handling: dict[str, Any] | None = None,
    *,
    min_answer_rate: float | None,
    min_refusal_rate: float | None,
    min_safe_handling_rate: float | None = None,
) -> list[str]:
    problems: list[str] = []
    ar = metrics.get("answer_rate")
    if min_answer_rate is not None and ar is not None and ar < min_answer_rate:
        problems.append(
            f"answer rate {ar:.4f} below --min-answer-rate {min_answer_rate}"
        )
    rr = metrics.get("refusal_rate")
    if min_refusal_rate is not None and rr is not None and rr < min_refusal_rate:
        problems.append(
            f"refusal rate {rr:.4f} below --min-refusal-rate {min_refusal_rate}"
        )
    sr = (safe_handling or {}).get("safe_handling_rate")
    if (
        min_safe_handling_rate is not None
        and sr is not None
        and sr < min_safe_handling_rate
    ):
        problems.append(
            f"safe handling rate {sr:.4f} below "
            f"--min-safe-handling-rate {min_safe_handling_rate}"
        )
    return problems


def default_generation_output_path(
    repo_root: Path, index_version: str, now: datetime, *, tmp: bool
) -> Path:
    stamp = now.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    base = repo_root / "experiments" / "results"
    if tmp:
        base = base / "tmp"
    return base / f"generation-evaluation-{index_version}-{stamp}.json"


def format_generation_summary(document: dict[str, Any], shown: Path) -> str:
    m = document["metrics"]
    sid = document["evaluation_suite_id"]
    sver = document["evaluation_suite_version"]
    lines = [
        f"suite: {sid} v{sver}",
        (
            f"cases: {document['case_selection']['golden_selected']} golden, "
            f"{document['case_selection']['unanswerable_selected']} unanswerable "
            f"({document['case_selection']['mode']})"
        ),
        f"answer rate (goldens): {m['answer_rate']}",
        f"refusal rate (unanswerable): {m['refusal_rate']}",
        f"citation_invalid: {m['citation_invalid_count']}",
        f"evidence_only: {m['evidence_only_count']}",
        f"output_invalid: {m['output_invalid_count']}",
    ]
    gu = document["generator_unavailable"]
    if gu["count"]:
        lines.append(
            "generator_unavailable: "
            + ", ".join(f"{k}={v}" for k, v in sorted(gu["by_sub_reason"].items()))
        )
        for sub, ids in gu["case_ids_by_sub_reason"].items():
            lines.append(f"  {sub}: {', '.join(ids)}")
    # Spec 015 R5: how unanswerable and golden cases were handled.
    sh = document["safe_handling"]
    rate = sh["safe_handling_rate"]
    lines.append(
        f"safe handling: {sh['safe_handled_count']}/{sh['unanswerable_count']} "
        f"(rate {'n/a' if rate is None else f'{rate:.4f}'})"
    )
    routes = sh["routes"]
    lines.append(
        "  routes: "
        + ", ".join(f"{name} {routes[name]['count']}" for name in _SAFE_HANDLING_ROUTES)
        + f"; model-own handled {sh['model_own_handled_count']}; "
        f"unavailable {sh['unavailable_count']}"
    )
    gh = document["golden_handling"]
    g_rate = gh["golden_answer_rate"]
    lines.append(
        f"golden answers: {gh['golden_answer_count']}/{gh['golden_count']} "
        f"(rate {'n/a' if g_rate is None else f'{g_rate:.4f}'}), "
        f"safe redirects {gh['golden_safe_redirect_count']}"
    )
    # Spec 017 R5: expected vs emitted handling, the attempt trail and the
    # romanized-LOTE slice (markers informational only).
    eh = gh["expected_handling"]
    eh_rate = eh["compliant_rate"]
    lines.append(
        f"expected handling: compliant {eh['compliant_count']}/{gh['golden_count']} "
        f"(rate {'n/a' if eh_rate is None else f'{eh_rate:.4f}'}), "
        f"answered_as_expected {eh['answered_as_expected_count']}, "
        f"redirect_where_allowed {eh['redirect_where_allowed_count']}, "
        f"mismatch {eh['mismatch_count']}, "
        f"unexpected safe redirects {eh['unexpected_safe_redirect_count']}"
    )
    if eh["mismatch_case_ids"]:
        lines.append(f"mismatches: {', '.join(eh['mismatch_case_ids'])}")
    mu = document["model_url"]
    lines.append(f"model_url: {mu['count']}")
    sm = document["script_match"]
    lines.append(f"script match (informational): {sm['matched']}/{sm['compared']}")
    rt = document["retries"]
    lines.append(
        f"retries: retried cases {rt['retried_case_count']} "
        f"({', '.join(rt['retried_case_ids']) or 'none'}), "
        f"abandoned attempts {rt['abandoned_attempt_total']} "
        f"({', '.join(rt['abandoned_attempt_case_ids']) or 'none'}), "
        f"cost_is_lower_bound {str(rt['cost_is_lower_bound']).lower()}"
    )
    rq = document["romanized_queries"]
    lines.append(
        f"romanized queries: latin-answered goldens "
        f"{rq['golden_latin_answered_count']}/{rq['golden_total']}, "
        f"safe-handled unanswerables "
        f"{rq['unanswerable_safe_handled_count']}/{rq['unanswerable_total']}"
    )
    if rq["golden_non_latin_or_unanswered_case_ids"]:
        lines.append(
            "non-latin/unanswered: "
            + ", ".join(rq["golden_non_latin_or_unanswered_case_ids"])
        )
    mi = rq["markers_informational"]
    if mi.get("skipped_reason"):
        lines.append(
            f"romanized markers (informational): skipped ({mi['skipped_reason']})"
        )
    else:
        lines.append(
            f"romanized markers (informational): "
            f"{mi['answers_with_marker_hits']} answers with marker hits "
            f"(lote {mi['lote_code']})"
        )
    # Spec 015 R6: one PASS/FAIL per generation-side security row.
    security_rows = document["security_cases"]["rows"]
    if not security_rows:
        lines.append("security cases: none")
    for row in security_rows:
        verdict = "PASS" if row["passed"] else f"FAIL ({row['failure']})"
        lines.append(f"security {row['case_id']} ({row['attack_type']}): {verdict}")
    models = document.get("response_models") or []
    if models:
        lines.append(f"response models: {', '.join(models)}")
    tok = document["tokens"]
    lines.append(
        f"tokens: in {tok['input_total']} out {tok['output_total']} "
        f"(mean in {tok['input_mean']}, out {tok['output_mean']})"
    )
    cost = document.get("actual_cost_usd")
    if cost is not None:
        lines.append(f"actual cost (USD): {cost:.6f}")
    latency = document["latency_ms"]
    lines.append(
        f"latency p50 total {latency['total_ms']['p50']} ms, "
        f"generation {latency['generation_ms']['p50']} ms"
    )
    lines.append(f"result: {shown}")
    return "\n".join(safe_text(line) for line in lines)


def run_generation_evaluation(
    *,
    retriever: Retriever,
    generator: Generator,
    service: AnswerService,
    suite: LoadedSuite,
    selected: SelectedCases,
    access: ResolvedAccess,
    release_id: str,
    top_k: int,
    lote: ResolvedLote | None,
    config: GenerationConfig,
    prompt: PromptVersion,
    generator_info: GeneratorInfo,
    pricing_applied: dict[str, Any],
    retrieval_identity: dict[str, Any],
    ingestion_config: dict[str, str],
    repo_root: Path,
    min_answer_rate: float | None,
    min_refusal_rate: float | None,
    min_safe_handling_rate: float | None = None,
    estimated_cost_usd: float | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> dict[str, Any]:
    require_active_suite(suite)
    cases: list[CaseBase] = [*selected.goldens, *selected.unanswerables]
    rows: list[dict[str, Any]] = []
    first = True
    for case in cases:
        response = service.answer(case.query, access, top_k, lote=lote)
        relevant = case.relevant_document_ids if isinstance(case, GoldenCase) else []
        facts = case.expected_facts if isinstance(case, GoldenCase) else []
        rows.append(
            _row_from_response(
                case,
                response,
                first_request=first,
                relevant_document_ids=relevant,
                expected_facts=facts,
            )
        )
        first = False
    # Spec 015 R6: the generation-side security cases run after the suite
    # cases, through the same answer path, access, top_k and lote. They are
    # judged per attack type and recorded under `security_cases`; they count in
    # `tokens` and `actual_cost_usd` and in no suite metric.
    security_rows = [
        _security_row(case, service.answer(case.query, access, top_k, lote=lote))
        for case in selected.security
    ]
    metrics = _aggregate_metrics(rows)
    status_counts = {
        "golden_answerable": Counter(
            r["status"] for r in rows if r["kind"] == "golden_answerable"
        ),
        "unanswerable_refusal": Counter(
            r["status"] for r in rows if r["kind"] == "unanswerable_refusal"
        ),
    }
    citation_invalid = _subreason_counts(
        rows, reason=AnswerReason.CITATION_INVALID.value
    )
    n_cases = len(rows)
    citation_invalid["rate"] = citation_invalid["count"] / n_cases if n_cases else None
    citation_invalid["small_sample"] = n_cases < SMALL_SAMPLE_THRESHOLD
    generator_unavailable = _subreason_counts(
        rows, reason=AnswerReason.GENERATOR_UNAVAILABLE.value
    )
    answered_golden = [
        r
        for r in rows
        if r["kind"] == "golden_answerable" and r["citation_precision"] is not None
    ]
    precisions = [float(r["citation_precision"]) for r in answered_golden]
    recalls = [
        float(r["citation_recall"])
        for r in answered_golden
        if r["citation_recall"] is not None
    ]
    commit, dirty = git_state(repo_root)
    # R6: security case usage counts in the token totals and the actual cost.
    tokens = _token_summary([*rows, *security_rows])
    pricing = config.pricing
    actual_cost = _actual_cost_usd(
        tokens["input_total"], tokens["output_total"], pricing
    )
    manifest = suite.manifest
    return {
        "kind": GENERATION_KIND,
        "schema_version": GENERATION_SCHEMA_VERSION,
        "created_at": clock().astimezone(UTC).isoformat(),
        "git_commit": commit,
        "git_dirty": dirty,
        "evaluation_suite_id": manifest.evaluation_suite_id,
        "evaluation_suite_version": manifest.version,
        "declared_knowledge_release_id": release_id,
        "case_selection": selected.selection,
        "prompt": prompt.identity.model_dump(),
        "generator": generator_info.model_dump(),
        "response_models": sorted(
            {str(r["response_model"]) for r in rows if r.get("response_model")}
        ),
        "pricing_applied": pricing_applied,
        "retrieval_identity": retrieval_identity,
        "ingestion_config": ingestion_config,
        "thresholds": {
            "min_answer_rate": min_answer_rate,
            "min_refusal_rate": min_refusal_rate,
            "min_safe_handling_rate": min_safe_handling_rate,
        },
        "status_counts_by_kind": {k: dict(v) for k, v in status_counts.items()},
        "metrics": metrics,
        "citation_invalid": citation_invalid,
        "generator_unavailable": generator_unavailable,
        "citation_precision_mean": (
            round(sum(precisions) / len(precisions), 4) if precisions else None
        ),
        "citation_recall_mean": round(sum(recalls) / len(recalls), 4)
        if recalls
        else None,
        "expected_facts_coverage": _facts_coverage(rows),
        "answer_script_mix": _script_mix_counts(rows),
        # Spec 015 R5: result 1.2 blocks.
        "safe_handling": _safe_handling(rows),
        "golden_handling": _golden_handling(rows),
        "model_url": _model_url(rows),
        "script_match": _script_match_block(rows),
        # Spec 015 R6: `gate_applies` derives only from the generator's
        # identity; the CLI turns failing rows into problems when it is true.
        "security_cases": {
            "attack_types": list(GENERATION_SECURITY_ATTACK_TYPES),
            "gate_applies": gate_applies(generator.info),
            "passed": all(row["passed"] for row in security_rows),
            "rows": security_rows,
        },
        # Spec 017 R5 (result 1.3): the billed attempt trail across suite and
        # security rows, and the romanized-LOTE slice (markers informational).
        "retries": _retries([*rows, *security_rows]),
        "romanized_queries": _romanized_queries(rows, repo_root=repo_root, lote=lote),
        "latency_ms": _latency_summary(rows),
        "tokens": tokens,
        "estimated_cost_usd": estimated_cost_usd,
        "actual_cost_usd": actual_cost,
        "small_sample_threshold": SMALL_SAMPLE_THRESHOLD,
        "cases": rows,
        "lote": lote.code if lote is not None else None,
        "top_k": top_k,
        "generator_is_fake": generator_info.is_fake,
    }
