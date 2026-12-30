"""Limits on `POST /v1/answer`, at startup and on `GET /internal/limits`
(Spec 018 R8)."""

import json
import logging
import sqlite3
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from way2australia_api.lifespan import StartupError
from way2australia_api.limits import PRODUCTION_STORE_PATH, PROXY_ADDRESS, open_store
from way2australia_api.main import create_app
from way2australia_rag.generation.fake import FakeGenerator, FakeMode
from way2australia_rag.generation.service import AnswerService
from way2australia_rag.serving.stack import ServingNotReadyError, StackHolder

from .support import CountingGenerator, fake_settings, indexed_client, stack_factory
from .test_answer_route import QUERY, wait_for, write_serving
from .test_limits import MIDNIGHT, NOON, OTHER, VISITOR, FakeClock

pytestmark = pytest.mark.filterwarnings(
    "ignore:Payload indexes have no effect:UserWarning"
)

PRODUCTION = {
    "app_env": "production",
    "limits_enabled": True,
    "limits_store_path": PRODUCTION_STORE_PATH,
}


@pytest.fixture
def store(tmp_path: Path) -> Path:
    return tmp_path / "limits.sqlite"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def opened() -> list[Path]:
    return []


@pytest.fixture
def open_client(
    fake_lexical: Path,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    store: Path,
    clock: FakeClock,
    opened: list[Path],
) -> Iterator[Any]:
    """`open_client(limits=..., ...)` -> a TestClient with limits on."""
    clients: list[TestClient] = []
    index = indexed_client()
    index.close = lambda: None  # type: ignore[method-assign]  # shared index

    def opener(path: Path) -> sqlite3.Connection:
        opened.append(path)
        return open_store(store)

    def make(
        limits: dict[str, Any] | None = None,
        *,
        settings: dict[str, Any] | None = None,
        peer: str = VISITOR,
        slots: int = 4,
        generator: FakeGenerator | None = None,
        gate: threading.Event | None = None,
    ) -> TestClient:
        gen = generator or CountingGenerator()
        monkeypatch.setattr(
            "way2australia_api.lifespan.build_generator", lambda *_a, **_k: gen
        )
        path = write_serving(
            tmp_path,
            limits={"enabled": True, "store_path": str(store), **(limits or {})},
            concurrency={"max_in_flight": slots},
        )
        values = {"app_env": "development", **(settings or {})}
        app = create_app(
            fake_settings(serving_config=path, **values),
            stack_factory=stack_factory(index, gate=gate),
            limits_clock=clock,
            limits_store_opener=opener,
        )
        client = TestClient(app, raise_server_exceptions=False, client=(peer, 50000))
        client.__enter__()
        clients.append(client)
        if gate is None:
            wait_for(lambda: client.get("/ready").status_code == 200)
        return client

    yield make
    for client in clients:
        client.__exit__(None, None, None)


def ask(client: TestClient, forwarded: str | None = None, **body: Any) -> Any:
    headers = {} if forwarded is None else {"X-W2A-Client-IP": forwarded}
    return client.post("/v1/answer", json=body or {"query": QUERY}, headers=headers)


def count(client: TestClient) -> int:
    return client.app.state.limiter.today()[1]  # type: ignore[attr-defined]


def in_flight(client: TestClient) -> int:
    return client.app.state.slots.in_flight  # type: ignore[attr-defined]


def assert_limited(response: Any, error: str, retry_after: int) -> None:
    assert response.status_code == 429
    request_id = response.headers["X-Request-ID"]
    assert response.json() == {"request_id": request_id, "error": error}
    assert response.headers["Retry-After"] == str(retry_after)


def test_limits_off_create_no_store_and_no_internal_route(
    open_client: Any, store: Path, opened: list[Path]
) -> None:
    client = open_client({"enabled": False, "per_visitor_per_minute": 1})
    assert [ask(client).status_code for _ in range(3)] == [200, 200, 200]
    assert opened == [] and not store.exists()
    assert client.app.state.limiter is None
    assert client.get("/internal/limits").status_code == 404
    paths = {getattr(r, "path", None) for r in client.app.routes}
    assert "/internal/limits" not in paths


def test_429_bodies_slot_release_and_log_line(
    open_client: Any,
    clock: FakeClock,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.INFO, logger="way2australia_api.answer")
    client = open_client({"per_visitor_per_minute": 1, "daily_cap": 2}, slots=1)
    first = ask(client)
    assert first.status_code == 200 and first.json()["contract_version"] == "1.0"
    assert count(client) == 1
    calls: list[int] = []
    with monkeypatch.context() as patch:
        patch.setattr(AnswerService, "answer", lambda *a, **k: calls.append(1))
        clock.now = NOON + 20
        limited = ask(client)
    assert_limited(limited, "rate_limited", 40)
    assert calls == [] and in_flight(client) == 0 and count(client) == 1
    clock.now = NOON + 60
    assert ask(client).status_code == 200
    capped = ask(client)
    assert_limited(capped, "daily_cap_reached", int(MIDNIGHT - clock.now))
    assert in_flight(client) == 0 and count(client) == 2
    lines = [
        json.loads(r.getMessage())
        for r in caplog.records
        if r.name == "way2australia_api.answer"
    ]
    assert [line for line in lines if line["event"] == "limited"] == [
        {
            "event": "limited",
            "request_id": r.headers["X-Request-ID"],
            "error": r.json()["error"],
        }
        for r in (limited, capped)
    ]
    assert VISITOR not in caplog.text


def test_a_question_counts_even_when_generation_fails(open_client: Any) -> None:
    client = open_client(generator=FakeGenerator(FakeMode.UNAVAILABLE))
    assert ask(client).json()["reason"] == "generator_unavailable"
    assert count(client) == 1


def test_rejected_requests_are_not_counted(
    open_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = open_client({"per_visitor_per_minute": 1}, slots=1)
    big = client.post(
        "/v1/answer",
        content=json.dumps({"query": "a" * 20000}),
        headers={"content-type": "application/json"},
    )
    assert big.status_code == 413
    for body in ({"lote": "ml"}, {"query": "  "}, {"query": QUERY, "lote": "zz"}):
        assert ask(client, **body).status_code == 422
    held = client.app.state.slots.try_acquire()
    busy = ask(client)
    held.release()
    assert (busy.status_code, busy.json()["error"]) == (503, "busy")

    def closed(*_a: Any, **_k: Any) -> Any:
        raise ServingNotReadyError("no serving stack is open")

    with monkeypatch.context() as patch:
        patch.setattr(StackHolder, "acquire", closed)
        shutdown = ask(client)
    assert (shutdown.status_code, shutdown.json()["error"]) == (503, "not_ready")
    assert count(client) == 0
    assert ask(client).status_code == 200  # the visitor window is untouched too


def test_not_ready_is_not_counted(open_client: Any) -> None:
    gate = threading.Event()
    client = open_client({"per_visitor_per_minute": 1}, gate=gate)
    try:
        response = ask(client)
        assert (response.status_code, response.json()["error"]) == (503, "not_ready")
        assert count(client) == 0
    finally:
        gate.set()
    wait_for(lambda: client.get("/ready").status_code == 200)
    assert ask(client).status_code == 200


def test_concurrent_route_requests_stay_within_the_limit(open_client: Any) -> None:
    client = open_client({"per_visitor_per_minute": 3}, slots=8)
    with ThreadPoolExecutor(8) as pool:
        codes = sorted(pool.map(lambda _: ask(client).status_code, range(8)))
    assert codes == [200] * 3 + [429] * 5
    assert count(client) == 3 and in_flight(client) == 0


def test_store_failure_is_500_and_nothing_is_processed(
    open_client: Any,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = open_client()
    client.app.state.limiter._store.close()
    calls: list[int] = []
    monkeypatch.setattr(AnswerService, "answer", lambda *a, **k: calls.append(1))
    response = ask(client)
    request_id = response.headers["X-Request-ID"]
    assert response.status_code == 500
    assert response.json() == {"request_id": request_id, "error": "internal_error"}
    assert f"answer failed: request_id={request_id}" in caplog.text
    assert calls == [] and in_flight(client) == 0
    assert client.get("/internal/limits").status_code == 500


def test_internal_status_and_persistence_across_restarts(
    open_client: Any, clock: FakeClock
) -> None:
    client = open_client({"daily_cap": 1})
    assert ask(client).status_code == 200
    assert client.get("/internal/limits").json() == {
        "enabled": True,
        "day": "2027-01-05",
        "count": 1,
        "daily_cap": 1,
        "per_visitor_per_minute": 5,
    }
    assert "/internal/limits" not in client.get("/openapi.json").json()["paths"]
    restarted = open_client({"daily_cap": 1})
    assert_limited(ask(restarted), "daily_cap_reached", int(MIDNIGHT - NOON))
    clock.now = MIDNIGHT
    status = restarted.get("/internal/limits").json()
    assert (status["day"], status["count"]) == ("2027-01-06", 0)


def test_production_uses_the_address_from_the_proxy(
    open_client: Any, opened: list[Path], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    client = open_client(
        {"enabled": False, "per_visitor_per_minute": 1},
        settings=PRODUCTION,
        peer=PROXY_ADDRESS,
    )
    assert opened == [Path(PRODUCTION_STORE_PATH)]
    assert ask(client, VISITOR).status_code == 200
    assert_limited(ask(client, VISITOR), "rate_limited", 60)
    assert ask(client, OTHER).status_code == 200
    assert client.get("/internal/limits").status_code == 404
    assert VISITOR not in caplog.text and OTHER not in caplog.text


def test_spoofed_headers_do_not_escape_the_limit(open_client: Any) -> None:
    client = open_client(
        {"per_visitor_per_minute": 1}, settings=PRODUCTION, peer="172.30.0.1"
    )
    assert ask(client, VISITOR).status_code == 200
    assert_limited(ask(client, OTHER), "rate_limited", 60)
    spoofed = client.post(
        "/v1/answer",
        json={"query": QUERY},
        headers={"X-Forwarded-For": OTHER, "X-Real-IP": OTHER},
    )
    assert_limited(spoofed, "rate_limited", 60)
    assert client.get("/internal/limits").json()["count"] == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {},
        {"limits_enabled": True},
        {"limits_enabled": True, "limits_store_path": "/tmp/other.sqlite"},
    ],
)
def test_production_startup_refuses_wrong_limits(
    overrides: dict[str, Any], generators: list[CountingGenerator]
) -> None:
    app = create_app(fake_settings(app_env="production", **overrides))
    with pytest.raises(StartupError, match="serving limits"):
        with TestClient(app):
            pass  # pragma: no cover
    assert generators == []


def test_an_unopenable_store_stops_startup(
    fake_lexical: Path, tmp_path: Path, generators: list[CountingGenerator]
) -> None:
    app = create_app(
        fake_settings(
            app_env="development",
            limits_enabled=True,
            limits_store_path=str(tmp_path / "missing" / "limits.sqlite"),
        )
    )
    with pytest.raises(StartupError, match="limits store") as caught:
        with TestClient(app):
            pass  # pragma: no cover
    assert str(tmp_path) not in str(caught.value)
    assert generators[0].closed == 1
