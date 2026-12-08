"""Readiness model and model locks (Spec 013 R7, R8; Spec 014 R3-R5)."""

import threading
import time
from collections.abc import Callable, Sequence

import pytest
from way2australia_rag.ingestion.embedding import FakeEmbedder
from way2australia_rag.rerank.base import RerankScores
from way2australia_rag.rerank.errors import RerankerUnavailableError, RerankSkipReason
from way2australia_rag.rerank.fake import FakeReranker
from way2australia_rag.retrieval.breaker import CircuitBreaker
from way2australia_rag.retrieval.errors import (
    FallbackReason,
    RetrievalUnavailableError,
)
from way2australia_rag.serving.guard import SKIPPED, GuardOutcome, ModelGuard
from way2australia_rag.serving.locks import LockedEmbedder, LockedReranker
from way2australia_rag.serving.readiness import Readiness


def test_starting_and_failed_are_503_with_no_detail() -> None:
    readiness = Readiness(fake=True)
    snap = readiness.snapshot()
    assert (snap.http_status, snap.to_body()) == (
        503,
        {"status": "starting", "fake": True},
    )
    readiness.set_failed()
    snap = readiness.snapshot()
    assert (snap.http_status, snap.to_body()["status"]) == (503, "failed")


def test_ready_ok_has_no_reasons() -> None:
    readiness = Readiness()
    readiness.set_ready()
    snap = readiness.snapshot()
    assert snap.http_status == 200
    assert snap.to_body() == {
        "status": "ok",
        "degraded_reasons": [],
        "breaker": "closed",
        "fake": False,
    }


def test_each_degraded_reason_and_the_breaker_states() -> None:
    now = [0.0]
    breaker = CircuitBreaker(
        1, 10, lambda: now[0], open_reason=FallbackReason.QDRANT_UNAVAILABLE
    )
    readiness = Readiness()
    readiness.set_ready()
    readiness.set_breaker_provider(lambda: breaker)
    assert readiness.snapshot().degraded_reasons == ("dense_circuit_open",)
    now[0] = 11.0
    breaker.admit()  # the probe: half-open
    assert readiness.snapshot().degraded_reasons == ("dense_circuit_half_open",)
    assert readiness.snapshot().breaker == "half_open"
    readiness.set_rerank_skipped(True)
    readiness.set_reopen_refused(True)
    readiness.set_abandoned_provider(lambda: 2)
    snap = readiness.snapshot()
    assert snap.status == "degraded"
    assert snap.degraded_reasons == (
        "dense_circuit_half_open",
        "rerank_skipped",
        "dense_reopen_refused",
        "abandoned_generation",
    )
    assert snap.to_body()["abandoned_in_flight"] == 2
    readiness.set_reopen_refused(False)
    assert "dense_reopen_refused" not in readiness.snapshot().degraded_reasons


def test_abandoned_inference_reason_comes_and_goes() -> None:
    """Spec 014 R10: provider true -> 200 `degraded` with `abandoned_inference`
    (never 503); provider false -> the reason is gone; no new body field."""
    readiness = Readiness()
    readiness.set_ready()
    flag = [True]
    readiness.set_inference_provider(lambda: flag[0])
    snap = readiness.snapshot()
    assert snap.http_status == 200
    assert (snap.status, snap.degraded_reasons) == (
        "degraded",
        ("abandoned_inference",),
    )
    flag[0] = False
    snap = readiness.snapshot()
    assert (snap.status, snap.degraded_reasons, snap.http_status) == ("ok", (), 200)


def test_abandoned_inference_orders_after_the_other_reasons() -> None:
    """Spec 014 R10: listed after `abandoned_generation`; the body gains no
    new field (`abandoned_in_flight` is the abandoned-generation count)."""
    now = [0.0]
    breaker = CircuitBreaker(
        1, 10, lambda: now[0], open_reason=FallbackReason.QDRANT_UNAVAILABLE
    )
    readiness = Readiness()
    readiness.set_ready()
    readiness.set_breaker_provider(lambda: breaker)
    readiness.set_rerank_skipped(True)
    readiness.set_reopen_refused(True)
    readiness.set_abandoned_provider(lambda: 1)
    readiness.set_inference_provider(lambda: True)
    snap = readiness.snapshot()
    assert snap.degraded_reasons == (
        "dense_circuit_open",
        "rerank_skipped",
        "dense_reopen_refused",
        "abandoned_generation",
        "abandoned_inference",
    )
    assert set(snap.to_body()) == {
        "status",
        "degraded_reasons",
        "breaker",
        "fake",
        "abandoned_in_flight",
    }


class GatedEmbedder(FakeEmbedder):
    def __init__(self) -> None:
        super().__init__(8)
        self.inside = threading.Event()
        self.release = threading.Event()

    def embed_query(self, text: str) -> list[float]:
        self.inside.set()
        assert self.release.wait(5)
        return super().embed_query(text)


class RecordingReranker(FakeReranker):
    def __init__(self) -> None:
        super().__init__()
        self.scored = threading.Event()

    def score(self, query: str, texts: Sequence[str]) -> RerankScores:
        result = super().score(query, texts)
        self.scored.set()
        return result


def test_embedder_and_reranker_locks_are_separate() -> None:
    embedder = GatedEmbedder()
    reranker = RecordingReranker()
    locked_e = LockedEmbedder(embedder)
    locked_r = LockedReranker(reranker)
    thread = threading.Thread(target=locked_e.embed_query, args=("a",))
    thread.start()
    try:
        assert embedder.inside.wait(5)
        # Request A is inside the embedder; request B reranks meanwhile.
        locked_r.score("q", ["x", "y"])
        assert reranker.scored.is_set()
        # A second embed is serialized behind A.
        second = threading.Thread(target=locked_e.embed_query, args=("b",))
        second.start()
        second.join(0.2)
        assert second.is_alive()
    finally:
        embedder.release.set()
        thread.join(5)
        second.join(5)
    assert not thread.is_alive() and not second.is_alive()


def test_locks_pass_identity_through() -> None:
    embedder = FakeEmbedder(8)
    reranker = FakeReranker()
    assert LockedEmbedder(embedder).info is embedder.info
    assert LockedEmbedder(embedder).device == embedder.device
    assert LockedReranker(reranker).info is reranker.info
    assert LockedReranker(reranker).device == reranker.device


def test_eligible_reranker_load_failure_is_sticky_and_asked_once() -> None:
    inner = FakeReranker(fail_on_load=True)
    locked = LockedReranker(inner)
    for _ in range(3):
        with pytest.raises(RerankerUnavailableError) as raised:
            locked.load()
        assert raised.value.reason is RerankSkipReason.MODEL_UNAVAILABLE
    assert inner.load_calls == 1
    assert locked.load_failed


def test_non_eligible_reranker_load_failure_is_not_sticky() -> None:
    class Broken(FakeReranker):
        def load(self) -> None:
            self.load_calls += 1
            raise ValueError("config")

    inner = Broken()
    locked = LockedReranker(inner)
    for _ in range(2):
        with pytest.raises(ValueError):
            locked.load()
    assert inner.load_calls == 2
    assert not locked.load_failed


# -- capped guards (Spec 014 R3, R4, R5) -------------------------------------


class GatedReranker(FakeReranker):
    def __init__(self) -> None:
        super().__init__()
        self.inside = threading.Event()
        self.release = threading.Event()

    def score(self, query: str, texts: Sequence[str]) -> RerankScores:
        self.inside.set()
        assert self.release.wait(5)
        return super().score(query, texts)


def wait_for(predicate: Callable[[], bool], timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while not predicate():
        if time.monotonic() > deadline:
            return False
        time.sleep(0.005)
    return True


def test_embed_cap_timeout_is_unavailable_and_the_next_call_is_busy() -> None:
    embedder = GatedEmbedder()
    guard = ModelGuard("embed", 0.2)
    locked = LockedEmbedder(embedder, guard)
    with pytest.raises(RetrievalUnavailableError) as raised:
        locked.embed_query("q")
    try:
        assert raised.value.reason is FallbackReason.INFERENCE_TIMEOUT
        assert guard.abandoned
        # A second request while the abandoned call runs is busy at once.
        with pytest.raises(RetrievalUnavailableError) as raised:
            locked.embed_query("q")
        assert raised.value.reason is FallbackReason.INFERENCE_BUSY
    finally:
        embedder.release.set()
    assert wait_for(lambda: not guard.abandoned)
    # After the abandoned call ends the model serves normally again.
    assert locked.embed_query("q") == embedder.embed_query("q")


def test_rerank_cap_timeout_is_unavailable_and_the_next_call_is_busy() -> None:
    reranker = GatedReranker()
    guard = ModelGuard("rerank", 0.2)
    locked = LockedReranker(reranker, guard)
    with pytest.raises(RerankerUnavailableError) as raised:
        locked.score("q", ["a", "b"])
    try:
        assert raised.value.reason is RerankSkipReason.INFERENCE_TIMEOUT
        with pytest.raises(RerankerUnavailableError) as raised:
            locked.score("q", ["a", "b"])
        assert raised.value.reason is RerankSkipReason.INFERENCE_BUSY
    finally:
        reranker.release.set()
    assert wait_for(lambda: not guard.abandoned)
    assert locked.score("q", ["a", "b"]).scores


def test_a_model_error_inside_the_cap_propagates_unchanged() -> None:
    class BrokenEmbedder(FakeEmbedder):
        def embed_query(self, text: str) -> list[float]:
            raise ValueError("model broke")

    class BrokenReranker(FakeReranker):
        def score(self, query: str, texts: Sequence[str]) -> RerankScores:
            raise ValueError("model broke")

    locked_e = LockedEmbedder(BrokenEmbedder(8), ModelGuard("embed", 5.0))
    with pytest.raises(ValueError):
        locked_e.embed_query("q")
    locked_r = LockedReranker(BrokenReranker(), ModelGuard("rerank", 5.0))
    with pytest.raises(ValueError):
        locked_r.score("q", ["a"])


def test_mark_failed_makes_a_warm_up_failure_sticky() -> None:
    locked = LockedReranker(FakeReranker())
    assert not locked.load_failed
    error = RerankerUnavailableError(RerankSkipReason.MODEL_UNAVAILABLE)
    locked.mark_failed(error)
    assert locked.load_failed
    for _ in range(2):
        with pytest.raises(RerankerUnavailableError) as raised:
            locked.load()
        assert raised.value is error


def test_warm_is_uncapped_and_try_warm_skips_a_held_lock() -> None:
    embedder = GatedEmbedder()
    locked = LockedEmbedder(embedder, ModelGuard("embed", 0.2))
    warmer = threading.Thread(target=lambda: locked.warm("warm-up"))
    warmer.start()
    try:
        assert embedder.inside.wait(5)
        # The held lock is skipped, never waited for (R12).
        skipped: list[object] = []
        waiter = threading.Thread(
            target=lambda: skipped.append(locked.try_warm("warm-up"))
        )
        waiter.start()
        waiter.join(1)
        assert not waiter.is_alive()
        assert skipped == [SKIPPED]
    finally:
        embedder.release.set()
        warmer.join(5)
        assert not warmer.is_alive()
    result = locked.try_warm("warm-up")
    assert result.outcome is GuardOutcome.OK and result.value


def test_load_is_uncapped_behind_an_abandoned_score() -> None:
    reranker = GatedReranker()
    locked = LockedReranker(reranker, ModelGuard("rerank", 0.2))
    with pytest.raises(RerankerUnavailableError) as raised:
        locked.score("q", ["a"])
    assert raised.value.reason is RerankSkipReason.INFERENCE_TIMEOUT
    loader = threading.Thread(target=locked.load)
    loader.start()
    try:
        loader.join(0.2)
        assert loader.is_alive()  # uncapped: waits out the abandoned call
    finally:
        reranker.release.set()
        loader.join(5)
        assert not loader.is_alive()
    assert not locked.load_failed
