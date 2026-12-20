"""Wall-clock cap for one generation call (Spec 013 R6).

The worker is a daemon thread. A pool worker is joined at interpreter exit and
would make a CLI hang after the cap. Abandoned work keeps running; its result
is discarded and a late exception is logged by class name only.

Spec 017 R2: `AttemptCounters` counts attempts started and abandoned inside the
capped call. `run_with_cap` runs the worker inside a copied context, so nested
`run_with_cap` calls (per-attempt caps) record into the same counters; even if
an outer cap wins a scheduling race, the exact counts stay readable.
"""

import contextlib
import contextvars
import logging
import threading
import time
from collections.abc import Callable, Iterator
from typing import TypeVar

from way2australia_rag.generation.errors import (
    GeneratorUnavailableError,
    UnavailableReason,
)

T = TypeVar("T")

_log = logging.getLogger(__name__)


class AttemptCounters:
    """Attempts started and abandoned in the active generation call (Spec 017)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._attempts = 0
        self._abandoned = 0

    def record_attempt(self) -> None:
        with self._lock:
            self._attempts += 1

    def record_abandoned(self) -> None:
        with self._lock:
            self._abandoned += 1

    def snapshot(self) -> tuple[int, int]:
        """`(attempts, abandoned_attempts)` recorded so far, exact at any race."""
        with self._lock:
            return self._attempts, self._abandoned


_COUNTERS: contextvars.ContextVar[AttemptCounters | None] = contextvars.ContextVar(
    "w2a_generation_attempt_counters", default=None
)


def active_attempt_counters() -> AttemptCounters | None:
    """The counters of the enclosing `attempt_counters()` scope, if any."""
    return _COUNTERS.get()


@contextlib.contextmanager
def attempt_counters() -> Iterator[AttemptCounters]:
    """Open a fresh `AttemptCounters` for the enclosed generation call."""
    counters = AttemptCounters()
    token = _COUNTERS.set(counters)
    try:
        yield counters
    finally:
        _COUNTERS.reset(token)


class AbandonedWork:
    """A generation call that outlived its cap. Callbacks run once, at the end."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._callbacks: list[Callable[[], None]] = []
        self._done = False

    def add_done_callback(self, fn: Callable[[], None]) -> None:
        with self._lock:
            if self._done:
                run_now = True
            else:
                self._callbacks.append(fn)
                run_now = False
        if run_now:
            fn()

    def _finish(self) -> None:
        with self._lock:
            self._done = True
            callbacks = self._callbacks
            self._callbacks = []
        for fn in callbacks:
            fn()


class _Run:
    def __init__(self) -> None:
        self.abandoned = False
        self.finished = False


def _log_abandoned(error: Exception) -> None:
    # Class only: client messages can carry URLs or credentials.
    _log.warning("abandoned generation work raised %s", type(error).__name__)


def run_with_cap(
    fn: Callable[[], T],
    cap_s: float,
    *,
    on_abandoned: Callable[[AbandonedWork], None] | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> T:
    """Run `fn` on a daemon thread and wait at most `cap_s` seconds.

    On time, return the result or re-raise the exception. Past the cap, call
    `on_abandoned` and raise `GeneratorUnavailableError(DEADLINE)`.
    """
    done = threading.Event()
    lock = threading.Lock()
    state = _Run()
    work = AbandonedWork()
    outcome: list[T] = []
    error: list[Exception] = []

    def worker() -> None:
        try:
            outcome.append(fn())
        except Exception as exc:
            error.append(exc)
        finally:
            with lock:
                state.finished = True
                abandoned = state.abandoned
            if abandoned and error:
                _log_abandoned(error[0])
            try:
                work._finish()
            finally:
                done.set()

    # The worker inherits the caller's context so nested attempts record into
    # the active `AttemptCounters` (Spec 017 R2).
    context = contextvars.copy_context()
    threading.Thread(target=context.run, args=(worker,), daemon=True).start()
    started = clock()
    remaining = cap_s - (clock() - started)
    if remaining < 0:
        remaining = 0.0
    finished_in_time = done.wait(remaining)
    if not finished_in_time:
        with lock:
            if state.finished:
                finished_in_time = True
            else:
                state.abandoned = True
    if finished_in_time:
        if error:
            raise error[0]
        if not outcome:
            raise GeneratorUnavailableError(UnavailableReason.DEADLINE)
        return outcome[0]
    if on_abandoned is not None:
        on_abandoned(work)
    raise GeneratorUnavailableError(UnavailableReason.DEADLINE)
