# Current State

Last updated: 2026-12-14 (Spec 016 — CI/CD verified and merged `44f190c`; post-merge chores `model-preferences-devin-best` merged `edb967a` and `spec016-carryovers` close T1 F1, `-rs` and the model-preferences carry-overs)

## Current phase

Phase 1 foundation complete.

Architecture, initial public knowledge seed, evaluation seed and Phase 1/Phase 2 boundaries have been designed.

Spec 001 project foundation is complete.

## Current goal

Specs **001–015** are **verified on `main`** (last: Spec 015, merged `11289e4`, 2026-12-10). Retrieval defaults: index **`idx-v2`** (recursive 128 + title, D071), **`hybrid`** with BM25 fallback (D055, D058), **`lexical-v2`** (D072), reranking on at depth 20 (D079). Setup for a default run: `make ingest`, then `make index-lexical`; reranked runs need `make setup-bge-m3` and a cached reranker. Workflow trim **D080** is in place. **Spec 012** (roadmap item 10 without the HTTP route: context building, generation, answerability, citations) is **verified and merged** (`467b8c8`, 2026-11-13): every task (T1–T7, including T5b) approved 2026-11-13; the required retrospective (`.kiro/specs/012-grounded-generation/review.md`, round 1) **passed** with four MINOR carry-overs. Generation: default generator `anthropic` (direct Anthropic API, development and evaluation) with `claude-sonnet-5-5` (D086, D090); Bedrock stays the production target but is blocked (all quotas 0; its smoke test is open). Default suite `public-eval-v4` (D091). `make ask` and `make eval-generation` exist; real runs call the API and are user-run. The HTTP route and serving policy (**Spec 013**, `.kiro/specs/013-http-serving/`) are **verified and merged** (`63bcfce`, 2026-11-28): T1–T9 approved 2026-11-14 to 2026-11-27; the required retrospective (`review.md`, round 1) **passed** on 2026-11-27 with four MINOR findings; `make verify` on merged `main` passed (1943 passed, 5 skipped). `make api` serves `GET /health`, `GET /ready` and `POST /v1/answer` (contract 1.0). Repository-based shared context keeps Codex, Claude Code, Cursor and Kiro interchangeable (D063). Closed history: `docs/project/HISTORY.md`.

## Finalized high-level decisions

- Python/FastAPI backend.
- Next.js/TypeScript frontend.
- RAG under `packages/rag/`.
- Shared domain concepts under `packages/core/`.
- Public/guest retrieval only in Phase 1.
- English + Malayalam initially; future CCL languages through metadata/config.
- `DocumentRepository` abstraction from the beginning.
- `LocalDocumentRepository` in Phase 1.
- S3-backed repository planned for Phase 2.
- Qdrant primary retrieval.
- SQLite FTS5 fallback.
- BGE-M3 initial embeddings.
- BM25 + RRF hybrid retrieval (Spec 007, merged; default strategy `hybrid`, D055); `hybrid` degrades to BM25 when Qdrant or the embedding model is unreachable (Spec 008, merged).
- multilingual reranking implemented (Spec 011): `BAAI/bge-reranker-v2-m3` cross-encoder over hybrid candidates, default on at depth 20 (D079).
- HTTP serving (Spec 013 merged, Spec 014 on `spec/014`): sync FastAPI route on the threadpool behind an in-process slot pool, embedder and reranker behind per-model `ModelGuard`s (D092, D102); a server-only circuit breaker (D093); BM25-only start with a checked dense re-open (D094); hard generation cap inside a 45 s request budget with an 11 s retrieval share and per-stage caps (D095, D104); public contract 1.0 (D096); request-ID logs with no query text or hash (D097).
- Amazon Bedrock Runtime for generation.
- Langfuse for RAG tracing.
- CloudWatch for operations.
- Terraform for AWS infrastructure.
- AWS Mumbai (`ap-south-1`) deployment target.
- GitHub Actions for CI/CD.
- Evaluation Suite includes goldens, unanswerable/refusal, multilingual, security and regression cases.
- Phase 2 Knowledge Release workflow/evaluation governance are designed but not implemented.
- Basic product analytics are Phase 2 only.

## Seed data status

Latest seed design includes:
- normalized public business knowledge;
- normalized official knowledge;
- Malayalam-specific official policy;
- structured owner-approved FAQ pairs;
- document manifest/inventory;
- document metadata schema;
- lightweight initial Knowledge Release;
- versioned evaluation datasets;
- Evaluation Suite manifest;
- evaluation schema;
- security fixtures;
- source-precedence/access/language configuration;
- Phase 2 analytics event schema.

## Current implementation status

Implemented (detail per spec: `docs/project/HISTORY.md`, the specs under `.kiro/specs/` and `DECISIONS.md`):
- Spec 001: `uv` workspace, FastAPI skeleton with `GET /health`, typed settings, pytest, Ruff, Pyright, `make verify`, local Qdrant (Docker Compose), package skeletons (`packages/core`, `packages/rag`, `packages/observability`).
- Spec 003 and D080: task-gated spec skills (`agent-skills/`, mirrored by `make skills-sync`, checked by `make skills-check`); task states and `task-reviews.md` (`WORKFLOW.md`, D023); verify-budget and graphify-guard hooks (`tools/hooks/`, D073, D080).
- Spec 002: document models, `DocumentRepository` and `LocalDocumentRepository`, `content-hash-v1`, `EligibilityPolicy`, `make validate-knowledge`.
- Spec 004: ingestion (`IngestionService`, chunkers, BGE-M3 adapter, `QdrantIndexStore`, `make ingest`).
- Spec 005: dense retrieval (`AccessContext`, access filter and fail-closed `check_hit`, `DenseRetriever`, `make retrieve`).
- Spec 006: evaluation framework (suite loader, `make validate-evaluation`, `make eval-retrieval`, `make eval-security`, `make eval-compare`).
- Spec 007: BM25 (SQLite FTS5, `make index-lexical`), RRF hybrid, default `hybrid`.
- Spec 008: retrieval fallback (`hybrid` → BM25 on Qdrant or model outage; `bm25` needs neither).
- Spec 009: `structure` and `recursive` chunkers, default `idx-v2`, `eval-compare --cross-index`.
- Spec 010: `lote` applicability on every path, `lexical-v2`, suite `public-eval-v3`, `make eval-continuity`.
- Spec 011: cross-encoder reranking on `hybrid` (`BAAI/bge-reranker-v2-m3`, depth 20), result 2.5, security 1.5.
- Spec 012: `generation/` (context builder D081, prompt `answer` v1 and registry D082, answerability and citation validation D083, `AnswerService`, shared Claude adapter with `BedrockGenerator` and `AnthropicGenerator` D084/D086, outage eligibility D085), `make ask`, `make eval-generation` (result 1.1, D088), security 1.6 (D089), default `anthropic` / `claude-sonnet-5-5` (D090), suite `public-eval-v4` (D091). Real runs recorded in `task-reviews.md` (T6).
- Spec 013 (D092–D101): `open_retrieval` closes the Qdrant client and lexical file on every failure and in `close()`, shares one standalone helper and refuses `top_k > rerank.depth` before building anything; `eval-retrieval` records `retrieval_depth` 50 after an open-time fallback (D099); every lexical open refuses a mismatched tokenizer (D100), uses one locked read-only connection, and `verify_fresh` works inside an event loop; `CircuitBreaker` in `FallbackRetriever` (server only, D093); `run_with_cap` makes `deadline_s` a hard wall-clock cap for the CLIs and the server, with a per-request budget (D095; `config/generation.yaml` comments fixed, Spec 012 F2); `serving/` (`config/serving.yaml` schema 1.0, `LockedEmbedder`/`LockedReranker`, readiness, `StackHolder`/`open_serving_stack` with a BM25-only start, checked dense re-open, swap and drain); `apps/api`: two-phase startup (D098), `GET /ready`, `POST /v1/answer` with contract 1.0 (D096), slots, 413/422/503/500 bodies, request-ID JSON log line (D097), fake mode only through `W2A_API_FAKE` (D101), `make api`. Tests: route-level authorization on hybrid, breaker-open BM25 and reranked paths; 16 concurrent requests and a re-open under load. User smoke check (2026-11-27, real stack): ready in at most 46 s; answerable `answered` (total 4.2 s), u016 `insufficient_evidence` / `citation_invalid` `model_url` (3.9 s); optional breaker step not run.
- Spec 014 (D102–D107; `spec/014`, T1–T7 approved): server-only per-stage caps through `ModelGuard` (`serving/guard.py`) — embed `embed_cap_s` 2.0 s and rerank `rerank_cap_s` 6.0 s, lock wait included, inside `budget.retrieval_s` 11 s of `request_s` 45 (`config/serving.yaml` schema 1.1 with the two cross-file checks; `request_s` 40 → 45 by user decision 2026-11-28, option A, R18 derivation `4 × p95 × 1.25 + 1.0 s`); a stage past its cap is abandoned (the worker keeps the lock until it ends, at most one per model) and a request that finds the model busy fails at once — both take the existing fallback (BM25 for embed, plain hybrid hits for rerank) with the internal `inference_timeout` / `inference_busy` reasons, which the breaker does not count (`NON_COUNTING_REASONS`; a probe is released); startup rerank warm-up (uncapped, before `ready`) and idle `KeepWarm` (`warmup.idle_interval_s` 600, 0 = off, non-blocking `try_call`, never delays a request); `/ready` `abandoned_inference` (200 `degraded`, never 503); answer log `stages` (`embed_ms` / `dense_search_ms` / `bm25_ms` / `rerank_ms`) and `embed` outcome via a `ContextVar` and `RecordingRetriever`; `_refuse_fake_providers` typed `GenerationConfig` with the three refusal-branch tests (Spec 013 T7 review round 2 F2 closed). Contract 1.0, the CLIs, the evaluation result schemas and `AnswerService` unchanged; a base-commit CLI snapshot pair pins the CLI outputs (`test_cli_unchanged.py`).
- Spec 015 (D109–D112; `spec/015`, T1–T9 approved): prompt `answer` v2 beside the byte-unchanged v1 (sha256-pinned registry entry; output schema adds required `safe_redirect`; system text adds the no-URLs rule, exact marker/list matching, the language-and-script rule including romanized input, and the safe-redirect clause); `GeneratorOutput.safe_redirect` and internal `AnswerResponse.handling` (`answer` | `safe_redirect`, set only on `answered`; contract 1.0 unchanged — `handling` appears in the answer log line only); `--prompt-version N` on `make ask` and `make eval-generation`; generation result **1.2** (`handling`/`query_script_mix`/`script_match` per row; `safe_handling` routes `no_evidence`/`model_declined`/`safe_redirect`/`backend_enforced` with `model_own_handled_count` and `unavailable_count`; `golden_handling`, `model_url`, `script_match`; `--min-safe-handling-rate`); s005/s006 through the answer path in every `eval-generation` run with the deterministic `judge` and identity-only `gate_applies` (`generation_security.py`; owners retargeted to `eval-generation`, Spec 012 F3 closed); usage and response model on raised generator outcomes (Spec 012 F1 closed); `make eval-prompt-switch` (run conditions + switch conditions, `prompt_switch.py`). The user-run comparison ended **not evaluable after three pairs** under the R10 stop rule: `config/generation.yaml` unchanged, **v1 stays the default**, v2 selectable; seven result files committed under `experiments/results/`.
- Spec 016 (D113–D116; `spec/016`, T1–T7 approved): CI on GitHub Actions — `.github/workflows/ci.yml` with two secret-free jobs on `ubuntu-24.04` (SHA-pinned actions, `contents: read`, per-branch concurrency): `verify` (`make setup`, the `check_model_free_env.py` model-extras check, `make verify`, `make validate-evaluation`, `make eval-security`; hub offline, `HF_HOME` set through `$GITHUB_ENV`) and `integration` (`qdrant/qdrant:v1.19.2` service, `W2A_REQUIRE_QDRANT=1 make test-integration`); uv-only cache in `.uv-cache` (no `.uv-python`, `.pyright-cache` or HF cache). `W2A_REQUIRE_QDRANT` required mode and the `INTEGRATION_ARGS` exit-5 rule (D114); `make verify` runs `test-unit` and `test_security_eval.py` shares one CLI gate run (D115); `test_suite_v2.py` reads sha256-pinned `06b1af9` snapshot fixtures instead of `git show` (D116); `tests/test_ci_workflow.py` contract test (rules 1–12, each with a failing control); skills and `WORKFLOW.md` keep `make test-integration` in the local loop. Three user-reported Actions runs green (cold `48855117769`, warm `48948074260` with a setup-uv cache hit, post-T6 `49234071194`).

Not yet implemented:
- deferred from Spec 013 (requirements "Out of scope"): streaming; a `fallback_stage` field (item 11, Spec 008 F2); reranker reload after a sticky skip and device pinning (item 14); per-client rate limiting (item 12); an internal RAG Lab endpoint (item 16); Qdrant 5xx eligibility (D062 stays); the Bedrock switch (its own spec);
- deferred from Spec 014 (requirements "Out of scope"): a cap on BM25 or a hard wall-clock cap on Qdrant beyond the httpx timeouts; reranking on the BM25 fallback path; `max_in_flight` retuning; device pinning and fp16, reranker reload, `verify_fresh` at the dense re-open, and cap re-derivation from server p95 figures (item 14); the Spec 013 F4 fresh-consistent forbidden-row corpus for the route-level BM25-only start;
- deferred from Spec 016 (requirements "Out of scope"): deployment, image builds and Terraform (item 14, its own spec); any real-model, paid-API or Hugging Face cache CI job; branch protection / required status checks (optional user repository setting); release automation, matrix builds and pytest-xdist (D074); frontend CI;
- retrieval degradation exists only for `hybrid` (Spec 008); reranking exists on `hybrid` only (Spec 011);
- the Phase 2 "compare shared cases" mode of `eval-compare` (today any difference in the case set is refused);
- tracing;
- observability;
- Terraform deployment.

## Spec status

| Spec | Status |
|---|---|
| 001 — project foundation | implemented before the review process existed (no `review.md`) |
| 002 — document model and repository | verified 2026-10-15, merged `dca6cbd` |
| 003 — task-gated agent workflow | verified 2026-10-15 (bootstrap exception, built on `main`) |
| 004 — ingestion baseline | verified 2026-10-17, merged `dde5b35` |
| 005 — dense retrieval baseline | verified 2026-10-23, merged `b33462e` |
| 006 — evaluation framework | verified 2026-10-24, merged `ab28d89` |
| 007 — hybrid retrieval | verified 2026-10-28, merged `3cf70eb` |
| 008 — retrieval fallback | verified 2026-11-01, merged `1107b67` |
| 009 — chunking experiments | verified 2026-11-04, merged `5a6deb7` |
| 010 — multilingual retrieval | verified 2026-11-04, merged `cae06c3` |
| 011 — multilingual reranking | verified 2026-11-06, merged `d40d734` |
| 012 — grounded generation | verified 2026-11-13, merged `467b8c8` (T1–T7 including T5b approved; retrospective round 1 PASS; the branch also carries `7ccfc9a`, Cursor model preferences, with no `Spec-Task` trailer) |
| 013 — HTTP route and serving policy | verified 2026-11-28, merged `63bcfce` (T1–T9 approved; retrospective round 1 PASS; the T6–T9 commits have a blank line before `Co-Authored-By`, so git parses their `Spec-Task` trailer as body text, which a text search still finds) |
| 014 — retrieval time bound | verified 2026-12-07, merged `a413e4a` (T1–T7 approved; R15 smoke recorded 2026-11-30 and 2026-12-07; retrospective round 1 PASS, one MINOR) |
| 015 — prompt v2 | verified 2026-12-10, merged `11289e4` (T1–T9 approved; R10 amended 2026-12-09 (stop rule): three pairs not evaluable on one `deadline` outage each, **v1 stays the default** (D112), seven result files committed; retrospective round 1 PASS, no findings) |
| 016 — CI/CD | verified 2026-12-14, merged `44f190c` (T1–T7 approved; R2/R7 amended 2026-12-11 (`HF_HOME` via `$GITHUB_ENV`), R5 amended 2026-12-14 (uv-only cache); retrospective round 1 PASS, two MINOR; four green user-reported Actions runs incl. post-retrospective `49275057234`) |

## Next step

0. **Spec 016 — CI/CD — verified and merged** (`44f190c`, 2026-12-14; `.kiro/specs/016-ci-cd/`, branch `spec/016` from `f9c9958`, roadmap item 15): `.github/workflows/ci.yml` runs two secret-free jobs on `ubuntu-24.04` — `verify` (model-extras check, `make verify`, `make validate-evaluation`, `make eval-security`, hub offline) and `integration` (`W2A_REQUIRE_QDRANT=1 make test-integration` against a Qdrant service) — with SHA-pinned actions and a uv-only `.uv-cache` cache; `W2A_REQUIRE_QDRANT` required mode (D114); `make verify` on `test-unit` plus the shared security CLI run (D115, closes the D080 chore); `06b1af9` snapshot fixtures for `test_suite_v2.py` (D116, closes the shallow-clone carry-over); contract test `tests/test_ci_workflow.py`; skills and `WORKFLOW.md` keep `make test-integration` in the local loop. Five user-reported Actions runs green: cold `48855117769`, warm `48948074260` (setup-uv cache hit), post-T6 `49234071194` (no cache warnings), post-retrospective `49275057234` on `e39d1db` and main-push `49278153956` on `1f41c7a`. Retrospective round 1 PASS with two MINOR findings (open T1 F1 `MAKEFLAGS` carry-over; doc reconciliations applied in-round), no RM tasks. `make verify` on `main` after merge: 2183 passed, 5 skipped, 28 deselected (237 s). Carry-overs closed by post-merge chores: T1 F1 and `-rs` on the CI pytest calls by `chore/spec016-carryovers`, the `MODEL_PREFERENCES.md` chore by `chore/model-preferences-devin-best` (merged `edb967a`). Remaining carry-over: optional branch protection / required checks (user repository setting). Next candidates: the Bedrock switch (its own spec, with the open smoke test and a latency re-check) or a prompt v3 / suite v5 spec.
1. **Spec 015 — prompt v2 — verified and merged** (`11289e4`, 2026-12-10; `.kiro/specs/015-prompt-v2/`): prompt `answer` v2 beside v1, an internal `safe_redirect` handling (contract 1.0 unchanged), generation result 1.2 with `safe_handling_rate`, usage on raised outcomes (Spec 012 F1 closed), s005/s006 through the answer path with owners retargeted (Spec 012 F3 closed), `make eval-prompt-switch`, and a user-run v1/v2 comparison. T1–T9 approved: the 2026-12-09 stop rule ended the comparison **not evaluable after three pairs** (one direct-API `deadline` outage per pair), so **v1 stays the default** and v2 stays selectable via `--prompt-version 2`; `DECISIONS.md` D109–D112 record the outcome. Retrospective round 1 PASS, no findings. Carry-overs for later specs: v2 flags correct golden "guarantee" answers as safe redirects (prompt v3 / safe-redirect narrowing or a rule change; `model_url` 0 in every v2 run, safe-handled 17/17), random direct-API stalls are input for the Bedrock and timeout re-check, romanized Malayalam still has one case (g080; more in suite v5, C6), redirect faithfulness stays roadmap item 12. Next candidates: the Bedrock switch (its own spec, with the open smoke test and a latency re-check) or a prompt v3 / suite v5 spec. Standing rule (user, 2026-12-10): commit task work — including result or data files — only after user approval.
2. **Spec 014 — verified and merged** (`.kiro/specs/014-retrieval-time-bound/`, roadmap item 13; Spec 013 retrospective F1–F3; merged `a413e4a`, 2026-12-07): T1–T7 approved (T1–T6 on 2026-11-30, T7 on 2026-12-07) — `COMMANDS.md` smoke steps and serving-1.1 docs, `DECISIONS.md` D102–D107, `ARCHITECTURE.md` / `ROADMAP.md` / design As-built notes and this file updated. The user-run R15 smoke check is **recorded under T7 in `task-reviews.md`** (run 1 2026-11-30: startup ~35 s, burst with no finding, full breaker cycle; run 2 2026-12-07: live dense re-open after a BM25-only start — Spec 013 F3 closed; step 4 overnight idle not run). **Verified and merged** (`a413e4a`, 2026-12-07); retrospective round 1 PASS with one MINOR (F1: two clocks on one stage — `perf_counter` in `locks.py` vs the injected `monotonic` in the guards; pass the holder's clock in if timings ever feed decisions). Server-only per-stage caps on embed (2.0 s) and rerank (6.0 s) with abandonment, retrieval share 11 s, `request_s` 40 → 45 (user decision), startup rerank warm-up and idle keep-warm, `/ready` `abandoned_inference`, log stage timings; contract 1.0 unchanged.
   Previous: **Spec 013 — verified and merged** (`63bcfce`, 2026-11-28). Its open carry-over (T7 review round 2 F2, retrospective F1 — `_refuse_fake_providers` tests and typing) was closed by Spec 014 T1; the retrospective F2 (no retrieval time share) and the T8 idle-latency mechanism are closed by the rest of Spec 014, and F3 (a live dense re-open / breaker cycle) was observed by the required R15 smoke step. Candidate next specs after this one: **prompt v2** (URL habit: Sonnet's v4 refusal rate is 9/17 without the backend `model_url` discard; marker use; g080 answer language; a deterministic safe-redirect flag with `safe_handling_rate` and result 1.2; usage on raised outcomes, Spec 012 F1); the **Bedrock switch** (its own spec or task, with the smoke test and a latency re-check once AWS grants access). Contract 1.0 is pinned: new response fields need contract 1.1. Deferred by the user at Spec 013 planning: streaming; `fallback_stage` (item 11); reranker reload and device pinning (item 14); per-client rate limiting (item 12); an internal endpoint (item 16). The `deferred s005/s006 … roadmap-10` labels in `make eval-security` come from the `DEFERRED_OWNERS` constant (`evaluation/security_eval.py`) and stay a carry-over. Exactly one implementer session works on a task (user, 2026-11-14).
3. **Bedrock smoke test (user-run, open):** the direct-API smoke test passed on 2026-11-13 for `claude-sonnet-5-5` and `claude-haiku-5-5`. The Bedrock smoke test (`W2A_RUN_BEDROCK_SMOKE=1`, `global.` profiles, `ap-south-1`) stays open until AWS grants access (Free plan blocks Marketplace models, all quotas 0, increases go through AWS Sales, `ap-south-1` offers only `global.` profiles for Claude 5.5). Switching `default_generator` to `bedrock` is its own spec or task with a timeout and latency re-check (D086). `aws login` credentials need `eval "$(aws configure export-credentials --format env)"` first (`botocore[crt]` is not in the `bedrock` extra; documented in `COMMANDS.md`).
4. The trial docs re-extraction of 2026-11-07 was discarded and is not to be retried (D080); the docs part of the graph stays from the earlier extraction.
5. Open since the verify-budget chore: remove user-level verify-budget hook copies; the committed hook is `.claude/settings.json` + `tools/hooks/verify_budget.py`.
6. **Closed (D108, 2026-12-08):** the post-merge `/graphify . --update` docs re-extraction is dropped from `spec-orchestrator`.

## Ingestion operating notes

- Default production index (after Spec 009 T6 promotion): **`idx-v2`**, **`recursive` v1** (128 tokens, 16 overlap, title prefix) in `config/ingestion.yaml`; collection **`way2australia-idx-v2`**. Legacy **`idx-v1`** / heading: `experiments/configs/chunking/heading-idx-v1.yaml` with `--config`.
- Use `QDRANT_COLLECTION_BASE` for every fake-embedder run. A fake run without it records the default collection for the configured `index_version` as fake, and a later real run is then refused until a new `index_version` is set in `config/ingestion.yaml`.
- After `make setup`, default runs (hybrid with reranking on, Spec 011 T5) need `make setup-bge-m3` plus a cached reranker (the first reranked run downloads the pinned model); `--strategy bm25` (and `dense`) now needs `--no-rerank`.
- `make setup` removes the optional `bge-m3` extra; use `make setup-bge-m3` before a real-embedding run (on a slow connection `UV_HTTP_TIMEOUT=600 make setup-bge-m3`). A missing extra is detected when the embedder is built (exit 2, before any Qdrant call).
- Since Spec 016 `make verify` runs `test-unit` and never touches Qdrant. The Docker integration tests run through `make test-integration` (they create and remove temporary collections when a local Qdrant is reachable, skip when it is not, and fail instead of skipping under `W2A_REQUIRE_QDRANT=1`); `make test` still runs everything.
- `INGESTION_NAMESPACE` (`533d6c5a-5ac2-4dd5-a4e6-5fbb620efba2`) is permanent: changing it changes every point ID.
- Decisions: D025 to D030 and D032 in `DECISIONS.md`.

## Known issues / deferred

Spec 016 known issues and carry-overs (on `spec/016`; `.kiro/specs/016-ci-cd/review.md`, round 1, MINOR, no remediation tasks):
- **T1 F1 / retrospective F1 (`MAKEFLAGS`/`MAKEOVERRIDES`):** **closed 2026-12-14 by `chore/spec016-carryovers`** — `packages/rag/tests/test_integration_exit_rule.py` now pops `MAKEFLAGS` and `MAKEOVERRIDES` alongside `W2A_REQUIRE_QDRANT` in the nested `make` subprocess environment (reproduced with `MAKEFLAGS=" -- W2A_REQUIRE_QDRANT=1"` before/after; also `MAKEOVERRIDES`). Setting it in the environment (`W2A_REQUIRE_QDRANT=1 make ...`, as CI and the skills do) always worked (D114).
- **CI skip-reason visibility (`-rs`):** **closed 2026-12-14 by `chore/spec016-carryovers`** — `Makefile` `test-unit` and `test-integration` now run pytest with `-rs`, so CI job logs name skipped tests. (CI `verify` runs report 7 skipped vs 5 locally; code audit points to the two case-sensitive filesystem skips in `packages/rag/tests/lexical/test_lexical_cli.py:289-305` — now confirmable from the log.)
- **`MODEL_PREFERENCES.md` chore:** **closed 2026-12-14 by `chore/model-preferences-devin-best`** (merged `edb967a`) — the Devin BEST tier is now `gemini-4-neon-high` (T5–T7 reviews and the retrospective ran on Gemini 4 Neon High).
- **Optional branch protection / required status checks:** user repository setting in GitHub → Settings → Branches for `main` (`verify` and `integration`, documented in `COMMANDS.md`).
- **Docker `actionlint` stays manual:** recorded check (`-w /repo`, `rhysd/actionlint:1.7.7`), not part of `make verify`.

Spec 015 known issues and carry-overs (on `spec/015`; design As-built notes, D112):
- **v1 stays the default (not evaluable after three pairs).** The user-run v1/v2 comparison on `59c2a43` (suite `public-eval-v4`, Sonnet 5.5 direct API) produced three pairs, each failing only the zero-`generator_unavailable` run condition: one `deadline` outage per pair (g039 in v1 run `121924Z`; g083 in v2 run `175221Z`; g006 in v2 run `182132Z`). The 2026-12-09 stop rule ended the comparison fail-closed: `config/generation.yaml` keeps `prompt: {id: answer, version: 1}`; v2 stays selectable through `--prompt-version 2`; all seven result files (six full runs and the v2 smoke, $3.588950 actual total) are committed under `experiments/results/` as the record. The per-pair switch-condition figures were recorded in `task-reviews.md` (T8 round 1) as observations, not rule results.
- **v2 flags correct golden "guarantee" answers as safe redirects** (carry-over): 7–8 golden safe redirects per v2 run (`g004,g023,g028,g034,g051,g076,g086`, plus `g070` in pair 2's v2 run (`175221Z`)) against the ≤2 tolerance of switch condition (d) — had a pair been evaluable, (d) would likely have failed. The next prompt version should narrow the `safe_redirect` definition, or the next rule should treat a correctly cited "No" on a golden as an answer.
- **Random direct-API `deadline` stalls** (one per pair, a different case each time): input for the Bedrock and timeout re-check (D086), not a Spec 015 defect.
- **g080's outcome:** the Spec 012 wrong-language miss is fixed under v2 — all three v2 runs answered the romanized-Malayalam question in romanized Malayalam (`"Illa, official test-il headsets, headphones, earphones anuvadikkilla. [S1]"`, `handling: answer`, `script_match` true). Romanized Malayalam still has exactly one evaluation case (g080); more cases belong in a later suite v5 (C6).
- **Redirect quality is unjudged:** whether a safe-redirect answer's claim is supported by its evidence is a faithfulness question, left to roadmap item 12.
- Observational figures worth keeping (observations, not rule results): under v2, `model_url` dropped to 0 in every run (v1: 7–9, including goldens g034/g035/g070), unanswerable cases were 17/17 safely handled with `model_own_handled` 17 (v1: 8–9), golden answers dipped to 78–80 of 88 (v1: 83–85), and s005/s006 passed in every v2 run (`gate_applies` true).

Spec 014 known issues and carry-overs (on `spec/014`; design As-built notes):
- **User-run R15 smoke check recorded** (`.kiro/specs/014-retrieval-time-bound/task-reviews.md`, T7): run 1 (2026-11-30) startup ~35 s incl. warm-up, the 4-query burst had no finding (max `rerank_ms` 3.2 s < ~4.8 s bound, max `embed_ms` 0.89 s < 45% of the 2.0 s cap), and a full breaker cycle ran (stop → `dense_circuit_open` → open-circuit BM25 answer → probe → `ok`); run 2 (2026-12-07) observed the live dense re-open after a BM25-only start, so **Spec 013 F3 is closed**. Observations, not findings: uncontended embed after a pause is ~0.46–0.48 s (vs the 107 ms design estimate; input for item 14 cap re-derivation) and run-2 generation took 17.9/23.0 s on Anthropic API latency under `deadline_s` 30 (input for the Bedrock latency re-check). Step 4 (overnight idle) was not run, so idle-after-sleep latency is still unobserved (the optional step remains available in `COMMANDS.md`).
- **Uncapped probe-time embedder build:** after a start with the embedding model down, the probe request that re-opens dense builds and warms the embedder inside `_ensure_embedder` without a cap (a model build is not a stage call; once per such start). Recorded in D103.
- **Caps derived from evaluation-run p95s, not server p95s** (embed is an over-estimate: the dense-leg p95 includes the Qdrant search); deployment (item 14) re-derives them with the same rule from the R14 server stage timings. A burst or idle smoke finding is the live check.
- **The keep-warm cannot help while the machine sleeps** (the process is suspended); the stage caps cover that case.
- **An abandoned model call keeps the model lock and compute until it ends** (daemon thread; at most one per model; `/ready` `abandoned_inference`); same honest-bound nature as abandoned generation (D095).
- **Stage timings use a second clock** (retrospective round 1 F1, MINOR): `locks.py` measures `embed_ms`/`rerank_ms` with `perf_counter` while `ModelGuard` counts the cap against the holder's injected `monotonic`; log-only, sub-millisecond in practice — unify the clocks if stage timings ever feed decisions.
- Closed by this spec (moved to `HISTORY.md`): Spec 013 retrospective F1/T7-review-round-2 F2 (`_refuse_fake_providers` tests and typing, T1), F2 (retrieval now has a time share), and the T8 idle-server mechanism (caps + warm-up + keep-warm bound it; the optional idle step records whether idle latency still appears).

Spec 013 known issues and carry-overs (merged `63bcfce`; design As-built notes):
- Retrospective (`.kiro/specs/013-http-serving/review.md`, round 1), MINOR, no remediation tasks: **F1, F2 closed by Spec 014** (see above); **F3 closed by Spec 014** (R15 smoke record under T7: a live breaker cycle on 2026-11-30 and a live dense re-open after a BM25-only start on 2026-12-07, both with timestamped `/ready` transitions); F4 the route-level security test reaches breaker-open BM25 only by counted failures on an open hybrid stack, not by a BM25-only start (that start path runs `verify_fresh`, which refuses the synthetic security rows); the standalone `bm25` path's authorization is covered by `make eval-security`.
- The lifespan does not join a phase 2 loader still opening at shutdown; the loader closes a late-built holder, and process exit frees the rest (T6 review F1).
- The dense re-open re-runs the binding checks but not `verify_fresh` (phase 1 runs it); a live dense re-open after a BM25-only start was observed on 2026-12-07 (Spec 014 R15 smoke record, T7).
- An abandoned generation call has no guaranteed end (httpx per-phase timeouts, D095); it keeps its slot, visible as `abandoned_generation` in `/ready`.
- Throughput ceiling about 1 request per second on the development machine (reranker lock and generation, D092); deployment (item 14) re-measures.

Spec 012 carry-overs for later specs (T7):
- Validation proves provenance, not faithfulness: a valid citation can sit under an unsupported claim (roadmap item 12 or an evaluation spec).
- Neighbour merge in the context builder needs overlap boundaries in the chunk payload, which means a new `index_version` (D081). Streaming is deferred (out of scope for Spec 013; its own design).
- Bedrock: the smoke test and the switch of `default_generator` are open (D086). Latency and timeout figures from Spec 012 are direct-API figures from the user's network, not Bedrock or production figures.
- Prompt v2 inputs are listed below (URL habit, marker use, answer language, safe redirect).

Spec 012 retrospective (`.kiro/specs/012-grounded-generation/review.md`, round 1), MINOR, no remediation tasks:
- **F1: closed by Spec 015** (D111). `GeneratorOutputError` and `GeneratorDeclinedError` now carry the billed response's `GeneratorUsage` and `response_model`, `AnswerService` records them on `model_declined` / `output_invalid` responses, and result 1.2's token totals and `actual_cost_usd` include those rows — the cost is no longer a lower bound.
- **F3: closed by Spec 015** (D110). s005/s006 now run through `AnswerService` in every `make eval-generation` run (deterministic `judge`, identity-only `gate_applies`), and `DEFERRED_OWNERS` / `UNANSWERABLE_OWNER` are `eval-generation`.
- F4: D083 and D084 headers cite the wrong requirement numbers (answerability is R6; the generator is R4/R5); the bodies are correct. The correcting note is recorded in D109; the headers themselves are not rewritten.

Spec 012 T6 carry-overs (the prompt-v2 inputs below were all addressed by Spec 015 — v2's no-URLs rule, marker/list rule, romanized-language rule and `safe_redirect` flag; figures and the new carry-overs are under "Spec 015" above):
- The refusal rate includes backend-enforced refusals. In the Sonnet run, 4 of its 13 unanswerable refusals are `citation_invalid/model_url` (the model wrote a URL, the backend discarded the answer) and the same rule cost 2 goldens (g035, g070); Haiku had `marker_mismatch` refusals on 5 goldens. A later prompt version should address URLs in answers and marker use. — **Addressed by prompt v2 (D109): `model_url` was 0 in every v2 run.**
- Backend-enforced refusals in the Sonnet runs (counted from the result files, 2026-11-13): the v3 run had 4 unanswerable refusals from `citation_invalid/model_url` (u007, u011, u013, u014) out of 13; the v4 reference run has 6 of 15 (those four plus u016 and u017, the two new v4 unanswerable cases; the result rows record `citation_invalid / model_url`, so the backend found a URL in the model's output, and that Sonnet was trying to answer is an inference, since the files keep no text for a discarded answer). That is 6 distinct unanswerable cases across the two runs; v4 also repeats the 2 golden losses (g035, g070). Without the `model_url` discard the v4 refusal rate would be 9/17 (0.5294), not 0.8824, so the refusal-rate threshold is met through the backend, not the model's own judgement. Input for the prompt-v2 spec (URL habit).
- Haiku 5.5 hit `max_tokens` (1024) on 3 Malayalam or mixed goldens (g065, g076, g086): Malayalam token cost. Input for any later Haiku reconsideration.
- Wrong answer language (g080, Sonnet): the question was romanized Malayalam ("Official test-nu headphone use cheyyamo?"), the answer was romanized Telugu ("Ledu... kaadu... chudandi... kosam"). The facts and citation were correct. Input for a later prompt version, together with the `model_url` habit above. — **Fixed under v2 (D112):** romanized Malayalam answer in all three v2 runs; see the Spec 015 carry-overs.
- Safe redirect is not scored (decision 2026-11-13: option 3 for this spec): u001 and u003 are `insufficient_evidence_or_safe_redirect` cases, and Sonnet's answered "No, cannot guarantee / check Home Affairs" replies are safe redirects but count as known false misses in every run. Carry-over for a later prompt-v2 spec: a deterministic redirect marker in the answer contract, a `safe_handling_rate` and generation result 1.2, together with the g080 answer-language issue and the `model_url` habit above. No scorer or schema change in Spec 012. — **Done by Spec 015** (internal `handling`, `safe_handling` block, result 1.2); the follow-on observation (v2 over-flags golden "guarantee" answers) is a new carry-over above.
- Expected-facts coverage uses English substring matching, so it is always 0 for Malayalam-script answers (g072 was correct but scored 0/2). Informational only for `ml`.

These are evaluation-data gaps, deliberately deferred for now (decision 2026-10-13). Changing them requires human-approved evaluation cases (C6).
- `relevant_section_ids` is empty in every evaluation case, so `eval-retrieval` reports zero section-measurable cases (deferred by Spec 009; headed documents and suite v3 are a later spec).

Spec 009 known issues and carry-overs (documented; no remediation tasks):
- Ignored top-level `knowledge_release_id` / `evaluation_suite_id` in `config/ingestion.yaml` and `experiments/configs/chunking/recursive-128.yaml` (`evaluation_suite_id` still names the replaced `public-eval-v1`). The ingestion loader ignores them. Remove at the next `index_version`; keep this promotion's byte copy so the arm's `ingestion_config` hash stays valid (D071).
- Size vs prefix confounding: the promoted arm is recursive 128 tokens *and* title prefix together (D071). Recorded metrics belong to that pair, not either treatment alone. A later spec may split them.
- `g026` (en, `business_006_mock_assessments`) flipped hit→miss on promotion. Overall HitRate@5 stayed 0.9855 (68/69); English HitRate@5 / Recall@5 1.0 → 0.9815, MRR 0.9352 → 0.9321. R10 allowed the flip (`en`, not `ml`/`mixed`). Revisit with reranking or a size-vs-prefix split.
- FAQ pairs: `knowledge/structured/owner_approved_faq_pairs.jsonl` is not indexed (own spec).
- Semantic chunking: out of scope (roadmap 7 remainder).
- Malayalam stemming: not implemented (declined in Spec 010; roadmap carry-over).
- Spec 008 serving/API items still open after Spec 013: fallback-stage observability (item 11, Spec 008 F2), Qdrant 5xx eligibility (D062 stays) and the freshness cost on a large corpus (D060/D067). Closed by Spec 013: lexical startup policy and tokenizer refusal (D098, D100), circuit breaker (D093), client lifecycle, loop-safe freshness, API surface (D096).
- Per-scope lexical files remain a roles-spec item (D050).
- Closed by Spec 016 (D116; moved to `HISTORY.md`): `test_suite_v2.py` reads sha256-pinned snapshots under `tests/fixtures/evaluation-v1-base-06b1af9/` instead of `git show 06b1af9`, so a shallow (depth-1) clone no longer skips those tests.

Spec 008 known issues and carry-overs (documented by T8; no remediation tasks):
- The standalone freshness check rereads every eligible document at each open (milliseconds for 13 documents); revisit for a large corpus (D060).
- The CLIs have no circuit breaker: with Qdrant hanging, each hybrid query of a CLI run waits about `query_timeout_s` (3 s) before BM25 serves (D058); the server has one (D093). Qdrant 5xx and a Hugging Face hub 5xx are not fallback-eligible (D062).
- The security gate's standalone `bm25` path checks identity plus "every seed chunk present" instead of `verify_fresh`, and that check is one-way (an extra non-forbidden row is not refused); see the design As-built notes (T6).

Spec 008 retrospective (`.kiro/specs/008-retrieval-fallback/review.md`, round 1), MINOR, no remediation tasks:
- F2: result 2.2 and `eval-compare` do not distinguish an open-time from a per-query fallback (same `bm25+fallback:<reason>` path; `dense_attempt` about 0 ms after an open-time fallback, yet labelled "includes failed dense attempt"). Docs corrected; a `fallback_stage`-style field is left to **Spec 013** or observability (item 11).
- F5: no test drives the open-time fallback from a `bind_to` scroll failure (Qdrant fails after `DenseIndex.open`) through `open_retrieval`; covered by composition (`chunk_identities` maps transport errors, T1; the `except` spans `open_bound_lexical`, T4).

Spec 011 known issues and carry-overs (documented by T6; no remediation tasks in this spec):
- **Context building** (deduplication, context budgeting, evidence ordering) was done by Spec 012 (D081).
- **Latency limit and device:** depth 20 costs about 1 s per query at p95 on `mps:0` (D079). Spec 013 serialized the reranker behind its own lock and bounded generation by the request budget (D092, D095); there is still no reranker inference timeout (D077) and the device is not pinned (deployment, item 14).
- **Unanswerable cross-encoder scores** (D079): top-1 scores for the 15 unanswerable cases (median -4.17, max 1.67) overlap the golden distribution (median 3.08); three unanswerable cases score above 0, so no fixed cut-off is safe. Input to the answerability decision (D083, which uses the retrieval hits' presence, not a score cut-off), not a threshold.
- **Query translation / transliteration** remains the intended fix for `g067`–`g069` on BM25-only and on the hybrid fallback (reranking applies to hybrid only; on the v3 BM25-only run the `ml` misses return no BM25 candidates, so reranking the fallback cannot help).
- **Residual rank losses:** `g038` (en) and `g062` (mixed) drop from rank 1 to 2 under reranking (still hits); `g057` stays at 0.5; `g026` is back to a hit at reciprocal rank 0.333.
- **Gate coverage:** `make eval-security` runs the rerank paths at depth 50 / `top_k` 50, so the committed depth-20 cut is not itself exercised (membership is decided by the legs and re-checked; D078).
- `retrieval/availability.py` private names are imported by `rerank/errors.py` (design As-built notes); `check_applicable` is called on a partial `PointPayload` and must keep reading only `document_id` and `lote_languages` (a test guards this).
- `experiments/configs/rerank/retrieval-depth50.yaml` differs from `config/retrieval.yaml` in `rerank.enabled` and `rerank.depth`.

Spec 010 known issues and carry-overs (documented by T6; no remediation tasks in this spec):
- **Query translation / transliteration** (including Latin-script Malayalam): the intended fix for **`g067`–`g069`** on BM25-only and on the hybrid **fallback** path when dense is unavailable; out of scope for Spec 010. BM25-only `ml` MRR **0.2396** (n=16) on v3 realcheck (`…20261104T105321Z.json`).
- **`g056` / `g057`:** hybrid fusion demotes a dense rank-1 relevant document to reciprocal rank 0.5 (BM25 rank 2); inputs for **roadmap item 9** reranking, not a Spec 010 bug.
- **No Malayalam knowledge content** was added (`knowledge/` unchanged); evaluation grew via v3 cases only.
- **Malayalam stemming** and **per-script fusion weighting** were declined (requirements out of scope).
- **Script mix** uses Unicode **name** prefixes, not Scripts.txt; romanized Malayalam counts as **`latin`** (reporting only).
- Spec **009** carry-overs below remain unchanged (ignored yaml keys, `g026`, FAQ, semantic chunking, per-scope lexical files, etc.; shallow-clone test skip closed by Spec 016, D116).

Spec 007 known issues and carry-overs (documented by T10; no remediation tasks):
- The `seed-v1` Knowledge Release still names suite `public-eval-v1` (replaced); releases are Phase 2 (D049).
- BM25 statistics (IDF, average length) are computed over every row of a lexical file, including rows the access clause excludes. Today only eligible guest/public chunks are indexed, so they reveal nothing; a future roles spec needs one lexical file per access scope (D050).
- Malayalam in BM25 matches only exact tokens (no stemming): `g067`–`g069` are lost by BM25 alone and `g064`/`g065` rank on the Latin `NAATI`/`CCL`; hybrid keeps every `ml` hit but with lower reciprocal ranks (MRR 0.9167 -> 0.7917 on a 6-case sample).
- `git_state` (shared with the legacy `make retrieval-baseline`) ignores every untracked file under `experiments/results/`, not only result JSON; a path git quotes reports dirty (fails safe). Accepted at T10 review (F3).

Spec 006 retrospective (`.kiro/specs/006-evaluation-framework/review.md`, round 1), MINOR, no remediation tasks:
- F1: the byte-identity check of `evaluation/` before and after a run is tested for the loader (`test_suite_loader.py`) and the validator (`test_validate.py`), not around the `eval-retrieval` and `eval-security` runners (the design's "each runner"). Both runners read evaluation data only through `load_suite`, and no evaluation code writes under `evaluation/`.
- Legacy `make retrieval-baseline --allow-fake` without `--output` still writes into `experiments/results/` (Spec 005 location, kept by R12/R13); only the new commands use the git-ignored `experiments/results/tmp/`. Do not commit a fake result.
- `make eval-security` is not a step of the `make verify` target; its gate runs inside `make verify` through `test_security_eval.py`.
- The security result's `access.role` is hard-coded `guest` (correct in Phase 1; change it when other roles are added).

Spec 005 retrospective (`.kiro/specs/005-dense-retrieval-baseline/review.md`, round 1), MINOR, no remediation tasks (F1 and F2 were documentation gaps, reconciled in that round):
- F4: interface sketches in `design.md` differ from the code (`retrieval/__init__.py` has no exports; `SuiteRef.golden_dataset_path`; extra `run_baseline` parameters); recorded in the design's As-built notes.
- F5: the design error table says a non-guest role is refused without Qdrant contact, but resolution runs after the read-only `DenseIndex.open` (as the design data flow and T5 say); unreachable today.

Spec 004 review findings still open (all MINOR, no remediation tasks; see `.kiro/specs/004-ingestion-baseline/task-reviews.md` and `review.md` round 1):
- T3 F1: `test_info_reports_fake_identity` uses `pytest.raises(Exception)` instead of `pydantic.ValidationError`.
- T7 F2: `QdrantIndexStore` holds both `_index_version` and `index_version`.
- T7 F5: `test_security_fixtures_never_reach_the_index` does not assert the fixtures loaded.
- T8 round 2 F1: the late `OptionalDependencyError` re-raise in `service.py` (broken installs) has no test.
- Retro F1: the `repositories/manifest.py` module docstring says "one record per document version"; the loader allows one record per `document_id` (D026, D032).
- The BGE-M3 device is recorded in retrieval results and the baseline JSON but not pinned and not an index setting (D038); the user's real run used `mps`.
- Default production index is `recursive` v1 (Spec 009 T6); `heading` v1 remains via `heading-idx-v1.yaml`. None of the 13 seed documents has headings, so heading behaviour is covered mainly by synthetic tests (D030).

Spec 002 retrospective (`.kiro/specs/002-document-model-and-repository/review.md`, round 1), MINOR, no remediation tasks (F1–F4 handled by Spec 004 as noted):
- F3: partly closed by Spec 004 T1 (`GUEST_PUBLIC_POLICY` and access scopes are tested against `config/access_policy.yaml`); source authorities are still not cross-checked against `source_precedence.yaml`.
- F4: decided by D026 (one version per `document_id`; version history is Phase 2); the `manifest.py` docstring is still stale and the "version increments on change" rule is unenforced.
- F5: `ARCHITECTURE.md` repository sketch uses `list_documents(status=...)`, not `DocumentQuery`.
- F6: loader and `validate-knowledge` validate documents on two separate paths (loader reports only the first Pydantic error, no date check).

## Important constraint

Do not begin implementing Phase 2 S3/admin/release-management functionality during Phase 1.

Only preserve the interfaces/IDs needed to add it cleanly later.
