"""Idle keep-warm (Spec 014 R12, R13)."""

import logging
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from qdrant_client import QdrantClient
from retrieval.test_cli import ingest
from retrieval.test_opening import fake_lexical  # noqa: F401  (fixture)
from retrieval.test_opening_lifecycle import CountingClient
from way2australia_rag.generation.fake import FakeGenerator
from way2australia_rag.lexical.store import LexicalIndex
from way2australia_rag.retrieval.breaker import BreakerState
from way2australia_rag.serving.keepwarm import KeepWarm, KeepWarmOutcome
from way2australia_rag.serving.locks import LockedEmbedder
from way2australia_rag.serving.stack import StackHolder, open_serving_stack

from serving.test_stack import (
    Clock,
    ClosingReranker,
    CountingEmbedder,
    EmbedderFactory,
    GatedEmbedder,
    SwitchFactory,
    ask,
    down,
    make_inputs,
)

INTERVAL = 600.0  # a real config value; `run_once` is driven directly on a fake clock


@pytest.fixture
def up_client() -> CountingClient:
    inner = QdrantClient(":memory:")
    ingest(inner)
    return CountingClient(inner)


def open_holder(factory: Any, **kwargs: Any) -> StackHolder:
    kwargs.setdefault("idle_interval_s", INTERVAL)
    return open_serving_stack(make_inputs(factory, **kwargs))


def test_interval_zero_starts_no_thread(
    fake_lexical: Path,  # noqa: F811
) -> None:
    """R12, R13: `idle_interval_s` 0 switches the keep-warm off — no thread."""
    holder = open_serving_stack(make_inputs(SwitchFactory(down()), idle_interval_s=0))
    try:
        assert holder._keep_warm._thread is None
    finally:
        holder.close()


def test_run_once_skips_within_the_interval_and_warms_when_idle(
    fake_lexical: Path,  # noqa: F811
    up_client: CountingClient,
) -> None:
    """R12: a request that started within the interval skips the round; an
    idle server warms the embedder and the reranker once each."""
    clock = Clock()
    reranker = ClosingReranker()
    embedders = EmbedderFactory()
    holder = open_holder(
        SwitchFactory(up_client),
        clock=clock,
        reranker=reranker,
        embedder_factory=embedders,
    )
    try:
        embedder = embedders.built[0]
        assert embedder.warmed == 1 and reranker.score_calls == 1  # start-up warm-up
        ask(holder)  # an answer request starts at clock.now
        skipped = holder._keep_warm.run_once()
        assert skipped.ran is False
        assert skipped.embed is None and skipped.rerank is None
        clock.now += INTERVAL + 1
        round_ = holder._keep_warm.run_once()
        assert round_.ran
        assert round_.embed is KeepWarmOutcome.WARMED
        assert round_.rerank is KeepWarmOutcome.WARMED
        assert embedder.warmed == 3  # warm-up + the ask + the round
        assert reranker.score_calls == 3
    finally:
        holder.close()


def test_round_skips_a_held_lock_without_waiting(
    fake_lexical: Path,  # noqa: F811
    up_client: CountingClient,
) -> None:
    """R13: a held model lock means that model is skipped, never waited for."""
    clock = Clock()
    embedder = GatedEmbedder(64)
    holder = open_holder(
        SwitchFactory(up_client),
        clock=clock,
        embedder_factory=lambda _c, _p: embedder,
        rerank=True,
    )
    try:
        embedder.release.clear()
        # An uncapped warm-up on another thread holds the embedder's lock.
        locked = holder._embedder
        assert locked is not None
        warmer = threading.Thread(target=lambda: locked.warm("hold"))
        warmer.start()
        try:
            assert embedder.inside.wait(5)
            clock.now += INTERVAL + 1
            started = time.monotonic()
            round_ = holder._keep_warm.run_once()
            assert time.monotonic() - started < 1.0
            assert round_.embed is KeepWarmOutcome.SKIPPED
            assert round_.rerank is KeepWarmOutcome.WARMED
        finally:
            embedder.release.set()
            warmer.join(5)
            assert not warmer.is_alive()
    finally:
        holder.close()


def test_bm25_only_start_skips_the_embed(
    fake_lexical: Path,  # noqa: F811
    up_client: CountingClient,
) -> None:
    """R12: with no embedder built (an outage start) the embed warm is absent."""
    clock = Clock()
    holder = open_holder(
        SwitchFactory(up_client),
        clock=clock,
        embedder_factory=EmbedderFactory(fail_times=1),
        rerank=True,
    )
    try:
        assert holder.dense is False and holder._embedder is None
        clock.now += INTERVAL + 1
        round_ = holder._keep_warm.run_once()
        assert round_.embed is KeepWarmOutcome.ABSENT
        assert round_.rerank is KeepWarmOutcome.WARMED
    finally:
        holder.close()


def test_rerank_off_skips_the_rerank(
    fake_lexical: Path,  # noqa: F811
    up_client: CountingClient,
) -> None:
    """R12: reranking off — nothing to warm on the rerank side."""
    clock = Clock()
    holder = open_holder(SwitchFactory(up_client), clock=clock, rerank=False)
    try:
        clock.now += INTERVAL + 1
        round_ = holder._keep_warm.run_once()
        assert round_.embed is KeepWarmOutcome.WARMED
        assert round_.rerank is KeepWarmOutcome.ABSENT
    finally:
        holder.close()


def test_load_failed_reranker_skips_the_rerank(
    fake_lexical: Path,  # noqa: F811
    up_client: CountingClient,
) -> None:
    """R12: a reranker skipped at open (`load_failed`) is never re-warmed."""
    clock = Clock()
    holder = open_holder(
        SwitchFactory(up_client),
        clock=clock,
        reranker=ClosingReranker(fail_on_load=True),
        rerank=True,
    )
    try:
        assert holder._reranker is not None and holder._reranker.load_failed
        clock.now += INTERVAL + 1
        round_ = holder._keep_warm.run_once()
        assert round_.embed is KeepWarmOutcome.WARMED
        assert round_.rerank is KeepWarmOutcome.ABSENT
    finally:
        holder.close()


def test_a_keep_warm_failure_is_logged_by_class_and_readiness_is_unchanged(
    fake_lexical: Path,  # noqa: F811
    up_client: CountingClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """R12: a warm failure is a WARNING naming the error class only — never
    fatal, and readiness and the breaker are untouched."""
    secret = "user:pass@host"  # a plausible leak: it must never be logged

    class Fragile(CountingEmbedder):
        def __init__(self, size: int) -> None:
            super().__init__(size)
            self.fail = False

        def embed_query(self, text: str) -> list[float]:
            if self.fail:
                raise RuntimeError(f"broke at {secret}")
            return super().embed_query(text)

    clock = Clock()
    embedder = Fragile(64)
    holder = open_holder(
        SwitchFactory(up_client),
        clock=clock,
        embedder_factory=lambda _c, _p: embedder,
    )
    try:
        holder.readiness.set_ready()
        before = holder.readiness.snapshot().degraded_reasons
        embedder.fail = True
        clock.now += INTERVAL + 1
        logger_name = "way2australia_rag.serving.keepwarm"
        with caplog.at_level(logging.WARNING, logger=logger_name):
            round_ = holder._keep_warm.run_once()
        assert round_.embed is KeepWarmOutcome.FAILED
        messages = [record.getMessage() for record in caplog.records]
        assert any("RuntimeError" in message for message in messages)
        assert all(secret not in message for message in messages)
        assert all("broke" not in message for message in messages)
        assert holder.readiness.snapshot().degraded_reasons == before
        assert holder.breaker is not None
        assert holder.breaker.state is BreakerState.CLOSED
    finally:
        holder.close()


def test_stop_returns_within_its_bound_with_a_warm_call_in_progress() -> None:
    """R12: `stop` never waits past its bound on a warm call still running."""
    embedder = GatedEmbedder(64)
    embedder.release.clear()
    keep_warm = KeepWarm(
        0.05,  # a short interval so the loop reaches a round quickly
        lambda: LockedEmbedder(embedder),
        lambda: None,
        False,
        lambda: 0.0,  # the last request is long ago: every wake warms
    )
    keep_warm.start()
    try:
        assert embedder.inside.wait(5)  # the loop thread is inside the gated warm
        started = time.monotonic()
        keep_warm.stop(timeout_s=0.3)
        assert time.monotonic() - started <= 0.3 + 0.5
    finally:
        embedder.release.set()
        if keep_warm._thread is not None:
            keep_warm._thread.join(5)
            assert not keep_warm._thread.is_alive()


def test_close_stops_the_keep_warm_then_the_stack_then_the_models(
    fake_lexical: Path,  # noqa: F811
    up_client: CountingClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R12: shutdown order — keep-warm stop, current stack, retired stacks
    (none here), then embedder, reranker, generator."""
    events: list[str] = []
    original_close = LexicalIndex.close

    def lexical_close(self: LexicalIndex) -> None:
        events.append("stack")
        original_close(self)

    monkeypatch.setattr(LexicalIndex, "close", lexical_close)

    class RecordingEmbedder(CountingEmbedder):
        def close(self) -> None:
            events.append("embedder")
            super().close()

    class RecordingReranker(ClosingReranker):
        def close(self) -> None:
            events.append("reranker")
            super().close()

    class RecordingGenerator(FakeGenerator):
        def close(self) -> None:
            events.append("generator")
            super().close()

    embedder = RecordingEmbedder(64)
    reranker = RecordingReranker()
    generator = RecordingGenerator()
    holder = open_holder(
        SwitchFactory(up_client),
        embedder_factory=lambda _c, _p: embedder,
        reranker=reranker,
        generator=generator,
        rerank=True,
    )
    real_stop = holder._keep_warm.stop

    def stop_spy(timeout_s: float = 2.0) -> None:
        events.append("keep_warm")
        real_stop(timeout_s)

    monkeypatch.setattr(holder._keep_warm, "stop", stop_spy)
    holder.close()
    assert events == ["keep_warm", "stack", "embedder", "reranker", "generator"]
