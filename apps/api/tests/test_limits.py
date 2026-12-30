"""Limits overrides, visitor identification and `RateLimiter` (Spec 018 R8)."""

import sqlite3
import threading
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
import yaml
from starlette.requests import Request
from way2australia_api.config import Settings
from way2australia_api.limits import (
    PRODUCTION_STORE_PATH,
    PROXY_ADDRESS,
    PURGE_INTERVAL_S,
    RateLimiter,
    Refusal,
    open_store,
    resolve_limits,
    visitor_address,
)
from way2australia_rag.serving.config import (
    LimitsConfig,
    ServingConfig,
    ServingConfigurationError,
)

from .support import REPO_ROOT

KOLKATA = ZoneInfo("Asia/Kolkata")
NOON = datetime(2027, 1, 5, 12, 0, tzinfo=KOLKATA).timestamp()
MIDNIGHT = datetime(2027, 1, 6, 0, 0, tzinfo=KOLKATA).timestamp()
VISITOR = "203.0.113.7"
OTHER = "198.51.100.9"


class FakeClock:
    def __init__(self, now: float = NOON) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def serving(**limits: Any) -> ServingConfig:
    data = yaml.safe_load((REPO_ROOT / "config/serving.yaml").read_text("utf-8"))
    data["limits"].update(limits)
    return ServingConfig.model_validate(data)


def settings(**values: Any) -> Settings:
    values.setdefault("app_env", "development")
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def store(tmp_path: Path) -> Path:
    return tmp_path / "limits.sqlite"


@pytest.fixture
def make(store: Path, clock: FakeClock) -> Iterator[Callable[..., RateLimiter]]:
    built: list[RateLimiter] = []

    def build(**limits: Any) -> RateLimiter:
        interval = limits.pop("purge_interval_s", PURGE_INTERVAL_S)
        config: LimitsConfig = serving(
            enabled=True, store_path=str(store), **limits
        ).limits
        limiter = RateLimiter(
            config, open_store(store), clock=clock, purge_interval_s=interval
        )
        built.append(limiter)
        return limiter

    yield build
    for limiter in built:
        limiter.close()


def rows(store: Path) -> list[tuple[str, int]]:
    connection = sqlite3.connect(store)
    try:
        return connection.execute("SELECT day, count FROM daily").fetchall()
    finally:
        connection.close()


# --- overrides ----------------------------------------------------------------------


def test_overrides_default_to_unset_and_keep_the_config() -> None:
    config = serving()
    assert resolve_limits(config, settings()) == config.limits


def test_overrides_come_from_the_two_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("W2A_LIMITS_ENABLED", "true")
    monkeypatch.setenv("W2A_LIMITS_STORE_PATH", PRODUCTION_STORE_PATH)
    limits = resolve_limits(serving(), settings(app_env="production"))
    assert limits.enabled is True
    assert limits.store_path == PRODUCTION_STORE_PATH


def test_no_other_variable_overrides_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIMITS_ENABLED", "true")
    monkeypatch.setenv("LIMITS_STORE_PATH", "/elsewhere.sqlite")
    monkeypatch.setenv("W2A_LIMITS_DAILY_CAP", "9999")
    monkeypatch.setenv("W2A_LIMITS_PER_VISITOR_PER_MINUTE", "60")
    config = serving()
    assert resolve_limits(config, settings()) == config.limits


def test_an_override_can_turn_limits_off_outside_production() -> None:
    limits = resolve_limits(serving(enabled=True), settings(limits_enabled=False))
    assert limits.enabled is False


def test_an_invalid_path_override_is_refused() -> None:
    with pytest.raises(ServingConfigurationError, match="W2A_LIMITS_STORE_PATH"):
        resolve_limits(serving(), settings(limits_store_path=""))


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({}, "limits.enabled"),
        (
            {"limits_enabled": False, "limits_store_path": PRODUCTION_STORE_PATH},
            "limits.enabled",
        ),
        ({"limits_enabled": True}, "limits.store_path"),
        (
            {"limits_enabled": True, "limits_store_path": "/tmp/other.sqlite"},
            "limits.store_path",
        ),
    ],
)
def test_production_refuses_other_limits(overrides: dict[str, Any], field: str) -> None:
    with pytest.raises(ServingConfigurationError, match=field) as caught:
        resolve_limits(serving(), settings(app_env="production", **overrides))
    assert "/" not in str(caught.value)


# --- visitor address ----------------------------------------------------------------


def request(peer: str | None, *headers: tuple[str, str]) -> Request:
    return Request(
        {
            "type": "http",
            "client": None if peer is None else (peer, 1234),
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers],
        }
    )


HEADER = "X-W2A-Client-IP"


@pytest.mark.parametrize(
    ("value", "expected"),
    [(VISITOR, VISITOR), ("2001:0DB8:0:0::1", "2001:db8::1")],
)
def test_production_trusts_the_proxy_header(value: str, expected: str) -> None:
    forwarded = request(PROXY_ADDRESS, (HEADER, value))
    assert visitor_address(forwarded, production=True) == expected


@pytest.mark.parametrize(
    "headers",
    [
        [],
        [(HEADER, "not-an-ip")],
        [(HEADER, "")],
        [(HEADER, f"{VISITOR}, {OTHER}")],
        [(HEADER, "fe80::1%eth0")],
        [(HEADER, VISITOR), (HEADER, OTHER)],
        [("X-Forwarded-For", VISITOR)],
        [("Forwarded", f"for={VISITOR}")],
        [("X-Real-IP", VISITOR)],
    ],
)
def test_production_falls_back_to_the_peer(headers: list[tuple[str, str]]) -> None:
    forwarded = request(PROXY_ADDRESS, *headers)
    assert visitor_address(forwarded, production=True) == PROXY_ADDRESS


def test_header_is_ignored_from_other_peers_and_outside_production() -> None:
    spoofed = request(OTHER, (HEADER, VISITOR), ("X-Forwarded-For", VISITOR))
    assert visitor_address(spoofed, production=True) == OTHER
    local = request(PROXY_ADDRESS, (HEADER, VISITOR))
    assert visitor_address(local, production=False) == PROXY_ADDRESS
    assert visitor_address(request(None, (HEADER, VISITOR)), production=True) == (
        "unknown"
    )


# --- limiter ------------------------------------------------------------------------


def test_per_visitor_window_boundaries(
    make: Callable[..., RateLimiter], clock: FakeClock
) -> None:
    limiter = make(per_visitor_per_minute=2)
    assert limiter.admit(VISITOR) is None
    clock.now += 10.5
    assert limiter.admit(VISITOR) is None
    assert limiter.admit(VISITOR) == Refusal("rate_limited", 50)  # 49.5 rounded up
    assert limiter.admit(OTHER) is None  # visitors are independent
    clock.now = NOON + 59.9
    assert limiter.admit(VISITOR) == Refusal("rate_limited", 1)
    assert limiter.today() == ("2027-01-05", 3)  # refusals are not counted
    clock.now = NOON + 60
    assert limiter.admit(VISITOR) is None
    assert limiter.admit(VISITOR) == Refusal("rate_limited", 11)


def test_daily_cap_is_shared_and_wins_over_the_visitor_limit(
    make: Callable[..., RateLimiter],
) -> None:
    limiter = make(per_visitor_per_minute=1, daily_cap=2)
    assert limiter.admit(VISITOR) is None
    assert limiter.admit(OTHER) is None
    expected = Refusal("daily_cap_reached", 12 * 3600)
    assert limiter.admit(VISITOR) == expected
    assert limiter.admit("192.0.2.1") == expected
    assert len(limiter._windows) == 2
    assert limiter.today() == ("2027-01-05", 2)


def test_daily_count_resets_at_kolkata_midnight(
    make: Callable[..., RateLimiter], clock: FakeClock, store: Path
) -> None:
    limiter = make(daily_cap=1)
    clock.now = MIDNIGHT - 0.25
    assert limiter.admit(VISITOR) is None
    assert limiter.admit(OTHER) == Refusal("daily_cap_reached", 1)
    clock.now = MIDNIGHT
    assert limiter.today() == ("2027-01-06", 0)
    assert limiter.admit(OTHER) is None
    assert rows(store) == [("2027-01-06", 1)]  # earlier days are deleted


def test_retry_after_follows_a_daylight_saving_day(
    make: Callable[..., RateLimiter], clock: FakeClock
) -> None:
    # Sydney's 2027-04-04 has 25 hours.
    clock.now = datetime(2027, 4, 4, tzinfo=ZoneInfo("Australia/Sydney")).timestamp()
    limiter = make(daily_cap=1, daily_reset_timezone="Australia/Sydney")
    assert limiter.admit(VISITOR) is None
    assert limiter.admit(OTHER) == Refusal("daily_cap_reached", 25 * 3600)


def test_daily_count_survives_a_restart_and_windows_do_not(
    make: Callable[..., RateLimiter], store: Path
) -> None:
    first = make(per_visitor_per_minute=1, daily_cap=2)
    assert first.admit(VISITOR) is None
    assert first.admit(VISITOR) is not None
    first.close()
    second = make(per_visitor_per_minute=1, daily_cap=2)
    assert second.today() == ("2027-01-05", 1)
    assert second.admit(VISITOR) is None
    second.close()
    third = make(per_visitor_per_minute=1, daily_cap=2)
    refusal = third.admit(OTHER)
    assert refusal is not None and refusal.error == "daily_cap_reached"
    assert VISITOR.encode() not in store.read_bytes()


def burst(limiters: list[RateLimiter], visitors: list[str]) -> int:
    barrier = threading.Barrier(len(visitors))

    def one(index: int) -> Refusal | None:
        barrier.wait(10)
        return limiters[index % len(limiters)].admit(visitors[index])

    with ThreadPoolExecutor(len(visitors)) as pool:
        return sum(r is None for r in pool.map(one, range(len(visitors))))


def test_concurrent_requests_cannot_exceed_the_visitor_limit(
    make: Callable[..., RateLimiter],
) -> None:
    limiter = make(per_visitor_per_minute=5)
    assert burst([limiter], [VISITOR] * 24) == 5
    assert limiter.today()[1] == 5


def test_concurrent_requests_cannot_exceed_the_daily_cap(
    make: Callable[..., RateLimiter],
) -> None:
    limiter = make(daily_cap=7)
    assert burst([limiter], [f"192.0.2.{i}" for i in range(24)]) == 7
    assert limiter.today()[1] == 7


def test_two_connections_cannot_exceed_the_daily_cap(
    make: Callable[..., RateLimiter], store: Path
) -> None:
    limiters = [make(daily_cap=7), make(daily_cap=7)]
    assert burst(limiters, [f"192.0.2.{i}" for i in range(24)]) == 7
    assert rows(store) == [("2027-01-05", 7)]


def test_purge_drops_expired_identifiers(
    make: Callable[..., RateLimiter], clock: FakeClock
) -> None:
    limiter = make()
    limiter.admit(VISITOR)
    clock.now += 30
    limiter.admit(OTHER)
    keys = list(limiter._windows)
    assert len(keys) == 2
    assert all(len(k) == 32 and VISITOR.encode() not in k for k in keys)
    clock.now = NOON + 59
    limiter.purge()
    assert len(limiter._windows) == 2
    clock.now = NOON + 60
    limiter.purge()
    assert list(limiter._windows) == [keys[1]]
    clock.now = NOON + 90
    limiter.purge()
    assert limiter._windows == {}


def test_the_daemon_thread_purges_without_requests(
    make: Callable[..., RateLimiter], clock: FakeClock
) -> None:
    assert PURGE_INTERVAL_S == 10
    limiter = make(purge_interval_s=0.01)
    limiter.admit(VISITOR)
    limiter.start()
    assert limiter._purger is not None and limiter._purger.daemon
    clock.now += 60
    deadline = time.monotonic() + 5
    while limiter._windows:
        assert time.monotonic() < deadline, "purge thread did not run"
        time.sleep(0.01)
    limiter.close()
    assert not limiter._purger.is_alive()


def test_a_store_failure_raises_and_records_nothing(
    make: Callable[..., RateLimiter], store: Path
) -> None:
    limiter = make()
    limiter._store.execute(
        "CREATE TRIGGER fail BEFORE INSERT ON daily"
        " BEGIN SELECT RAISE(ABORT, 'full'); END"
    )
    with pytest.raises(sqlite3.Error):
        limiter.admit(VISITOR)
    assert limiter._windows == {}
    assert rows(store) == []
    limiter._store.execute("DROP TRIGGER fail")
    assert limiter.admit(VISITOR) is None  # the transaction was rolled back
    limiter._store.execute("UPDATE daily SET count = 'corrupt'")
    with pytest.raises(sqlite3.Error):
        limiter.admit(VISITOR)


def test_an_unusable_store_fails_at_open(store: Path, clock: FakeClock) -> None:
    config = serving(enabled=True).limits
    with pytest.raises(sqlite3.Error):
        open_store(store.parent / "missing" / "limits.sqlite")
    store.write_bytes(b"this is not a database" * 100)
    with pytest.raises(sqlite3.Error):
        RateLimiter(config, open_store(store), clock=clock)
    store.unlink()
    RateLimiter(config, open_store(store), clock=clock).close()
    read_only = sqlite3.connect(
        f"{store.as_uri()}?mode=ro",
        uri=True,
        check_same_thread=False,
        isolation_level=None,
    )
    with pytest.raises(sqlite3.Error):
        RateLimiter(config, read_only, clock=clock)
