"""Model wrappers around `ModelGuard` for the threadpool route.

(Spec 013 R7, Spec 014 R3-R5.) Every model call goes through a `ModelGuard`
(`serving/guard.py`): one guard serializes embedder calls and a separate one
serializes reranker calls, so one request can embed while another reranks.

With a capped guard, `embed_query` and `score` map `StageTimeout` /
`StageBusy` to the fallback-eligible errors (`RetrievalUnavailableError` and
`RerankerUnavailableError` with the `inference_*` reasons); `load`,
`embed_documents` and warm-up calls stay uncapped. Built without a guard
(`cap_s=None`) the wrappers behave exactly as the Spec 013 locks. Identity
(`info`) and `device` pass through unguarded: they are read-only after
construction.
"""

from collections.abc import Sequence
from threading import Lock
from time import perf_counter

from way2australia_rag.ingestion.embedding import Embedder, EmbedderInfo
from way2australia_rag.rerank.base import Reranker, RerankerInfo, RerankScores
from way2australia_rag.rerank.errors import (
    RerankerUnavailableError,
    RerankSkipReason,
    classify_reranker_error,
)
from way2australia_rag.retrieval.errors import (
    FallbackReason,
    RetrievalUnavailableError,
)
from way2australia_rag.serving.guard import (
    GuardOutcome,
    ModelGuard,
    StageBusy,
    StageTimeout,
    TryResult,
)
from way2australia_rag.serving.timing import record_embed, record_rerank


def _ms(started: float) -> float:
    return (perf_counter() - started) * 1000.0


class LockedEmbedder:
    def __init__(self, inner: Embedder, guard: ModelGuard | None = None) -> None:
        self._inner = inner
        self._guard = guard if guard is not None else ModelGuard("embed", None)
        self.info: EmbedderInfo = inner.info

    @property
    def device(self) -> str | None:
        return self._inner.device

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Uncapped: nothing in the server calls it."""
        return self._guard.call_uncapped(lambda: self._inner.embed_documents(texts))

    def embed_query(self, text: str) -> list[float]:
        started = perf_counter()
        try:
            result = self._guard.call(lambda: self._inner.embed_query(text))
        except StageTimeout:
            # R14: the outcome and the wall time go to the request's record.
            record_embed(_ms(started), GuardOutcome.TIMEOUT)
            raise RetrievalUnavailableError(FallbackReason.INFERENCE_TIMEOUT) from None
        except StageBusy:
            record_embed(_ms(started), GuardOutcome.BUSY)
            raise RetrievalUnavailableError(FallbackReason.INFERENCE_BUSY) from None
        record_embed(_ms(started), GuardOutcome.OK)
        return result

    def warm(self, text: str) -> list[float]:
        """Startup warm-up: one uncapped query embedding."""
        return self._guard.call_uncapped(lambda: self._inner.embed_query(text))

    def try_warm(self, text: str) -> TryResult[list[float]]:
        """Keep-warm: one non-blocking embedding; `SKIPPED` while busy."""
        return self._guard.try_call(lambda: self._inner.embed_query(text))

    def close(self) -> None:
        close = getattr(self._inner, "close", None)
        if callable(close):
            close()


class LockedReranker:
    """Serializes `load` and `score`; `score` is capped by the guard.

    An eligible load failure is sticky for the life of the process (D077): later
    `load` calls re-raise it without asking the model again, so a re-opened stack
    keeps the open-time skip instead of silently turning reranking back on.
    """

    def __init__(self, inner: Reranker, guard: ModelGuard | None = None) -> None:
        self._inner = inner
        self._guard = guard if guard is not None else ModelGuard("rerank", None)
        self._state = Lock()  # guards _load_failure for non-model-lock readers
        self._load_failure: Exception | None = None
        self.info: RerankerInfo = inner.info

    @property
    def device(self) -> str | None:
        return self._inner.device

    @property
    def load_failed(self) -> bool:
        with self._state:
            return self._load_failure is not None

    def load(self) -> None:
        self._guard.call_uncapped(self._load)

    def _load(self) -> None:
        with self._state:
            if self._load_failure is not None:
                raise self._load_failure
        try:
            self._inner.load()
        except Exception as error:
            if classify_reranker_error(error) is not None:
                with self._state:
                    self._load_failure = error
            raise

    def mark_failed(self, error: Exception) -> None:
        """Store an eligible warm-up scoring failure as the sticky failure, so
        `load_failed` and readiness `rerank_skipped` report it (Spec 014 R11)."""
        with self._state:
            self._load_failure = error

    def score(self, query: str, texts: Sequence[str]) -> RerankScores:
        started = perf_counter()
        try:
            result = self._guard.call(lambda: self._inner.score(query, texts))
        except StageTimeout:
            # R14: the wall time goes to the request's record (lock wait too).
            record_rerank(_ms(started))
            raise RerankerUnavailableError(RerankSkipReason.INFERENCE_TIMEOUT) from None
        except StageBusy:
            record_rerank(_ms(started))
            raise RerankerUnavailableError(RerankSkipReason.INFERENCE_BUSY) from None
        record_rerank(_ms(started))
        return result

    def warm(self, query: str, texts: Sequence[str]) -> RerankScores:
        """Startup warm-up: one uncapped scoring pass (Spec 014 R11)."""
        return self._guard.call_uncapped(lambda: self._inner.score(query, texts))

    def try_warm(self, query: str, texts: Sequence[str]) -> TryResult[RerankScores]:
        """Keep-warm: one non-blocking scoring pass; `SKIPPED` while busy."""
        return self._guard.try_call(lambda: self._inner.score(query, texts))

    def close(self) -> None:
        close = getattr(self._inner, "close", None)
        if callable(close):
            close()
