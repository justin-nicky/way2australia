"""AnswerService end to end, fake retriever and generator (Spec 012 R3, R6, R7)."""

import threading
from typing import Any

import pytest
from way2australia_core import AccessContext, Role
from way2australia_rag.generation.anthropic_api import AnthropicGenerator
from way2australia_rag.generation.base import GeneratorOutput, GeneratorUsage
from way2australia_rag.generation.config import AnthropicConfig
from way2australia_rag.generation.context import ContextBuilder
from way2australia_rag.generation.deadline import AbandonedWork
from way2australia_rag.generation.errors import (
    GeneratorUnavailableError,
    UnavailableReason,
)
from way2australia_rag.generation.fake import FakeGenerator, FakeMode
from way2australia_rag.generation.models import (
    AnswerHandling,
    AnswerReason,
    AnswerStatus,
)
from way2australia_rag.generation.prompts import PromptRegistry
from way2australia_rag.generation.service import AnswerService
from way2australia_rag.retrieval.access import resolve_access
from way2australia_rag.retrieval.applicability import ResolvedLote
from way2australia_rag.retrieval.errors import (
    LanguageApplicabilityError,
    RetrievalAuthorizationError,
)

from .support import (
    REPO_ROOT,
    FakeCapRunner,
    FakeRetriever,
    generation_config,
    hit,
    output,
)
from .test_anthropic_api import MODEL, OptionsStub, _reply
from .test_bedrock import Clock

ACCESS = resolve_access(AccessContext(role=Role.GUEST, tenant_id="way2australia"))
CONFIG = generation_config()
PROMPT = PromptRegistry(REPO_ROOT).get(CONFIG.prompt.id, CONFIG.prompt.version)
HITS = [
    hit(
        1,
        "Coaching is optional.",
        source_url="https://example.test/a",
        authority="naati",
    ),
    hit(2, "Fees change every year."),
]


def service(
    generator: Any, hits: list[Any] | None = None, retriever: Any = None
) -> AnswerService:
    return AnswerService(
        retriever or FakeRetriever(HITS if hits is None else hits),
        ContextBuilder(CONFIG.context),
        PROMPT,
        generator,
        CONFIG,
    )


def test_answered_with_validated_citations_and_complete_identity() -> None:
    generator = FakeGenerator(citations=["S2", "S1"])
    response = service(generator).answer("Is coaching compulsory?", ACCESS)
    assert response.status == AnswerStatus.ANSWERED
    assert response.reason is None and response.sub_reason is None
    assert response.answer == "Fake answer. [S2][S1]"
    assert [c.source_id for c in response.citations] == ["S2", "S1"]
    assert response.citations[1].source_url == "https://example.test/a"
    assert response.citations[1].source_authority == "naati"
    assert response.message is None and response.evidence == []
    identity = response.identity
    assert identity.generator == generator.info
    assert identity.prompt == PROMPT.identity
    retrieval = identity.retrieval
    assert retrieval["strategy"] == "hybrid"
    assert retrieval["rerank"]["model_id"] == "fake-reranker"
    assert {
        "requested_strategy",
        "fallback_reason",
        "index_version",
        "collection",
        "embedder_model_id",
        "embedder_is_fake",
        "lexical",
        "lote",
        "top_k",
    } <= set(retrieval)
    assert response.usage is not None and response.usage.attempts == 1
    assert set(response.latency_ms) == {
        "retrieval_ms",
        "context_ms",
        "generation_ms",
        "total_ms",
    }
    assert response.context.blocks == 2 and response.context.received == 2


class _FixedOutput(FakeGenerator):
    """Returns one crafted output unchanged (Spec 015 R3 mapping table)."""

    def __init__(self, fixed: GeneratorOutput) -> None:
        super().__init__()
        self._fixed = fixed

    def generate(
        self, prompt: Any, *, deadline_s: float | None = None
    ) -> GeneratorOutput:
        self.calls += 1
        return self._fixed


# Spec 015 R3: `handling` is set only on an answered response, from the flag.
def test_a_plain_answer_records_handling_answer() -> None:
    response = service(FakeGenerator()).answer("Is coaching compulsory?", ACCESS)
    assert response.status == AnswerStatus.ANSWERED
    assert response.handling == AnswerHandling.ANSWER


def test_a_safe_redirect_records_handling_safe_redirect() -> None:
    response = service(FakeGenerator(FakeMode.SAFE_REDIRECT)).answer("q", ACCESS)
    assert response.status == AnswerStatus.ANSWERED
    assert response.handling == AnswerHandling.SAFE_REDIRECT
    assert response.answer is not None and "[S1]" in response.answer
    assert [c.source_id for c in response.citations] == ["S1"]


def test_answerable_false_with_the_flag_stays_model_declined() -> None:
    fixed = output("", [], answerable=False, safe_redirect=True)
    response = service(_FixedOutput(fixed)).answer("q", ACCESS)
    assert response.status == AnswerStatus.INSUFFICIENT_EVIDENCE
    assert response.reason == AnswerReason.MODEL_DECLINED
    assert response.handling is None


def test_the_flag_with_a_broken_citation_stays_citation_invalid() -> None:
    generator = FakeGenerator(FakeMode.SAFE_REDIRECT, citations=["S99"])
    response = service(generator).answer("q", ACCESS)
    assert response.status == AnswerStatus.INSUFFICIENT_EVIDENCE
    assert response.reason == AnswerReason.CITATION_INVALID
    assert response.sub_reason == "unknown_id"
    assert response.handling is None


def test_top_k_defaults_from_config_and_lote_is_passed() -> None:
    retriever = FakeRetriever(HITS)
    lote = ResolvedLote(code="ml")
    service(FakeGenerator(), retriever=retriever).answer("q", ACCESS, lote=lote)
    service(FakeGenerator(), retriever=retriever).answer("q", ACCESS, top_k=3)
    assert retriever.calls[0][1] == CONFIG.retrieval.top_k
    assert retriever.calls[0][2] == lote
    assert retriever.calls[1][1] == 3


def test_pre_gate_makes_zero_generator_calls() -> None:
    generator = FakeGenerator()
    response = service(generator, hits=[]).answer("anything", ACCESS)
    assert generator.calls == 0
    assert response.status == AnswerStatus.INSUFFICIENT_EVIDENCE
    assert response.reason == AnswerReason.NO_EVIDENCE
    assert response.identity.generator is None
    assert response.usage is None
    assert response.message == PROMPT.messages["en"]
    assert response.message_language == "en"
    assert response.latency_ms["generation_ms"] == 0.0


@pytest.mark.parametrize(
    ("mode", "status", "reason", "sub_reason"),
    [
        (
            FakeMode.DECLINE,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.MODEL_DECLINED,
            None,
        ),
        (
            FakeMode.REFUSAL,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.MODEL_DECLINED,
            None,
        ),
        (
            FakeMode.MAX_TOKENS,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.OUTPUT_INVALID,
            "max_tokens",
        ),
        (
            FakeMode.MALFORMED_JSON,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.OUTPUT_INVALID,
            "json",
        ),
        (
            FakeMode.SCHEMA_MISMATCH,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.OUTPUT_INVALID,
            "schema",
        ),
        (
            FakeMode.UNKNOWN_ID,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.CITATION_INVALID,
            "unknown_id",
        ),
        (
            FakeMode.MARKER_MISMATCH,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.CITATION_INVALID,
            "marker_mismatch",
        ),
        (
            FakeMode.DUPLICATE_ID,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.CITATION_INVALID,
            "duplicate_id",
        ),
        (
            FakeMode.EMPTY_CITATIONS,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.CITATION_INVALID,
            "no_citation",
        ),
        (
            FakeMode.MODEL_URL,
            AnswerStatus.INSUFFICIENT_EVIDENCE,
            AnswerReason.CITATION_INVALID,
            "model_url",
        ),
    ],
)
def test_every_contract_defect_end_to_end(
    mode: FakeMode, status: AnswerStatus, reason: AnswerReason, sub_reason: str | None
) -> None:
    generator = FakeGenerator(mode)
    response = service(generator).answer("Is coaching compulsory?", ACCESS)
    assert generator.calls == 1
    assert (response.status, response.reason, response.sub_reason) == (
        status,
        reason,
        sub_reason,
    )
    assert response.answer is None and response.citations == []
    assert response.message == PROMPT.messages["en"]
    assert response.identity.generator == generator.info


@pytest.mark.parametrize(
    "mode",
    [
        FakeMode.REFUSAL,
        FakeMode.MALFORMED_JSON,
        FakeMode.SCHEMA_MISMATCH,
        FakeMode.MAX_TOKENS,
    ],
)
def test_raised_outcomes_record_the_billed_usage(mode: FakeMode) -> None:
    """Spec 015 R1: model_declined and output_invalid carry the response usage."""
    generator = FakeGenerator(mode, record=True)
    response = service(generator).answer("Is coaching compulsory?", ACCESS)
    assert response.status == AnswerStatus.INSUFFICIENT_EVIDENCE
    assert response.reason in (
        AnswerReason.MODEL_DECLINED,
        AnswerReason.OUTPUT_INVALID,
    )
    prompt = generator.prompts[0]
    expected = GeneratorUsage(
        input_tokens=(len(prompt.system) + len(prompt.user)) // 4,
        output_tokens=0,
        attempts=1,
    )
    assert response.usage == expected
    # Wrong-value control: a different billed figure must not match.
    assert response.usage != GeneratorUsage(
        input_tokens=(expected.input_tokens or 0) + 1,
        output_tokens=0,
        attempts=1,
    )
    assert response.identity.response_model is None


def test_generator_unavailable_records_no_usage() -> None:
    """An outage is not a billed response: nothing is recorded (Spec 015 R1)."""
    response = service(FakeGenerator(FakeMode.UNAVAILABLE)).answer("q", ACCESS)
    assert response.status == AnswerStatus.EVIDENCE_ONLY
    assert response.reason == AnswerReason.GENERATOR_UNAVAILABLE
    assert response.usage is None
    assert response.identity.response_model is None


@pytest.mark.parametrize("sub", list(UnavailableReason))
def test_generator_unavailable_serves_evidence_only(sub: UnavailableReason) -> None:
    generator = FakeGenerator(FakeMode.UNAVAILABLE, unavailable=sub)
    response = service(generator).answer("Is coaching compulsory?", ACCESS)
    assert response.status == AnswerStatus.EVIDENCE_ONLY
    assert response.reason == AnswerReason.GENERATOR_UNAVAILABLE
    assert response.sub_reason == sub.value
    assert response.answer is None and response.message is None
    assert [s.source_id for s in response.evidence] == ["S1", "S2"]
    assert response.evidence[0].source_url == "https://example.test/a"
    assert response.evidence[0].snippet == "Coaching is optional."


def test_evidence_only_snippets_use_safe_text_and_are_cut() -> None:
    text = "line one\n\x1b[31mred\x1b[0m‮evil " + "x" * 500
    generator = FakeGenerator(FakeMode.UNAVAILABLE)
    response = service(generator, hits=[hit(1, text)]).answer("q", ACCESS)
    snippet = response.evidence[0].snippet
    assert len(snippet) <= CONFIG.evidence_only.snippet_chars
    assert "\n" not in snippet and "\x1b" not in snippet and "‮" not in snippet
    assert snippet.startswith("line one red")


def test_non_eligible_generator_errors_propagate() -> None:
    with pytest.raises(RuntimeError):
        service(FakeGenerator(FakeMode.NON_ELIGIBLE)).answer("q", ACCESS)


@pytest.mark.parametrize(
    "error",
    [
        RetrievalAuthorizationError("blocked", document_id="doc_x"),
        LanguageApplicabilityError("blocked", document_id="doc_x"),
    ],
)
def test_retrieval_errors_propagate_without_a_generator_call(error: Exception) -> None:
    generator = FakeGenerator()
    with pytest.raises(type(error)):
        service(generator, retriever=FakeRetriever(HITS, error)).answer("q", ACCESS)
    assert generator.calls == 0


def test_message_language_follows_the_query_script() -> None:
    malayalam = "കോചിംഗ് വേണോ?"
    response = service(FakeGenerator(), hits=[]).answer(malayalam, ACCESS)
    assert response.message_language == "ml"
    assert response.message == PROMPT.messages["ml"]
    mixed = f"Is coaching {malayalam}"
    assert (
        service(FakeGenerator(), hits=[]).answer(mixed, ACCESS).message_language == "ml"
    )
    assert (
        service(FakeGenerator(), hits=[])
        .answer("plain english", ACCESS)
        .message_language
        == "en"
    )


def test_a_mapped_code_without_a_message_falls_back_to_the_default_language() -> None:
    config = CONFIG.model_copy(
        update={
            "languages": CONFIG.languages.model_copy(
                update={"script_to_language": {"devanagari": "zz"}}
            )
        }
    )
    svc = AnswerService(
        FakeRetriever([]),
        ContextBuilder(config.context),
        PROMPT,
        FakeGenerator(),
        config,
    )
    response = svc.answer("कोचिंग", ACCESS)
    assert response.message_language == "en"
    assert response.message == PROMPT.messages["en"]


def test_output_cannot_change_citation_metadata_or_inject_text() -> None:
    generator = FakeGenerator(FakeMode.MODEL_URL)
    response = service(generator).answer("q", ACCESS)
    dumped = response.model_dump_json()
    assert "example.test/page" not in dumped
    assert response.citations == []


class _WithDeadline(FakeGenerator):
    """A fake that reports a configured cap, so a budget can tighten it."""

    seen_deadline: float | None = None

    @property
    def deadline_s(self) -> float:
        return 30.0

    def generate(self, prompt: Any, *, deadline_s: float | None = None) -> Any:
        self.seen_deadline = deadline_s
        return super().generate(prompt, deadline_s=deadline_s)


def test_a_budget_below_min_generation_does_not_call_the_generator() -> None:
    generator = _WithDeadline()
    response = service(generator).answer(
        "Is coaching compulsory?",
        ACCESS,
        budget_s=1.0,
        min_generation_s=2.0,
    )
    assert generator.calls == 0
    assert response.status == AnswerStatus.EVIDENCE_ONLY
    assert response.reason == AnswerReason.GENERATOR_UNAVAILABLE
    assert response.sub_reason == "deadline"
    assert response.identity.generator is None
    assert [item.source_id for item in response.evidence] == ["S1", "S2"]


def test_a_budget_with_no_generator_deadline_also_skips_the_call() -> None:
    generator = FakeGenerator()
    response = service(generator).answer(
        "q", ACCESS, budget_s=0.5, min_generation_s=2.0
    )
    assert generator.calls == 0
    assert response.sub_reason == "deadline"
    assert response.identity.generator is None


def test_a_budget_that_leaves_room_passes_the_tighter_cap() -> None:
    generator = _WithDeadline()
    response = service(generator).answer(
        "Is coaching compulsory?",
        ACCESS,
        budget_s=10.0,
        min_generation_s=2.0,
    )
    assert generator.calls == 1
    assert response.status == AnswerStatus.ANSWERED
    assert generator.seen_deadline is not None
    assert generator.seen_deadline <= 10.0
    assert generator.seen_deadline == pytest.approx(10.0, abs=1.0)


def test_a_prompt_records_only_issued_evidence() -> None:
    generator = FakeGenerator(record=True)
    service(generator).answer("Is coaching compulsory?", ACCESS)
    assert len(generator.prompts) == 1
    user = generator.prompts[0].user
    assert 'id="S1"' in user and 'id="S2"' in user and 'id="S3"' not in user


# --- Spec 017 R2: attempt counts on every AnswerResponse -------------------------


def _stall_adapter(
    script: list[Any],
    runner: Any,
    *,
    backoff_s: float = 1.0,
) -> tuple[AnthropicGenerator, Clock]:
    """An AnthropicGenerator on a fake clock with an injected attempt cap."""
    clock = Clock()
    clock.now = 0.0
    client = OptionsStub(script, clock)
    generator = AnthropicGenerator(
        AnthropicConfig(
            model_id=None,
            effort="low",
            max_tokens=1024,
            request_timeout_s=10,
            retries=2,
            backoff_s=backoff_s,
            deadline_s=30,
        ),
        MODEL,
        "cli",
        client=client,
        clock=clock,
        sleep=clock.sleep,
        attempt_cap_runner=runner,
    )
    return generator, clock


def test_a_fake_response_reports_its_attempt_counts() -> None:
    response = service(FakeGenerator()).answer("Is coaching compulsory?", ACCESS)
    assert response.status == AnswerStatus.ANSWERED
    assert (response.attempts, response.abandoned_attempts) == (1, 0)
    assert response.usage is not None and response.usage.abandoned_attempts == 0


def test_a_fake_outage_row_carries_its_attempt_counts() -> None:
    generator = FakeGenerator(FakeMode.UNAVAILABLE, attempts=2, abandoned_attempts=1)
    response = service(generator).answer("q", ACCESS)
    assert response.status == AnswerStatus.EVIDENCE_ONLY
    assert response.reason == AnswerReason.GENERATOR_UNAVAILABLE
    assert response.usage is None
    assert (response.attempts, response.abandoned_attempts) == (2, 1)


def test_all_stalled_attempts_report_exact_counts_through_the_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every attempt stalls past its cap without raising: the row records
    `timeout`, `attempts == 3`, `abandoned_attempts == 3` at 29.75 s <= 30 s."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    runner = FakeCapRunner()
    generator, clock = _stall_adapter(
        [(99.0, _reply()), (99.0, _reply()), (99.0, _reply())], runner
    )
    response = service(generator).answer("Is coaching compulsory?", ACCESS)
    assert response.status == AnswerStatus.EVIDENCE_ONLY
    assert response.reason == AnswerReason.GENERATOR_UNAVAILABLE
    assert response.sub_reason == "timeout"
    assert response.usage is None
    assert response.attempts == 3
    assert response.abandoned_attempts == 3
    assert clock.now == 29.75 and clock.now <= 30.0
    runner.finish_all()


def test_a_stall_then_success_row_reports_attempts_and_abandoned(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Attempt 1 abandoned at its cap; attempt 2 answers within the deadline."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    runner = FakeCapRunner()
    generator, _ = _stall_adapter([(99.0, _reply()), _reply()], runner)
    response = service(generator).answer("Is coaching compulsory?", ACCESS)
    assert response.status == AnswerStatus.ANSWERED
    assert response.usage is not None
    assert (response.usage.attempts, response.usage.abandoned_attempts) == (2, 1)
    assert (response.attempts, response.abandoned_attempts) == (2, 1)
    runner.finish_all()


def test_an_outer_cap_race_still_records_exact_attempt_counts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The request-level cap fires while the adapter is mid-attempt; the
    `AttemptCounters` carried through `run_with_cap` still give exact counts."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    release = threading.Event()
    calls = {"n": 0}
    works: list[AbandonedWork] = []

    def runner(fn: Any, cap_s: float, **kwargs: Any) -> Any:
        calls["n"] += 1
        if calls["n"] == 1:
            # Attempt 1 is abandoned at its cap.
            work = AbandonedWork()
            works.append(work)
            on_abandoned = kwargs.get("on_abandoned")
            if on_abandoned is not None:
                on_abandoned(work)
            raise GeneratorUnavailableError(UnavailableReason.DEADLINE)
        # Attempt 2 stalls without returning or raising; the outer cap wins.
        release.wait(10)
        return fn()

    generator, _ = _stall_adapter([_reply(), _reply()], runner, backoff_s=0.01)
    abandoned: list[AbandonedWork] = []
    try:
        response = service(generator).answer(
            "Is coaching compulsory?",
            ACCESS,
            budget_s=2.5,
            on_abandoned=abandoned.append,
        )
        assert response.status == AnswerStatus.EVIDENCE_ONLY
        assert response.reason == AnswerReason.GENERATOR_UNAVAILABLE
        assert response.sub_reason == "deadline"  # the outer cap, not the adapter
        assert response.usage is None
        assert (response.attempts, response.abandoned_attempts) == (2, 1)
        assert len(abandoned) == 1  # the whole generate call was abandoned
    finally:
        release.set()
        for work in works:
            work._finish()  # noqa: SLF001 - test stand-in for a finished thread
