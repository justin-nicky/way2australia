# 014 — Retrieval Time Bound Requirements

Status: approved (2026-11-28)

## Goal

Bound retrieval time in the HTTP server, so that a cold or slow model call cannot use up the per-request budget and cost the request its generation step. This closes the "retrieval-time limit" left open in roadmap item 13 and the Spec 013 retrospective findings F2 (retrieval has no time share), F3 (live dense re-open and live breaker cycle not observed) and F1 / T7 review round 2 F2 (fake-provider refusal tests and typing). Concretely:

- the embed and rerank stages each get a wall-clock cap inside a retrieval share of the per-request budget; past its cap, or when its model is busy, a stage takes the fallback that already exists for it (BM25 for embed, plain hybrid hits for rerank) and generation is still called;
- the models are warm before `/ready` reports ready, and an optional keep-warm keeps them warm on an idle server; warm-up is an optimization only, the caps are the guarantee;
- the per-stage time of every answered request is visible in the answer log line, so the cause of a slow request can be seen;
- the live recovery path (Qdrant stopped and started under a running server) is observed once by the user.

Repository facts that shape the scope (checked 2026-11-28 on `main` `ac31060`):

- `AnswerService.answer` calls `retrieve` with no time limit (`generation/service.py`); the budget is checked only after retrieval and context building, and the generator is skipped when less than `min_generation_s` remains (D095). `config/serving.yaml` (schema 1.0) is checked as `request_s >= deadline_s + qdrant.query_timeout_s + min_generation_s` (30 + 3 + 2 <= 40).
- Hybrid retrieval runs on one thread: embed the query, Qdrant search (bounded by `query_timeout_s` 3, `connect_timeout_s` 2), BM25 (SQLite, milliseconds), fusion, then the cross-encoder over 20 candidates (`retrieval/hybrid.py`, `retrieval/reranking.py`).
- The embedder and reranker are synchronous PyTorch calls with no inference timeout (D077). A Python thread cannot be killed; the only available bound is to stop waiting and abandon the call, as `run_with_cap` does for generation (`generation/deadline.py`).
- `LockedEmbedder` and `LockedReranker` (`serving/locks.py`) take a plain blocking lock, so an abandoned call would make later requests queue behind it.
- Phase 2 warms the embedder with one `embed_query` and only loads the reranker (no scoring pass); nothing warms the models after startup, and `/ready` reads state only (D098).
- The answer log line records `latency_ms` retrieval, context, generation and total only; it has no stage breakdown (D097).
- Evidence: one observation. A server idle about 2 days answered its first request with retrieval 40117.8 ms (`evidence_only` / `generator_unavailable` / `deadline`); right after a fresh start retrieval was 1.7 s (Spec 013 T8 smoke, 2026-11-25). Qdrant alone is bounded at a few seconds, so most of that time was model compute (likely paging of idle model memory, unconfirmed).
- `_refuse_fake_providers` (`apps/api/.../lifespan.py`) types `generation` as `Any`, and its test covers the generator branch only.

Decisions resolved with the user in the Decision Brief (approved 2026-11-28):

1. **Per-stage caps with abandonment, server only.** The embed and rerank stages each have a cap. A request waits at most the cap for its model lock and call; past it, the call is abandoned (it keeps the lock until it ends) and the stage takes its fallback. The CLIs and evaluation runs keep today's behaviour, as with the breaker (D093).
2. **No queueing.** A request that cannot get a model lock within the stage cap takes the same fallback as a timeout. While an abandoned call of a stage is still running, a new request takes that stage's fallback at once, without waiting for the lock.
3. **No breaker counting.** An embed timeout or busy fallback does not count toward the dense circuit breaker (this replaces the user's earlier note that it should).
4. **Budget shape.** A retrieval share `budget.retrieval_s` with embed and rerank caps in `config/serving.yaml` (schema 1.1). Config validation guarantees `retrieval_s >= qdrant.query_timeout_s + embed cap + rerank cap` and `request_s >= retrieval_s + generator deadline_s + min_generation_s`.
5. **Contract 1.0 unchanged.** Timeout and busy reasons stay internal (log line and `/ready` only); the answer keeps the existing public statuses and reasons. Any new public answer value would need contract 1.1 and the user's approval first.
6. **`/ready` value `abandoned_inference` (Q-A, option a).** One new degraded reason while any abandoned embed or rerank call runs; the server stays ready (200 `degraded`, never 503), like `abandoned_generation`. No new body field.
7. **Warm-up.** Startup runs one embed and one rerank scoring pass before `/ready` is ready. An idle keep-warm runs through the same locks, skips when any request ran within the idle window, never blocks a real request (try-acquire, give up if busy), logs its failures without changing readiness, and is switched off by an interval of 0 in `config/serving.yaml`.
8. **Acceptance.** Stage timings and outcome labels in the answer log line (no query text, D097 unchanged); a required user-run Qdrant stop/start smoke step with timestamps; an optional overnight-idle step, recorded if run; unit tests with fake slow models for the five named cases (R13).
9. **Carry-over task boxes.** Tests for the embedder, enabled-fake-reranker and disabled-fake-reranker branches of `_refuse_fake_providers`, and `generation: GenerationConfig` instead of `Any`.

## Dependencies

- Spec 013 (verified, merged `63bcfce`): `StackHolder`, `open_serving_stack`, `LockedEmbedder`, `LockedReranker`, `Readiness`, `SlotPool`, `config/serving.yaml` 1.0, the per-request budget and `run_with_cap` (D092–D101).
- Spec 011: `RerankingRetriever`, the per-query rerank skip and the sticky open-time skip (D077, D079).
- Spec 008: `FallbackRetriever`, `FallbackReason`, the eligibility rules (D057–D062).
- Spec 012: `AnswerService`, `AnswerResponse`, the generator deadline (D084, D095).
- Retrospective notes: `.kiro/specs/013-http-serving/review.md` "Notes for the next spec" and design As-built notes.
- The user-run smoke check (R15) needs Docker Qdrant, the real collection and lexical file, `make setup-bge-m3`, a cached reranker, `make setup-anthropic` and `ANTHROPIC_API_KEY`.

## R1 — Fake-provider refusal carry-over

### Acceptance criteria

- Tests show that phase 1, without `W2A_API_FAKE`, refuses a configuration whose ingestion embedder provider is `fake`, and one with reranking enabled and reranker provider `fake`, each with a `StartupError` whose message names that provider ("fake embedder", "fake reranker") and contains no path or key.
- A test shows that a configuration with reranking **disabled** and reranker provider `fake` is not refused by `_refuse_fake_providers`.
- The existing generator-branch test still passes.
- `_refuse_fake_providers` types its `generation` parameter as `GenerationConfig`, not `Any`; Pyright passes.

## R2 — Serving configuration 1.1 and budget checks

### Acceptance criteria

- `config/serving.yaml` has `schema_version: "1.1"` and new keys for the retrieval share, the embed cap, the rerank cap and the keep-warm idle interval; the loader refuses an unknown or missing key and any other schema version, as for 1.0.
- Each new key has a documented range; a value outside it is refused with a path- and secret-free message.
- The loader refuses a configuration where the retrieval share is below `qdrant.query_timeout_s` + embed cap + rerank cap.
- The loader refuses a configuration where `request_s` is below the retrieval share + the generator `deadline_s` + `min_generation_s`. This replaces the Spec 013 check (`deadline_s + query_timeout_s + min_generation_s`), which the two checks together imply.
- The committed values set `request_s` to 45 (user decision 2026-11-28, from the R18 cap derivation) and pass both checks.
- Tests cover each refusal and the committed file.

## R3 — Embed stage cap

### Acceptance criteria

- In the server, a query embedding waits at most the embed cap, counted from the start of the stage and including the time spent waiting for the embedder lock.
- When the embed cap is reached, the request stops waiting, the embedding call is abandoned, and the dense leg is unavailable for that request: `hybrid` serves BM25 through the existing fallback path, unreranked, as for any dense outage.
- An abandoned embedding call keeps the embedder lock until it ends; its result is discarded and a late exception is logged by error class only.
- At most one abandoned embedding call exists at a time.
- The fallback is recorded internally with a timeout reason distinct from the Spec 008 outage reasons (`qdrant_unavailable`, `qdrant_timeout`, `model_unavailable`).

## R4 — Rerank stage cap

### Acceptance criteria

- In the server, reranking waits at most the rerank cap, counted from the start of the stage and including the time spent waiting for the reranker lock.
- When the rerank cap is reached, the request stops waiting, the scoring call is abandoned, and the request is served the plain hybrid hits as a per-query rerank skip (Spec 011 behaviour for `stage: query`).
- An abandoned scoring call keeps the reranker lock until it ends; its result is discarded and a late exception is logged by error class only.
- At most one abandoned scoring call exists at a time.
- The skip is recorded internally with a reason distinct from the existing hub-load reasons, so a cap skip and a model outage can be told apart in the log line.
- A rerank cap skip is per query: it does not make the open-time skip sticky and does not set the readiness `rerank_skipped` reason.

## R5 — No queueing behind a busy or abandoned model

### Acceptance criteria

- A request that cannot get a model lock within that stage's cap (another request holds it) takes the same fallback as a timeout (R3 or R4) and is recorded with a distinct "busy" reason. It is never queued past the cap.
- While an abandoned call of a stage is still running, a new request takes that stage's fallback at once, without waiting for the lock, and is recorded with the "busy" reason.
- When the abandoned call ends, the next request uses the model normally again.

## R6 — Fallbacks do not count toward the breaker

### Acceptance criteria

- An embed timeout or busy fallback does not count as a dense failure: the breaker's consecutive-failure count and state are unchanged, and the breaker cannot open from timeouts alone.
- When the request is a breaker probe (half-open) and its embed times out or is busy, the probe is released (a new cool-down, nothing counted, D093 `release`), and BM25 serves.
- Rerank timeouts and busy skips have no effect on the breaker.
- Spec 013 breaker behaviour for Qdrant and model outages is unchanged (existing breaker tests pass).

## R7 — Server only; CLIs and evaluation unchanged

### Acceptance criteria

- The caps, the busy fallback, the keep-warm and the startup rerank warm-up exist only in the server path. `make retrieve`, `make eval-retrieval`, `make eval-security`, `make eval-continuity`, `make ask` and `make eval-generation` build no caps and behave as before.
- Retrieval, security and generation result schemas (2.5, 1.6, 1.1) and their field meanings are unchanged; no new reason value can appear in a CLI result file.
- Tests show that the CLI open path builds the uncapped wrappers or none, and that an existing deterministic fake-embedder run produces the same result as before this spec (excluding timestamps, git state and latencies).
- `make eval-security` passes.

## R8 — Generation keeps its share

### Acceptance criteria

- When the embed or rerank cap is reached and evidence exists, the generator is still called; the request is not `evidence_only` / `deadline` because of the time retrieval took, as long as every stage kept within its bound.
- The generator cap stays `min(deadline_s, remaining budget)` (D095).
- A route test with fake slow models where the embedder and the reranker would each take longer than the whole request budget returns a response produced by the generator, with total latency within the request budget plus a small tolerance.

## R9 — Public contract unchanged

### Acceptance criteria

- `AnswerContract` stays 1.0: the pin test is unchanged and passes; no field, status or reason value is added.
- A capped or busy request maps to the existing public statuses and reasons (normally `answered`, or `insufficient_evidence` / `evidence_only` by the existing rules).
- The new internal timeout and busy reasons do not appear in any answer response body.

## R10 — Readiness `abandoned_inference`

### Acceptance criteria

- While any abandoned embed or rerank call is still running, `GET /ready` returns 200 with `status: degraded` and `abandoned_inference` in `degraded_reasons`; it never returns 503 for this reason.
- When no abandoned model call remains, the reason disappears (and the status returns to `ok` if no other reason applies).
- No new field is added to the `/ready` body; existing reasons, including `abandoned_generation`, keep their meaning and order rules.

## R11 — Startup warm-up

### Acceptance criteria

- Phase 2 runs one query embedding and, when reranking is enabled on `hybrid`, one rerank scoring pass on a short fixed text, before readiness becomes ready.
- A warm-up scoring failure follows the existing reranker load policy: an eligible failure is a sticky open-time skip (readiness `rerank_skipped`), and any other failure fails phase 2 as a load failure does today.
- The startup warm-up uses no caps (it is part of `starting`).

## R12 — Idle keep-warm

### Acceptance criteria

- With a keep-warm interval above 0, a background keep-warm runs one small embedding and one small rerank scoring pass when no answer request has started within the last interval. Keep-warm runs do not count as requests.
- The keep-warm uses the same `LockedEmbedder` and `LockedReranker` locks with a non-blocking acquire: if a lock is held (a request or an abandoned call), that model's warm-up is skipped for this round. It never makes a request wait.
- It skips the embedding while no embedder is built (BM25-only start), and the reranking when reranking is off or skipped.
- A keep-warm failure is logged by error class only; it is not fatal, does not change readiness, and does not touch the breaker.
- An interval of 0 switches it off: no keep-warm thread or timer runs.
- The keep-warm stops at shutdown before the models are closed, and shutdown does not wait more than a bounded time for it.

## R13 — Tests with fake slow models

### Acceptance criteria

Deterministic tests (no real model, no sleep-based timing tolerance where an event or injected clock can be used) cover at least:

- **Embed cap hit:** a slow fake embedder past the embed cap gives BM25 hits, the timeout reason in the log record, an unchanged breaker, and a generator call.
- **Rerank cap hit:** a slow fake reranker past the rerank cap gives the plain hybrid hits, the cap skip reason in the log record, and a generator call.
- **Request during an abandoned call:** while an abandoned embed (and, separately, rerank) call is still running, a new request takes that stage's fallback at once with the busy reason, and `/ready` shows `abandoned_inference`; after the call ends, the next request uses the model and the reason clears.
- **Keep-warm skipping when busy:** with a model lock held, a keep-warm round skips that model and does not block; a request is never delayed by the keep-warm.
- **Keep-warm off at 0:** with interval 0 no keep-warm runs.

## R14 — Answer log line stage timings and outcomes

### Acceptance criteria

- The answer log line adds per-stage timings in milliseconds for embed, dense search, BM25 and rerank (null when a stage did not run), and outcome labels for the embed and rerank stages (for example `ok`, timeout, busy; for rerank also the existing `applied` / `skipped:<reason>:<stage>` / `off` labels).
- No query text, no query hash, no answer or evidence text, no URL and no exception message is added (D097 unchanged); a test checks that the query text does not appear in the line.
- Stage timings are measured on the server path and attributed to the request that ran them, also under concurrent requests; library result models and CLI result files are not changed for this.

## R15 — User-run smoke check

### Acceptance criteria

- `docs/project/COMMANDS.md` "HTTP API smoke check" gains a **required** Qdrant stop/start step: with the real stack running and ready, stop Qdrant, send requests until the breaker opens, send one query while the circuit is open (expect BM25 served, public status `answered`), start Qdrant, wait the cool-down, send the probe request, and confirm `ok`. The record lists each `/ready` change with its timestamp (`dense_circuit_open`, the probe / `dense_circuit_half_open` when seen, `ok`) and the open-circuit query's HTTP status, public status, `served_strategy`, `fallback_reason` and latencies from the log line.
- It also gains an **optional** idle step: leave the server idle (overnight, machine awake), send one query, and record the stage timings, the embed and rerank outcomes, whether generation was called, and `/ready` before and after. It is recorded if run; the spec does not wait for it.
- It also gains a **required** concurrent-load step (live R18 check): with the real stack ready and the circuit closed, send `max_in_flight` (4) queries at the same time, once, and record for each its HTTP status, public status, the `stages` timings, the `embed` and `rerank` outcomes and `fallback_reason`, compared with `budget.embed_cap_s` and `budget.rerank_cap_s`. The expected result is no cap or busy fallback; any that occurs is recorded as a finding for the cap derivation, not hidden.
- The startup step records the time to ready with the rerank warm-up included.
- The run is recorded in `.kiro/specs/014-retrieval-time-bound/task-reviews.md`. Agents do not run it.

## R16 — Spec-wide verification

### Acceptance criteria

- `make verify` passes (Ruff, Pyright, pytest).
- `make eval-security` passes.
- The R15 required steps are recorded.

## R17 — Documentation and decisions

### Acceptance criteria

- `DECISIONS.md` records the stage caps and abandonment, the busy rule, no breaker counting, the budget checks, `abandoned_inference`, and the warm-up and keep-warm policy (new D-numbers from D102), and notes where D077, D093, D095 and D098 are amended.
- `ARCHITECTURE.md` (HTTP serving), `COMMANDS.md` (serving config 1.1, readiness reasons, log fields, smoke check), `ROADMAP.md` item 13 and `CURRENT_STATE.md` describe the implemented reality; closed carry-overs move to `HISTORY.md`.
- `design.md` gains As-built notes for any departure from the design.

## R18 — Normal load does not trigger cap fallbacks

### Acceptance criteria

- A test with `max_in_flight` concurrent requests and fake models at normal speed (rerank about 1 s per call, embed at its measured normal time) shows that no request is served unreranked or BM25 because of a cap or busy fallback (R3, R4, R5): every request reports embed `ok` and rerank `applied`.
- The normal-load test also runs a sustained variant: it keeps `max_in_flight` requests in flight for about 12 requests total (a new request starts as each finishes) with the fake reranker at about 1 s per call, and asserts that no request gets `inference_busy` or `inference_timeout`. `threading.Lock` is not FIFO, so the one-shot burst cannot show starvation at the serialized stage. If the sustained variant fails, the options go to the user (for example a FIFO ticket lock in `ModelGuard`); the cap is not raised instead.
- The design derives the embed and rerank cap values from `max_in_flight` × the measured p95 time of that stage plus a stated margin, names the source of each p95 figure, and shows the arithmetic.
- The design re-checks both R2 budget checks with the derived values and shows the arithmetic. The values proposed in the Decision Brief (embed 2 s, rerank 3 s, retrieval share 8 s) are provisional until this derivation.
- Constraint: if the derived values would require changing `budget.request_s`, the generator `deadline_s` or `budget.min_generation_s`, the design surfaces the options to the user for a decision and does not choose one itself.

## Out of scope

- Caps, busy fallback, keep-warm or rerank warm-up in the CLIs or evaluation runs.
- Any change to `AnswerContract` 1.0 (contract 1.1), and any new `/ready` body field.
- Counting timeouts or busy fallbacks toward the dense breaker.
- Interrupting or killing a running model call; an async rewrite (D092).
- Making `/ready` run inference.
- A cap on BM25 (SQLite) or a hard wall-clock cap on Qdrant beyond its httpx timeouts (D095 honest bound).
- Reranking on the BM25 fallback path.
- Device pinning, fp16 or quantization, model re-load after a sticky skip (roadmap item 14).
- Retuning `max_in_flight` or the request budget beyond what R2 needs.
- Streaming; prompt v2; the Bedrock switch; usage on raised outcomes (Spec 012 F1).
- A `fallback_stage` field (item 11); per-client rate limiting (item 12); an internal RAG Lab endpoint (item 16).
- Qdrant 5xx eligibility (D062 stays); re-running `verify_fresh` at the dense re-open.
- A fresh-consistent forbidden-row corpus for the BM25-only start through the route (Spec 013 F4).

## Risks

- Lock waiting under load counts against the stage caps (the reranker is serialized at about 1 s per call), so caps sized too small would degrade normal traffic; R18 requires caps derived from `max_in_flight` and measured p95 stage times, and a test that normal load triggers no cap or busy fallback.
- The retrieval share is a sum of stage bounds, not a hard cap on retrieval as a whole: Qdrant's timeout is per httpx phase, and BM25 is uncapped. The generator cap is computed from the real remaining time, so an overrun shrinks generation rather than the budget.
- The keep-warm cannot help while the machine sleeps (the process is suspended); the caps cover that case.
- An abandoned model call keeps compute busy until it ends; at most one per model exists.
- The cause of the 40 s incident is inferred from one observation; the R14 timings and the optional R15 idle step are how it gets confirmed.

## Definition of Done

- Every requirement R1–R18 is met and each task's verification passes.
- Every task is approved by the user and committed once with its `Spec-Task: 014/<task-id>` trailer.
- The required R15 smoke steps are recorded in `task-reviews.md`.
- The required `spec-reviewer` retrospective passes and the docs match the code.
- `CURRENT_STATE.md` describes the implemented reality.

## Traceability

| Requirement | Task(s) | Verification |
|---|---|---|
| R1 | T1 | fake-provider refusal tests (embedder, enabled fake reranker, disabled fake reranker, generator) in `apps/api/tests`; `make typecheck`; `make verify` |
| R2 | T2 | `packages/rag/tests/serving/test_serving_config.py` (ranges, schema, both checks, committed file); `make verify` |
| R3 | T3, T4 | `test_guard.py`, `test_readiness_and_locks.py`, `test_stack.py` (embed cap → BM25, abandonment, late error by class); `make verify` |
| R4 | T3, T4 | `test_guard.py`, `test_stack.py` (rerank cap → plain hybrid, per-query skip, `rerank_skipped` unset); `make verify` |
| R5 | T3, T4 | `test_guard.py` (immediate busy while abandoned, lock-wait busy), `test_stack.py`; `make verify` |
| R6 | T4 | `packages/rag/tests/retrieval/test_fallback.py` / `test_breaker.py` (non-counting on DENSE, probe release, other reasons counted); `make verify` |
| R7 | T4, T7 | factory-spy and same-result tests for the CLIs; `make eval-security`; `make verify` |
| R8 | T4, T6 | service-level and route-level tests with models slower than the budget (`test_stack.py`, `apps/api/tests/test_time_bound.py`); `make verify` |
| R9 | T6 | contract pin test unchanged; no `inference_` in bodies (`test_time_bound.py`); `make verify` |
| R10 | T6 | `test_readiness_and_locks.py`; `test_time_bound.py` (`abandoned_inference`, 200 `degraded`); `make verify` |
| R11 | T5 | `test_stack.py` (warm-up score before ready, eligible → sticky skip, other → open fails); `make verify` |
| R12 | T5 | `packages/rag/tests/serving/test_keepwarm.py`, `test_stack.py` (idle window, try-acquire, off at 0, shutdown order); `make verify` |
| R13 | T3, T4, T5, T6 | the five named cases: embed cap and rerank cap (`test_time_bound.py`), request during an abandoned call (`test_guard.py`, `test_time_bound.py`), keep-warm busy and off at 0 (`test_keepwarm.py`); `make verify` |
| R14 | T6 | log-line tests (fields, nulls, per-request attribution under concurrency, no query text); `make verify` |
| R15 | T7 | `docs/project/COMMANDS.md` smoke steps; user-run record (startup, 4-query burst, Qdrant stop/start with timestamps, optional idle) in `task-reviews.md` |
| R16 | T7 (each task runs `make verify`) | `make verify`, `make eval-security`, R15 required steps recorded |
| R17 | T7 | doc review: `DECISIONS.md` D102+, `ARCHITECTURE.md`, `COMMANDS.md`, `ROADMAP.md`, `CURRENT_STATE.md`, `HISTORY.md`, design As-built notes |
| R18 | T2, T6, T7 | committed caps from the design derivation (T2); `test_time_bound.py::test_normal_load_triggers_no_cap_fallback`; live 4-query burst in the smoke record |

## Change log

<!-- Approved amendments only, one dated line each:
- YYYY-MM-DD — <R#/T#>: <what changed and why>. Re-opened <T#>. -->
- 2026-11-28 — R15: added a required concurrent-load smoke step (4 simultaneous queries once, stage timings and outcomes recorded against the caps) as a live check of R18 (user decision on the design, 2026-11-28). R2: committed `request_s` is 45, not 40, because the R18 cap derivation needs a retrieval share of 11 s and 11 + 30 + 2 = 43 (user chose design option A, 2026-11-28). No task existed yet; none re-opened.
- 2026-11-30 — R18/T6: added a sustained variant to the normal-load test. `threading.Lock` is not FIFO, so the one-shot burst cannot show starvation at the serialized reranker; the variant keeps `max_in_flight` requests in flight for about 12 requests total with the fake reranker at 1 s and asserts no request gets `inference_busy` or `inference_timeout`. On failure the implementer brings options to the user (for example a FIFO ticket lock in `ModelGuard`) instead of raising the cap (user decision, 2026-11-30). T6 not started; none re-opened.
- 2026-11-30 — T4 (R7): corrected the CLI snapshot commands. Inside `(cd "$WT" && VAR="$PWD/..." cmd)` the `$PWD` expands after the `cd`, so the old commands would have written the snapshots into the worktree and `git worktree remove --force` would have deleted them. The commands now capture `OUT` in this checkout, `mkdir -p` it, write there, and `test -f` both JSON files before the worktree is removed (user decision, 2026-11-30). T4 not started; none re-opened.
