"""Per-model call guard: a wall-clock cap and no queueing (Spec 014 R3-R5).

A `ModelGuard` owns the lock that serializes one model's calls. A capped
`call` does four things:

1. fail at once with `StageBusy` while an abandoned call still runs;
2. wait for the lock for at most the cap, then fail with `StageBusy`;
3. run the call on a short-lived daemon thread and wait for the rest of the
   cap;
4. past the cap, mark the call abandoned and fail with `StageTimeout`.

An abandoned call's worker keeps the lock until the model returns; the
result is discarded and a late exception is logged by class only. Because
the lock is held for the whole life of a call, at most one abandoned call
per model exists. `try_call` is the non-blocking variant for keep-warm, and
`call_uncapped` is the Spec 013 blocking lock for startup warm-up. A guard
built with `cap_s=None` behaves exactly as the Spec 013 lock.
"""

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Generic, TypeVar

T = TypeVar("T")

_log = logging.getLogger(__name__)


class GuardOutcome(StrEnum):
    """How one guarded call ended; the values are the log labels (R14)."""

    OK = "ok"
    TIMEOUT = "inference_timeout"
    BUSY = "inference_busy"


class StageTimeout(Exception):
    """The call ran past its cap; it was abandoned and keeps the model lock."""


class StageBusy(Exception):
    """An abandoned call still runs, or the lock was not free within the cap."""


@dataclass(frozen=True)
class TryResult(Generic[T]):
    """Outcome of `ModelGuard.try_call`: `SKIPPED`, or the call's value."""

    outcome: GuardOutcome
    value: T | None = None


# try_call did not run the call: an abandoned call is running or the lock is
# held (a busy model, never waited for).
SKIPPED: TryResult[Any] = TryResult(GuardOutcome.BUSY)


class ModelGuard:
    """Caps the calls of one model; abandoned calls keep the lock (R3, R4, R5).

    `name` is the stage name used in log lines. `cap_s=None` is the Spec 013
    behaviour: every call is a plain blocking lock on the calling thread.
    `clock` and `thread_factory` are test seams.
    """

    def __init__(
        self,
        name: str,
        cap_s: float | None,
        *,
        clock: Callable[[], float] = time.monotonic,
        thread_factory: Callable[..., threading.Thread] = threading.Thread,
    ) -> None:
        self._name = name
        self._cap_s = cap_s
        self._clock = clock
        self._thread_factory = thread_factory
        self._lock = threading.Lock()
        self._state = threading.Lock()
        self._abandoned = False

    @property
    def abandoned(self) -> bool:
        """An abandoned call is still running (it holds the model lock)."""
        with self._state:
            return self._abandoned

    def call(self, fn: Callable[[], T]) -> T:
        """Run `fn` under the lock, waiting at most the cap (lock wait + call).

        Raises `StageBusy` when an abandoned call still runs or the lock is
        not free in time, `StageTimeout` when the call itself outlives the
        cap. A model error inside the cap propagates unchanged.
        """
        cap = self._cap_s
        if cap is None:
            return self.call_uncapped(fn)
        started = self._clock()
        if self.abandoned:
            raise StageBusy(f"{self._name}: an abandoned call is still running")
        if not self._lock.acquire(timeout=cap):
            raise StageBusy(f"{self._name}: the model lock was not free in time")
        remaining = cap - (self._clock() - started)
        if remaining <= 0:
            self._lock.release()
            raise StageBusy(f"{self._name}: the model lock was not free in time")

        done = threading.Event()
        finished = False  # guarded by self._state
        outcome: list[T] = []
        error: list[BaseException] = []

        def worker() -> None:
            nonlocal finished
            try:
                outcome.append(fn())
            except BaseException as exc:  # re-raised on the calling thread
                error.append(exc)
            finally:
                with self._state:
                    finished = True
                    was_abandoned = self._abandoned
                    self._abandoned = False
                if was_abandoned and error:
                    # Class only: messages can carry URLs or credentials.
                    _log.warning(
                        "%s: abandoned call raised %s",
                        self._name,
                        type(error[0]).__name__,
                    )
                try:
                    # threading.Lock may be released by a thread other than the
                    # one that acquired it: this hand-off is what the guard
                    # relies on.
                    self._lock.release()
                finally:
                    done.set()

        self._thread_factory(target=worker, daemon=True).start()
        finished_in_time = done.wait(remaining)
        if not finished_in_time:
            with self._state:
                if finished:
                    # The worker ended between the wait timing out and the
                    # check: the same race guard as run_with_cap (D095).
                    finished_in_time = True
                else:
                    self._abandoned = True
            if not finished_in_time:
                _log.warning("%s: call abandoned past its cap", self._name)
                raise StageTimeout(f"{self._name}: the call ran past its cap")
        if error:
            raise error[0]
        return outcome[0]

    def try_call(self, fn: Callable[[], T]) -> TryResult[T]:
        """Non-blocking variant for keep-warm: never waits, never abandons."""
        if self.abandoned:
            return SKIPPED
        if not self._lock.acquire(blocking=False):
            return SKIPPED
        try:
            return TryResult(GuardOutcome.OK, fn())
        finally:
            self._lock.release()

    def call_uncapped(self, fn: Callable[[], T]) -> T:
        """Spec 013 behaviour: a plain blocking lock (startup warm-up)."""
        with self._lock:
            return fn()
