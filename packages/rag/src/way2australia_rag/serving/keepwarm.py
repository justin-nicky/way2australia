"""Idle keep-warm for the serving stack (Spec 014 R12).

A daemon thread owned by `StackHolder` runs one round per
`warmup.idle_interval_s`, counted from the last answer request or the last
round, whichever is later. Each round is one tiny embedding and one tiny
scoring pass through `try_warm` — the non-blocking path on the same guards
the requests use, so a held lock or an abandoned call skips that model for
the round and is never waited for. `interval_s == 0` switches it off
(`start` creates no thread). A round's failure is logged at WARNING by
class only: never fatal, and readiness and the breaker are untouched.
"""

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from way2australia_rag.serving.guard import SKIPPED, TryResult
from way2australia_rag.serving.locks import LockedEmbedder, LockedReranker

_log = logging.getLogger(__name__)

_WARMUP_TEXT = "warm-up"


class KeepWarmOutcome(StrEnum):
    """What one model did in a round; also the DEBUG log labels."""

    WARMED = "warmed"
    SKIPPED = "skipped"  # busy: a lock held or an abandoned call running
    FAILED = "failed"
    ABSENT = "absent"  # nothing to warm (not built, off, or load_failed)


@dataclass(frozen=True)
class KeepWarmRound:
    """One `run_once` decision, reported for tests and the DEBUG line.

    `ran` is False when the round was skipped because a request started
    within the interval; `embed` and `rerank` are then None.
    """

    ran: bool
    embed: KeepWarmOutcome | None = None
    rerank: KeepWarmOutcome | None = None


class KeepWarm:
    """Warms the shared models while no answer request is in flight.

    `embedder` and `reranker` are read through callables so the current
    shared models are used (the embedder can appear on a probe re-open and
    is absent after a BM25-only start). `last_request` returns the time the
    holder last recorded in `acquire`. Keep-warm rounds never call
    `acquire`, so they do not count as requests.
    """

    def __init__(
        self,
        interval_s: float,
        embedder: Callable[[], LockedEmbedder | None],
        reranker: Callable[[], LockedReranker | None],
        rerank_on: bool,
        last_request: Callable[[], float],
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._interval_s = interval_s
        self._embedder = embedder
        self._reranker = reranker
        self._rerank_on = rerank_on
        self._last_request = last_request
        self._clock = clock
        self._stop = threading.Event()
        self._last_warm = self._clock()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Spawn the daemon thread — no-op when the interval is 0 (R12, R13)."""
        if self._interval_s == 0 or self._thread is not None:
            return
        self._last_warm = self._clock()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def run_once(self) -> KeepWarmRound:
        """One keep-warm decision; also the unit the loop calls and tests drive.

        The whole round is skipped when a request started within the
        interval. Otherwise the embedder is warmed when one is built (none
        after a BM25-only start) and the reranker when reranking is on and
        not `load_failed`, each through `try_warm`: a busy model is skipped
        and never waited for. Readiness and the breaker are untouched.
        """
        if self._clock() - self._last_request() < self._interval_s:
            return KeepWarmRound(ran=False)
        embedder = self._embedder()
        reranker = self._reranker()
        embed = (
            self._warm("embed", lambda: embedder.try_warm(_WARMUP_TEXT))
            if embedder is not None
            else KeepWarmOutcome.ABSENT
        )
        rerank = (
            self._warm(
                "rerank", lambda: reranker.try_warm(_WARMUP_TEXT, [_WARMUP_TEXT])
            )
            if self._rerank_on and reranker is not None and not reranker.load_failed
            else KeepWarmOutcome.ABSENT
        )
        self._last_warm = self._clock()
        _log.debug("keep-warm round: embed %s, rerank %s", embed.value, rerank.value)
        return KeepWarmRound(ran=True, embed=embed, rerank=rerank)

    def stop(self, timeout_s: float = 2.0) -> None:
        """Wake the thread and join it for at most `timeout_s`.

        A warm call still running keeps its daemon thread; process exit ends
        it, the same rule as an abandoned stage call.
        """
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout_s)

    def _loop(self) -> None:
        while not self._stop.is_set():
            wait = self._interval_s - (
                self._clock() - max(self._last_request(), self._last_warm)
            )
            if wait > 0 and self._stop.wait(wait):
                return
            try:
                self.run_once()
            except Exception as error:  # noqa: BLE001 - the loop must not die
                _log.warning("keep-warm round failed: %s", type(error).__name__)

    @staticmethod
    def _warm(name: str, warm: Callable[[], TryResult[Any]]) -> KeepWarmOutcome:
        try:
            result = warm()
        except Exception as error:  # noqa: BLE001 - class only: messages can leak
            _log.warning("keep-warm %s failed: %s", name, type(error).__name__)
            return KeepWarmOutcome.FAILED
        return KeepWarmOutcome.SKIPPED if result is SKIPPED else KeepWarmOutcome.WARMED
