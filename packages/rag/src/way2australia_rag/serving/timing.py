"""Per-request stage timings for the answer log line (Spec 014 R14).

The route opens `stage_record()` around `AnswerService.answer`; the locked
model wrappers write their capped-call wall time (lock wait included, since
that is what counts against the cap) and the embed outcome into the
`current_record` ContextVar, and `RecordingRetriever` — wrapped around each
stack's top-level retriever by `StackHolder._make_stack`, so a swapped stack
is wrapped too — derives the leg times from
`RetrievalResult.leg_latency_ms`. FastAPI runs the sync handler on a
threadpool thread in its own context copy, so each request writes only its
own record, also under concurrent requests. Library result models, CLI
result files and `retrieval_identity` are unchanged: nothing here reads or
emits query text, a hash, a URL or an exception message (D097).
"""

import contextvars
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from way2australia_rag.retrieval.access import ResolvedAccess
from way2australia_rag.retrieval.applicability import ResolvedLote
from way2australia_rag.retrieval.base import DEFAULT_TOP_K, Retriever, Strategy
from way2australia_rag.retrieval.models import RetrievalResult
from way2australia_rag.serving.guard import GuardOutcome


@dataclass
class StageRecord:
    """The stage timings and embed outcome of one answer request.

    Every field is milliseconds or a fixed label; `None` means that stage
    did not run (an open circuit, a BM25 fallback, no rerank call). The
    embed outcome is a `GuardOutcome` value — `ok`, `inference_timeout`,
    `inference_busy` — or `not_run`.
    """

    embed_ms: float | None = None
    embed_outcome: str = "not_run"
    dense_search_ms: float | None = None
    bm25_ms: float | None = None
    rerank_ms: float | None = None


# The record of the request this thread is serving; `None` outside a route.
current_record: contextvars.ContextVar[StageRecord | None] = contextvars.ContextVar(
    "way2australia_rag_stage_record", default=None
)


@contextmanager
def stage_record() -> Iterator[StageRecord]:
    """Open a fresh record for the current request and yield it for the log."""
    record = StageRecord()
    token = current_record.set(record)
    try:
        yield record
    finally:
        current_record.reset(token)


def record_embed(elapsed_ms: float, outcome: GuardOutcome) -> None:
    """Write the embed stage's wall time and outcome (lock wait included)."""
    record = current_record.get()
    if record is not None:
        record.embed_ms = elapsed_ms
        record.embed_outcome = outcome.value


def record_rerank(elapsed_ms: float) -> None:
    """Write the rerank stage's wall time (lock wait included)."""
    record = current_record.get()
    if record is not None:
        record.rerank_ms = elapsed_ms


class RecordingRetriever:
    """Derives the leg timings of one `retrieve` into the current record.

    `bm25_ms` is the `bm25` leg time and `dense_search_ms` is the `dense`
    leg minus the recorded embed time (the leg's `latency_ms` covers embed
    plus the Qdrant search); both stay `None` when that leg did not run — a
    BM25 fallback carries `dense_attempt` and `bm25` instead.
    """

    def __init__(self, inner: Retriever) -> None:
        self._inner = inner
        self.strategy: Strategy = inner.strategy

    def retrieve(
        self,
        query_text: str,
        access: ResolvedAccess,
        top_k: int = DEFAULT_TOP_K,
        *,
        lote: ResolvedLote | None = None,
    ) -> RetrievalResult:
        result = self._inner.retrieve(query_text, access, top_k, lote=lote)
        record = current_record.get()
        if record is not None:
            legs = result.leg_latency_ms or {}
            record.bm25_ms = legs.get("bm25")
            dense = legs.get("dense")
            if dense is not None:
                record.dense_search_ms = max(0.0, dense - (record.embed_ms or 0.0))
        return result
