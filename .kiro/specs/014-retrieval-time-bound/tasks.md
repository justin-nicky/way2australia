# 014 — Retrieval Time Bound Tasks

Status: verified (2026-12-07, merged a413e4a) (branch spec/014, base ac31060)

Implement the tasks in order; each depends on the ones before it. Requirements: `requirements.md` (approved 2026-11-28; R2 and R15 amended at design approval, see its change log). Design: `design.md` (approved 2026-11-28). Branch `spec/014` from `main` `ac31060`.

Rules for every task:
- **Protected paths.** `knowledge/` and `evaluation/` never change. `config/` changes only as each task's "Allowed protected-path changes" line says. Every task checks `git status --porcelain -- evaluation knowledge config`, and the reviewer compares the output with the allowed list.
- **Server only (R7).** Guards, caps, the busy fallback, the rerank warm-up score and the keep-warm are built only by `open_serving_stack` / `StackHolder`. No CLI module (`retrieval/cli.py`, `evaluation/*`, `generation/cli.py`, `ingestion/cli.py`) is edited, except where a task names a test it adds. Retrieval, security and generation result schemas (2.5, 1.6, 1.1), `RetrievalResult`, `AnswerResponse` and `retrieval_identity` are not changed.
- **Unchanged behaviour.** These are not edited: access and applicability builders, `check_hit`, `check_applicable`, `rrf_fuse`, `HybridRetriever`, `RerankingRetriever` (it already maps `RerankerUnavailableError` to a per-query skip), `DenseRetriever`, `ContextBuilder`, prompts, `validate_citations`, `AnswerService`, `run_with_cap`, `AnswerContract` and its pin test, `config/retrieval.yaml`, `config/ingestion.yaml`, `config/generation.yaml`. Existing tests pass with their assertions unchanged, except where a task names the test it changes and why (the serving config 1.0 → 1.1 fixtures and the replaced budget check).
- **`make verify` needs no Docker, PyTorch, extras, network, API keys or model files**, and passes with an empty `HF_HOME` and `HF_HUB_OFFLINE=1`. New tests use fake or gated models, in-memory or stub Qdrant clients and temporary lexical files.
- **Agents never** call the Anthropic API or Bedrock, run the real embedder, reranker or generator, start `make api` against a real collection, or write to a `w2a-realcheck-*` or `way2australia-*` collection. The smoke check is user-owned.
- **Verify budget.** At most two `make verify` runs per agent session: iterate with targeted `uv run pytest <paths>` and `make lint typecheck`, then run `make verify` once at the end of the task.
- **Threads in tests.** Slow fakes block on a `threading.Event` the test controls; every test releases its events and joins its threads with a timeout before it ends; clocks are injected where the code reads time. No test sleeps longer than 1 s in total, **except** the R18 normal-load test (T6), which runs fake models at normal speed by R18's wording (about 4–5 s) and is the only such test.
- **No secrets and no query text** in code, config, fixtures, logs or docs. Log lines and messages name fields, codes, stages and class names only.
- **Contract 1.0 stays pinned (R9).** No new `AnswerContract` field, status or reason; no new `/ready` body field. The only new public value is the `/ready` degraded reason `abandoned_inference` (user decision Q-A).
- **Graph once per spec (D080).** Tasks do not run `graphify update .`; `spec-orchestrator` runs it once before the retrospective.
- **Amendments.** Any task box or design edit added after approval gets a dated `## Change log` line in `requirements.md`.
- **`task-reviews.md`** is edited only by exact, targeted edits.
- **Next-spec work is out.** No device pinning, fp16, reranker reload, `fallback_stage` field, rate limiting, internal endpoint, prompt v2, Bedrock switch, streaming, Qdrant 5xx eligibility, `verify_fresh` at re-open, BM25 cap, reranking on the BM25 fallback, `max_in_flight` change, or F4 security corpus (requirements "Out of scope"). Findings in those areas go to the T7 handoff as carry-overs.

## T1 — Fake-provider refusal carry-over

**State:** approved (2026-11-30)
**Requirements:** R1

- [x] Test: phase 1 without `W2A_API_FAKE` refuses an ingestion embedder provider `fake` with a `StartupError` whose message contains "fake embedder" and no path or key (T7 review round 2 F2).
- [x] Test: phase 1 without `W2A_API_FAKE` refuses `rerank.enabled: true` with `rerank.provider: fake` with a `StartupError` whose message contains "fake reranker" and no path or key.
- [x] Test: `rerank.enabled: false` with `rerank.provider: fake` is not refused by `_refuse_fake_providers` (the start proceeds past the check).
- [x] Type the `generation` parameter of `_refuse_fake_providers` (`apps/api/src/way2australia_api/lifespan.py`) as `GenerationConfig` instead of `Any`; drop the unused `Any` import if nothing else uses it.
- [x] Parametrize the three branch tests with the existing generator-branch test (`test_fake_provider_outside_fake_mode_is_refused_at_startup`, `apps/api/tests/test_answer_route.py`) or place them beside it; the generator assertion is unchanged.

Allowed protected-path changes: none (configs are patched in memory, as the existing test does).

### Verification

- `uv run pytest apps/api/tests` (iteration), `make lint typecheck`, then `make verify` once.
- `git status --porcelain -- evaluation knowledge config` is empty.

## T2 — Serving configuration 1.1 and budget checks

**State:** approved (2026-11-30)
**Requirements:** R2, R18

- [x] `serving/config.py`: `schema_version: Literal["1.1"]` (1.0 refused); `BudgetConfig` gains `retrieval_s` (> 0, ≤ 120), `embed_cap_s` (> 0, ≤ 30), `rerank_cap_s` (> 0, ≤ 60); new `WarmupConfig.idle_interval_s` (0, or 30 to 86400); strict, `extra="forbid"` as today.
- [x] Replace the Spec 013 cross-file check with the two design checks: `retrieval_s >= qdrant.query_timeout_s + embed_cap_s + rerank_cap_s`, and `request_s >= retrieval_s + generator_deadline_s + min_generation_s` (fake deadline 0). Messages name fields only.
- [x] `config/serving.yaml` → schema 1.1 with the design values: `request_s: 45`, `min_generation_s: 2`, `retrieval_s: 11`, `embed_cap_s: 2.0`, `rerank_cap_s: 6.0`, `warmup.idle_interval_s: 600`; comments name the R18 derivation and the user decision (2026-11-28).
- [x] Update every test fixture that writes a serving config 1.0 (name each file in the hand-off); the test of the old 30 + 3 + 2 check is replaced by the two new checks, with its docstring naming R2.
- [x] Tests (`packages/rag/tests/serving/test_serving_config.py`): each new range at both edges; schema 1.0 and unknown keys refused; check 1 refused (`retrieval_s` 10.5 with 3 + 2 + 6); check 2 refused (`request_s` 42.5 with 11 + 30 + 2); the committed file loads and passes both checks; messages contain no path or value.

Allowed protected-path changes: `config/serving.yaml` only.

### Verification

- `uv run pytest packages/rag/tests/serving apps/api/tests` (iteration), then `make verify` once.
- `git status --porcelain -- evaluation knowledge config` shows only `config/serving.yaml`.

## T3 — `ModelGuard`, capped model wrappers and internal reasons

**State:** approved (2026-11-30)
**Requirements:** R3, R4, R5, R13

- [x] New `serving/guard.py` per design: `ModelGuard(name, cap_s, *, clock, thread_factory)` with `call` (immediate `StageBusy` while abandoned; `lock.acquire(timeout=cap)` → `StageBusy`; daemon worker; past the cap set `abandoned` and raise `StageTimeout`; worker clears the flag, logs a late exception by class only, then releases the lock), `try_call` (non-blocking; `SKIPPED` when abandoned or locked), `call_uncapped`, `abandoned`; `GuardOutcome` (`ok`, `inference_timeout`, `inference_busy`).
- [x] `retrieval/errors.py`: `FallbackReason.INFERENCE_TIMEOUT` / `INFERENCE_BUSY` with path-free messages, and `NON_COUNTING_REASONS`. `rerank/errors.py`: `RerankSkipReason.INFERENCE_TIMEOUT` / `INFERENCE_BUSY`.
- [x] `serving/locks.py`: `LockedEmbedder` and `LockedReranker` take a `ModelGuard`; `embed_query` and `score` go through `guard.call` and map `StageTimeout` / `StageBusy` to `RetrievalUnavailableError(INFERENCE_TIMEOUT / INFERENCE_BUSY)` and `RerankerUnavailableError(INFERENCE_TIMEOUT / INFERENCE_BUSY)`; `load`, `embed_documents` and warm-up use `call_uncapped`; `warm(text)` / `try_warm(text)`; `LockedReranker.mark_failed(error)`. Model errors raised within the cap propagate unchanged. A guard built with `cap_s=None` behaves exactly as Spec 013 (the existing lock-overlap test passes unchanged).
- [x] Tests (new `packages/rag/tests/serving/test_guard.py`; `test_readiness_and_locks.py`), with gated fakes and an injected clock: call within the cap returns the result and releases the lock; cap reached → `StageTimeout`, `abandoned` true, the lock stays held until the gated call is released, then `abandoned` false and the lock free; a second call while abandoned → `StageBusy` without waiting (bounded by a short timeout in the test); a lock held by an ordinary call past the cap → `StageBusy`; at most one abandoned call per guard; a late exception is logged by class with no message; the finish-at-the-deadline race returns the result; `try_call` returns `SKIPPED` without blocking when locked or abandoned; the locked wrappers raise the mapped errors with the right reasons; a model error inside the cap propagates unchanged.

Allowed protected-path changes: none.

### Verification

- `uv run pytest packages/rag/tests/serving packages/rag/tests/retrieval packages/rag/tests/rerank` (iteration), then `make verify` once.
- `git status --porcelain -- evaluation knowledge config` is empty.

## T4 — Server wiring, breaker non-counting and CLI non-change

**State:** approved (2026-11-30)
**Requirements:** R3, R4, R5, R6, R7, R8

- [x] **First, before any T4 code change: generate the CLI snapshots at the spec/014 base commit (R7).**
  - Write the new test module `packages/rag/tests/serving/test_cli_unchanged.py`. It drives the two CLIs in-process through `way2australia_rag.evaluation.cli.main`, reusing the existing harness (`evaluation/test_cli.py` `index_factory` and `RealStub`, an in-memory Qdrant).
  - `make eval-retrieval` cannot be used: it has no `--embedder` or `--allow-fake` and refuses a fake index. A real `make` run needs Qdrant and BGE-M3. The in-process runs need neither Docker nor a model.
  - **Retrieval argv:** `["retrieval", "--repo-root", <repo>, "--strategy", "dense", "--no-rerank", "--output", <file>]` with `client_factory=index_factory(RealStub())` and `embedder_factory` returning `RealStub()`.
  - **Generation argv:** `["generation", "--repo-root", <repo>, "--generator", "fake", "--allow-fake", "--embedder", "fake", "--strategy", "dense", "--no-rerank", "--all", "--output", <file>]` with `client_factory=index_factory(FakeEmbedder(64))` and `embedder_factory` returning `FakeEmbedder(64)`.
  - If either argv is refused at the base commit, use the closest argv of an existing passing test in `test_cli.py` / `test_generation_eval.py` and record it.
  - With `W2A_WRITE_CLI_SNAPSHOTS=<dir>` set, the module writes the two results there instead of comparing.
  - `QDRANT_COLLECTION_BASE` is not needed, because nothing touches a live Qdrant (the harness unsets it).
  - Commands, run from the repository root:
    ```
    BASE=$(git merge-base main spec/014)
    WT="$TMPDIR/w2a-014-base"
    git worktree add "$WT" "$BASE"
    cp packages/rag/tests/serving/test_cli_unchanged.py "$WT/packages/rag/tests/serving/"
    OUT="$PWD/packages/rag/tests/serving/fixtures/cli_unchanged"
    mkdir -p "$OUT"
    (cd "$WT" && W2A_WRITE_CLI_SNAPSHOTS="$OUT" uv run pytest packages/rag/tests/serving/test_cli_unchanged.py)
    test -f "$OUT/retrieval_eval.json" && test -f "$OUT/generation_eval.json"
    git worktree remove --force "$WT"
    ```
    `$OUT` is captured in this checkout before the subshell `cd`s into the worktree, so the snapshots land here; the `test -f` pair verifies both JSON files exist in this checkout before the worktree is removed.
- [x] Store the two snapshots as test fixtures in that test's own fixtures directory, `packages/rag/tests/serving/fixtures/cli_unchanged/retrieval_eval.json` and `generation_eval.json`. They do not go under the top-level `evaluation/` data directory or under `experiments/results/`. They are part of T4's single task commit, made once on the user's approval (task work stays uncommitted until then), and they are not edited after they are generated.
- [x] Record in the hand-off the base commit SHA (`git merge-base main spec/014`), the exact commands above and both argv lists as run, and the `uv run pytest` output line of the snapshot run.
- [x] `test_cli_unchanged.py`, in compare mode (the default, which is what `make verify` runs), runs the same two CLI calls on the current code and compares each result JSON with its snapshot, field by field. Before comparing it removes these keys at any depth:
  - `created_at`;
  - `git_commit` and `git_dirty`;
  - `latency_ms`, `warmup_ms`, and every key ending in `_ms` (`warmup_rerank_load_ms`, `duration_ms`, `retrieval_ms`, `context_ms`, `generation_ms`, `total_ms`);
  - any field holding the output or temporary path, if present (name it in the hand-off).

  Everything else must be equal. A difference fails the test and names the first differing path.
- [x] Tests (R7, factory spy): the `make retrieve`, `eval-retrieval`, `eval-security`, `ask` and `eval-generation` open paths never construct `ModelGuard`. No CLI code path can produce an `inference_*` reason (grep check recorded in the hand-off).
- [x] `retrieval/fallback.py`: in `_retrieve_with_breaker`, a `RetrievalUnavailableError` whose reason is in `NON_COUNTING_REASONS` neither records a failure nor a success on `DENSE`, and calls `release(PROBE)` on a probe; BM25 serves with that `fallback_reason`. Every other reason is handled as today; the `breaker=None` path is not touched.
- [x] `serving/stack.py`: `StackHolder` builds one embed guard (`budget.embed_cap_s`) and one rerank guard (`budget.rerank_cap_s`) and passes them to `LockedEmbedder` / `LockedReranker`; phase 2 warm-up (`_ensure_embedder`, reranker `load`) uses the uncapped path.
- [x] Tests (`packages/rag/tests/retrieval/test_fallback.py` or `test_breaker.py`): `failure_threshold` + 1 consecutive `INFERENCE_TIMEOUT` and `INFERENCE_BUSY` failures on `DENSE` leave the breaker closed with count 0; one `QDRANT_TIMEOUT` after them still counts 1; a probe with a non-counting reason releases (half-open → open, new cool-down, count unchanged); other reasons still counted (existing tests unchanged).
- [x] Tests (`packages/rag/tests/serving/test_stack.py`): a holder with a gated fake embedder past `embed_cap_s` serves BM25 hits with `fallback_reason` `inference_timeout` (R3); a gated fake reranker past `rerank_cap_s` serves the plain hybrid hits with rerank `skipped:inference_timeout:query` and readiness `rerank_skipped` not set (R4); a request during an abandoned call falls back at once with `inference_busy` (R5); the next request after release uses the models.
- [x] Test (R8, service level): with the embedder gated past the whole request budget, `AnswerService.answer(budget_s=request_s, …)` through the holder's stack calls the fake generator and returns within `request_s` + 0.5 s.

Allowed protected-path changes: none.

### Verification

- The snapshot run at the base commit is recorded in the hand-off: base SHA, commands, both argv lists, and the pytest line.
- `uv run pytest packages/rag/tests/serving/test_cli_unchanged.py` passes in compare mode on the T4 code. It is also part of `make verify`.
- `packages/rag/tests/serving/fixtures/cli_unchanged/retrieval_eval.json` and `generation_eval.json` are new in T4's diff and are not modified after the snapshot run.
- `uv run pytest packages/rag/tests/retrieval packages/rag/tests/serving packages/rag/tests/evaluation packages/rag/tests/generation` (iteration), then `make verify` once.
- `make eval-security` passes (record the output line in the hand-off).
- `git status --porcelain -- evaluation knowledge config` is empty.
- `git worktree list` shows no leftover base worktree.

## T5 — Startup rerank warm-up and idle keep-warm

**State:** approved (2026-11-30)
**Requirements:** R11, R12, R13

- [x] `serving/stack.py` `_preload_reranker`: after a successful `load()` with reranking on for `hybrid`, one uncapped `warm("warm-up", ["warm-up"])`; an eligible failure (`classify_reranker_error`) → `mark_failed`, sticky skip, readiness `rerank_skipped`; any other failure propagates (phase 2 fails and closes everything, D098).
- [x] New `serving/keepwarm.py` `KeepWarm` per design: `start` (no thread when `idle_interval_s == 0`), `run_once` (skip the round if an answer request started within the interval; warm the embedder via `try_warm` if built; warm the reranker via `try_warm` if reranking is on and not `load_failed`; a busy model is skipped, never waited for; failures logged at WARNING by class only; readiness and breaker untouched), `stop(timeout_s=2.0)`.
- [x] `StackHolder`: records the request start at each `acquire()`; owns, starts (after `start()` succeeds) and stops `KeepWarm`; `close()` order: keep-warm stop, current stack, drain retired stacks, models and generator.
- [x] Tests (`packages/rag/tests/serving/test_keepwarm.py`, `test_stack.py`), injected clock and gated fakes: warm-up score counted before the holder is returned (so before readiness `ready`); eligible warm-up failure → sticky skip and `rerank_skipped`; other failure → open fails and every resource is closed; `run_once` skips when a request started within the interval and warms when idle; **keep-warm skips a held lock without waiting** (R13); BM25-only start skips the embed; reranking off or `load_failed` skips the rerank; a keep-warm failure is logged by class and readiness is unchanged; **interval 0 starts no thread** (R13); `stop` returns within its bound with a gated warm call in progress; `close()` order.

Allowed protected-path changes: none.

### Verification

- `uv run pytest packages/rag/tests/serving apps/api/tests/test_serving_startup.py` (iteration), then `make verify` once.
- `git status --porcelain -- evaluation knowledge config` is empty.

## T6 — Readiness, stage timings, log fields and route-level tests

**State:** approved (2026-11-30)
**Requirements:** R8, R9, R10, R13, R14, R18

- [x] `serving/readiness.py`: `DegradedReason.ABANDONED_INFERENCE` (after `abandoned_generation`) and `set_inference_provider`; the holder registers `embed_guard.abandoned or rerank_guard.abandoned`. Status 200 `degraded`, never 503, for this reason; no new body field.
- [x] New `serving/timing.py`: `StageRecord`, `current_record` (`ContextVar`), `stage_record()`, `RecordingRetriever` (wraps each stack's top-level retriever in `_make_stack`, so swapped stacks too); the guards write embed and rerank time (lock wait included) and the embed outcome; `RecordingRetriever` derives `bm25_ms` and `dense_search_ms` from `leg_latency_ms`.
- [x] `apps/api/.../api/answer.py`: open `stage_record()` around `stack.service.answer`; `logs.py`: `stages` (`embed_ms`, `dense_search_ms`, `bm25_ms`, `rerank_ms`) and `embed` (`ok` | `inference_timeout` | `inference_busy` | `not_run`); `rerank` labels gain the two new reasons. No query text, hash, URL or exception message.
- [x] New `apps/api/tests/test_time_bound.py` (test serving config with small caps, gated fakes, fake generator):
  - **embed cap hit** → BM25 hits, `fallback_reason` and `embed` `inference_timeout`, breaker closed with count 0, generator called (R13);
  - **rerank cap hit** → plain hybrid hits, `rerank` `skipped:inference_timeout:query`, generator called (R13);
  - **request during an abandoned call** (embed, and separately rerank) → falls back at once with `inference_busy`; `/ready` 200 `degraded` with `abandoned_inference`; after release the next request is `embed: ok` / `rerank: applied` and the reason is gone (R10, R13);
  - **models slower than the budget still generate** → response produced by the generator, total within `request_s` + 0.5 s (R8);
  - the response body never contains `inference_`, and the contract pin test is unchanged (R9);
  - an embed-cap BM25 fallback over the Spec 013 route security fixture returns only guest/public rows (design "Security").
- [x] **R18 normal-load test** (`test_time_bound.py::test_normal_load_triggers_no_cap_fallback`): the committed `config/serving.yaml` caps (2.0 / 6.0) and `max_in_flight` 4, fake reranker sleeping 1.0 s per call, fake embedder 0.1 s, 4 concurrent requests → every log record `embed: ok`, `rerank: applied`, `fallback_reason` null, all 200. Sustained variant (`test_normal_load_sustained_triggers_no_cap_fallback` or a second phase of the same test): keep `max_in_flight` requests in flight for about 12 requests total (a new request starts as each finishes), fake reranker still 1.0 s → no request logs `inference_busy` or `inference_timeout`. `threading.Lock` is not FIFO, so the one-shot burst cannot show starvation; if the sustained variant fails, bring the options to the user (for example a FIFO ticket lock in `ModelGuard`) rather than raising the cap (amendment 2026-11-30).
- [x] Tests (R14): fields present; nulls for stages that did not run (breaker open: `embed: not_run`); two concurrent requests with different gated timings get their own values; the query text is absent from the log line. Tests (R10, `packages/rag/tests/serving/test_readiness_and_locks.py`): provider true → `degraded` with the reason; false → gone; order with other reasons.
- [x] Test (R13, route level): a request concurrent with a gated keep-warm round is not delayed by it.

Allowed protected-path changes: none.

### Verification

- `uv run pytest apps/api/tests packages/rag/tests/serving` (iteration), then `make verify` once.
- `git status --porcelain -- evaluation knowledge config` is empty.

## T7 — Documentation, decisions, user smoke check and handoff

**State:** approved (2026-12-07)
**Requirements:** R15, R16, R17, Definition of Done

- [x] `docs/project/COMMANDS.md` "HTTP API smoke check" per design "User-run smoke check (R15)", with exact commands: (1) startup, time to `ok` with the rerank warm-up; (2) **required concurrent-load step**: 4 simultaneous queries once (`curl … &` four times, then `wait`), recording HTTP status, public status, `stages`, `embed`, `rerank`, `fallback_reason` against `embed_cap_s` 2.0 and `rerank_cap_s` 6.0, with a finding if any fallback occurs or a `rerank_ms` exceeds about 4.8 s; (3) **required Qdrant stop/start step** with each `/ready` change timestamped (`dense_circuit_open`, probe / `dense_circuit_half_open` when seen, `ok`) and one open-circuit query (BM25, `answered`, its log fields); (4) **optional idle step** (overnight, machine awake). Also document serving config 1.1 keys and checks, `abandoned_inference`, the new log fields and internal reasons.
- [x] `docs/project/DECISIONS.md`, from D102: stage caps and abandonment through `ModelGuard` (amends D077 D-B for the server); no queueing / busy fallback; non-counting reasons and probe release (amends D093); retrieval share, the two budget checks and the R18 cap derivation with its arithmetic; **`request_s` 40 → 45, user decision 2026-11-28, option A (amends D095)**; `abandoned_inference` (amends D098); startup rerank warm-up and keep-warm; new internal `FallbackReason` / `RerankSkipReason` members (amends Spec 008 R1's closed set); stage timings in the log line (D097 unchanged).
- [x] `docs/project/ARCHITECTURE.md` "HTTP serving" (guards, fallbacks, keep-warm, timing), `ROADMAP.md` item 13 (retrieval-time limit done for the server), `TECH_STACK.md` if it names the serving budget.
- [x] `design.md` `## As-built notes` for every departure from the design found in T1–T6.
- [x] `docs/project/CURRENT_STATE.md`: implemented reality, spec row, known issues and carry-overs (including any smoke findings and the uncapped probe-time embedder build after an embedder-outage start); closed carry-overs (Spec 013 F1, F2, F3 when recorded) moved to `HISTORY.md`.
- [x] Spec-wide checks: `make verify` and `make eval-security`; record results in the hand-off.
- [x] **User-run smoke check** (agents do not run it): the user runs steps 1–3 (and 4 if chosen) and the record goes in `.kiro/specs/014-retrieval-time-bound/task-reviews.md` under T7: readiness timestamps, warm-up time, the four burst rows, the Qdrant step transitions with timestamps and the open-circuit query row, and the idle step if run. This box stays unticked until the user's record is there.
- [x] Check `requirements.md` traceability and Definition of Done against the result; any carry-over for a later spec is named in `CURRENT_STATE.md`, not implemented.

Allowed protected-path changes: none.

### Verification

- `make verify` and `make eval-security` pass (outputs recorded in the hand-off).
- The user's smoke record (steps 1–3, optional 4) is present in `task-reviews.md`.
- `git status --porcelain -- evaluation knowledge config` is empty.
