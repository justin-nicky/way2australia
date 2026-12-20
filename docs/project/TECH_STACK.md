# Tech Stack

This file records the currently selected implementation stack and intentional non-selections.

## Backend

- Language: Python
- API framework: FastAPI
- ASGI server: `uvicorn`, from the existing `fastapi[standard]` dependency of `apps/api` (no new dependency); `make api` runs it (Spec 013). `apps/api` depends on the workspace package `way2australia-rag` for the serving stack (`serving/`), retrieval and generation (Spec 013 T6)
- Data validation/settings: Pydantic / Pydantic Settings
- Manifest schema validation: `jsonschema` (JSON Schema validation of the document manifest, `packages/rag`)
- Evaluation schema references: `referencing` (JSON Schema `$ref` registry for the evaluation suite and case schemas, direct dependency of `packages/rag`, Spec 006)
- Frontmatter parsing: `pyyaml` (YAML frontmatter of knowledge documents, `packages/rag`)
- Chunk tokenization (Spec 009): `tokenizers` and `huggingface_hub` in the base `packages/rag` dependencies (no PyTorch); `BgeM3Tokenizer` loads `tokenizer.json` from the Hugging Face cache for the truncation guard and chunker caps; the embedder still uses the optional `bge-m3` extra (D064)
- Runtime configuration: `pydantic-settings` (`QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION_BASE`, `W2A_TENANT_ID`; `RuntimeSettings` in `packages/rag`, built once per CLI run by `load_runtime_settings`, D034)
- Qdrant client: `qdrant-client` (`packages/rag`); retrieval creates it through `retrieval_client_factory` with the `config/retrieval.yaml` timeouts and `check_compatibility=False` (Spec 008, D059)
- HTTP client: httpx
- Testing: pytest
- Data analysis/evaluation support: Pandas where useful

## Frontend

- Next.js
- TypeScript

## RAG core

### Vector database
- Qdrant

### Lexical store
- SQLite FTS5 (standard library, no new dependency): the BM25 store for the `bm25` and `hybrid` strategies (Spec 007, D050) and the fallback store when Qdrant or the embedding model is unavailable (Spec 008, D058; `bm25` needs neither Qdrant nor the `bge-m3` extra); a derived local file per collection, built by `make index-lexical` from eligible guest/public chunks only (a roles spec needs one file per access scope, because BM25 statistics are computed over the whole file)

### Embeddings
- BGE-M3 initially
- `sentence-transformers` in the optional `bge-m3` extra of `packages/rag` (`[project.optional-dependencies]`, installed by `uv sync --extra bge-m3` through `make setup-bge-m3`; brings PyTorch); the model revision is pinned to a commit SHA in `config/ingestion.yaml`; the device is not pinned (`sentence-transformers` picks CUDA, Apple `mps` or CPU); it is recorded in retrieval results and the baseline JSON (D038)
- a deterministic fake embedder for tests and CI

Reason:
- multilingual suitability;
- English/Malayalam support;
- local/open-source experimentation;
- low re-indexing cost during comparisons.

### Sparse retrieval
- BM25 through FTS5 `bm25()` over the lexical file's recorded tokenizer (`lexical-v1` or `lexical-v2`; default **`lexical-v2`**, D072 amending D051); implemented; also the retrieval fallback (Spec 008): `hybrid` degrades to BM25 on a Qdrant or model outage, no new dependency

### Fusion
- Reciprocal Rank Fusion (RRF), implemented (D052); parameters in `config/retrieval.yaml`

### Reranking
- Local multilingual BGE reranker: `BAAI/bge-reranker-v2-m3` (Apache-2.0) through `sentence-transformers` `CrossEncoder`, pinned to revision `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`; optional `reranker` extra installed by `make setup-bge-m3`; implemented by Spec 011 (D075), hybrid only, default depth 20 (D079). A hosted reranker can be added behind the `Reranker` Protocol in Phase 2.

### Generation
- Direct Anthropic API: the default and production provider (D117, Spec 017). Client: the Anthropic Python SDK (`anthropic` extra, `make setup-anthropic`, key only from `ANTHROPIC_API_KEY`); `default_generator: anthropic`, `claude-sonnet-5-5` at `$2 / $10` per Mtok in `config/generation.yaml` schema `1.1`. Production data processed outside India is accepted for now (privacy notice: Spec 018). Stalls are mitigated (not eliminated) by a hard per-attempt wall-clock cap (`request_timeout_s: 10`, D118 — Pair 1's post-fix v1 run still had 4 `generator_unavailable` timeouts; a production risk for Spec 018).
- Amazon Bedrock Runtime: **dormant, not deleted** (D117). Code, tests, the `bedrock` extra, `make setup-bedrock` and the `bedrock:` config block (`model_id: null`) stay in place for potential future use; all account quotas remain 0 and the Bedrock smoke test is still open (D084, D086). Any future Bedrock switch is its own spec or task. Bedrock Knowledge Bases and Agents remain non-goals.
- Both Claude generators share one adapter (`generation/claude.py`); a non-Anthropic provider would be a new `Generator` implementation.

## Evaluation

- pytest for deterministic tests
- custom retrieval metrics (plain Python, no dependency: document-level HitRate@k, Recall@k and MRR in `packages/rag/.../retrieval/metrics.py`, Spec 005; script-mix slice uses stdlib `unicodedata`, D072)
- DeepEval where useful (not yet a dependency)

Primary retrieval metrics:
- Recall@5
- MRR
- HitRate@5

Generation/e2e evaluation may include:
- correctness;
- faithfulness;
- answer relevance;
- citation correctness/coverage;
- refusal quality;
- failure rate.

LLM-as-judge metrics are not the sole source of truth.

## Observability

### RAG/application tracing
- Langfuse

### Infrastructure/application operations
- Amazon CloudWatch

## Containers

- Docker
- Docker Compose

## CI/CD

- GitHub Actions (Spec 016, D113): `.github/workflows/ci.yml` runs two secret-free, hub-offline jobs on `ubuntu-24.04` (`verify` and `integration` against a `qdrant/qdrant:v1.19.2` service container) with SHA-pinned actions (`actions/checkout`, `astral-sh/setup-uv` with uv `0.13.0`), uv-only `.uv-cache` caching and the `tests/test_ci_workflow.py` contract test (no new Python dependency; optional manual Docker `rhysd/actionlint:1.7.7` check)

## Infrastructure as Code

- Terraform

## AWS target

Initial region:
- Mumbai (`ap-south-1`)

Likely Phase 1 AWS services:
- EC2
- ECR
- EBS
- S3
- IAM
- CloudWatch
- SSM / Secrets Manager (Anthropic API key storage, Spec 018)
- (Bedrock Runtime only if a future spec revives the dormant Bedrock path)

## Phase 2 storage direction

### Source documents
- Amazon S3

### Metadata/workflow/audit
- relational metadata database
- exact engine intentionally not locked yet

### Derived retrieval index
- Qdrant

## Current intentionally avoided choices

Do not introduce these unless a later spec/decision explicitly changes direction:

- LangGraph
- Bedrock Knowledge Bases as the core RAG implementation
- Bedrock Agents / AgentCore for Phase 1
- Kubernetes / EKS
- multiple vector databases
- full agent orchestration
- fine-tuning
- complex microservices
- heavyweight framework abstractions that hide retrieval/evaluation behavior

## Developer tooling

- graphify (`graphifyy`): knowledge graph of code and docs for coding agents, in `graphify-out/` (D048). Not a product or RAG dependency.

## Tooling philosophy

Prefer plain, inspectable Python and small replaceable interfaces.

Use frameworks only where they improve productivity without obscuring the RAG mechanics being studied.
