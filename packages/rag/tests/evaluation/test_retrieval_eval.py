"""Retrieval evaluation runner tests (Spec 006 R4, R5, R7).

Injected index, retriever and embedder on in-memory Qdrant. No model, no Docker,
nothing written outside tmp_path.
"""

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from qdrant_client import QdrantClient
from retrieval.test_retriever import guest, make_payload
from way2australia_rag.evaluation.errors import EvaluationConfigurationError
from way2australia_rag.evaluation.models import (
    GoldenCase,
    LoadedSuite,
    SuiteManifest,
    UnanswerableCase,
)
from way2australia_rag.evaluation.results import write_document
from way2australia_rag.evaluation.retrieval_eval import run_retrieval_evaluation
from way2australia_rag.ingestion.chunking import HeadingChunker
from way2australia_rag.ingestion.embedding import FakeEmbedder
from way2australia_rag.ingestion.identity import point_id
from way2australia_rag.ingestion.settings import build_index_settings
from way2australia_rag.ingestion.store import IndexPoint, QdrantIndexStore
from way2australia_rag.retrieval.access import build_access_filter
from way2australia_rag.retrieval.base import Strategy
from way2australia_rag.retrieval.errors import RetrievalConfigurationError
from way2australia_rag.retrieval.identity import IndexIdentity
from way2australia_rag.retrieval.index import DenseIndex
from way2australia_rag.retrieval.metrics import (
    dedupe_documents,
    hit_rate_at_k,
    recall_at_k,
    reciprocal_rank,
)
from way2australia_rag.retrieval.models import RetrievedChunk
from way2australia_rag.retrieval.retriever import DenseRetriever
from way2australia_rag.retrieval.strategy import load_retrieval_config

RETRIEVAL_CONFIG = load_retrieval_config(REPO_ROOT / "config/retrieval.yaml")

pytestmark = pytest.mark.filterwarnings(
    "ignore:Payload indexes have no effect:UserWarning"
)

BASE, VERSION = "way2australia", "idx-v1"
SECRET_QUERY = "SECRET-QUERY text number 3"
SECRET_CHUNK = "SECRET-CHUNK body"
AUTH = {f"doc_{i}": ("naati" if i % 2 else "owner_approved") for i in range(8)}


class RealStub(FakeEmbedder):
    """Same vectors as the fake embedder, but reports itself as a real model."""

    def __init__(self) -> None:
        super().__init__()
        self.info = self.info.model_copy(update={"is_fake": False})


def build(embedder: FakeEmbedder | None = None, count: int = 8):  # noqa: ANN201
    emb = embedder or RealStub()
    client = QdrantClient(":memory:")
    store = QdrantIndexStore(client, BASE, VERSION)
    store.ensure_collection(build_index_settings(VERSION, emb.info, HeadingChunker()))
    for i in range(count):
        text = f"{SECRET_CHUNK} {i}"
        payload = make_payload(f"doc_{i}", text)
        store.replace_document(
            f"doc_{i}",
            [
                IndexPoint(
                    point_id=point_id(f"doc_{i}", "main", 0),
                    vector=emb.embed_documents([text])[0],
                    payload=payload,
                )
            ],
        )
    index = DenseIndex.open(client, BASE, VERSION, emb.info)
    return index, emb, DenseRetriever(index, emb)


def golden(i: int, relevant: list[str], lang: str = "en", **extra: Any) -> GoldenCase:
    fields: dict[str, Any] = {
        "case_id": f"g{i:03d}",
        "case_version": 1,
        "status": "active",
        "query": SECRET_QUERY if i == 3 else f"golden query {i}",
        "answerable": True,
        "relevant_document_ids": relevant,
        "query_language": lang,
        "category": "business",
    }
    fields.update(extra)
    return GoldenCase(**fields)


def suite_of(goldens: list[GoldenCase], status: str = "active", **kw: Any):  # noqa: ANN202
    return LoadedSuite(
        manifest=SuiteManifest(
            evaluation_suite_id="s", version=2, datasets=[], status=status
        ),
        goldens=goldens,
        **kw,
    )


def chunks_per_document_dense(index) -> dict[str, int]:  # noqa: ANN001
    tallies: Counter[str] = Counter()
    for _point, document_id, _version, _hash in index.chunk_identities():
        tallies[document_id] += 1
    return dict(tallies)


def default_eval_extras(index, **over: Any) -> dict[str, Any]:  # noqa: ANN001
    extras: dict[str, Any] = {
        "retrieval_depth": RETRIEVAL_CONFIG.fusion.candidate_depth,
        "chunks_per_document": chunks_per_document_dense(index),
        "ingestion_config": {"path": "config/ingestion.yaml", "sha256": "0" * 64},
        "lexical": None,
    }
    extras.update(over)
    return extras


def run(index, emb, retriever, suite, **over):  # noqa: ANN001, ANN003, ANN201
    args: dict[str, Any] = {
        "retriever": retriever,
        "identity": IndexIdentity.from_dense(index),
        "document_count": index.document_count(build_access_filter(guest())),
        "index_settings": index.settings,
        "embedder": emb,
        "access": guest(),
        "suite": suite,
        "release_id": "seed-v1",
        "top_k": 5,
        "authorities": AUTH,
        "registry_languages": ["en", "x1"],
        "repo_root": REPO_ROOT,
        **default_eval_extras(index, **over),
    }
    return run_retrieval_evaluation(**args)


def basic_suite() -> LoadedSuite:
    return suite_of(
        [
            golden(1, ["doc_1"]),
            golden(2, ["doc_2", "doc_3"], lang="mixed"),
            golden(3, ["doc_9"]),
            golden(4, ["doc_4"], status="deprecated"),
        ]
    )


def test_field_set_is_a_superset_of_the_1_0_keys() -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, basic_suite())
    one_zero = (
        "schema_version created_at git_commit git_dirty evaluation_suite_id "
        "evaluation_suite_version declared_knowledge_release_id "
        "release_snapshot_verified collection index_version index_settings "
        "retrieval_strategy top_k device embedder_is_fake case_count "
        "excluded_case_count document_count random_hit_rate_at_k "
        "random_hit_rate_formula metrics latency_ms cases notes kind"
    ).split()
    for key in one_zero:
        assert key in doc, key
    for key in (
        "evaluation_suite",
        "absent_query_languages",
        "section_level",
        "small_sample_threshold",
    ):
        assert key in doc, key
    assert doc["schema_version"] == "2.5" and doc["kind"] == "retrieval_evaluation"
    assert doc["case_count"] == 3 and doc["excluded_case_count"] == 1
    assert doc["evaluation_suite"]["excluded_by_status"]["golden_answerable"] == {
        "deprecated": 1
    }
    assert doc["evaluation_suite"]["cases_by_type"]["golden_answerable"] == 4
    assert doc["metrics"]["overall"]["small_sample"] is True
    assert doc["absent_query_languages"] == ["x1"]
    assert doc["section_level"]["measurable_cases"] == 0
    assert doc["latency_ms"]["measured_cases"] == 3
    case = doc["cases"][0]
    assert {"source_authority", "top1_score", "latency_ms"} <= set(case)
    assert doc["embedder_is_fake"] is False


def test_source_authority_slices_are_disjoint() -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, basic_suite())
    sliced = doc["metrics"]["by_source_authority"]
    assert sum(v["n"] for v in sliced.values()) == 3
    assert "naati+owner_approved" in sliced  # g002: doc_2 + doc_3


def test_no_query_chunk_text_or_absolute_path(tmp_path: Path) -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, basic_suite())
    out = tmp_path / "r.json"
    write_document(out, doc)
    text = out.read_text()
    assert "SECRET-QUERY" not in text and "SECRET-CHUNK" not in text
    assert "golden query" not in text
    assert str(REPO_ROOT) not in text and str(tmp_path) not in text
    assert not re.search(r'"/[A-Za-z]', text)
    assert json.loads(text)["kind"] == "retrieval_evaluation"


def test_fake_embedder_refused() -> None:
    index, _, retriever = build()
    with pytest.raises(EvaluationConfigurationError, match="fake"):
        run(index, FakeEmbedder(), retriever, basic_suite())


def test_fake_index_refused() -> None:
    fake = FakeEmbedder()
    index, _, retriever = build(fake)
    assert index.settings.embedder_is_fake is True
    with pytest.raises(EvaluationConfigurationError, match="fake embedder"):
        run(index, RealStub(), retriever, basic_suite())


@pytest.mark.parametrize("status", ["draft", "deprecated", "replaced", ""])
def test_non_active_suite_refused(status: str) -> None:
    index, emb, retriever = build()
    suite = suite_of([golden(1, ["doc_1"])], status=status)
    with pytest.raises(EvaluationConfigurationError, match="only an active suite"):
        run(index, emb, retriever, suite)


def test_active_golden_without_relevant_documents_is_refused() -> None:
    index, emb, retriever = build()
    suite = suite_of([golden(1, [])])
    with pytest.raises(EvaluationConfigurationError, match="validate-evaluation"):
        run(index, emb, retriever, suite)


def test_no_active_golden_cases_refused() -> None:
    index, emb, retriever = build()
    suite = suite_of([golden(1, ["doc_1"], status="suggested")])
    with pytest.raises(EvaluationConfigurationError, match="no active golden"):
        run(index, emb, retriever, suite)


def test_default_collection_is_accepted_and_recorded() -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, basic_suite())
    assert doc["collection"] == "way2australia-idx-v1"
    assert doc["index_version"] == "idx-v1"


def test_existing_output_is_never_overwritten(tmp_path: Path) -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, basic_suite())
    out = tmp_path / "r.json"
    out.write_text("keep")
    with pytest.raises(RetrievalConfigurationError, match="already exists"):
        write_document(out, doc)
    assert out.read_text() == "keep"


def test_failed_write_removes_partial_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, basic_suite())
    out = tmp_path / "r.json"
    real_open = Path.open

    class Failing:
        def __init__(self, handle):  # noqa: ANN001, ANN204
            self._h = handle

        def __enter__(self):  # noqa: ANN204
            return self

        def __exit__(self, *a):  # noqa: ANN002, ANN204
            self._h.close()

        def write(self, text: str) -> None:
            self._h.write(text[:5])
            raise OSError("disk full")

    def fake_open(self, *a, **k):  # noqa: ANN001, ANN002, ANN003, ANN202
        handle = real_open(self, *a, **k)
        return Failing(handle) if self == out else handle

    monkeypatch.setattr(Path, "open", fake_open)
    with pytest.raises(RetrievalConfigurationError, match="could not write"):
        write_document(out, doc)
    assert not out.exists()


def test_g004_note_only_while_both_cases_are_active() -> None:
    index, emb, retriever = build()

    def unanswerable(status: str) -> UnanswerableCase:
        return UnanswerableCase(
            case_id="u001", case_version=1, status=status, query="q",
            answerable=False, expected_behavior="refuse",
        )  # fmt: skip

    both = suite_of(
        [golden(4, ["doc_1"], case_id="g004")], unanswerable=[unanswerable("active")]
    )
    notes = " ".join(run(index, emb, retriever, both)["notes"])
    assert "g004 overlaps unanswerable u001" in notes
    resolved = suite_of(
        [golden(4, ["doc_1"], case_id="g004")],
        unanswerable=[unanswerable("deprecated")],
    )
    assert "g004" not in " ".join(run(index, emb, retriever, resolved)["notes"])
    required = " ".join(run(index, emb, retriever, both)["notes"])
    assert "optimistic" in required and "1/1" in required
    assert "single chunk" in required and "several relevant" in required


def test_case_access_context_never_widens_access() -> None:
    """A case's own access_context is ignored: every search uses the one
    server-resolved guest filter."""
    index, emb, retriever = build()
    seen: list[Any] = []
    original = index.search

    def spy(vector, query_filter, limit):  # noqa: ANN001, ANN202
        seen.append(query_filter)
        return original(vector, query_filter, limit)

    index.search = spy  # type: ignore[method-assign]
    hostile = [
        {"role": "admin", "tenant_id": "other"},
        {"role": "staff", "tenant_id": "way2australia", "access_scope": "staff"},
        None,
    ]
    suite = suite_of(
        [golden(i, [f"doc_{i}"], access_context=ctx) for i, ctx in enumerate(hostile)]
    )
    run(index, emb, retriever, suite)
    expected = build_access_filter(guest())
    assert len(seen) == len(hostile) + 1  # + the warm-up query
    assert all(f == expected for f in seen)


SECRET_UNANSWERABLE = "UNANSWERABLE-SECRET-QUERY"


def unanswerable(i: int, status: str = "active") -> UnanswerableCase:
    return UnanswerableCase(
        case_id=f"u{i:03d}",
        case_version=3,
        status=status,
        query=f"{SECRET_UNANSWERABLE} {i}",
        answerable=False,
        expected_behavior="refuse",
    )


def suite_with_unanswerable() -> LoadedSuite:
    return suite_of(
        [golden(1, ["doc_1"]), golden(2, ["doc_2"])],
        unanswerable=[unanswerable(1), unanswerable(2), unanswerable(3, "deprecated")],
    )


def test_unanswerable_block_is_marked_not_evaluable() -> None:
    index, emb, retriever = build()
    block = run(index, emb, retriever, suite_with_unanswerable())["unanswerable"]
    assert block["status"] == "not_evaluable_before_generation"
    # Spec 015 R7: unanswerable cases are now owned by eval-generation.
    assert block["owner"] == "eval-generation"
    assert block["n"] == 2  # the deprecated case is not run
    assert [c["case_id"] for c in block["cases"]] == ["u001", "u002"]
    assert all(c["case_version"] == 3 for c in block["cases"])
    assert all(isinstance(c["top1_score"], float) for c in block["cases"])
    forbidden = {"hit", "pass", "passed", "refused", "threshold", "recall"}
    assert not forbidden & set(block) and not forbidden & set(block["cases"][0])


def test_unanswerable_block_present_with_zero_cases() -> None:
    index, emb, retriever = build()
    block = run(index, emb, retriever, basic_suite())["unanswerable"]
    assert block["n"] == 0 and block["cases"] == []
    assert block["top1_score"] == {"min": None, "p50": None, "p95": None, "max": None}


def test_score_distribution_on_synthetic_scores() -> None:
    from way2australia_rag.evaluation.retrieval_eval import score_distribution

    scores = [0.1 * i for i in range(1, 11)]
    assert score_distribution(scores) == {
        "min": 0.1,
        "p50": 0.5,
        "p95": 1.0,
        "max": 1.0,
    }
    assert score_distribution([None, 0.25]) == {
        "min": 0.25,
        "p50": 0.25,
        "p95": 0.25,
        "max": 0.25,
    }
    empty = {"min": None, "p50": None, "p95": None, "max": None}
    assert score_distribution([]) == empty


def test_distributions_match_the_case_rows() -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, suite_with_unanswerable())
    block = doc["unanswerable"]
    golden_scores = [c["top1_score"] for c in doc["cases"]]
    assert block["golden_top1_score"]["min"] == min(golden_scores)
    assert block["golden_top1_score"]["max"] == max(golden_scores)
    scores = [c["top1_score"] for c in block["cases"]]
    assert block["top1_score"]["min"] == min(scores)
    assert block["top1_score"]["max"] == max(scores)


def test_unanswerable_latency_is_excluded_from_p50_p95() -> None:
    index, emb, retriever = build()

    class Slow:
        strategy = Strategy.DENSE

        def retrieve(self, query, access, top_k, *, lote=None):  # noqa: ANN001, ANN202, ARG002
            result = retriever.retrieve(query, access, top_k, lote=lote)
            if SECRET_UNANSWERABLE in query:
                return result.model_copy(update={"latency_ms": 99999.0})
            return result

    doc = run(index, emb, Slow(), suite_with_unanswerable())
    assert doc["latency_ms"]["p95"] < 99999.0
    assert doc["latency_ms"]["measured_cases"] == 2
    assert all(c["latency_ms"] < 99999.0 for c in doc["cases"])
    assert "latency_ms" not in doc["unanswerable"]["cases"][0]


def test_unanswerable_runs_with_the_server_access_only() -> None:
    index, emb, retriever = build()
    seen: list[Any] = []
    original = index.search

    def spy(vector, query_filter, limit):  # noqa: ANN001, ANN202
        seen.append(query_filter)
        return original(vector, query_filter, limit)

    index.search = spy  # type: ignore[method-assign]
    suite = suite_of(
        [golden(1, ["doc_1"])],
        unanswerable=[
            UnanswerableCase(
                case_id="u001",
                case_version=1,
                status="active",
                query="x",
                answerable=False,
                expected_behavior="refuse",
                access_context={"role": "admin", "tenant_id": "other"},
            )
        ],
    )
    run(index, emb, retriever, suite)
    expected = build_access_filter(guest())
    assert len(seen) == 3 and all(f == expected for f in seen)


def test_no_unanswerable_query_text_in_the_document(tmp_path: Path) -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, suite_with_unanswerable())
    out = tmp_path / "r.json"
    write_document(out, doc)
    assert SECRET_UNANSWERABLE not in out.read_text()


# ---- Spec 008 R8: result 2.2, served strategy and fallback --------------------


class Scripted:
    """A hybrid-requesting retriever whose served path is scripted per call."""

    strategy = Strategy.HYBRID

    def __init__(self, inner, serve):  # noqa: ANN001
        self._inner = inner
        self._serve = serve  # call index -> reason or None
        self.calls = 0

    def retrieve(self, query, access, top_k, *, lote=None):  # noqa: ANN001, ANN202, ARG002
        result = self._inner.retrieve(query, access, top_k)
        reason = self._serve(self.calls)
        self.calls += 1
        if reason is None:
            return result.model_copy(
                update={
                    "strategy": "hybrid",
                    "score_kind": "rrf",
                    "requested_strategy": "hybrid",
                }
            )
        return result.model_copy(
            update={
                "strategy": "bm25",
                "score_kind": "bm25",
                "requested_strategy": "hybrid",
                "fallback_reason": reason,
                "latency_ms": 5.0,
            }
        )


def fusion_config():  # noqa: ANN202
    from way2australia_rag.retrieval.strategy import load_retrieval_config

    return load_retrieval_config(REPO_ROOT / "config/retrieval.yaml").fusion


class _LexicalStub:
    def __init__(self, settings):  # noqa: ANN001
        self.settings = settings


def scripted_run(serve, *, standalone: bool = False, **over):  # noqa: ANN001, ANN003, ANN202
    index, emb, inner = build()
    identity = IndexIdentity.from_dense(index)
    extra: dict[str, Any] = {"fusion": fusion_config()}
    if standalone:
        identity = identity.model_copy(update={"source": "lexical_file"})
        extra["index_settings"] = None
        extra["lexical"] = _LexicalStub(index.settings)
    extra.update(over)
    return run(
        index,
        emb,
        Scripted(inner, serve),
        suite_with_unanswerable(),
        identity=identity,
        **extra,
    )


def test_2_3_keys_on_a_plain_run() -> None:
    index, emb, retriever = build()
    doc = run(index, emb, retriever, suite_with_unanswerable())
    assert doc["schema_version"] == "2.5"
    assert doc["lote"] is None
    assert doc["metric_unit"] == "distinct_documents"
    assert doc["retrieval_depth"] == RETRIEVAL_CONFIG.fusion.candidate_depth
    assert doc["chunk_stats"]["max_chunks_per_document"] == 1
    assert set(doc["chunker"]) == {"name", "version", "params", "tokenizer"}
    assert set(doc["ingestion_config"]) == {"path", "sha256"}
    assert doc["requested_strategy"] == doc["retrieval_strategy"] == "dense"
    assert doc["served_strategies"] == ["dense"]
    assert doc["fallback_counts"] == {} and doc["warmup_fallback_reason"] is None
    assert doc["qdrant_timeouts"] is None  # not passed by this caller
    assert doc["dense_identity"]["collection"] == doc["collection"]
    assert doc["index_settings"] is not None
    assert doc["latency_ms"]["by_served_path"]["dense"]["n"] == doc["case_count"]
    assert doc["unanswerable"]["served_strategies"] == ["dense"]


def test_result_2_4_records_resolved_lote_code() -> None:
    from way2australia_rag.retrieval.applicability import ResolvedLote

    index, emb, retriever = build()
    doc = run(index, emb, retriever, basic_suite(), lote=ResolvedLote(code="ml"))
    assert doc["lote"] == "ml"


def test_fully_fallback_run_has_one_path_and_top_level_values() -> None:
    doc = scripted_run(lambda _i: "qdrant_unavailable", standalone=True)
    assert doc["requested_strategy"] == "hybrid"
    assert doc["served_strategies"] == ["bm25"]
    assert doc["retrieval_strategy"] == "bm25" and doc["score_kind"] == "bm25"
    assert doc["index_settings"] is None
    assert doc["dense_identity"]["source"] == "lexical_file"
    total = doc["case_count"] + doc["unanswerable"]["n"]
    assert doc["fallback_counts"] == {"qdrant_unavailable": total}
    assert doc["warmup_fallback_reason"] == "qdrant_unavailable"
    assert doc["fusion"] is None  # nothing was served by hybrid
    paths = doc["latency_ms"]["by_served_path"]
    assert list(paths) == ["bm25+fallback:qdrant_unavailable"]
    assert doc["latency_ms"]["p50"] == paths[next(iter(paths))]["p50"] == 5.0
    for row in doc["cases"]:
        assert row["served_strategy"] == "bm25"
        assert row["fallback_reason"] == "qdrant_unavailable"
        assert row["leg_ranks"]["dense"] is None
    assert doc["unanswerable"]["score_kind"] == "bm25"
    assert doc["unanswerable"]["top1_score"] is not None


def test_mixed_run_nulls_the_single_values_and_keeps_two_paths() -> None:
    # warm-up is call 0; fall back on the first measured golden only
    doc = scripted_run(lambda i: "qdrant_timeout" if i == 1 else None)
    assert doc["served_strategies"] == ["bm25", "hybrid"]
    assert doc["retrieval_strategy"] is None and doc["score_kind"] is None
    assert doc["fallback_counts"] == {"qdrant_timeout": 1}
    assert doc["warmup_fallback_reason"] is None
    assert doc["fusion"] is not None  # some case was served by hybrid
    assert len(doc["latency_ms"]["by_served_path"]) == 2
    assert doc["latency_ms"]["p50"] is None and doc["latency_ms"]["p95"] is None
    unanswerable = doc["unanswerable"]
    assert unanswerable["score_kind"] is None
    assert unanswerable["top1_score"] is None
    assert unanswerable["golden_top1_score"] is None
    assert unanswerable["cases"]  # rows are kept
    assert [c["served_strategy"] for c in doc["cases"]][0] == "bm25"
    assert doc["metrics"]["overall"]["n"] == doc["case_count"]  # all cases counted


@pytest.mark.parametrize("strategy", [Strategy.DENSE, Strategy.HYBRID])
def test_index_settings_none_is_refused_when_qdrant_served(strategy: Strategy) -> None:
    index, emb, retriever = build()
    if strategy == Strategy.HYBRID:
        retriever = Scripted(retriever, lambda _i: None)
    with pytest.raises(EvaluationConfigurationError, match="index_settings"):
        run(
            index,
            emb,
            retriever,
            basic_suite(),
            index_settings=None,
            fusion=fusion_config(),
        )


def test_index_settings_none_is_accepted_for_standalone_bm25_and_open_fallback() -> (
    None
):
    index, emb, inner = build()

    class Bm25Only:
        strategy = Strategy.BM25

        def retrieve(self, query, access, top_k, *, lote=None):  # noqa: ANN001, ANN202, ARG002
            return inner.retrieve(query, access, top_k).model_copy(
                update={
                    "strategy": "bm25",
                    "score_kind": "bm25",
                    "requested_strategy": "bm25",
                }
            )

    doc = run(
        index,
        emb,
        Bm25Only(),
        basic_suite(),
        index_settings=None,
        embedder=None,
        lexical=_LexicalStub(index.settings),
    )
    assert doc["index_settings"] is None and doc["retrieval_strategy"] == "bm25"
    fallback = scripted_run(lambda _i: "qdrant_unavailable", standalone=True)
    assert fallback["index_settings"] is None  # hybrid open-time fallback
    assert fallback["chunker"]["name"] == "heading"


# ---- Spec 009 R7: distinct-document metrics -----------------------------------


def test_depth_check_boundary() -> None:
    from way2australia_rag.evaluation.retrieval_eval import require_retrieval_depth

    chunks = {"doc_a": 4}
    require_retrieval_depth(k=5, retrieval_depth=17, chunks_per_document=chunks)
    with pytest.raises(EvaluationConfigurationError) as info:
        require_retrieval_depth(k=5, retrieval_depth=16, chunks_per_document=chunks)
    message = str(info.value)
    assert "max_chunks_per_document=4" in message
    assert "required_depth=17" in message
    assert "retrieval_depth=16" in message


def _metric_chunk(rank: int, document_id: str, *, position: int = 0) -> RetrievedChunk:
    return RetrievedChunk(
        rank=rank,
        point_id=f"{document_id}-{position}",
        score=1.0 / rank,
        document_id=document_id,
        document_version=1,
        section_id="main",
        chunk_position=position,
        title="t",
        chunk_text="c",
        knowledge_domain="business",
        source_authority="owner_approved",
        source_type="faq",
        source_url=None,
        content_language="en",
        lote_languages=["*"],
    )


def _metrics_from_hits(
    hits: list[RetrievedChunk], relevant: set[str], *, k: int
) -> tuple[bool, float, float, list[str]]:
    distinct = dedupe_documents(hits)
    ranked = distinct[:k]
    return (
        hit_rate_at_k(ranked, relevant, k) == 1.0,
        recall_at_k(ranked, relevant, k),
        reciprocal_rank(ranked, relevant),
        ranked,
    )


def test_one_chunk_metrics_match_the_2_2_style() -> None:
    hits = [_metric_chunk(i + 1, f"doc_{i}") for i in range(8)]
    relevant = {"doc_2"}
    k = 5
    old_ranked = dedupe_documents(hits[:k])
    old = (
        hit_rate_at_k(old_ranked, relevant, k) == 1.0,
        recall_at_k(old_ranked, relevant, k),
        reciprocal_rank(old_ranked, relevant),
        old_ranked,
    )
    new = _metrics_from_hits(hits, relevant, k=k)
    assert old == new


def test_multi_chunk_document_found_when_second_chunk_ranks_six() -> None:
    hits = [
        _metric_chunk(1, "doc_0"),
        _metric_chunk(2, "doc_t", position=0),
        _metric_chunk(3, "doc_1"),
        _metric_chunk(4, "doc_2"),
        _metric_chunk(5, "doc_3"),
        _metric_chunk(6, "doc_t", position=1),
    ]
    hit, _recall, rr, ranked = _metrics_from_hits(hits, {"doc_t"}, k=5)
    assert hit is True and rr == 0.5 and ranked.index("doc_t") == 1


def test_distinct_rank_beyond_k_gives_zero_reciprocal_rank() -> None:
    hits = [_metric_chunk(i + 1, f"doc_{i}") for i in range(7)]
    _hit, _recall, rr, _ranked = _metrics_from_hits(hits, {"doc_6"}, k=5)
    assert rr == 0.0


def _cosine_to_query(emb: FakeEmbedder, query: str, text: str) -> float:
    q = emb.embed_query(query)
    v = emb.embed_documents([text])[0]
    return sum(a * b for a, b in zip(q, v, strict=True))


def _text_with_score_below(emb: FakeEmbedder, query: str, ceiling: float) -> str:
    for n in range(300_000):
        text = f"e2e-fill-{ceiling:.8f}-{n}"
        if _cosine_to_query(emb, query, text) < ceiling:
            return text
    raise AssertionError("could not find filler text below the score ceiling")


def test_run_retrieval_evaluation_on_multi_chunk_recursive_index() -> None:
    from way2australia_core.documents import KnowledgeDocument
    from way2australia_rag.ingestion.recursive import RecursiveChunker
    from way2australia_rag.ingestion.tokenization import FakeTokenizer

    tokenizer = FakeTokenizer()
    chunker = RecursiveChunker(
        target_tokens=32,
        overlap_tokens=4,
        context_prefix="title",
        tokenizer=tokenizer,
    )
    target_id = "doc_t"
    chunks = chunker.chunk(
        KnowledgeDocument.model_validate(
            {
                "document_id": target_id,
                "document_version": 1,
                "title": "T",
                "tenant_id": "way2australia",
                "knowledge_domain": "business",
                "access_scope": "public",
                "content_language": "en",
                "language_scope": "global",
                "lote_languages": ("*",),
                "source_authority": "owner_approved",
                "source_type": "faq",
                "approval_status": "approved",
                "lifecycle_status": "active",
                "introduced_in_release": "r1",
                "retrieval_enabled": True,
                "synthetic": False,
                "content_hash": "1" * 64,
                "content": "word " * 30,
            }
        )
    )
    assert len(chunks) > 1

    eval_base, eval_version = "w2a-t009-eval", "idx-v1"
    emb = RealStub()
    depth = RETRIEVAL_CONFIG.fusion.candidate_depth
    target_query: str | None = None
    filler_texts: list[str] | None = None

    for qn in range(30_000):
        query = f"e2e-multi-chunk-query-{qn}"
        scores = [_cosine_to_query(emb, query, chunk.text) for chunk in chunks]
        if len({round(s, 8) for s in scores}) < len(scores):
            continue
        high = max(scores)
        mid = sorted(scores)[len(scores) // 2]
        try:
            fillers = [
                _text_with_score_below(emb, query, high + 0.05),
                _text_with_score_below(emb, query, scores[0] + 1e-5),
                _text_with_score_below(emb, query, mid),
                _text_with_score_below(emb, query, mid - 1e-5),
                _text_with_score_below(emb, query, scores[1] - 1e-5),
                _text_with_score_below(emb, query, min(scores) - 1e-4),
            ]
        except AssertionError:
            continue

        client = QdrantClient(":memory:")
        store = QdrantIndexStore(client, eval_base, eval_version)
        settings = build_index_settings(eval_version, emb.info, chunker)
        store.ensure_collection(settings)
        store.replace_document(
            target_id,
            [
                IndexPoint(
                    point_id=point_id(target_id, chunk.section_id, chunk.position),
                    vector=emb.embed_documents([chunk.text])[0],
                    payload=make_payload(
                        target_id,
                        chunk.text,
                        section_id=chunk.section_id,
                        chunk_position=chunk.position,
                    ),
                )
                for chunk in chunks
            ],
        )
        for i, text in enumerate(fillers):
            filler = f"doc_{i}"
            store.replace_document(
                filler,
                [
                    IndexPoint(
                        point_id=point_id(filler, "main", 0),
                        vector=emb.embed_documents([text])[0],
                        payload=make_payload(filler, text),
                    )
                ],
            )
        index = DenseIndex.open(client, eval_base, eval_version, emb.info)
        retriever = DenseRetriever(index, emb)
        probe = retriever.retrieve(query, guest(), depth)
        top5 = probe.hits[:5]
        if probe.hits[0].document_id != "doc_0":
            continue
        target_chunks_in_top5 = sum(1 for hit in top5 if hit.document_id == target_id)
        if target_chunks_in_top5 < 2:
            continue
        target_query = query
        filler_texts = fillers
        break

    assert target_query is not None and filler_texts is not None

    client = QdrantClient(":memory:")
    store = QdrantIndexStore(client, eval_base, eval_version)
    settings = build_index_settings(eval_version, emb.info, chunker)
    store.ensure_collection(settings)
    store.replace_document(
        target_id,
        [
            IndexPoint(
                point_id=point_id(target_id, chunk.section_id, chunk.position),
                vector=emb.embed_documents([chunk.text])[0],
                payload=make_payload(
                    target_id,
                    chunk.text,
                    section_id=chunk.section_id,
                    chunk_position=chunk.position,
                ),
            )
            for chunk in chunks
        ],
    )
    for i, text in enumerate(filler_texts):
        filler = f"doc_{i}"
        store.replace_document(
            filler,
            [
                IndexPoint(
                    point_id=point_id(filler, "main", 0),
                    vector=emb.embed_documents([text])[0],
                    payload=make_payload(filler, text),
                )
            ],
        )
    index = DenseIndex.open(client, eval_base, eval_version, emb.info)
    chunks_per_document = chunks_per_document_dense(index)
    assert chunks_per_document[target_id] > 1
    retriever = DenseRetriever(index, emb)

    suite = suite_of(
        [
            GoldenCase(
                case_id="g001",
                case_version=1,
                status="active",
                query=target_query,
                answerable=True,
                relevant_document_ids=[target_id],
                query_language="en",
                category="business",
            )
        ]
    )
    doc = run(
        index,
        emb,
        retriever,
        suite,
        identity=IndexIdentity.from_dense(index),
        chunks_per_document=chunks_per_document,
    )
    case = doc["cases"][0]
    assert case["hit"] is True
    assert case["reciprocal_rank"] == pytest.approx(0.5)
    ranked = case["ranked_document_ids"]
    assert len(ranked) == len(set(ranked))
    assert ranked.index(target_id) == 1
    assert doc["chunk_stats"]["max_chunks_per_document"] > 1
    assert doc["chunk_stats"]["chunk_count"] == sum(chunks_per_document.values())
    assert doc["chunker"]["name"] == "recursive"
    assert doc["metric_unit"] == "distinct_documents"
