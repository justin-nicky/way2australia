"""Per-visitor rate limit and shared daily cap (Spec 018 R8, design §7).

The daily count lives in SQLite and holds no visitor identifier. Visitor
timestamps stay in memory, keyed by an HMAC of the address with a random
per-process key, and a daemon thread purges expired ones. One process only.
"""

import hashlib
import hmac
import ipaddress
import logging
import math
import secrets
import sqlite3
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from datetime import time as day_time
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import ValidationError
from starlette.requests import Request
from way2australia_rag.serving.config import (
    LimitsConfig,
    ServingConfig,
    ServingConfigurationError,
)

from way2australia_api.config import Settings

logger = logging.getLogger(__name__)

PRODUCTION_STORE_PATH = "/var/lib/way2australia/rate-limit.sqlite"
PROXY_ADDRESS = "172.30.0.2"  # Caddy on the private bridge
CLIENT_IP_HEADER = "X-W2A-Client-IP"
WINDOW_S = 60.0
PURGE_INTERVAL_S = 10.0
_UNKNOWN_PEER = "unknown"

# One key per process, so identifiers cannot be matched across restarts.
_PROCESS_KEY = secrets.token_bytes(32)

Clock = Callable[[], float]  # seconds since the epoch
StoreOpener = Callable[[Path], sqlite3.Connection]


def resolve_limits(config: ServingConfig, settings: Settings) -> LimitsConfig:
    """Apply the two overrides; production needs limits on at the fixed path."""
    values = config.limits.model_dump()
    if settings.limits_enabled is not None:
        values["enabled"] = settings.limits_enabled
    if settings.limits_store_path is not None:
        values["store_path"] = settings.limits_store_path
    try:
        limits = LimitsConfig.model_validate(values)
    except ValidationError:
        raise ServingConfigurationError(
            "serving limits: check W2A_LIMITS_STORE_PATH"
        ) from None
    if settings.app_env == "production":
        if not limits.enabled:
            raise ServingConfigurationError(
                "serving limits: production requires limits.enabled"
            )
        if limits.store_path != PRODUCTION_STORE_PATH:
            raise ServingConfigurationError(
                "serving limits: production requires the fixed limits.store_path"
            )
    return limits


def peer_address(request: Request) -> str:
    return request.client.host if request.client is not None else _UNKNOWN_PEER


def visitor_address(request: Request, *, production: bool) -> str:
    """The forwarded address only in production, from the proxy, and valid."""
    peer = peer_address(request)
    if not production or peer != PROXY_ADDRESS:
        return peer
    values = request.headers.getlist(CLIENT_IP_HEADER)
    if len(values) != 1 or "%" in values[0]:
        return peer
    try:
        return str(ipaddress.ip_address(values[0]))
    except ValueError:
        return peer


def open_store(path: Path) -> sqlite3.Connection:
    """Autocommit connection; the limiter drives transactions under its lock."""
    return sqlite3.connect(path, check_same_thread=False, isolation_level=None)


@dataclass(frozen=True)
class Refusal:
    error: Literal["rate_limited", "daily_cap_reached"]
    retry_after_s: int


def _retry_after(seconds: float) -> int:
    return max(1, math.ceil(seconds))


class RateLimiter:
    def __init__(
        self,
        config: LimitsConfig,
        store: sqlite3.Connection,
        *,
        clock: Clock = time.time,
        purge_interval_s: float = PURGE_INTERVAL_S,
    ) -> None:
        self.config = config
        self._store = store
        self._clock = clock
        self._zone = ZoneInfo(config.daily_reset_timezone)
        self._lock = threading.Lock()
        self._windows: dict[bytes, list[float]] = {}
        self._purge_interval_s = purge_interval_s
        self._stop = threading.Event()
        self._purger: threading.Thread | None = None
        try:
            with self._transaction():
                store.execute(
                    "CREATE TABLE IF NOT EXISTS daily"
                    " (day TEXT PRIMARY KEY, count INTEGER NOT NULL)"
                )
                # A write probe: a read-only store must fail at startup.
                store.execute("INSERT INTO daily (day, count) VALUES ('', 0)")
                store.execute("DELETE FROM daily WHERE day = ''")
                self._count(self._day(clock()).isoformat())
        except BaseException:
            store.close()
            raise

    def start(self) -> None:
        if self._purger is None:
            self._purger = threading.Thread(
                target=self._purge_loop, name="limits-purge", daemon=True
            )
            self._purger.start()

    def close(self) -> None:
        self._stop.set()
        if self._purger is not None:
            self._purger.join(2.0)
        with self._lock:
            self._windows.clear()
            self._store.close()

    def admit(self, visitor: str) -> Refusal | None:
        """Count one question against both limits, or refuse and count none."""
        key = hmac.new(_PROCESS_KEY, visitor.encode(), hashlib.sha256).digest()
        with self._lock:
            now = self._clock()
            today = self._day(now)
            day = today.isoformat()
            stamps = self._live(key, now)
            with self._transaction():
                if self._count(day) >= self.config.daily_cap:
                    return Refusal(
                        "daily_cap_reached",
                        _retry_after(self._next_midnight(today) - now),
                    )
                if len(stamps) >= self.config.per_visitor_per_minute:
                    return Refusal(
                        "rate_limited", _retry_after(min(stamps) + WINDOW_S - now)
                    )
                self._store.execute("DELETE FROM daily WHERE day < ?", (day,))
                self._store.execute(
                    "INSERT INTO daily (day, count) VALUES (?, 1)"
                    " ON CONFLICT(day) DO UPDATE SET count = count + 1",
                    (day,),
                )
            stamps.append(now)
            self._windows[key] = stamps
            return None

    def today(self) -> tuple[str, int]:
        with self._lock:
            day = self._day(self._clock()).isoformat()
            return day, self._count(day)

    def purge(self) -> None:
        """Drop every expired visitor timestamp."""
        with self._lock:
            now = self._clock()
            for key in list(self._windows):
                self._live(key, now)

    def _live(self, key: bytes, now: float) -> list[float]:
        stamps = [s for s in self._windows.get(key, ()) if now - s < WINDOW_S]
        if stamps:
            self._windows[key] = stamps
        else:
            self._windows.pop(key, None)
        return stamps

    def _purge_loop(self) -> None:
        while not self._stop.wait(self._purge_interval_s):
            try:
                self.purge()
            except Exception as error:  # noqa: BLE001 - the loop must not die
                logger.warning("limits purge failed: %s", type(error).__name__)

    def _day(self, now: float) -> date:
        return datetime.fromtimestamp(now, self._zone).date()

    def _next_midnight(self, today: date) -> float:
        tomorrow = today + timedelta(days=1)
        return datetime.combine(tomorrow, day_time.min, self._zone).timestamp()

    def _count(self, day: str) -> int:
        row = self._store.execute(
            "SELECT count FROM daily WHERE day = ?", (day,)
        ).fetchone()
        if row is None:
            return 0
        count = row[0]
        if not isinstance(count, int) or count < 0:
            raise sqlite3.DatabaseError("invalid daily count")
        return count

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        self._store.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._store.execute("COMMIT")
        except BaseException:
            if self._store.in_transaction:
                self._store.execute("ROLLBACK")
            raise
