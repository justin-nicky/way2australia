"""Per-request stage timing records (Spec 014 R14)."""

import threading
from typing import Any

from way2australia_rag.retrieval.base import Strategy
from way2australia_rag.retrieval.models import RetrievalResult
from way2australia_rag.serving.guard import GuardOutcome
from way2australia_rag.serving.timing import (
    RecordingRetriever,
    current_record,
    record_embed,
    record_rerank,
    stage_record,
)

# `retrieve` is typed for `ResolvedAccess`; the tests never look at it.
ACCESS: Any = object()


def _result(legs: dict[str, float] | None) -> RetrievalResult:
    return RetrievalResult(
        hits=[],
        collection="c",
        index_version="v1",
        embedder_model_id="m",
        embedder_revision="r",
        embedder_is_fake=True,
        device=None,
        top_k=5,
        latency_ms=1.0,
        leg_latency_ms=legs,
    )


class StubRetriever:
    strategy = Strategy.HYBRID

    def __init__(self, result: RetrievalResult) -> None:
        self._result = result
        self.calls: list[tuple[Any, ...]] = []

    def retrieve(
        self,
        query_text: str,
        access: Any,
        top_k: int = 5,
        *,
        lote: Any = None,
    ) -> RetrievalResult:
        self.calls.append((query_text, access, top_k, lote))
        return self._result


def test_stage_record_yields_a_fresh_record_and_resets_the_var() -> None:
    assert current_record.get() is None
    # Outside a request the record helpers are no-ops, never errors.
    record_embed(1.0, GuardOutcome.OK)
    record_rerank(1.0)
    with stage_record() as record:
        assert current_record.get() is record
        assert record.embed_outcome == "not_run"
        assert (
            record.embed_ms,
            record.dense_search_ms,
            record.bm25_ms,
            record.rerank_ms,
        ) == (None, None, None, None)
    assert current_record.get() is None


def test_record_helpers_write_the_embed_outcome_and_stage_times() -> None:
    with stage_record() as record:
        record_embed(12.5, GuardOutcome.TIMEOUT)
        record_rerank(33.0)
        assert record.embed_ms == 12.5
        assert record.embed_outcome == "inference_timeout"
        assert record.rerank_ms == 33.0
        record_embed(4.0, GuardOutcome.BUSY)
        assert record.embed_outcome == "inference_busy"
        record_embed(3.0, GuardOutcome.OK)
        assert record.embed_outcome == "ok"


def test_recording_retriever_derives_the_leg_times() -> None:
    inner = StubRetriever(_result({"dense": 150.0, "bm25": 2.0, "rerank": 900.0}))
    retriever = RecordingRetriever(inner)
    with stage_record() as record:
        record.embed_ms = 100.0  # as written by the locked embedder
        result = retriever.retrieve("q", ACCESS, 3)
    assert result is inner._result  # the result passes through unchanged
    assert record.bm25_ms == 2.0
    # dense_search_ms = the dense leg minus the embed time.
    assert record.dense_search_ms == 50.0


def test_recording_retriever_leaves_absent_legs_null() -> None:
    # The BM25 fallback leg map carries `dense_attempt`, not `dense`.
    inner = StubRetriever(_result({"dense_attempt": 5.0, "bm25": 1.5}))
    retriever = RecordingRetriever(inner)
    with stage_record() as record:
        retriever.retrieve("q", ACCESS)
    assert record.bm25_ms == 1.5
    assert record.dense_search_ms is None


def test_recording_retriever_without_a_record_just_delegates() -> None:
    inner = StubRetriever(_result({"dense": 1.0, "bm25": 1.0}))
    assert RecordingRetriever(inner).retrieve("q", ACCESS) is inner._result
    assert current_record.get() is None


def test_concurrent_requests_write_their_own_records() -> None:
    """R14: two threads each see only their own record (ContextVar isolation)."""
    gate = threading.Event()
    seen: dict[str, Any] = {}

    def run(name: str, embed_ms: float) -> None:
        with stage_record() as record:
            record_embed(embed_ms, GuardOutcome.OK)
            gate.wait(5)  # overlap both contexts, then read
            seen[name] = (current_record.get(), record.embed_ms)

    threads = [
        threading.Thread(target=run, args=("a", 11.0)),
        threading.Thread(target=run, args=("b", 22.0)),
    ]
    for thread in threads:
        thread.start()
    gate.set()
    for thread in threads:
        thread.join(5)
        assert not thread.is_alive()
    (record_a, embed_a), (record_b, embed_b) = seen["a"], seen["b"]
    assert record_a is not record_b
    assert (embed_a, embed_b) == (11.0, 22.0)
    assert current_record.get() is None  # the test thread never had a record
