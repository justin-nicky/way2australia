# Roadmap

## Phase 0 — Project bootstrap

Goal:
Create a shared, multi-agent, spec-driven development environment.

Includes:
- `AGENTS.md`
- Claude adapter
- project context files
- SDD workflow (Spec 003: task-gated agent workflow)
- stable command interface
- initial specs

Status:
In progress.

---

## Phase 1 — Production-oriented RAG

Target duration:
Approximately one focused week.

### 1. Project foundation
- Python workspace
- FastAPI skeleton
- repository boundaries
- local development tooling
- tests
- Qdrant local dependency

### 2. Document model + repository
- `KnowledgeDocument`
- metadata/versioning
- `DocumentRepository`
- `LocalDocumentRepository`
- manifest/schema validation

### 3. Ingestion baseline
- content hashing
- idempotent ingestion
- chunking
- embedding
- Qdrant upsert

### 4. Dense retrieval baseline
- BGE-M3
- dense top-k retrieval
- public access filter
- first measurable retrieval baseline

### 5. Evaluation framework
- versioned Evaluation Suite
- golden cases
- refusal cases
- security cases
- Recall@5
- MRR
- HitRate@5
- language/domain slices

### 6. Hybrid retrieval
- BM25
- RRF
- dense vs sparse vs hybrid comparisons

### 7. Chunking experiments
**Status (Spec 009):** **verified (2026-11-04, merged `5a6deb7` on `main`)**. Delivered: `recursive` v1 and `structure` v1 chunkers beside unchanged `heading` v1; BGE-M3-aligned token counting and a pre-embed truncation guard; `ChunkerIdentity` and settings 1.1 (dense and lexical); per-document lexical freshness; distinct-document `eval-retrieval` metrics and result 2.3; `eval-compare --cross-index`; security result 1.3 over three chunkers; default production index **`idx-v2`** (`recursive` 128 / 16 with title prefix — confounded arm, D071). Operator default: `make ingest` then `make index-lexical` for `idx-v2`.
- Still deferred (same spec carry-overs / later specs): FAQ-aware retrieval/indexing; optional semantic chunking; separating chunk size from title prefix in experiments; headed-document / `relevant_section_ids` evaluation coverage; `g026` en miss after promotion; per-scope lexical files (D050); Malayalam BM25 stemming (carry-over from Spec 010); Spec 008 serving items (**Spec 013**, the HTTP surface; split from roadmap item 10).

### 8. Multilingual retrieval
**Status (Spec 010):** **verified (2026-11-04, merged `cae06c3`)**. Delivered: suite `public-eval-v3`; optional `--lote` applicability on every retrieval path; lexical settings 1.2; tokenizers `lexical-v1` and `lexical-v2` (default **`lexical-v2`**, D072); result 2.4 with script-mix reporting; `eval-compare --cross-tokenizer`; `make eval-continuity`; security result 1.4 with dual `lote` modes. **Deferred (documented in `CURRENT_STATE.md`):** query translation/transliteration for Latin-script Malayalam queries on BM25 fallback; Malayalam knowledge content; Malayalam stemming; per-script fusion weighting; script-mix uses Unicode name prefixes, not `Script` property files.
- English and Malayalam evaluation slices (`query_language`)
- mixed queries and romanized Malayalam counted as `latin` in script mix
- `lote_languages` enforced at retrieval time (separate from access)

### 9. Reranking + context building
- multilingual reranker — done by Spec 011 (D075–D079; `BAAI/bge-reranker-v2-m3`, hybrid only, depth 20)
- deduplication, context budgeting, evidence ordering — done by Spec 012 (D081): exact-text dedup, `max_blocks`/`max_chars` budget, rank order, source IDs; neighbour merge deferred (needs overlap boundaries in the payload)

### 10. Grounded generation + citations
**Status:** the library is verified on `main` (Spec 012, merged `467b8c8`): context builder, versioned prompt `answer` v1, `AnswerService`, answerability (pre-gate, model assessment, backend enforcement), citation validation, Claude generators (D084, D086), `make ask`, `make eval-generation`, security 1.6, suite v4, default `claude-sonnet-5-5` (D081–D091). The HTTP route and serving policy are done by Spec 013 (merged `63bcfce`, D092–D101): `POST /v1/answer` with public contract 1.0, `GET /ready`, `make api`, two-phase startup, slots, model locks, a hard generation cap inside a per-request budget, request-ID logging without query text. Spec 015 (`spec/015`, D109–D112) added prompt `answer` v2 beside the unchanged v1 (`safe_redirect` flag, no-URLs rule, language-and-script rule; internal `AnswerResponse.handling`, contract 1.0 unchanged), `--prompt-version` on `make ask` / `make eval-generation`, generation result 1.2 with safe-handling routes, the s005/s006 security cases in the answer path with owners retargeted, usage on raised outcomes, and `make eval-prompt-switch`; the v1/v2 comparison ended not evaluable under the R10 stop rule. Spec 017 (`spec/017`, D117–D122) made the **direct Anthropic API the default and production provider** (Bedrock code kept dormant), added hard per-attempt stall recovery with abandoned-attempt accounting and `/ready` reporting (`request_timeout_s: 10`, `_OUTER_CAP_MARGIN_S 0.25`, `AttemptCounters`), built prompt `answer` v3 (three-way `Safe redirect.` + hash-covered `<supported_languages>` prefix), promoted suite **`public-eval-v5`** with `expected_handling` and 10 human-approved romanized/mixed cases, shipped generation result **1.3** (expected-handling scoring, retry/`cost_is_lower_bound`, romanized Latin counts + informational markers) and rewrote `make eval-prompt-switch V1=… V3=…` (switch rule v2). The T7b language/script gate **failed** — v3's prefix induced Malayalam-script answers even for English questions — so **v1 stays the default** (`prompt.version: 1`); v3 remains selectable via `--prompt-version 3` but **is not fit for use** (it answers even fully English questions in Malayalam script), and the script problem carries to a future spec, which should start from the T2a text `3d0115a`, the version without the prefix. Not done: streaming, tracing, faithfulness checks (item 12), a prompt v3 language/script fix (carry-over).
- Direct Anthropic API (default/production; Bedrock code dormant)
- versioned prompts
- answerability
- insufficient-evidence response
- backend-owned citation validation

### 11. Observability
- Langfuse traces
- stage latency
- model/tokens/cost metadata
- release/config IDs

### 12. Security
- authorization regression
- staff canary
- prompt injection tests
- poisoned retrieved content
- citation manipulation tests
- input/cost limits

### 13. Graceful degradation
- dense → BM25
- reranker failure → hybrid results
- Qdrant failure → SQLite FTS5
- model failure → evidence-only response where appropriate

Reranker failure path done by Spec 011 (D077): an eligible reranker outage serves the plain hybrid hits, marked as skipped, and never becomes a BM25 fallback. Spec 013 added a per-request budget; Spec 014 bounds reranker (and embedder) inference inside it by abandonment at the stage caps (D102).

Done early by Spec 008 (D056), ahead of item 7: retrieval degradation. `hybrid` serves BM25 from the local SQLite FTS5 file when Qdrant or the embedding model is unreachable (dense → BM25 and Qdrant failure → SQLite FTS5), and an explicit `bm25` needs neither Qdrant nor the `bge-m3` extra. The model failure path is done by Spec 012 (D085): an eligible generator outage gives `evidence_only` / `generator_unavailable`. Done by Spec 013 for the server (D093, D094, D100): a minimal circuit breaker (`failure_threshold` 3 consecutive eligible dense outages, fixed `cooldown_s` 30, one probe; the CLIs keep D058); a server start with Qdrant or the embedding model down serves BM25 with the breaker open, and the probe re-opens dense after the startup binding checks and swaps the stack; a missing, stale, foreign or mismatched-tokenizer lexical file stops startup (and every CLI refuses a mismatched tokenizer). The retrieval-time limit is done for the server by Spec 014 (D102–D107): per-stage caps on embed (2.0 s) and rerank (6.0 s) inside an 11 s retrieval share of `request_s` 45 — a stage past its cap or busy takes its existing fallback (BM25 or plain hybrid hits), the call is abandoned not killed, and readiness reports `abandoned_inference`; startup warm-up and an idle keep-warm keep the models hot; the CLIs and evaluation are unchanged. Spec 017 (D118) extended the same abandonment pattern into generation: each Anthropic API attempt now runs under a hard per-attempt wall-clock cap (`request_timeout_s` 10 s, `run_with_cap` + `_OUTER_CAP_MARGIN_S` 0.25) inside the 30 s request deadline, so a stalled attempt is abandoned, retried and counted (`attempts`/`abandoned_attempts` on the response, the result `1.3` `retries` block and `cost_is_lower_bound`), and a still-running abandoned thread surfaces on `/ready` (`abandoned_generation` + `abandoned_in_flight`) until it ends. Still open in this item: Qdrant 5xx eligibility (D062 stays) and the item-14 deployment re-derivation of the caps from server p95 figures.

### 14. AWS deployment
- Docker
- Terraform
- EC2
- ECR
- CloudWatch
- IAM
- Anthropic API key storage in AWS Secrets Manager or SSM Parameter Store (Spec 018; D117 — the runtime calls the direct Anthropic API, so the deployment needs outbound egress to `api.anthropic.com`; the production privacy notice for data processed outside India is deferred to Spec 018)
- the deployed image must ship `config/language_registry.json` (Spec 017 T7a carry-over: `PromptRegistry` reads it at startup because v3 lists `user_prefix.md`, even while `prompt.version: 1` is the default)
- (Bedrock code is dormant — no Bedrock infrastructure unless a future spec revives it, D117)

### 15. CI/CD + regression gates — CI done by Spec 016 (D113–D116)
- lint/type/test — done: `verify` job runs `make setup`, a model-extras check, `make verify` (ruff, pyright, `test-unit`), `make validate-evaluation`, `make eval-security`
- retrieval regression — done as far as Phase 1 goes: `eval-security` and the golden-suite validators are deterministic gates; `integration` job runs `W2A_REQUIRE_QDRANT=1 make test-integration` against a `qdrant/qdrant:v1.19.2` service
- security regression — done: `make eval-security` in the `verify` job (hub offline, no secrets)
- citation validation — done: covered inside `make verify` / the golden suites
- deterministic gates — done: the whole workflow is secret-free, deterministic and model-free; actions pinned to commit SHAs on `ubuntu-24.04`
- still open in this item: deployment/CD (item 14), real-model or paid CI jobs, an HF cache, required status checks (optional repository setting); release automation, matrix builds and pytest-xdist (D074)

### 16. Recruiter demo
- user query UI
- RAG Lab
- engineering metrics
- experiment comparisons
- documented architecture/story

---

## Phase 2 — Knowledge Operations

### External document storage
- `S3DocumentRepository`
- immutable/versioned document bodies in S3
- metadata database

### Admin content management
- view active documents
- create/edit/upload document versions
- controlled draft workflow

### Knowledge Release Candidate
- create candidate from active release
- preserve previous active release during editing

### Change impact analysis
- structured document diff
- changed-section detection
- deterministic relationship lookup
- affected evaluation-case identification

### Evaluation Governance
Existing evaluation/golden cases can be:
- kept;
- modified;
- deprecated;
- replaced.

Nothing changes active evaluation truth without admin approval.

### LLM suggestions
LLM may suggest:
- obsolete cases;
- changed expected facts;
- new factual cases;
- edge cases;
- multilingual cases;
- refusal/security cases;
- uncovered knowledge sections.

Admin can:
- accept;
- edit + accept;
- reject;
- manually create another case.

Suggestions remain inactive until approved.

### Preview indexing
- re-chunk changed documents
- embed changed documents
- build/update candidate index

### Candidate evaluation
- run candidate Evaluation Suite
- compare against current active release
- hard-block security/authorization regressions where defined

### Publishing
- human approval
- atomic active-release switch
- rollback support

### Audit
Track:
- document versions;
- hashes/diffs;
- actors/timestamps/reasons;
- evaluation-case decisions;
- LLM suggestions;
- admin modifications;
- approvals;
- release outcomes.

### Basic analytics
Potentially:
- common topics;
- unsupported questions;
- language demand;
- knowledge gaps;
- latency/cost/fallback trends;
- release comparison.

---

## Future

Possible later capabilities:
- authenticated registered users;
- subscriber/private knowledge;
- staff/admin retrieval;
- additional CCL languages;
- user-specific history/progress where appropriate;
- broader analytics;
- agent capabilities only where they solve a real product problem.
