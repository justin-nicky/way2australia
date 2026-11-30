"""`ModelGuard` cap, busy and abandonment semantics (Spec 014 R3, R4, R5).

Slow calls are gated on a `threading.Event` the test controls, the worker
threads are captured through `thread_factory` so every test joins them, and
each test releases its events before it ends. Waits are bounded caps
(0.2–0.3 s), never sleeps.
"""

import logging
import threading
from collections.abc import Callable
from typing import Any

import pytest
from way2australia_rag.serving.guard import (
    SKIPPED,
    GuardOutcome,
    ModelGuard,
    StageBusy,
    StageTimeout,
    TryResult,
)


def capture_threads() -> tuple[list[threading.Thread], Callable[..., threading.Thread]]:
    """A `thread_factory` that remembers every worker it creates."""
    threads: list[threading.Thread] = []

    def factory(**kwargs: Any) -> threading.Thread:
        thread = threading.Thread(**kwargs)
        threads.append(thread)
        return thread

    return threads, factory


class ReleasingLock:
    """A model lock whose `release` blocks on a test event.

    Installed as `guard._lock` (the same private-lock substitution as
    `test_lexical_runtime`) it keeps a finished worker between "finished" and
    "`done` set", which is the only deterministic handle on the deadline race.
    """

    def __init__(self) -> None:
        self._inner = threading.Lock()
        self.allow_release = threading.Event()

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        if blocking:
            return self._inner.acquire(timeout=timeout)
        return self._inner.acquire(blocking=False)

    def release(self) -> None:
        assert self.allow_release.wait(5)
        self._inner.release()

    def locked(self) -> bool:
        return self._inner.locked()


def gated() -> tuple[threading.Event, threading.Event]:
    """`inside` fires when the call starts; `release` lets it end."""
    return threading.Event(), threading.Event()


def test_a_call_within_the_cap_returns_and_releases_the_lock() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 5.0, thread_factory=factory)
    assert guard.call(lambda: 42) == 42
    assert len(threads) == 1
    threads[0].join(5)
    assert not guard.abandoned
    # The lock is free again.
    result = guard.try_call(lambda: "again")
    assert result.outcome is GuardOutcome.OK and result.value == "again"


def test_cap_reached_abandons_and_the_lock_is_held_until_the_call_ends() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 0.2, thread_factory=factory)
    inside, release = gated()

    def slow() -> str:
        inside.set()
        assert release.wait(5)
        return "late"

    with pytest.raises(StageTimeout):
        guard.call(slow)
    assert inside.is_set()
    assert guard.abandoned
    # The abandoned call still holds the model lock.
    assert guard.try_call(lambda: "x") is SKIPPED
    release.set()
    threads[0].join(5)
    assert not threads[0].is_alive()
    assert not guard.abandoned
    # The flag cleared and the lock is free: the next call runs normally.
    assert guard.call(lambda: "next") == "next"


def test_a_call_while_abandoned_is_busy_at_once() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 0.2, thread_factory=factory)
    _inside, release = gated()

    def slow() -> None:
        assert release.wait(5)

    with pytest.raises(StageTimeout):
        guard.call(slow)
    assert guard.abandoned

    raised: list[BaseException] = []

    def second() -> None:
        try:
            guard.call(lambda: "x")
        except BaseException as error:
            raised.append(error)

    caller = threading.Thread(target=second)
    caller.start()
    caller.join(1)  # bound: StageBusy is immediate, never the cap wait
    try:
        assert not caller.is_alive()
        assert len(raised) == 1 and isinstance(raised[0], StageBusy)
    finally:
        release.set()
        threads[0].join(5)


def test_a_lock_held_by_an_ordinary_call_past_the_cap_is_busy() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 0.2, thread_factory=factory)
    inside, release = gated()

    def holder() -> str:
        inside.set()
        assert release.wait(5)
        return "held"

    blocking = threading.Thread(target=lambda: guard.call_uncapped(holder))
    blocking.start()
    try:
        assert inside.wait(5)
        with pytest.raises(StageBusy):
            guard.call(lambda: "x")  # waits the cap, then fails with busy
        assert len(threads) == 0  # the refused call never started a worker
    finally:
        release.set()
        blocking.join(5)
        assert not blocking.is_alive()


def test_at_most_one_abandoned_call_per_guard() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 0.2, thread_factory=factory)
    _inside, release = gated()

    def slow() -> None:
        assert release.wait(5)

    with pytest.raises(StageTimeout):
        guard.call(slow)
    try:
        for _ in range(3):
            with pytest.raises(StageBusy):
                guard.call(slow)
        assert len(threads) == 1  # no second worker ever ran
    finally:
        release.set()
        threads[0].join(5)
    assert guard.call(lambda: "ok") == "ok"


def test_a_late_exception_is_logged_by_class_with_no_message(
    caplog: pytest.LogCaptureFixture,
) -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 0.2, thread_factory=factory)
    _inside, release = gated()
    sentinel = "xyzzy secret text"

    def failing() -> None:
        assert release.wait(5)
        raise RuntimeError(sentinel)

    with caplog.at_level(logging.WARNING, logger="way2australia_rag.serving.guard"):
        with pytest.raises(StageTimeout):
            guard.call(failing)
        release.set()
        threads[0].join(5)
    assert not threads[0].is_alive()
    messages = [
        record.getMessage()
        for record in caplog.records
        if record.name == "way2australia_rag.serving.guard"
    ]
    assert any("RuntimeError" in message for message in messages)
    assert all(sentinel not in message for message in messages)


def test_a_call_finished_at_the_deadline_returns_its_result() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 0.2, thread_factory=factory)
    gate = ReleasingLock()
    guard._lock = gate  # type: ignore[assignment]
    # The worker finishes, then blocks in `release` before `done` is set; the
    # request thread's wait expires and the race check must see "finished".
    assert guard.call(lambda: "result") == "result"
    assert threads[0].is_alive()  # still parked inside release()
    gate.allow_release.set()
    threads[0].join(5)
    assert not threads[0].is_alive()
    assert not guard.abandoned
    assert guard.call(lambda: "next") == "next"


def test_try_call_skips_a_held_lock_without_blocking() -> None:
    guard = ModelGuard("embed", 0.2)
    inside, release = gated()

    def holder() -> None:
        inside.set()
        assert release.wait(5)

    blocking = threading.Thread(target=lambda: guard.call_uncapped(holder))
    blocking.start()
    try:
        assert inside.wait(5)
        results: list[TryResult[object]] = []
        waiter = threading.Thread(
            target=lambda: results.append(guard.try_call(lambda: "x"))
        )
        waiter.start()
        waiter.join(1)  # bound: SKIPPED is immediate, never a lock wait
        assert not waiter.is_alive()
        assert results == [SKIPPED]
    finally:
        release.set()
        blocking.join(5)
        assert not blocking.is_alive()
    result = guard.try_call(lambda: "x")
    assert result.outcome is GuardOutcome.OK and result.value == "x"


def test_try_call_skips_an_abandoned_call_without_blocking() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 0.2, thread_factory=factory)
    _inside, release = gated()

    def slow() -> None:
        assert release.wait(5)

    with pytest.raises(StageTimeout):
        guard.call(slow)
    try:
        results: list[TryResult[object]] = []
        waiter = threading.Thread(
            target=lambda: results.append(guard.try_call(lambda: "x"))
        )
        waiter.start()
        waiter.join(1)
        assert not waiter.is_alive()
        assert results == [SKIPPED]
    finally:
        release.set()
        threads[0].join(5)


def test_a_model_error_inside_the_cap_propagates_unchanged() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", 5.0, thread_factory=factory)
    error = ValueError("model broke")

    def broken() -> None:
        raise error

    with pytest.raises(ValueError) as raised:
        guard.call(broken)
    assert raised.value is error
    threads[0].join(5)
    assert not guard.abandoned


def test_an_uncapped_guard_is_the_spec_013_blocking_lock() -> None:
    threads, factory = capture_threads()
    guard = ModelGuard("embed", None, thread_factory=factory)
    inside, release = gated()

    def holder() -> str:
        inside.set()
        assert release.wait(5)
        return "held"

    first = threading.Thread(target=lambda: guard.call(holder))
    first.start()
    second_result: list[str] = []

    def second() -> None:
        second_result.append(guard.call(lambda: "next"))

    waiter = threading.Thread(target=second)
    waiter_started = False
    try:
        assert inside.wait(5)  # the first call holds the lock here
        waiter.start()
        waiter_started = True
        waiter.join(0.2)
        assert waiter.is_alive()  # queued behind the held lock, as before
    finally:
        release.set()
        first.join(5)
        if waiter_started:
            waiter.join(5)
    assert second_result == ["next"]
    # No worker thread was ever created: the calls ran on the callers' threads.
    assert len(threads) == 0
    assert not guard.abandoned
