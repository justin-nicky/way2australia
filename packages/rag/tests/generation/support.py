"""Shared helpers for generation tests."""

from pathlib import Path
from typing import Any, Callable

from way2australia_rag.generation.base import GeneratorOutput, GeneratorUsage
from way2australia_rag.generation.config import GenerationConfig, load_generation_config
from way2australia_rag.generation.context import EvidenceBlock
from way2australia_rag.generation.deadline import AbandonedWork
from way2australia_rag.generation.errors import (
    GeneratorUnavailableError,
    UnavailableReason,
)
from way2australia_rag.generation.prompts import (
    PromptRegistry,
    RenderedPrompt,
    render_prompt,
)
from way2australia_rag.retrieval.base import Strategy
from way2australia_rag.retrieval.models import (
    RerankRecord,
    RetrievalResult,
    RetrievedChunk,
)

REPO_ROOT = Path(__file__).resolve().parents[4]


class FakeCapRunner:
    """Deterministic per-attempt cap runner for fake-clock tests (Spec 017 R2).

    Runs `fn` inline; when the fake clock advanced past `cap_s`, the attempt is
    treated as abandoned: the clock is clamped to `started + cap_s` (the caller
    resumed at the cap, not when the late call returned), `on_abandoned` runs
    and `GeneratorUnavailableError(DEADLINE)` is raised — the observable shape
    of `run_with_cap` timing out. The `AbandonedWork` objects stay unfinished
    (like a still-running thread) until `finish_all` releases them.
    """

    def __init__(self) -> None:
        self.works: list[AbandonedWork] = []
        self.caps: list[float] = []

    def __call__(
        self,
        fn: Callable[[], Any],
        cap_s: float,
        *,
        on_abandoned: Callable[[AbandonedWork], None] | None = None,
        clock: Callable[[], float] | None = None,
    ) -> Any:
        assert clock is not None, "the adapter always passes its clock"
        self.caps.append(cap_s)
        started = clock()
        result = fn()
        if clock() - started > cap_s:
            # Clamp: the caller resumed when the cap fired, not later.
            clock.now = started + cap_s  # type: ignore[attr-defined]
            work = AbandonedWork()
            self.works.append(work)
            if on_abandoned is not None:
                on_abandoned(work)
            raise GeneratorUnavailableError(UnavailableReason.DEADLINE)
        return result

    def finish_all(self) -> None:
        for work in self.works:
            work._finish()  # noqa: SLF001 - test stand-in for a finished thread


def uncapped_runner(
    fn: Callable[[], Any],
    cap_s: float,
    *,
    on_abandoned: Callable[[AbandonedWork], None] | None = None,
    clock: Callable[[], float] | None = None,
) -> Any:
    """Per-attempt capping bypassed — the failing control (Spec 017 R2)."""
    return fn()


def evidence_block(source_id: str = "S1", text: str = "chunk text") -> EvidenceBlock:
    return EvidenceBlock(
        source_id=source_id,
        document_id=f"doc_{source_id}",
        document_version=1,
        section_id="sec_1",
        title="Title",
        source_authority="owner",
        source_url=None,
        content_language="en",
        chunk_text=text,
    )


def rendered_prompt(
    source_ids: tuple[str, ...] = ("S1", "S2"), *, prompt_version: int = 1
) -> RenderedPrompt:
    version = PromptRegistry(REPO_ROOT).get("answer", prompt_version)
    blocks = [evidence_block(sid, f"text of {sid}") for sid in source_ids]
    return render_prompt(version, blocks, "What is the fee?")


# --- Service helpers (T4) -------------------------------------------------------


def generation_config() -> GenerationConfig:
    return load_generation_config(REPO_ROOT / "config/generation.yaml", REPO_ROOT)


def output(
    answer: str,
    citations: list[str],
    *,
    answerable: bool = True,
    safe_redirect: bool = False,
) -> GeneratorOutput:
    return GeneratorOutput(
        answerable=answerable,
        answer=answer,
        citations=citations,
        safe_redirect=safe_redirect,
        usage=GeneratorUsage(input_tokens=1, output_tokens=1, attempts=1),
        stop_reason="end_turn",
    )


def hit(
    rank: int,
    text: str,
    *,
    document_id: str | None = None,
    title: str | None = None,
    source_url: str | None = None,
    authority: str = "owner",
) -> RetrievedChunk:
    return RetrievedChunk(
        rank=rank,
        point_id=f"p{rank}",
        score=1.0 / rank,
        document_id=document_id or f"doc_{rank}",
        document_version=2,
        section_id=f"sec_{rank}",
        chunk_position=0,
        title=title or f"Title {rank}",
        chunk_text=text,
        knowledge_domain="business",
        source_authority=authority,
        source_type="faq",
        source_url=source_url,
        content_language="en",
        lote_languages=["*"],
    )


def retrieval_result(
    hits: list[RetrievedChunk], *, fallback_reason: str | None = None
) -> RetrievalResult:
    return RetrievalResult(
        hits=hits,
        collection="way2australia-idx-test",
        index_version="idx-test",
        embedder_model_id="fake",
        embedder_revision="r1",
        embedder_is_fake=True,
        device=None,
        top_k=5,
        latency_ms=1.0,
        strategy="hybrid" if fallback_reason is None else "bm25",
        requested_strategy="hybrid" if fallback_reason else None,
        fallback_reason=fallback_reason,
        rerank=RerankRecord(
            model_id="fake-reranker",
            revision="r2",
            max_length=512,
            is_fake=True,
            device=None,
            depth=20,
            candidates=len(hits),
            truncated_pairs=0,
        ),
    )


class FakeRetriever:
    """Returns a fixed result; records the calls."""

    strategy = Strategy.HYBRID

    def __init__(
        self, hits: list[RetrievedChunk], error: Exception | None = None
    ) -> None:
        self.hits = hits
        self.error = error
        self.calls: list[tuple[str, int, object]] = []

    def retrieve(self, query_text, access, top_k=5, *, lote=None):  # type: ignore[no-untyped-def]
        self.calls.append((query_text, top_k, lote))
        if self.error is not None:
            raise self.error
        return retrieval_result(self.hits)
