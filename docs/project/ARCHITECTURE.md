# Architecture

## Repository boundaries

Target repository shape:

```text
apps/
  api/
  web/

packages/
  rag/
  core/
  observability/

knowledge/
sources/
evaluation/
tests/
config/
experiments/
analytics/
prompts/
docs/
infra/
```

Future agent folders are intentionally not created in the current phase.

## Responsibility boundaries

### `apps/api`
FastAPI application layer (HTTP concerns only; Spec 013):
- routes: `GET /health` (liveness), `GET /ready` (readiness), `POST /v1/answer`;
- request and response models: `AnswerRequest` and the public `AnswerContract` 1.0 with its own enums and the one `to_contract` mapping (D096);
- middleware: server request ID, body-size limit (D097);
- error handlers and error bodies (422 without input echo, 500 with request ID only, 503 with `Retry-After`);
- the answer slot pool (concurrency cap) and the answer log line;
- settings (`repo_root`, `serving_config`, `W2A_API_FAKE`) and the two-phase startup lifespan that wires the serving stack.

Routes stay thin: the answer route validates, takes a slot, resolves guest access on the server, leases the stack and calls `AnswerService`. Serving lifecycle code that a later worker could reuse (config, locks, readiness, stack holder) lives in `packages/rag/.../serving/`, not in `apps/api`.

### `apps/web`
Next.js/TypeScript frontend:
- recruiter-facing assistant;
- RAG Lab;
- engineering views.

### `packages/rag`
Reusable RAG capability:
- document repositories;
- ingestion;
- chunking;
- embeddings;
- retrieval;
- sparse retrieval;
- fusion;
- reranking;
- query transformation;
- context construction;
- grounded generation;
- citation validation;
- reliability/fallbacks.

### `packages/core`
Shared application/domain concepts:
- document models;
- access context;
- language context;
- roles/scopes;
- common errors/config types.

### `packages/observability`
Shared tracing/logging/metrics helpers where useful.

## DocumentRepository

RAG ingestion must depend on an abstraction conceptually like:

```python
class DocumentRepository(Protocol):
    async def get_document(
        self,
        document_id: str,
        version: int | None = None,
    ) -> KnowledgeDocument:
        ...

    async def list_documents(
        self,
        status: str = "active",
    ) -> list[KnowledgeDocument]:
        ...
```

### Phase 1
`LocalDocumentRepository`
→ reads approved local seed knowledge.

### Phase 2
`S3DocumentRepository`
→ reads immutable/versioned source documents outside application code.

The RAG pipeline must not need redesign when storage changes.

## Knowledge model

Documents should retain stable metadata such as:
- `document_id`;
- `document_version`;
- `tenant_id`;
- `knowledge_domain`;
- `access_scope`;
- `language_scope`;
- `lote_languages`;
- `content_language`;
- `source_authority`;
- `approval_status`;
- `last_reviewed_at`;
- lifecycle status;
- release/version metadata.

Important rule:

**Authorization, language applicability, content language and query language are separate dimensions.**

## Source documents vs derived artifacts

Source documents are truth.

Derived artifacts:
- chunks;
- embeddings;
- sparse index entries;
- Qdrant points;
- preview indexes.

Derived artifacts must be reproducible from:
- source document version;
- chunker version/config;
- embedding model/version;
- retrieval/index configuration.

## Ingestion (Phase 1 baseline, Spec 004; chunking experiments Spec 009)

Batch pipeline in `packages/rag/src/way2australia_rag/ingestion/`, run by `make ingest` (`python -m way2australia_rag.ingestion.cli`). No HTTP route. Default production config (after Spec 009 T6): schema 1.1, `index_version` `idx-v2`, `recursive` v1 (128 tokens, 16 overlap, title prefix). Legacy heading index: `--config experiments/configs/chunking/heading-idx-v1.yaml`.

| Module | Role |
|---|---|
| `config.py`, `chunker_build.py` | `IngestionConfig` schema 1.0 (`heading` only) and 1.1 (discriminated `heading` / `structure` / `recursive` chunker union); `chunker_identity(config)` without loading a tokenizer; `build_chunker` after `build_tokenizer` |
| `tokenization.py`, `guard.py` | `ChunkTokenizer` (`BgeM3Tokenizer`, `FakeTokenizer`), `build_tokenizer`; `check_chunks` truncation guard (D065) |
| `chunking.py`, `structure.py`, `recursive.py` | `Chunker` Protocol with `ChunkerIdentity`; `HeadingChunker` (`heading` v1, unchanged output), `StructureChunker`, `RecursiveChunker` |
| `embedding.py`, `bge_m3.py` | `Embedder` Protocol, deterministic `FakeEmbedder`, `BgeM3Embedder` (optional `bge-m3` extra, dense only) |
| `settings.py`, `payload.py`, `identity.py` | `IndexSettings` 1.1 (chunker fields; 1.0 upgraded in memory), mismatch comparison, 17-field `PointPayload`, UUIDv5 `point_id` under `INGESTION_NAMESPACE` |
| `store.py` | `QdrantIndexStore`: collection `<QDRANT_COLLECTION_BASE>-<index_version>` with a named `dense` vector and keyword payload indexes; companion `<collection>-settings` collection holding the recorded settings |
| `service.py` | `IngestionService.run()` → `RunReport`; per-document try covers chunk, guard, embed (wrong vector count refused) |
| `cli.py` | wiring, `--config`, summary, exit codes 0/1/2 |

Data flow:

```text
config/ingestion.yaml (or --config) + environment
  ↓
build_embedder, build_tokenizer, build_chunker
  ↓
ensure_collection (create, or refuse if recorded settings differ)
  ↓
list_eligible_documents(DocumentRepository, GUEST_PUBLIC_POLICY)   ← target state
  ↓
read_state() from Qdrant payloads                                 ← current state
  ↓
delete indexed document_ids not in the target
  ↓
per document (try): chunk → guard → expected point IDs → classify
  ↓
changed documents: embed (batch) → replace_document
  ↓
run summary
```

- Authorization is applied when choosing what to index: only documents that pass `GUEST_PUBLIC_POLICY` are chunked or embedded. The payload also carries `access_scope`, `tenant_id` and `owner_user_id` for retrieval-time filtering, separate from the language fields.
- Qdrant records what was indexed; there is no other state store. The index holds one version per `document_id`.
- Changing an index-defining setting means a new `index_version`, which gives a new collection; the store never deletes a collection.
- Decisions: D025–D030, D032, D064–D071.

## Retrieval (Phase 1 dense baseline, Spec 005; hybrid added by Spec 007; fallback by Spec 008; reranking by Spec 011)

Library code in `packages/rag/src/way2australia_rag/retrieval/` plus `languages.py` at the package root and the shared access types in `packages/core`. The HTTP server runs it through `serving/` (Spec 013, see "HTTP serving"). Developer CLIs run it: `make retrieve` (all strategies), `make index-lexical` and the legacy dense-only `make retrieval-baseline`.

| Module | Role |
|---|---|
| `core/access.py` | `Role`, frozen `AccessContext(role, tenant_id)` (blank tenant refused) |
| `access.py` | `guest_access`, `resolve_access` (the only role-to-policy mapping; guest returns `GUEST_PUBLIC_POLICY`), `ResolvedAccess`, `build_access_filter` (the only authorization filter builder), `check_hit` (fail-closed re-check) |
| `languages.py` (package root, not under `retrieval/`), `applicability.py` | `active_lote_codes`; `ResolvedLote`, `resolve_lote`, Qdrant/SQL applicability builders, `check_applicable` (`LanguageApplicabilityError`; orthogonal to access, D072) |
| `index.py` | `DenseIndex`: read-only binding to the collection and its `-settings` record; `search`, `document_count` |
| `retriever.py` | `DenseRetriever.retrieve(query, access, top_k, *, lote=None)` → `RetrievalResult` |
| `models.py`, `errors.py`, `text.py` | `RetrievedChunk`/`RetrievalResult`, error hierarchy, `safe_text` for printing payload text |
| `base.py`, `strategy.py` | `Strategy` (`dense`, `bm25`, `hybrid`), the `Retriever` Protocol (optional `lote` keyword), `RetrievalConfig` 1.3 (from `config/retrieval.yaml`, with `QdrantTimeouts`, `lexical.tokenizer` and `RerankConfig`, Spec 011) and `build_retriever`, the only place a strategy name becomes a retriever (`hybrid` is returned wrapped in `FallbackRetriever`; with a reranker, `FallbackRetriever(RerankingRetriever(HybridRetriever))`) |
| `bm25.py` | `BM25Retriever(identity, lexical)` over the lexical index; `build_sql_access_clause` (in `access.py`) is its authorization builder |
| `fusion.py`, `hybrid.py` | pure `rrf_fuse` and `HybridRetriever` (dense leg, then BM25 leg, at candidate depth); still fail closed |
| `errors.py`, `availability.py` | `RetrievalUnavailableError(reason)` and `FallbackReason`; `classify_qdrant_error` and `classify_model_error`, the one mapping per source (D057) |
| `qdrant_client.py` | `retrieval_client_factory`: the retrieval Qdrant client with the configured timeouts (D059) |
| `identity.py` | `IndexIdentity` (collection, `index_version`, embedder pair, fake flag, `source` `qdrant` or `lexical_file`) |
| `fallback.py` | `FallbackRetriever`: BM25 serves when the hybrid primary raises `RetrievalUnavailableError`, or when opening it did (D058) |
| `opening.py` | `open_retrieval(...) -> OpenedRetrieval` (the one wiring function for both CLIs: retriever, identity, `document_count`, `close`; with `rerank=True` it builds and loads the reranker once, D077; its `rerank` parameter defaults to off, so callers resolve the effective setting from `rerank.enabled`) and `open_standalone_lexical` (D060) |
| `reranking.py` | `RerankingRetriever` (Spec 011): top `rerank.depth` fused chunks, cross-encoder ordering, membership re-check, open/query skips (D076, D077) |
| `cli.py` | `make retrieve` (`--strategy`, `--rerank` / `--no-rerank` / `--reranker`) |
| `metrics.py`, `goldens.py`, `baseline.py`, `baseline_cli.py` | document-level metrics, read-only golden/suite/release loading, baseline runner and writer, `make retrieval-baseline` |

The lexical side lives in `packages/rag/src/way2australia_rag/lexical/` (Spec 007; settings 1.2 and freshness Spec 009): `tokenizer.py` (`TOKENIZERS`: `lexical-v1` unchanged output; `lexical-v2` adds Unicode-cited chillu sequence replacement before v1 steps; module-level `tokenize`/`query_terms` stay v1 aliases), `equivalents.py` (sequence table), `store.py` (SQLite FTS5 file: `chunks` with access columns, `lote_languages`, full payload, `chunk_terms` FTS5, settings 1.2 with `ChunkerIdentity`; 1.1 accepted without `--lote`; 1.0 refused), `build.py` (`production_entries`, atomic `build_lexical_index(..., tokenizer)`), `cli.py` (`make index-lexical`, `--tokenizer`, `--config`), and `freshness.py` (`verify_fresh` per D067). BM25 always queries with the tokenizer recorded in the file. Default tokenizer in `config/retrieval.yaml` is `lexical-v2` (D072). The file is a derived artifact, one per collection (or a second directory via `W2A_LEXICAL_INDEX_DIR`), bound to dense or to configuration plus the repository.

Query flow as built (dense strategy; `bm25` and `hybrid` described below):

```text
query text + environment (QDRANT_*, W2A_TENANT_ID) + config/ingestion.yaml
  ↓
load_runtime_settings            (empty tenant refused)
  ↓
build_embedder                   (missing bge-m3 extra exits 2 before any Qdrant call)
  ↓
Qdrant client → DenseIndex.open  (read-only; refuses a mismatched or missing index)
  ↓
resolve_access(guest_access(settings))  → ResolvedAccess(policy, tenant_id)
optional resolve_lote(CLI flag)         → ResolvedLote | None
  ↓
embed_query → Filter(must=[access, optional lote]) → query_points(dense, filter, limit=top_k)
  ↓
check_hit, then check_applicable when lote is set (authorization before applicability)
  ↓
RetrievalResult (hits sorted by score, document/section identity, header facts)
```

- Authorization: the filter is built from the server-resolved `ResolvedAccess` only (allowed `access_scope` values, server tenant, null `owner_user_id`) and is part of the Qdrant query, so unauthorized points never leave the store. The query text, the embedder and evaluation cases cannot change it. `check_hit` is a second line of defense. Future fallbacks must take the same `ResolvedAccess` and call `check_hit` (D035).
- Binding: the query embedder's model ID, revision, vector size, normalization and fake flag, plus `index_version`, must equal the recorded `IndexSettings`; chunker fields are not compared (D036).
- **Four language concepts (C4):** query language (evaluation slices only today), document `content_language`, CCL applicability (`lote_languages` / optional request `lote`), and authorization (`access_scope`, tenant, owner). Applicability filters run inside each leg when `lote` is set; omitted `lote` leaves behaviour unchanged. No query-language detection drives retrieval; script mix in results is reporting only.
- The baseline runner refuses a fake index without `--allow-fake`, uses one `ResolvedAccess` for every golden case (the case's `access_context` is ignored), computes document-level HitRate@k, Recall@k and MRR (overall, per `query_language`, per `category`), p50/p95 latency after an unmeasured warm-up, and the `min(1, k/N)` random expectation (D037).
- Decisions: D033–D041, D072 (applicability and tokenizers).

Hybrid retrieval (Spec 007, default strategy `hybrid` since D055):

```text
query → validate_request → ResolvedAccess (one, server-resolved); optional ResolvedLote
  dense leg:  embed_query → Qdrant filter (access + optional lote) → check_hit → check_applicable
  BM25 leg:   file tokenizer terms → FTS5 MATCH with SQL access AND lote clauses
              (WHERE before ORDER BY / LIMIT) → check_hit → check_applicable   (candidate_depth 50)
  → rrf_fuse (k 60, weights 1.0 / 1.0) → cut to top_k → RetrievalResult (score_kind rrf, leg ranks)
```

- Authorization is applied inside each leg's own query and re-checked per hit; fusion sees only authorized hits and fails closed (any leg error propagates; no single-leg fallback). An empty BM25 leg keeps the dense order.
- `dense` and `hybrid` build the embedder and open the dense index; `hybrid` also opens and binds the lexical file. `bm25` builds no embedder and no Qdrant client (Spec 008): it needs neither Qdrant nor the `bge-m3` extra, only the lexical file. See "Retrieval fallback" below.
- BM25 statistics (IDF, average document length) are computed over every row of a lexical file, including rows the access clause excludes. Today the production file holds only eligible public chunks (`production_entries` uses `GUEST_PUBLIC_POLICY`), so the statistics reveal nothing; only the security gate's temporary file holds forbidden rows. A future roles spec needs one lexical file per access scope, so that one scope's statistics never reflect another scope's text (D050).
- Decisions: D049–D055 (D056–D062 for the fallback below).

## Target RAG query flow

Target pipeline, partly implemented. Dense retrieval, BM25 retrieval, RRF fusion and the reranking stage exist (see "Retrieval" above and "Reranking" below); context building, generation and citation validation exist as a library and CLI (Spec 012, see "Grounded generation" below); the FastAPI route, validation and limits exist (Spec 013, see "HTTP serving" below). Query transformation does not exist.

```text
User
  ↓
FastAPI
  ↓
validation / limits
  ↓
AccessContext(role=guest, server tenant) → resolve_access → ResolvedAccess
  ↓
optional CCL lote (registry-validated; separate from access)
  ↓
optional query transform
  ↓
dense retrieval                       sparse/BM25 retrieval
  (access + applicability filters       (same ResolvedAccess and optional lote
   inside the Qdrant query;              inside SQL; check_hit; check_applicable)
   check_hit; check_applicable)
  ↓                                      ↓
RRF fusion (only already-authorized hits)
  ↓
reranker (Spec 011, hybrid only: cross-encoder over the top rerank.depth fused chunks;
  membership re-check; on reranker outage the plain hybrid hits are served)
  ↓
context builder (Spec 012: exact-text dedup, budget, rank order, source IDs S1…Sn)
  ↓
pre-gate: no evidence block → insufficient_evidence (generator not called)
  ↓
versioned prompt (escaped evidence blocks, then the question)
  ↓
Claude generator (default and production: direct Anthropic API, D117; Amazon Bedrock dormant)
  ↓
citation validation (fail closed → insufficient_evidence / citation_invalid)
  ↓
response (answered | insufficient_evidence | evidence_only)
```

Everything from the context builder on is implemented by Spec 012 as `AnswerService`; the FastAPI route, validation, limits, slots, circuit breaker and hard generation cap by Spec 013.

Authorization and optional language applicability are applied inside each retriever (dense, BM25 and the SQLite FTS5 fallback), as part of that retriever's own query, before fusion: every leg takes the same server-resolved `ResolvedAccess` and the same optional `ResolvedLote`, filters with them in the query, then re-checks each hit with `check_hit` and, when `lote` is set, `check_applicable` (D035, D040, D072). Neither filter is applied after RRF, after reranking or after generation.

## Reranking

Spec 011 (D075–D079). Reranking exists on `hybrid` only, inside the fallback:

```text
FallbackRetriever( RerankingRetriever( HybridRetriever(dense, bm25) ), bm25 )

query → access (+ optional lote) filters inside each leg → RRF fusion (top rerank.depth)
      → Reranker.score(query, chunk texts)       # BAAI/bge-reranker-v2-m3, pinned, raw logits
      → order by cross-encoder score (ties: fused rank) → cut to top_k
      → membership re-check: each hit equals exactly one leg-checked candidate, no duplicates;
        check_applicable when a lote is set
```

- Modules: `packages/rag/src/way2australia_rag/rerank/` (no exports in `__init__.py`): `base.py` (`Reranker` Protocol, `RerankerInfo`, `RerankScores`), `fake.py` (`FakeReranker`), `bge.py` (`BgeRerankerV2M3`, lazy `sentence-transformers` import), `errors.py` (`RerankSkipReason`, `RerankerUnavailableError`, `RerankerOutputError`, `classify_reranker_error`; reuses the private cause-chain helper of `retrieval/availability.py`), `build.py` (`build_reranker`); the stage itself is `retrieval/reranking.py`. The `rerank/` package knows nothing about access, `lote`, chunks or documents.
- Authorization and applicability stay inside the legs. The stage only reorders candidates it was given; it never fetches text or IDs, and the re-check runs on the reranked path and both skip paths.
- `RerankerUnavailableError` is separate from `RetrievalUnavailableError` and is caught only by the stage, so a reranker outage can never become a BM25 fallback. An eligible load failure at open is a sticky open-time skip for the run (`stage: open`); an eligible `score` failure skips that query (`stage: query`). Offline-and-not-cached weights are a configuration error (exit 2), not a skip. Malformed scores fail the query closed. Inference still cannot be pre-empted (D077), so the server bounds the wait instead: Spec 014 caps each rerank call through the `ModelGuard` and abandons it past `rerank_cap_s` (D102); the CLIs stay uncapped. Spec 013 added the server's model lifecycle (one locked reranker shared across stack generations, loaded at startup, D092, D094); a reranker reload and device choice are deployment items (14).
- A dense outage still reaches `FallbackRetriever`: BM25 serves without reranking.
- Default since Spec 011 T5: `rerank.enabled: true`, depth 20; `dense` and `bm25` need `--no-rerank`. Measured on the dev machine (`mps:0`): p95 about 1 s per query (D079).
- Context building (deduplication, budgeting, evidence ordering) was done by Spec 012 (D081).

## Retrieval fallback

Spec 008 (D056–D062) implements the retrieval part of graceful degradation. Other paths below are planned.

Implemented, for `hybrid` only (the default or `--strategy hybrid`):

```text
open_retrieval(hybrid)
  embedder (missing bge-m3 extra → exit 2, never a fallback)
  → Qdrant client (retrieval_client_factory, timeouts 2 s / 3 s) → DenseIndex.open → LexicalIndex.bind_to
      ok                      → FallbackRetriever(HybridRetriever, BM25Retriever(identity from dense), no open reason)
      RetrievalUnavailableError → open_standalone_lexical (check_identity + verify_fresh, no Qdrant, no embedder)
                                  → FallbackRetriever(no primary, BM25Retriever(expected identity), reason)
  per query: primary.retrieve(..., lote) → on RetrievalUnavailableError only → BM25Retriever.retrieve(same query, same access, same top_k, same lote)
  → RetrievalResult(strategy = served, requested_strategy = hybrid, fallback_reason, leg_latency_ms.dense_attempt)
```

- Eligible failures (`RetrievalUnavailableError`, D057): Qdrant connect or network error (`qdrant_unavailable`), Qdrant timeout (`qdrant_timeout`), and an embedding model load or download failure whose explicit `__cause__` chain holds a network or timeout error (`model_unavailable`). Nothing else falls back: HTTP status errors including 5xx (D062), a missing collection, a settings mismatch, a missing or stale lexical file, a missing `bge-m3` extra, a model load failure without a network cause, authorization errors and SQLite errors all exit 2. `fusion.py` and `hybrid.py` are unchanged; the wrapper sits outside fusion.
- Explicit `dense` and `bm25` never fall back. `dense` with Qdrant down exits 2 with `RetrievalUnavailableError`. `bm25` is standalone.
- Policy (D058): per query, no state, no circuit breaker; worst case about `query_timeout_s` per query when Qdrant hangs, retried on every query. That retry applies only after a successful open: when the open itself fails, the opened retriever has no primary, and every query of that run is served by BM25 with the open-time reason (no per-query dense attempt, so `leg_latency_ms.dense_attempt` is about 0 ms) until the stack is opened again. The CLIs open once per run and pass no breaker. The HTTP server adds a circuit breaker, a BM25-only start with a dense re-open, a lexical startup policy and a loop-safe freshness check (Spec 013, D093, D094, D098, D100; see "HTTP serving").
- Freshness (D060): the standalone path proves the lexical file matches the repository and configuration, not the live Qdrant collection. It rereads every eligible document at each open; revisit for a large corpus.
- Marking and evaluation (D061): `make retrieve` prints `strategy: bm25 (requested: hybrid; fallback: <reason>)` and a stderr warning only on fallback; `make eval-retrieval` writes result 2.2 (served strategies, fallback counts, latency by served path), and `make eval-compare` compares by the served strategy and refuses a file that mixes strategies. `make eval-security` gates five paths, two of them fallback paths (security result 1.2).

Authorization: the fallback adds no authorization logic. `FallbackRetriever` passes the caller's `ResolvedAccess` object unchanged to `BM25Retriever`, which applies the SQL access clause inside its query and calls `check_hit` on every hit (D035, D040). The lexical file holds only eligible guest/public chunks (D050). `RetrievalAuthorizationError` is never caught by the wrapper, so an authorization failure cannot become a fallback.

Planned, not implemented:

- query rewrite failure → original query;
- reranker failure/timeout → hybrid/RRF output: implemented by Spec 011 (see "Reranking"); the server now bounds rerank inference by abandonment at `rerank_cap_s` (Spec 014, D102) — the call is not killed, the request stops waiting;
- Langfuse unavailable → serving continues;
- model (generation) failure → `evidence_only` response: implemented by Spec 012 (D085, see "Grounded generation");
- weak evidence → insufficient-evidence response: implemented by Spec 012 (D083).

Any later fallback must preserve authorization the same way: take the same `ResolvedAccess`, apply the authorization filter inside its own query and call `check_hit` on every hit.

## Grounded generation (Spec 012; prompt v2 and result 1.2 by Spec 015; stall recovery, prompt v3, result 1.3 by Spec 017)

Library code in `packages/rag/src/way2australia_rag/generation/`, entry points `make ask` and `make eval-generation`. `AnswerService.answer(query, access, top_k, lote)` takes the opened retriever and the server-resolved guest `ResolvedAccess`; its only source of document text is the retrieved hits, and it holds no repository, Qdrant client or lexical handle (C3). Retrieval code is unchanged.

| Module | Role |
|---|---|
| `config.py` | `GenerationConfig` loader for `config/generation.yaml` (schema 1.1); refuses unknown keys and inconsistent limits |
| `context.py` | `ContextBuilder`: exact-text dedup, `max_blocks`/`max_chars` budget, rank order, source IDs (D081) |
| `prompts.py`, `language.py` | `PromptRegistry` (SHA-256 per version, D082) holding `answer` v1, v2 (D109) and v3 (D119; optional hash-covered `user_prefix.md` resolved from `config/language_registry.json` active `product_support` names), escaped rendering, `message_language` from config |
| `models.py` | `AnswerResponse`, `AnswerStatus`, `AnswerReason`, `AnswerHandling`, `Citation`, `EvidenceSource`, identities |
| `base.py`, `errors.py`, `fake.py` | `Generator` Protocol, `GeneratorOutput.safe_redirect`, outcome errors (the raised output/declined errors carry the billed usage and response model, D111), `GeneratorUsage.abandoned_attempts` and `abandoned_attempts_in_flight` (D118), deterministic `FakeGenerator` |
| `deadline.py` | `run_with_cap` request-level cap, `AttemptCounters` + `attempt_counters()` `ContextVar` scope (nested caps record into the caller's counters), `AbandonedWork` (D118) |
| `claude.py` | `ClaudeMessagesAdapter`: request, attempt loop with hard per-attempt wall-clock cap (`attempt_cap_runner`, `_OUTER_CAP_MARGIN_S` 0.25, abandoned attempts counted and retried as `TIMEOUT`, D118), deadline, error classification, output parsing incl. `safe_redirect` (shared, Claude-only) |
| `bedrock.py`, `anthropic_api.py`, `build.py` | `BedrockGenerator` (dormant, D117), `AnthropicGenerator` (default and production, D117/D086), `build_generator` |
| `citations.py` | `validate_citations` (D083) |
| `service.py`, `cli.py`, `cli_args.py` | `AnswerService` (retrieval → context → pre-gate → render → generate → validate → `handling`); `make ask`; the shared `--prompt-version` parsed by both CLIs (D109) |
| `evaluation/generation_eval.py` | `make eval-generation`: metrics, cost guard, result 1.3 (D088, D110, D121: expected-handling scoring, retry/abandoned-attempt block with `cost_is_lower_bound`, romanized Latin-script counts) |
| `evaluation/generation_security.py` | generation-side security case selection and the per-attack-type `judge`; identity-only `gate_applies` (D110) |
| `evaluation/romanized.py` | informational romanized-marker counter reading `evaluation/romanized_markers.json` (LOTE-keyed; single-active-LOTE auto-resolution, clean multi/zero-LOTE skip; never a gate, D121) |
| `evaluation/prompt_switch.py` | `make eval-prompt-switch V1=… V3=…`: the pure switch-rule `v2` checker over two `public-eval-v5` result `1.3` files (symmetric outage exclusion, conditions (a)–(g), D122; replaces Spec 015's retired `V1/V2` rule, D112) |

Statuses: `answered` (validated answer and citations), `insufficient_evidence` (`no_evidence`, `model_declined`, `citation_invalid`, `output_invalid`; fixed message in the query language) and `evidence_only` (`generator_unavailable`; metadata and a snippet, no generated text). Authorization is unchanged: the generator never sees or changes access filters, citation metadata comes from the payload, and model-written URLs fail validation (C10). Validation proves provenance, not faithfulness.

Prompt v2 (D109): `config/prompts/answer/v2/` sits beside the byte-unchanged v1 with a sha256-pinned registry entry; its output schema adds the required `safe_redirect` boolean, and its system text adds the no-URLs rule, exact marker/list matching, answer-in-the-question's-language-and-script (including romanized input) and the safe-redirect clause. `AnswerService` maps a validated answer's flag to the internal `AnswerResponse.handling` (`answer` | `safe_redirect`); every non-`answered` status carries `handling` None, so `answerable: false`, failed citations and outages are unaffected. The flag is a scored model claim, not trusted input — redirect answers go through the same citation validation. `--prompt-version N` selects the prompt in `make ask` and `make eval-generation` (resolved before retrieval opens; an unknown pair exits 2); the server reads `config/generation.yaml` only, and the default stayed v1 under the R10 stop rule (D112). HTTP contract 1.0 is unchanged; `handling` appears in the answer log line only.

Prompt v3 (Spec 017, D119): `config/prompts/answer/v3/` beside byte-unchanged v1/v2 — v2-identical output schema and `en`/`ml` messages; `system.md` re-draws `Safe redirect.` three-way (direct evidence-backed answers incl. "No" → `safe_redirect: false`; personal action/record/approval/guarantee/decision asks with an evidence-supported cited reply → `safe_redirect: true`; private/unavailable/invent-a-rule → `answerable: false`) and amends only `Language and script:` for the `<supported_languages>` disambiguation. The sha256-covered `user_prefix.md` renders `<supported_languages>…</supported_languages>` outside `<evidence>` and `<question>`, resolved from `config/language_registry.json` active `product_support` `display_name`s only — never `candidate_languages` — with fail-closed `PromptConfigurationError` on missing/malformed registry or placeholder problems; versions not listing `user_prefix.md` never read the registry file (v1/v2 render byte-identically). After the T7b user check failed the language/script gate (the prefix induced Malayalam-script answers even on English questions), **v3 stays opt-in via `--prompt-version 3` — but is not fit for use; `config/generation.yaml` keeps `prompt.version: 1`** (D122). The next prompt spec starts from the T2a text (commit `3d0115a`), the version without the `<supported_languages>` prefix.

`AnswerService.answer` also takes keyword-only `budget_s`, `min_generation_s` and `on_abandoned` (Spec 013, D095): the generator call runs through `run_with_cap` on a daemon thread, so `deadline_s` is a hard wall-clock cap for the CLIs and the server. Spec 017 adds a hard **per-attempt** wall-clock cap inside that budget (D118): each attempt runs under `attempt_cap_runner` (default `run_with_cap`) at `min(request_timeout_s, remaining)` with `_OUTER_CAP_MARGIN_S` 0.25 kept clear of the outer cap; a stalled attempt is abandoned (the daemon thread keeps running, tracked in `abandoned_attempts_in_flight`), classified `TIMEOUT` and retried with normal backoff; `AttemptCounters` records `attempts`/`abandoned_attempts` onto every `AnswerResponse` and `GeneratorUsage`. The service wraps the generator call in `attempt_counters()` and reports the max of outcome vs counters, so even an outer-cap `DEADLINE` race records exact counts. Not implemented: tracing (item 11), streaming, neighbour merge.

## HTTP serving (Spec 013, Spec 014)

One process opens one serving stack and answers guest questions over HTTP (D092–D101; stage caps D102–D107). `make api` runs `uvicorn way2australia_api.main:app`.

```text
POST /v1/answer
  → RequestIdMiddleware (server uuid4, X-Request-ID; incoming ID ignored)
  → BodySizeMiddleware (413 above max_body_bytes, before parsing)
  → pydantic AnswerRequest (extra fields forbidden → 422, no echo)
  → route (sync def on FastAPI's threadpool)
      readiness != ready            → 503 not_ready (Retry-After 5)
      SlotPool.try_acquire() None   → 503 busy (Retry-After 1)
      query length / empty, lote    → 422 (no echo)
      access = resolve_access(guest_access(settings))      (server tenant; never from the body)
      with holder.acquire() as stack, stage_record() as stages:  (lease; last-request time recorded)
          stack.service.answer(query, access, top_k=generation.retrieval.top_k, lote,
                               budget_s=45, min_generation_s=2, on_abandoned=slot.transfer)
              RecordingRetriever →
              FallbackRetriever(primary?, BM25, reason, breaker, on_probe)
                admit(): DENSE | PROBE | SKIP   (PROBE on a BM25-only stack → holder.try_reopen_dense())
                dense leg (LockedEmbedder via ModelGuard, embed_cap_s) + BM25 (locked SQLite)
                  → RRF → rerank (LockedReranker via ModelGuard, rerank_cap_s)
              context → pre-gate → run_with_cap(generate, cap) → citation validation
      to_contract(response, request_id) → answer log line (stages, embed; no query text) → slot.release()
  → 200 AnswerContract 1.0 (+ X-W2A-Fake: true in fake mode)
```

- **Packages.** `packages/rag/.../serving/`: `config.py` (`config/serving.yaml` schema 1.1, strict, with the two budget cross-checks), `guard.py` (`ModelGuard`, `GuardOutcome`, `StageTimeout`, `StageBusy`, `TryResult`), `locks.py` (`LockedEmbedder`, `LockedReranker` on a `ModelGuard`; sticky reranker skip), `keepwarm.py` (`KeepWarm`), `timing.py` (`StageRecord`, `stage_record()`, `RecordingRetriever`), `readiness.py` (phases and degraded reasons), `stack.py` (`ServingStack`, `StackHolder`, `open_serving_stack`, `try_reopen_dense`). `packages/rag/.../retrieval/breaker.py` (`CircuitBreaker`) and `generation/deadline.py` (`run_with_cap`, `AbandonedWork`). `apps/api/.../`: `lifespan.py`, `contract.py`, `slots.py`, `middleware.py`, `errors.py`, `logs.py`, `api/answer.py`, `api/ready.py`, `api/health.py`.
- **Two-phase startup (D098).** Phase 1, synchronous in the lifespan: configs and the two budget checks, the fake-provider refusal (D101), prompt, `build_generator`, active `lote` codes, standalone lexical identity, chunker, tokenizer and freshness. A failure stops the process with a path- and key-free message. Phase 2, on a background thread: build and warm the embedder (one `embed_query`), load the reranker and run one uncapped scoring warm-up (Spec 014 R11; an eligible failure is the sticky `rerank_skipped` skip, any other fails the start), open Qdrant; readiness `starting` (503) until it finishes, then `ready` (200, `ok` or `degraded`), or `failed` plus SIGTERM on a non-eligible error (everything opened is closed).
- **Stack holder (D094).** Configuration decides strategy, `rerank.enabled` and `default_generator`. The embedder, reranker, generator and breaker are shared across stack generations and closed at shutdown. With Qdrant or the embedding model down at startup, the stack is BM25-only with the breaker created open; the probe request re-opens dense (embedder retry first when it failed), runs the binding checks and swaps the stack; a mismatch is refused (`dense_reopen_refused`). In-flight requests finish on the stack they leased; a retired stack closes after its last lease. The holder records the request start at every `acquire()`, owns the `KeepWarm` thread and registers the `abandoned_inference` readiness provider.
- **Concurrency and stage caps (D092, D102).** Answer slots (`max_in_flight` 4) cap work, including abandoned generation; the embedder and reranker each sit behind a `ModelGuard`, which serializes calls and bounds them: a request waits at most the stage cap for the lock plus the call, fails `inference_busy` at once while an abandoned call runs or when the lock is not free in time, and abandons the call with `inference_timeout` past the cap (the worker keeps the lock until the model returns; at most one abandoned call per model). One shared read-only SQLite connection per lexical file behind a lock. An embed cap or busy failure serves BM25 (`fallback_reason` `inference_*`); a rerank one serves plain hybrid hits (`skipped:inference_*:query`, never sticky); generation is still called.
- **Time (D095, D104, D118).** `request_s` 45 with a retrieval share `retrieval_s` 11 = `query_timeout_s` 3 + `embed_cap_s` 2.0 + `rerank_cap_s` 6.0 (config-checked both ways). Generation runs under a hard wall-clock cap: the generator deadline tightened by the remaining request budget, skipped below `min_generation_s`. Inside that budget each Anthropic attempt is itself capped at `request_timeout_s` (10 s) by `attempt_cap_runner` (D118): a stalled attempt is abandoned and retried as `TIMEOUT`, so a stuck request settles well inside the deadline instead of burning it. An abandoned generation call keeps its slot until its thread ends; readiness shows `abandoned_generation`, `abandoned_inference` while an abandoned model call runs (D105), and `generator.abandoned_attempts_in_flight` is folded into `abandoned_generation` and the answer log's `abandoned_in_flight` while a freed-slot attempt thread still runs (D118). The retrieval share bounds the model stages; Qdrant's bound is per httpx phase and BM25 is uncapped, so an overrun shrinks generation through the real remaining budget, never the share.
- **Breaker (D093, D103).** Server only: 3 consecutive eligible dense outages open it for 30 s; BM25 serves; one probe then closes or re-opens it. `inference_timeout` / `inference_busy` are non-counting: nothing is recorded on a `DENSE` admission and a probe is released with a new cool-down. D058 and D062 are unchanged for the CLIs and for HTTP status errors.
- **Keep-warm (D106).** A daemon thread owned by the holder runs one tiny embed and rerank scoring pass per `warmup.idle_interval_s` (0 = off) when no answer request started within the interval, through the guards' non-blocking `try_call`: a busy or abandoned model is skipped for the round and never waited for; failures log a WARNING by class only and leave readiness and the breaker untouched.
- **Timing (D107).** `stage_record()` (a `ContextVar`) opens a `StageRecord` per request; the locked wrappers write embed and rerank wall times (lock wait included) and the embed outcome; `RecordingRetriever` derives `bm25_ms` and `dense_search_ms` from the result's `leg_latency_ms`. The log line carries `stages` and `embed` — no query text, hash, URL or exception message (D097).
- **Shutdown.** uvicorn stops accepting requests, then the lifespan closes the holder: `KeepWarm.stop()` (join ≤ 2 s), current stack, retired stacks (up to 5 s for leases), embedder, reranker, generator. A loader still opening is not joined; it closes the holder it finishes building, or process exit frees it. Abandoned model calls are daemon threads and end with the process.
- **Authorization.** Unchanged inside the legs (D035, D040, D072); the breaker, re-open and cap fallbacks change which leg serves, never the access or applicability arguments. Route-level tests (`apps/api/tests/test_route_security.py`, `test_time_bound.py`) prove no forbidden `document_id` is returned on hybrid, breaker-open BM25, reranked and embed-cap-fallback paths.

## Primary stack

- Python
- FastAPI
- Pydantic
- Qdrant
- SQLite FTS5 fallback
- BGE-M3 embeddings initially
- BM25 + RRF hybrid retrieval
- multilingual reranker
- Direct Anthropic API generation (default and production, D117; Amazon Bedrock code kept dormant)
- Langfuse AI observability
- CloudWatch operations
- DeepEval + custom metrics
- pytest
- Docker / Docker Compose
- GitHub Actions
- Terraform
- AWS Mumbai (`ap-south-1`)

## Evaluation architecture

Evaluation Suite contains:
- factual/golden cases;
- retrieval cases;
- multilingual cases;
- unanswerable/refusal cases;
- security cases;
- regression/edge cases.

Evaluation cases should have stable IDs and versions.
Do not couple evaluations to chunk IDs.

## Evaluation (Phase 1 framework, Spec 006)

Library code in `packages/rag/src/way2australia_rag/evaluation/`, one CLI (`evaluation/cli.py`) behind `make validate-evaluation`, `eval-retrieval`, `eval-security` and `eval-compare`. It sits on top of `retrieval/` and imports it unchanged; the only edits there are the `goldens.py` compatibility wrapper and the `document_id` attribute on `RetrievalAuthorizationError`. Nothing in `retrieval/`, `ingestion/` or `repositories/` imports `evaluation/` except that wrapper.

| Module | Role |
|---|---|
| `models.py`, `suite.py` | tolerant typed cases and suite; `load_suite` reads manifest and datasets read-only, ignores `access_context`, refuses unknown dataset types and escaping paths |
| `schemas.py`, `validate.py` | local `referencing` registry for the three schemas; all checks behind `validate-evaluation` (schemas, cross-checks, relevant documents through the repository, candidates) |
| `retrieval_eval.py`, `slices.py`, `sections.py` | run active goldens (and unanswerable cases, top-1 score only) through the chosen retriever; retrieve to candidate depth, dedupe by document for MRR@k (Spec 009); slices by query language, category and source authority; section-level metrics |
| `results.py`, `compare.py`, `continuity.py`, `script_mix.py` | read results 1.0–2.5; quality gate; `--cross-index` (D069), `--cross-tokenizer` (D072) and `--cross-rerank` (D078); per-case continuity without refusing suite/lote/case-set (rerank identity refused, D078) |
| `security_corpus.py`, `security_index.py`, `security_eval.py` | throwaway corpus with forbidden and non-applicable rows; gate over eight paths (Spec 011 adds three rerank paths with a fake reranker), three chunkers, two `lote` modes (security 1.5, D078; security 1.6 adds three generation checks, D089) |

Isolation and gates:
- Access: every query, quality or security, goes through `DenseRetriever` with the one `resolve_access(guest_access(settings))`; evaluation code builds no filter and reads no role, scope or tenant from a case (D033 to D035, D040).
- Quality runs refuse a fake embedder or fake index and read the index read-only (D036). Result files are never overwritten and hold IDs, scores and counts only (D043).
- The security gate runs on a throwaway `w2a-sectest-<8 hex>` collection with the fake embedder, normally in memory; ineligible content is written only there, never into a real index (D045). Failure is exit 1; a broken harness is exit 2, never a pass.
- Evaluation assets are never written by evaluation code (C6); candidates are `suggested`, never loaded as cases, and activated only by a human, versioned change.
- Ingestion eligibility is the only guard against synthetic or unapproved documents. Retrieval does not re-check it because the payload does not carry those fields, so `poisoned_public_document` (public scope, synthetic) is not an authorization case.
- Section-level keys are `"<document_id>#<section_id>"`. No active golden case has `relevant_section_ids` yet, so the section block reports zero measurable cases.
- The security result's `access.role` is hard-coded `guest`, correct in Phase 1; it must become the resolved role when other roles are added.
- Spec 007: `--strategy`, result 2.1; security 1.1. Spec 008: result 2.2; security 1.2. Spec 009: result 2.3; `--cross-index`; security 1.3. Spec 010: default suite `public-eval-v3`; `--lote`; result 2.4 with `by_script_mix`; `--cross-tokenizer`; `make eval-continuity`; security 1.4 with applicability. Spec 011: result 2.5 (rerank identity, served paths, skip and truncation counts); `--rerank` / `--no-rerank`; `--cross-rerank`; security 1.5 with eight paths. Spec 012: `make eval-generation` (`generation_eval.py`, generation result 1.1, D088); security 1.6 adds three generation checks (D089); default suite `public-eval-v4` (D091). Spec 015: generation result **1.2** (`handling` per row, `safe_handling` routes, `golden_handling`, `model_url`, `script_match`; outages are in no route and not safe handling, D110); the generation-side security cases s005/s006 run through `AnswerService` in every `eval-generation` run with a deterministic `judge` and an identity-only `gate_applies` (`generation_security.py`, D110); `make eval-prompt-switch` (`prompt_switch.py`, D112); `eval-security`/`retrieval-eval` owner labels retargeted to `eval-generation` with no result version bump. Spec 017: default suite **`public-eval-v5`** (125 cases: 96 goldens / 19 unanswerables / 10 security; `expected_handling` on goldens; v4 `replaced`, datasets byte-identical, D120); generation result **1.3** (per-row `expected_handling`/`handling_outcome`/`attempts`/`abandoned_attempts`, `golden_handling.expected_handling`, `retries` with `cost_is_lower_bound`, `romanized_queries` with informational LOTE-keyed markers, D121); `make eval-prompt-switch V1=… V3=…` switch rule `v2` with symmetric outage exclusion (D122). Decisions: D042–D047, D053–D054, D061–D072, D068–D070, D078, D088–D091, D109–D112, D117–D122.

## Knowledge Release

A Knowledge Release conceptually references:

```text
Knowledge Release
├── Document Snapshot
├── Evaluation Suite
├── RAG Config
└── Index Version
```

Phase 1 uses lightweight release identifiers for reproducibility.

## Phase 2 Knowledge Release workflow

```text
Active Release
   ↓
Admin starts change
   ↓
Knowledge Release Candidate
   ↓
new immutable document versions
   ↓
document diff
   ↓
deterministic impact analysis
   ↓
affected evaluation cases flagged
   ↓
LLM gap analysis / suggested cases
   ↓
admin review
   ├── keep
   ├── modify
   ├── deprecate
   ├── replace
   ├── accept suggestion
   ├── edit + accept
   ├── reject
   └── manually create case
   ↓
candidate Evaluation Suite
   ↓
rechunk changed documents
   ↓
candidate/preview index
   ↓
full evaluation
   ↓
admin approval
   ↓
atomic publish
   ↓
new Active Release
```

Nothing automatically changes active evaluations or production releases without human approval.

## Phase 2 storage

Target separation:

```text
S3
→ immutable/versioned source document bodies

Metadata database
→ document/version relationships
→ release state
→ evaluation suite state
→ review/approval/audit records

Qdrant
→ derived chunks/embeddings/index
```

Qdrant is not the document source of truth.

## Phase 2 audit

Document change records should eventually retain:
- document ID/version;
- previous version;
- hashes;
- changed sections;
- actor/time/reason;
- approval information.

Evaluation decisions should eventually retain:
- case ID/version;
- old/new status;
- action;
- reason;
- suggestion source;
- decision actor/time;
- original LLM suggestion;
- admin-edited version;
- final approved version.
