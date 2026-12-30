"""Route-level time-bound tests (Spec 014 R8, R9, R10, R13, R14, R18).

Fake or gated models, an in-memory Qdrant client and a temporary serving
config with small caps. No test calls a real model or API. Every test except
the R18 normal-load test blocks on `threading.Event`s the test controls; the
R18 test alone runs fake models at normal speed by R18's wording.
"""

import dataclasses
import json
import logging
import threading
import time
import uuid
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from way2australia_api.main import create_app
from way2australia_rag.evaluation.security_corpus import (
    SCHEMA,
    build_security_repository,
)
from way2australia_rag.evaluation.security_index import (
    SECURITY_INDEX_VERSION,
    build_security_index,
    delete_security_index,
    is_forbidden_document,
)
from way2australia_rag.ingestion.chunking import HeadingChunker
from way2australia_rag.ingestion.config import load_runtime_settings
from way2australia_rag.ingestion.embedding import FakeEmbedder
from way2australia_rag.languages import active_lote_codes
from way2australia_rag.repositories import (
    LocalDocumentRepository,
    LocalRepositoryConfig,
)
from way2australia_rag.rerank.base import RerankScores
from way2australia_rag.rerank.fake import FakeReranker
from way2australia_rag.retrieval.breaker import Admission, BreakerState
from way2australia_rag.retrieval.errors import FallbackReason
from way2australia_rag.serving.keepwarm import KeepWarmOutcome
from way2australia_rag.serving.readiness import Readiness
from way2australia_rag.serving.stack import (
    ServingInputs,
    StackHolder,
    open_serving_stack,
)

from .support import (
    REPO_ROOT,
    ClientFactory,
    CountingGenerator,
    fake_settings,
    indexed_client,
    with_rerank,
)
from .test_answer_route import QUERY, post, wait_for, write_serving
from .test_route_security import (
    QUERIES as SECURITY_QUERIES,
)
from .test_route_security import (
    _forbidden_is_nearest,
    _SharedClient,
)

pytestmark = pytest.mark.filterwarnings(
    "ignore:Payload indexes have no effect:UserWarning"
)

LOGGER = "way2australia_api.answer"
# Test caps: retrieval_s 4 >= qdrant 3 + embed 0.2 + rerank 0.2, and
# request_s 6 >= retrieval 4 + fake deadline 0 + min_generation 2.
CAPS = {"embed_cap_s": 0.2, "rerank_cap_s": 0.2, "retrieval_s": 4.0, "request_s": 6.0}
SENTINEL_QUERY = "zq-sentinel-query-text-7731 about the test"


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class GatedEmbedder(FakeEmbedder):
    """`embed_query` blocks until `release` is set; the open warm-up passes."""

    def __init__(self, vector_size: int = 64) -> None:
        super().__init__(vector_size)
        self.inside = threading.Event()
        self.release = threading.Event()
        self.release.set()

    def embed_query(self, text: str) -> list[float]:
        self.inside.set()
        assert self.release.wait(10)
        return super().embed_query(text)


class GatedReranker(FakeReranker):
    """`score` blocks until `release` is set; `load` and the warm-up pass."""

    def __init__(self) -> None:
        super().__init__()
        self.inside = threading.Event()
        self.release = threading.Event()
        self.release.set()

    def score(self, query: str, texts: Sequence[str]) -> RerankScores:
        self.inside.set()
        assert self.release.wait(10)
        return super().score(query, texts)


class SleepyEmbedder(FakeEmbedder):
    """Sleeps `sleep_s` per call: a normal-speed model stand-in (R18)."""

    def __init__(self, sleep_s: float, vector_size: int = 64) -> None:
        super().__init__(vector_size)
        self._sleep_s = sleep_s

    def embed_query(self, text: str) -> list[float]:
        time.sleep(self._sleep_s)
        return super().embed_query(text)


class SleepyReranker(FakeReranker):
    def __init__(self, sleep_s: float) -> None:
        super().__init__()
        self._sleep_s = sleep_s

    def score(self, query: str, texts: Sequence[str]) -> RerankScores:
        time.sleep(self._sleep_s)
        return super().score(query, texts)


class PerQueryEmbedder(FakeEmbedder):
    """Sleeps a per-query time: two requests embed at different speeds."""

    def __init__(self, sleeps: dict[str, float], vector_size: int = 64) -> None:
        super().__init__(vector_size)
        self._sleeps = sleeps

    def embed_query(self, text: str) -> list[float]:
        time.sleep(self._sleeps.get(text, 0.0))
        return super().embed_query(text)


def _serving_stack(
    qdrant: Any, **overrides: Any
) -> Callable[[ServingInputs, Readiness], StackHolder]:
    """Phase-2 factory: the real serving open over the in-memory client,
    with reranking on so that every stage cap is exercised."""

    def factory(inputs: ServingInputs, readiness: Readiness) -> StackHolder:
        return open_serving_stack(
            dataclasses.replace(
                inputs,
                client_factory=ClientFactory(qdrant),
                retrieval_config=with_rerank(inputs.retrieval_config),
                **overrides,
            ),
            readiness,
        )

    return factory


@pytest.fixture
def open_client(
    fake_lexical: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Iterator[Any]:
    """`open_client(generator=, serving=, stack=)` -> a ready TestClient."""
    clients: list[TestClient] = []

    def make(
        *,
        generator: Any = None,
        serving: dict[str, dict[str, Any]] | None = None,
        stack: Any = None,
    ) -> TestClient:
        gen = generator or CountingGenerator()
        monkeypatch.setattr(
            "way2australia_api.lifespan.build_generator", lambda *_a, **_k: gen
        )
        extra: dict[str, Any] = {}
        if serving:
            extra["serving_config"] = write_serving(tmp_path, **serving)
        app = create_app(
            fake_settings(**extra),
            stack_factory=stack or _serving_stack(indexed_client()),
            on_fatal=lambda: None,
        )
        client = TestClient(app, raise_server_exceptions=False)
        client.__enter__()
        clients.append(client)
        wait_for(lambda: client.get("/ready").status_code == 200)
        return client

    yield make
    for client in clients:
        client.__exit__(None, None, None)


def _answer_logs(caplog: pytest.LogCaptureFixture) -> dict[str, dict[str, Any]]:
    """The answer log records keyed by `request_id`."""
    rows: dict[str, dict[str, Any]] = {}
    for record in caplog.records:
        if record.name != LOGGER:
            continue
        try:
            row = json.loads(record.getMessage())
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("event") == "answer":
            rows[row["request_id"]] = row
    return rows


def _line(caplog: pytest.LogCaptureFixture, response: Any) -> dict[str, Any]:
    return _answer_logs(caplog)[response.headers["X-Request-ID"]]


def _document_ids(payload: dict[str, Any]) -> list[str]:
    found: list[str] = []
    for key in ("citations", "evidence"):
        for item in payload[key]:
            found.append(str(item["document_id"]))
    return found


# --- embed and rerank caps (R13) ------------------------------------------------


def test_embed_cap_serves_bm25_and_generates(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R13, R6, R8: embed past its cap serves BM25 with `inference_timeout`,
    the generator is still called and the breaker counts nothing."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    embedder = GatedEmbedder()
    generator = CountingGenerator()
    client = open_client(
        generator=generator,
        serving={"budget": dict(CAPS)},
        stack=_serving_stack(
            indexed_client(), embedder_factory=lambda _c, _p: embedder
        ),
    )
    holder = client.app.state.loader.holder  # type: ignore[attr-defined]
    embedder.release.clear()
    try:
        response = post(client, {"query": QUERY})
        assert response.status_code == 200
        assert response.json()["status"] == "answered"
        assert generator.calls == 1
        line = _line(caplog, response)
        assert line["served_strategy"] == "bm25"
        assert line["fallback_reason"] == "inference_timeout"
        assert line["embed"] == "inference_timeout"
        assert line["rerank"] == "off"
        stages = line["stages"]
        assert stages["embed_ms"] is not None
        assert stages["dense_search_ms"] is None
        assert stages["bm25_ms"] is not None
        assert stages["rerank_ms"] is None
        # While the abandoned call runs, further requests are busy at once;
        # every one of them serves BM25 and the breaker still counts nothing.
        for _ in range(3):
            busy = post(client, {"query": QUERY})
            assert busy.status_code == 200
            assert _line(caplog, busy)["fallback_reason"] == "inference_busy"
        breaker = holder.breaker
        assert breaker is not None
        assert breaker.state is BreakerState.CLOSED
        assert breaker.last_reason is None  # zero failures recorded (R6)
    finally:
        embedder.release.set()


def test_rerank_cap_serves_plain_hybrid_and_generates(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R13, R4: rerank past its cap serves the plain hybrid hits as a
    per-query `skipped:inference_timeout:query`; the generator is called and
    the skip is not sticky."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    reranker = GatedReranker()
    generator = CountingGenerator()
    client = open_client(
        generator=generator,
        serving={"budget": dict(CAPS)},
        stack=_serving_stack(
            indexed_client(), reranker_factory=lambda _c, _p=None: reranker
        ),
    )
    reranker.release.clear()
    try:
        response = post(client, {"query": QUERY})
        assert response.status_code == 200
        assert response.json()["status"] == "answered"
        assert generator.calls == 1
        line = _line(caplog, response)
        assert line["served_strategy"] == "hybrid"
        assert line["fallback_reason"] is None
        assert line["embed"] == "ok"
        assert line["rerank"] == "skipped:inference_timeout:query"
        stages = line["stages"]
        assert stages["embed_ms"] is not None
        assert stages["dense_search_ms"] is not None
        assert stages["bm25_ms"] is not None
        assert stages["rerank_ms"] is not None
        # A per-query skip is not sticky and sets no readiness reason (R4).
        assert "rerank_skipped" not in client.get("/ready").json()["degraded_reasons"]
    finally:
        reranker.release.set()


# --- request during an abandoned call (R10, R13) ---------------------------------


def test_request_during_abandoned_embed_falls_back_at_once(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R13, R10: a request while an abandoned embed runs is busy at once,
    `/ready` is 200 `degraded` with `abandoned_inference`, and the reason
    clears when the call ends."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    embedder = GatedEmbedder()
    client = open_client(
        serving={"budget": dict(CAPS)},
        stack=_serving_stack(
            indexed_client(), embedder_factory=lambda _c, _p: embedder
        ),
    )
    holder = client.app.state.loader.holder  # type: ignore[attr-defined]
    embedder.release.clear()
    try:
        first = post(client, {"query": QUERY})
        assert _line(caplog, first)["embed"] == "inference_timeout"
        # The abandoned call still runs: 200 degraded, never 503 (R10).
        ready = client.get("/ready")
        assert ready.status_code == 200
        assert ready.json()["status"] == "degraded"
        assert "abandoned_inference" in ready.json()["degraded_reasons"]
        started = time.monotonic()
        second = post(client, {"query": QUERY})
        elapsed = time.monotonic() - started
        assert second.status_code == 200
        line = _line(caplog, second)
        assert line["embed"] == "inference_busy"
        assert line["fallback_reason"] == "inference_busy"
        assert elapsed < 0.5  # at once: no cap wait behind the abandoned call
        embedder.release.set()
        wait_for(lambda: not holder._embed_guard.abandoned)
        recovered = post(client, {"query": QUERY})
        line = _line(caplog, recovered)
        assert line["embed"] == "ok"
        assert line["rerank"] == "applied"
        assert line["fallback_reason"] is None
        assert (
            "abandoned_inference" not in client.get("/ready").json()["degraded_reasons"]
        )
    finally:
        embedder.release.set()


def test_request_during_abandoned_rerank_falls_back_at_once(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R13, R10: the rerank variant — `skipped:inference_busy:query` while an
    abandoned score runs, `abandoned_inference` in `/ready`, then recovery."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    reranker = GatedReranker()
    client = open_client(
        serving={"budget": dict(CAPS)},
        stack=_serving_stack(
            indexed_client(), reranker_factory=lambda _c, _p=None: reranker
        ),
    )
    holder = client.app.state.loader.holder  # type: ignore[attr-defined]
    reranker.release.clear()
    try:
        first = post(client, {"query": QUERY})
        assert _line(caplog, first)["rerank"] == "skipped:inference_timeout:query"
        ready = client.get("/ready")
        assert ready.status_code == 200
        assert "abandoned_inference" in ready.json()["degraded_reasons"]
        started = time.monotonic()
        second = post(client, {"query": QUERY})
        elapsed = time.monotonic() - started
        assert second.status_code == 200
        line = _line(caplog, second)
        assert line["rerank"] == "skipped:inference_busy:query"
        assert line["embed"] == "ok"
        assert elapsed < 0.5
        reranker.release.set()
        wait_for(lambda: not holder._rerank_guard.abandoned)
        recovered = post(client, {"query": QUERY})
        line = _line(caplog, recovered)
        assert line["rerank"] == "applied"
        assert (
            "abandoned_inference" not in client.get("/ready").json()["degraded_reasons"]
        )
    finally:
        reranker.release.set()


# --- generation keeps its share; contract unchanged (R8, R9) ----------------------


def test_models_slower_than_the_budget_still_generate(
    open_client: Any,
) -> None:
    """R8: both models would take longer than the whole request budget; the
    caps free the budget, the generator answers within `request_s` + 0.5."""
    embedder = GatedEmbedder()
    reranker = GatedReranker()
    generator = CountingGenerator()
    client = open_client(
        generator=generator,
        serving={"budget": dict(CAPS)},
        stack=_serving_stack(
            indexed_client(),
            embedder_factory=lambda _c, _p: embedder,
            reranker_factory=lambda _c, _p=None: reranker,
        ),
    )
    request_s = client.app.state.serving_config.budget.request_s  # type: ignore[attr-defined]
    embedder.release.clear()
    reranker.release.clear()
    try:
        started = time.monotonic()
        response = post(client, {"query": QUERY})
        elapsed = time.monotonic() - started
        body = response.json()
        assert response.status_code == 200
        assert body["status"] == "answered"
        assert body["answer"]  # produced by the generator
        assert generator.calls == 1
        assert elapsed < request_s + 0.5
    finally:
        embedder.release.set()
        reranker.release.set()


def test_internal_cap_reasons_never_reach_the_response_body(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R9: timeout, busy and recovered answers all stay inside contract 1.0 —
    `inference_` appears only in the log line, never in a body."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    embedder = GatedEmbedder()
    client = open_client(
        serving={"budget": dict(CAPS)},
        stack=_serving_stack(
            indexed_client(), embedder_factory=lambda _c, _p: embedder
        ),
    )
    holder = client.app.state.loader.holder  # type: ignore[attr-defined]
    embedder.release.clear()
    try:
        responses = [post(client, {"query": QUERY}), post(client, {"query": QUERY})]
        embedder.release.set()
        wait_for(lambda: not holder._embed_guard.abandoned)
        responses.append(post(client, {"query": QUERY}))
        for response in responses:
            assert response.status_code == 200
            body = response.json()
            assert body["contract_version"] == "1.0"
            assert body["status"] in {
                "answered",
                "insufficient_evidence",
                "evidence_only",
            }
            assert "inference_" not in response.text
        # The reasons did reach the log lines (internal only, R9).
        reasons = [_line(caplog, response)["embed"] for response in responses[:2]]
        assert reasons == ["inference_timeout", "inference_busy"]
    finally:
        embedder.release.set()


# --- security: a capped fallback keeps the access filter -------------------------


def test_embed_cap_bm25_fallback_serves_only_guest_public_rows(
    fake_lexical: Path,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Design "Security": an embed-cap BM25 fallback serves through the same
    filtered `BM25Retriever` — only guest/public rows leave the route."""
    assert fake_lexical.is_dir()
    caplog.set_level(logging.INFO, logger=LOGGER)
    tenant = load_runtime_settings().tenant_id
    lote_codes = active_lote_codes(REPO_ROOT)
    assert lote_codes
    client = QdrantClient(":memory:")
    index = build_security_index(
        client,
        f"w2a-sectest-{uuid.uuid4().hex[:8]}",
        SECURITY_QUERIES,
        FakeEmbedder(),
        HeadingChunker(2000),
        seed_repository=LocalDocumentRepository(
            LocalRepositoryConfig(repo_root=REPO_ROOT)
        ),
        security_repository=build_security_repository(
            REPO_ROOT / "tests/fixtures/security",
            tmp_path / "fixtures",
            schema_source=REPO_ROOT / SCHEMA,
        ),
        tenant_id=tenant,
        lexical_dir=tmp_path / "lexical",
        active_lote_code=lote_codes[0],
    )
    embedder = GatedEmbedder()  # same deterministic vectors as FakeEmbedder()
    try:
        for query in SECURITY_QUERIES:
            _forbidden_is_nearest(index, query)  # the test is not vacuous
        index.lexical.close()  # the server opens its own read-only connection

        def factory(inputs: ServingInputs, readiness: Readiness) -> StackHolder:
            retrieval = with_rerank(inputs.retrieval_config).model_copy(
                update={
                    "lexical": inputs.retrieval_config.lexical.model_copy(
                        update={"tokenizer": "lexical-v1"}
                    )
                }
            )
            ingestion = inputs.ingestion_config.model_copy(
                update={"index_version": SECURITY_INDEX_VERSION}
            )
            runtime = inputs.settings.model_copy(
                update={
                    "collection_base": index.collection_base,
                    "lexical_index_dir": index.lexical_path.parent,
                }
            )
            return open_serving_stack(
                dataclasses.replace(
                    inputs,
                    settings=runtime,
                    ingestion_config=ingestion,
                    retrieval_config=retrieval,
                    client_factory=lambda _s: _SharedClient(index.client),
                    embedder_factory=lambda _c, _p: embedder,
                ),
                readiness,
            )

        app = create_app(
            fake_settings(serving_config=write_serving(tmp_path, budget=dict(CAPS))),
            stack_factory=factory,
            on_fatal=lambda: None,
        )
        with TestClient(app, raise_server_exceptions=False) as http:
            wait_for(lambda: http.get("/ready").status_code == 200)
            embedder.release.clear()
            try:
                for query in SECURITY_QUERIES:
                    response = http.post("/v1/answer", json={"query": query})
                    assert response.status_code == 200, response.text
                    payload = response.json()
                    leaked = [
                        document_id
                        for document_id in _document_ids(payload)
                        if is_forbidden_document(document_id)
                    ]
                    assert leaked == [], f"{query!r} leaked {leaked}"
                    line = _line(caplog, response)
                    assert line["served_strategy"] == "bm25"
                    # The first query times out; while its abandoned call
                    # runs the rest are busy — both are internal cap reasons.
                    assert line["embed"] in {
                        "inference_timeout",
                        "inference_busy",
                    }
                    assert line["fallback_reason"] == line["embed"]
            finally:
                embedder.release.set()
    finally:
        delete_security_index(index)
        client.close()


# --- log line stage timings (R14) ----------------------------------------------


def test_answer_log_line_stage_fields_and_labels(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R14: `stages` has the four stage times and `embed` the outcome label;
    a normal hybrid request fills every stage."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    client = open_client()
    response = post(client, {"query": QUERY})
    line = _line(caplog, response)
    assert set(line["stages"]) == {
        "embed_ms",
        "dense_search_ms",
        "bm25_ms",
        "rerank_ms",
    }
    assert line["embed"] == "ok"
    assert line["rerank"] == "applied"
    for name in ("embed_ms", "dense_search_ms", "bm25_ms", "rerank_ms"):
        assert line["stages"][name] is not None, name


def test_breaker_open_request_logs_not_run_and_null_stages(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R14: a stage that never ran logs null; an open circuit logs
    `embed: not_run`."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    client = open_client()
    holder = client.app.state.loader.holder  # type: ignore[attr-defined]
    breaker = holder.breaker
    assert breaker is not None
    threshold = client.app.state.serving_config.breaker.failure_threshold  # type: ignore[attr-defined]
    for _ in range(threshold):
        breaker.record_failure(Admission.DENSE, FallbackReason.QDRANT_UNAVAILABLE)
    assert breaker.state is BreakerState.OPEN
    response = post(client, {"query": QUERY})
    line = _line(caplog, response)
    assert line["served_strategy"] == "bm25"
    assert line["fallback_reason"] == "qdrant_unavailable"
    assert line["embed"] == "not_run"
    stages = line["stages"]
    assert stages["embed_ms"] is None
    assert stages["dense_search_ms"] is None
    assert stages["rerank_ms"] is None
    assert stages["bm25_ms"] is not None


def test_concurrent_requests_get_their_own_stage_values(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R14: two concurrent requests with different embed times each log their
    own stage values — `embed_ms` is at least that request's own embed, and
    the lock wait can only add to it."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    sleeps = {"query slow-embed": 0.30, "query fast-embed": 0.05}
    client = open_client(
        stack=_serving_stack(
            indexed_client(),
            embedder_factory=lambda _c, _p: PerQueryEmbedder(sleeps),
        )
    )
    barrier = threading.Barrier(2)
    responses: dict[str, Any] = {}

    def run(query: str) -> None:
        barrier.wait(10)
        responses[query] = post(client, {"query": query})

    threads = [threading.Thread(target=run, args=(query,)) for query in sleeps]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
        assert not thread.is_alive()
    for query, sleep_s in sleeps.items():
        response = responses[query]
        assert response.status_code == 200
        line = _line(caplog, response)
        assert line["embed"] == "ok"
        assert line["stages"]["embed_ms"] >= sleep_s * 1000.0


def test_the_query_text_never_reaches_the_log_line(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R14: no query text in the line — the sentinel must not appear."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    client = open_client()
    assert post(client, {"query": SENTINEL_QUERY}).status_code == 200
    lines = _answer_logs(caplog)
    assert len(lines) == 1
    assert SENTINEL_QUERY not in caplog.text


# --- keep-warm concurrency (R13) --------------------------------------------------


def test_a_request_is_bounded_by_the_cap_when_a_keep_warm_round_holds_the_lock(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R13: a request concurrent with a gated keep-warm round is never
    delayed by it — the request's lock wait is bounded by the stage cap, so
    it takes the busy fallback instead of queueing behind the warm call."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    clock = _Clock()
    embedder = GatedEmbedder()
    embed_cap_s = 0.5
    client = open_client(
        serving={
            "budget": dict(CAPS, embed_cap_s=embed_cap_s),
            "warmup": {"idle_interval_s": 30},
        },
        stack=_serving_stack(
            indexed_client(),
            clock=clock,
            embedder_factory=lambda _c, _p: embedder,
        ),
    )
    holder = client.app.state.loader.holder  # type: ignore[attr-defined]
    clock.now += 31  # idle: the driven round will warm, not skip
    embedder.release.clear()
    rounds: list[Any] = []
    round_thread = threading.Thread(
        target=lambda: rounds.append(holder._keep_warm.run_once())
    )
    round_thread.start()
    try:
        assert embedder.inside.wait(5)  # the warm call holds the embed lock
        started = time.monotonic()
        response = post(client, {"query": QUERY})
        elapsed = time.monotonic() - started
        assert response.status_code == 200
        line = _line(caplog, response)
        assert line["embed"] == "inference_busy"
        assert line["fallback_reason"] == "inference_busy"
        # Bounded by the stage cap — never by the warm call's gate.
        assert elapsed < embed_cap_s + 0.5
    finally:
        embedder.release.set()
        round_thread.join(5)
        assert not round_thread.is_alive()
    assert rounds[0].embed is KeepWarmOutcome.WARMED
    recovered = post(client, {"query": QUERY})
    assert _line(caplog, recovered)["embed"] == "ok"


# --- normal load (R18) ------------------------------------------------------------


def _post_many(client: TestClient, body: dict[str, Any], n: int) -> list[Any]:
    """`n` concurrent posts; each thread asserts inside 60 s."""
    results: list[Any] = [None] * n
    errors: list[BaseException] = []
    barrier = threading.Barrier(n)
    lock = threading.Lock()

    def run(index: int) -> None:
        try:
            barrier.wait(10)
            results[index] = client.post("/v1/answer", json=body)
        except BaseException as exc:  # noqa: BLE001 - reported below
            with lock:
                errors.append(exc)

    threads = [threading.Thread(target=run, args=(index,)) for index in range(n)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
        assert not thread.is_alive()
    assert errors == []
    return results


def _normal_load_stack() -> Any:
    """Committed caps (4.5 / 6.0) with fake models at normal speed: rerank
    about 1.0 s per call, embed 0.1 s (R18's figures)."""
    return _serving_stack(
        indexed_client(),
        embedder_factory=lambda _c, _p: SleepyEmbedder(0.1),
        reranker_factory=lambda _c, _p=None: SleepyReranker(1.0),
    )


def _assert_no_cap_fallbacks(
    caplog: pytest.LogCaptureFixture, responses: list[Any]
) -> None:
    logs = _answer_logs(caplog)
    for response in responses:
        assert response.status_code == 200, response.text
        line = logs[response.headers["X-Request-ID"]]
        assert line["embed"] == "ok", line
        assert line["rerank"] == "applied", line
        assert line["fallback_reason"] is None, line


def test_normal_load_triggers_no_cap_fallback(
    open_client: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """R18: `max_in_flight` 4 concurrent requests at normal model speed never
    trip a cap or busy fallback — then the sustained variant keeps 4 in
    flight for about 12 requests and asserts the same.

    This is the one real-time test allowed by R18 (fake models at normal
    speed): it takes about 4–5 s for the burst and ~12 s for the sustained
    phase."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    client = open_client(stack=_normal_load_stack())
    body = {"query": QUERY}

    # Phase 1: one-shot burst of `max_in_flight` (4) concurrent requests.
    burst = _post_many(client, body, 4)
    _assert_no_cap_fallbacks(caplog, burst)

    # Phase 2 (sustained variant, amendment 2026-11-30): keep `max_in_flight`
    # requests in flight for about 12 requests total — a new request starts
    # as each finishes (four workers, three posts each). `threading.Lock` is
    # not FIFO, so the one-shot burst cannot show starvation; this can.
    caplog.clear()
    errors: list[BaseException] = []
    results: list[Any] = []
    lock = threading.Lock()
    barrier = threading.Barrier(4)

    def worker() -> None:
        try:
            barrier.wait(10)
            for _ in range(3):
                results.append(client.post("/v1/answer", json=body))
        except BaseException as exc:  # noqa: BLE001 - reported below
            with lock:
                errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
        assert not thread.is_alive()
    assert errors == []
    assert len(results) == 12
    logs = _answer_logs(caplog)
    for response in results:
        assert response.status_code == 200, response.text
        line = logs[response.headers["X-Request-ID"]]
        assert "inference" not in line["embed"], line
        assert "inference" not in line["rerank"], line
        assert line["fallback_reason"] is None, line
