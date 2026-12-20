"""Answer service: retrieval, context, pre-gate, generation, citation validation.

Spec 012 R3, R6, R7. The service holds no repository, Qdrant client or lexical
handle (C3): evidence comes only from the retriever's result, which is already
access-filtered and applicability-checked. Model output never reaches retrieval or
access code and never supplies citation metadata.

Only `GeneratorUnavailableError`, `GeneratorDeclinedError` and
`GeneratorOutputError` are caught. Configuration errors, `RetrievalAuthorizationError`
and `LanguageApplicabilityError` propagate (fail closed).

A wall-clock cap (Spec 013 R6) bounds the generator call. With no budget and no
generator deadline, the call is not capped.
"""

import time
from collections.abc import Callable
from typing import Any

from way2australia_rag.generation.base import Generator, GeneratorUsage
from way2australia_rag.generation.citations import (
    CitationValidationError,
    validate_citations,
)
from way2australia_rag.generation.config import GenerationConfig
from way2australia_rag.generation.context import ContextBuilder, EvidenceBlock
from way2australia_rag.generation.deadline import (
    AbandonedWork,
    AttemptCounters,
    attempt_counters,
    run_with_cap,
)
from way2australia_rag.generation.errors import (
    GeneratorDeclinedError,
    GeneratorOutputError,
    GeneratorUnavailableError,
    UnavailableReason,
)
from way2australia_rag.generation.language import (
    FALLBACK_MESSAGE_LANGUAGE,
    message_language,
)
from way2australia_rag.generation.models import (
    AnswerHandling,
    AnswerIdentity,
    AnswerReason,
    AnswerResponse,
    AnswerStatus,
    Citation,
    ContextStats,
    EvidenceSource,
)
from way2australia_rag.generation.prompts import PromptVersion, render_prompt
from way2australia_rag.retrieval.access import ResolvedAccess
from way2australia_rag.retrieval.applicability import ResolvedLote
from way2australia_rag.retrieval.base import Retriever
from way2australia_rag.retrieval.models import RetrievalResult
from way2australia_rag.retrieval.text import safe_text


def retrieval_identity(result: RetrievalResult) -> dict[str, Any]:
    """Retrieval fields recorded with an answer (as result 2.5): served path,
    fallback, rerank record, index and lexical identity, `lote`."""
    return {
        "strategy": result.strategy,
        "requested_strategy": result.requested_strategy,
        "fallback_reason": result.fallback_reason,
        "score_kind": result.score_kind,
        "top_k": result.top_k,
        "collection": result.collection,
        "index_version": result.index_version,
        "embedder_model_id": result.embedder_model_id,
        "embedder_revision": result.embedder_revision,
        "embedder_is_fake": result.embedder_is_fake,
        "device": result.device,
        "lexical": result.lexical.model_dump() if result.lexical else None,
        "rerank": result.rerank.model_dump() if result.rerank else None,
        "lote": result.lote,
    }


def _ms(start: float, end: float) -> float:
    return round((end - start) * 1000, 3)


def _counted(
    source: GeneratorUnavailableError | GeneratorUsage | None,
    counters: AttemptCounters,
) -> tuple[int, int]:
    """`(attempts, abandoned_attempts)`: the larger of the outcome's own and the
    counters', so an outer-cap race still records the exact counts (Spec 017 R2)."""
    attempts, abandoned = counters.snapshot()
    if source is not None:
        attempts = max(attempts, source.attempts)
        abandoned = max(abandoned, source.abandoned_attempts)
    return attempts, abandoned


class AnswerService:
    def __init__(
        self,
        retriever: Retriever,
        builder: ContextBuilder,
        prompt_version: PromptVersion,
        generator: Generator,
        config: GenerationConfig,
    ) -> None:
        self._retriever = retriever
        self._builder = builder
        self._prompt = prompt_version
        self._generator = generator
        self._config = config

    def answer(
        self,
        query: str,
        access: ResolvedAccess,
        top_k: int | None = None,
        lote: ResolvedLote | None = None,
        *,
        budget_s: float | None = None,
        min_generation_s: float = 0.0,
        on_abandoned: Callable[[AbandonedWork], None] | None = None,
    ) -> AnswerResponse:
        started = time.perf_counter()
        result = self._retriever.retrieve(
            query,
            access,
            self._config.retrieval.top_k if top_k is None else top_k,
            lote=lote,
        )
        retrieved = time.perf_counter()
        blocks, stats = self._builder.build(result.hits)
        built = time.perf_counter()
        latency = {
            "retrieval_ms": _ms(started, retrieved),
            "context_ms": _ms(retrieved, built),
        }
        retrieval = retrieval_identity(result)

        def respond(
            status: AnswerStatus,
            reason: AnswerReason | None,
            *,
            sub_reason: str | None = None,
            answer: str | None = None,
            citations: list[Citation] | None = None,
            handling: AnswerHandling | None = None,
            called: bool = False,
            usage: GeneratorUsage | None = None,
            response_model: str | None = None,
            attempts: int = 0,
            abandoned_attempts: int = 0,
            generation_ms: float = 0.0,
        ) -> AnswerResponse:
            return self._response(
                query,
                status,
                reason,
                sub_reason,
                answer,
                citations or [],
                handling,
                blocks,
                stats,
                retrieval,
                called,
                usage,
                response_model,
                attempts,
                abandoned_attempts,
                {
                    **latency,
                    "generation_ms": generation_ms,
                    "total_ms": _ms(started, time.perf_counter()),
                },
            )

        # Pre-gate: no evidence, no generator call.
        if not blocks:
            return respond(AnswerStatus.INSUFFICIENT_EVIDENCE, AnswerReason.NO_EVIDENCE)

        # `built - started` is retrieval plus context. No extra clock read: the
        # generation-eval latency fixture counts every `perf_counter` call.
        cap = self._cap(budget_s, built - started)
        if budget_s is not None and cap is not None and cap < min_generation_s:
            return respond(
                AnswerStatus.EVIDENCE_ONLY,
                AnswerReason.GENERATOR_UNAVAILABLE,
                sub_reason=UnavailableReason.DEADLINE.value,
            )

        rendered = render_prompt(self._prompt, blocks, query)
        gen_start = time.perf_counter()
        # Spec 017 R2: the counters scope wraps the capped call so exact counts
        # survive even an outer-cap race (`max` of error/usage and counters).
        with attempt_counters() as counters:
            try:
                if cap is None:
                    output = self._generator.generate(rendered)
                else:
                    output = run_with_cap(
                        lambda: self._generator.generate(rendered, deadline_s=cap),
                        cap,
                        on_abandoned=on_abandoned,
                    )
            except GeneratorUnavailableError as error:
                attempts, abandoned = _counted(error, counters)
                return respond(
                    AnswerStatus.EVIDENCE_ONLY,
                    AnswerReason.GENERATOR_UNAVAILABLE,
                    sub_reason=error.reason.value,
                    called=True,
                    attempts=attempts,
                    abandoned_attempts=abandoned,
                    generation_ms=_ms(gen_start, time.perf_counter()),
                )
            except GeneratorDeclinedError as error:
                # Spec 015 R1: the billed response's usage and model are recorded.
                attempts, abandoned = _counted(error.usage, counters)
                return respond(
                    AnswerStatus.INSUFFICIENT_EVIDENCE,
                    AnswerReason.MODEL_DECLINED,
                    called=True,
                    usage=error.usage,
                    response_model=error.response_model,
                    attempts=attempts,
                    abandoned_attempts=abandoned,
                    generation_ms=_ms(gen_start, time.perf_counter()),
                )
            except GeneratorOutputError as error:
                attempts, abandoned = _counted(error.usage, counters)
                return respond(
                    AnswerStatus.INSUFFICIENT_EVIDENCE,
                    AnswerReason.OUTPUT_INVALID,
                    sub_reason=error.rule,
                    called=True,
                    usage=error.usage,
                    response_model=error.response_model,
                    attempts=attempts,
                    abandoned_attempts=abandoned,
                    generation_ms=_ms(gen_start, time.perf_counter()),
                )
            generation_ms = _ms(gen_start, time.perf_counter())
            attempts, abandoned = _counted(output.usage, counters)
            if not output.answerable:
                return respond(
                    AnswerStatus.INSUFFICIENT_EVIDENCE,
                    AnswerReason.MODEL_DECLINED,
                    called=True,
                    usage=output.usage,
                    response_model=output.response_model,
                    attempts=attempts,
                    abandoned_attempts=abandoned,
                    generation_ms=generation_ms,
                )
            try:
                citations = validate_citations(output, blocks)
            except CitationValidationError as error:
                return respond(
                    AnswerStatus.INSUFFICIENT_EVIDENCE,
                    AnswerReason.CITATION_INVALID,
                    sub_reason=error.rule,
                    called=True,
                    usage=output.usage,
                    response_model=output.response_model,
                    attempts=attempts,
                    abandoned_attempts=abandoned,
                    generation_ms=generation_ms,
                )
            return respond(
                AnswerStatus.ANSWERED,
                None,
                answer=output.answer,
                citations=citations,
                # Spec 015 R3: the model-set flag becomes the internal handling.
                handling=(
                    AnswerHandling.SAFE_REDIRECT
                    if output.safe_redirect
                    else AnswerHandling.ANSWER
                ),
                called=True,
                usage=output.usage,
                response_model=output.response_model,
                attempts=attempts,
                abandoned_attempts=abandoned,
                generation_ms=generation_ms,
            )

    def _cap(self, budget_s: float | None, elapsed_s: float) -> float | None:
        """The generator deadline, tightened by any remaining request budget.

        No budget and no deadline (the fake) returns None: the call is not capped.
        """
        configured = self._generator.deadline_s
        if budget_s is None:
            return configured
        remaining = budget_s - elapsed_s
        if configured is None:
            return remaining
        return min(configured, remaining)

    def _response(
        self,
        query: str,
        status: AnswerStatus,
        reason: AnswerReason | None,
        sub_reason: str | None,
        answer: str | None,
        citations: list[Citation],
        handling: AnswerHandling | None,
        blocks: list[EvidenceBlock],
        stats: ContextStats,
        retrieval: dict[str, Any],
        called: bool,
        usage: GeneratorUsage | None,
        response_model: str | None,
        attempts: int,
        abandoned_attempts: int,
        latency: dict[str, float],
    ) -> AnswerResponse:
        message: str | None = None
        language: str | None = None
        evidence: list[EvidenceSource] = []
        if status == AnswerStatus.INSUFFICIENT_EVIDENCE:
            wanted = message_language(query, self._config.languages.script_to_language)
            language = (
                wanted
                if wanted in self._prompt.messages
                else (FALLBACK_MESSAGE_LANGUAGE)
            )
            message = self._prompt.messages[language]
        elif status == AnswerStatus.EVIDENCE_ONLY:
            limit = self._config.evidence_only.snippet_chars
            evidence = [
                EvidenceSource(
                    source_id=block.source_id,
                    document_id=block.document_id,
                    document_version=block.document_version,
                    section_id=block.section_id,
                    title=block.title,
                    source_authority=block.source_authority,
                    source_url=block.source_url,
                    snippet=safe_text(block.chunk_text)[:limit],
                )
                for block in blocks
            ]
        return AnswerResponse(
            status=status,
            reason=reason,
            sub_reason=sub_reason,
            handling=handling,
            answer=answer,
            citations=citations,
            evidence=evidence,
            message=message,
            message_language=language,
            identity=AnswerIdentity(
                retrieval=retrieval,
                prompt=self._prompt.identity,
                generator=self._generator.info if called else None,
                response_model=response_model,
            ),
            usage=usage,
            attempts=attempts,
            abandoned_attempts=abandoned_attempts,
            latency_ms=latency,
            context=stats,
        )
