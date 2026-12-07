# 014 — Retrieval Time Bound Design

Status: approved (2026-11-28)

Requirements: `requirements.md` (approved 2026-11-28). Code facts checked on `main` `ac31060`.

## Design summary

- **One guard per model.** A `ModelGuard` (`serving/guard.py`) owns the lock that `LockedEmbedder` and `LockedReranker` already take. A capped call does four things:
  1. If an abandoned call of that model is still running, it fails at once with `busy`.
  2. Otherwise it waits for the lock for at most the stage cap, then fails with `busy`.
  3. With the lock, it runs the model call on a short-lived daemon thread and waits for the rest of the cap.
  4. Past the cap, it marks the call abandoned and fails with `timeout`. The worker keeps the lock until the model call returns, then clears the abandoned flag and releases the lock.

  `try_call` is a non-blocking variant used by the keep-warm.
- **Existing fallback paths only.**
  - The capped embedder raises `RetrievalUnavailableError` with a new reason. The dense retriever already lets it through (`retrieval/retriever.py:50-56` re-raises an unclassified error unchanged), and `FallbackRetriever` serves BM25.
  - The capped reranker raises `RerankerUnavailableError` with a new reason, and `RerankingRetriever` serves the plain hybrid hits as a per-query skip (`retrieval/reranking.py:83-87`).
  - No route or `AnswerService` change is needed for the fallback itself.
- **New internal reasons.** `FallbackReason.INFERENCE_TIMEOUT` / `INFERENCE_BUSY` and `RerankSkipReason.INFERENCE_TIMEOUT` / `INFERENCE_BUSY`. The same names are used in both enums, and they are distinct from the hub-load `model_timeout` (D077).
  - `FallbackRetriever` does not count these two reasons toward the breaker. On a probe it calls `release`.
  - Only the server can produce them: the CLIs never build a guard.
- **Server only by construction.** `LockedEmbedder`, `LockedReranker` and `StackHolder` are built only by `open_serving_stack` (`serving/stack.py`). The CLIs use the bare embedder and reranker, so their behaviour, result files and schemas do not change (R7).
- **Warm-up.**
  - Phase 2 adds one rerank scoring pass to the existing embed warm-up, before `ready`.
  - A `KeepWarm` thread owned by the holder runs a tiny embed and rerank when no answer request started within `warmup.idle_interval_s`. It uses `try_call` only, and an interval of 0 turns it off.
- **Visibility.**
  - `/ready` gains `abandoned_inference`: 200 `degraded`, never 503 (user, Q-A).
  - The answer log line gains `stages` timings and an `embed` outcome. Per-request attribution uses a `ContextVar` set by the route and a recording wrapper around the stack's top-level retriever. No library result model changes.
- **Config 1.1.** New `budget.retrieval_s`, `budget.embed_cap_s`, `budget.rerank_cap_s` and `warmup.idle_interval_s`, plus the two R2 checks.
- **Cap values (R18).** The derivation gives embed 2.0 s, rerank 6.0 s and a retrieval share of 11 s. With those values the second R2 check needs 43 s, so `budget.request_s` goes from 40 to **45** (user decision 2026-11-28, "Budget decision (recorded)").

## Package / file placement

| File | Change |
|---|---|
| `packages/rag/src/way2australia_rag/serving/guard.py` | **new**: `ModelGuard`, `GuardOutcome`, `StageTimeout`, `StageBusy`, `TryResult` |
| `packages/rag/src/way2australia_rag/serving/locks.py` | `LockedEmbedder` and `LockedReranker` take a `ModelGuard` (with a cap) instead of a bare `Lock`; capped `embed_query` / `score` map guard errors to retrieval and rerank errors; `try_warm()` for keep-warm; `LockedReranker.mark_failed(error)` for a warm-up scoring failure |
| `packages/rag/src/way2australia_rag/serving/timing.py` | **new**: `StageRecord`, `current_record` (`ContextVar`), `stage_record()` context manager, `RecordingRetriever` |
| `packages/rag/src/way2australia_rag/serving/keepwarm.py` | **new**: `KeepWarm` |
| `packages/rag/src/way2australia_rag/serving/stack.py` | builds the guards from `ServingConfig.budget`; rerank warm-up score in `_preload_reranker`; records the request start in `acquire()`; owns, starts and stops `KeepWarm`; wraps each stack's retriever in `RecordingRetriever`; registers the abandoned-inference provider with `Readiness` |
| `packages/rag/src/way2australia_rag/serving/readiness.py` | `DegradedReason.ABANDONED_INFERENCE`; `set_inference_provider` |
| `packages/rag/src/way2australia_rag/serving/config.py` | schema 1.1, new fields and ranges, the two checks (replacing `check_budget`'s formula) |
| `packages/rag/src/way2australia_rag/retrieval/errors.py` | `FallbackReason.INFERENCE_TIMEOUT`, `INFERENCE_BUSY`, `NON_COUNTING_REASONS`, messages |
| `packages/rag/src/way2australia_rag/rerank/errors.py` | `RerankSkipReason.INFERENCE_TIMEOUT`, `INFERENCE_BUSY` |
| `packages/rag/src/way2australia_rag/retrieval/fallback.py` | non-counting branch for `NON_COUNTING_REASONS` (D093 amended) |
| `config/serving.yaml` | schema 1.1 values (below) |
| `apps/api/src/way2australia_api/api/answer.py` | wraps `stack.service.answer` in `stage_record()`; passes the record to the log builder |
| `apps/api/src/way2australia_api/logs.py` | `stages` and `embed` fields |
| `apps/api/src/way2australia_api/lifespan.py` | `_refuse_fake_providers(..., generation: GenerationConfig)` (R1) |
| tests | `packages/rag/tests/serving/test_guard.py`, `test_keepwarm.py`, `test_timing.py` (new); `test_config.py`, `test_stack.py`, `test_readiness.py`, `tests/retrieval/test_fallback*.py` (extended); `apps/api/tests/test_answer_route.py`, `test_concurrency.py`, `test_serving_startup.py` (extended); `apps/api/tests/test_time_bound.py` (new, R8, R13, R18) |

`packages/rag` keeps no dependency on `apps/api`. Readiness gets the abandoned state through a provider callback, the same pattern as `abandoned_generation`.

## Components / boundaries

### `ModelGuard` (`serving/guard.py`)

```python
class GuardOutcome(StrEnum):
    OK = "ok"; TIMEOUT = "inference_timeout"; BUSY = "inference_busy"

class StageTimeout(Exception): ...   # cap reached while the call ran; call abandoned
class StageBusy(Exception): ...      # abandoned call running, or lock not obtained in time

class ModelGuard:
    def __init__(self, name: str, cap_s: float | None, *, clock=time.monotonic,
                 thread_factory=threading.Thread) -> None: ...
    @property
    def abandoned(self) -> bool: ...          # an abandoned call is still running
    def call(self, fn: Callable[[], T]) -> T: ...   # capped; raises StageTimeout / StageBusy
    def try_call(self, fn: Callable[[], T]) -> TryResult[T]: ...  # non-blocking; never waits
    def call_uncapped(self, fn: Callable[[], T]) -> T: ...  # startup warm-up only
```

How `call(fn)` works with cap `c` and `started = clock()`:
1. If `abandoned` is set, raise `StageBusy` at once (R5, second criterion).
2. `lock.acquire(timeout=c)`. If it fails, raise `StageBusy` (R5, first criterion). If the time left is 0 or less once the lock is held, release it and raise `StageBusy`.
3. Start a daemon worker. It runs `fn`, stores the result or exception, and in `finally` does the following under the guard's state lock: if the call was abandoned, it clears the flag and logs a late exception by class only. Then it releases the model lock and sets `done`. `threading.Lock` may be released by a thread other than the one that acquired it, which is the hand-off the guard relies on.
4. The request thread waits `done.wait(time left)`. If done: it returns the result or re-raises the exception (a model error propagates exactly as today). If not: under the state lock, and only if the worker has not finished in the meantime (the same race check as `run_with_cap`), it sets `abandoned` and raises `StageTimeout`.

One worker thread per capped call costs microseconds next to an embed of about 100 ms and a rerank of about 1 s. A persistent worker was rejected because a stuck call would block the next one in a less visible way.

`try_call(fn)` returns `SKIPPED` without waiting when `abandoned` is set or `lock.acquire(blocking=False)` fails. Otherwise it runs `fn` on the calling thread (the keep-warm thread) under the lock. It never abandons.

`call_uncapped(fn)` is the Spec 013 behaviour (blocking acquire, run, release). Phase 2 warm-up uses it.

Because the model lock is held for the whole life of a call, **at most one abandoned call per model** can exist (R3, R4).

### `LockedEmbedder` / `LockedReranker` (`serving/locks.py`)

- Each is constructed with a `ModelGuard`. `StackHolder` builds the guards with `cap_s = budget.embed_cap_s` / `budget.rerank_cap_s`.
- `LockedEmbedder.embed_query(text)` → `guard.call(lambda: inner.embed_query(text))`.
  - `StageTimeout` → `RetrievalUnavailableError(FallbackReason.INFERENCE_TIMEOUT)`
  - `StageBusy` → `RetrievalUnavailableError(FallbackReason.INFERENCE_BUSY)`
  - In each case the guard outcome and elapsed time go to the current `StageRecord`.
- `embed_documents` stays uncapped. Nothing in the server calls it.
- `LockedReranker.score(query, texts)` → `guard.call(...)`.
  - `StageTimeout` → `RerankerUnavailableError(RerankSkipReason.INFERENCE_TIMEOUT)`
  - `StageBusy` → `RerankerUnavailableError(RerankSkipReason.INFERENCE_BUSY)`
  - `RerankingRetriever` turns either into `skipped:<reason>:query` (stage `query`, not sticky, R4).
- `load()` keeps its sticky-skip semantics and uses `call_uncapped`.
- `warm(text)` (startup) and `try_warm(text)` (keep-warm) do one tiny inference through `call_uncapped` / `try_call`.
- `LockedReranker.mark_failed(error)` stores an eligible warm-up scoring failure as the sticky failure, so `load_failed` and readiness `rerank_skipped` report it (R11).

### Breaker interaction (`retrieval/fallback.py`, D093 amended)

`NON_COUNTING_REASONS = {INFERENCE_TIMEOUT, INFERENCE_BUSY}`. In `_retrieve_with_breaker`, the `except RetrievalUnavailableError` branch becomes:
- reason in `NON_COUNTING_REASONS` and admission `DENSE`: neither `record_failure` nor `record_success`. The count and state are unchanged, and BM25 serves (R6).
- reason in `NON_COUNTING_REASONS` and admission `PROBE`: `breaker.release(PROBE)`, which starts a new cool-down and counts nothing. BM25 serves (R6).
- any other reason: as today (`record_failure`).

The `breaker=None` path (CLIs) is not touched, and nothing on it can raise these reasons. On a BM25-only stack, the probe re-open (`try_reopen_dense`) runs the startup checks and swaps the stack, and the request then continues on the new retriever. If that retriever's capped embed times out, its own breaker (already closed by `record_success`) sees a non-counting `DENSE` failure, and BM25 serves.

Known limitation: after a start with the embedding model down, the probe request builds and warms the embedder inside `_ensure_embedder` without a cap (a model build is not a stage call). This happens once, only after an embedder-outage start, and is recorded in the decision record.

### Startup warm-up (R11)

`_ensure_embedder` is unchanged: one `embed_query("warm-up")`, now through `call_uncapped`.

`_preload_reranker`, after a successful `load()` and when reranking is on for `hybrid`, calls `reranker.warm("warm-up", ["warm-up"])`:
- Success: nothing more.
- An eligible error (`classify_reranker_error` is not `None`): `mark_failed(error)`, a sticky skip, and readiness `rerank_skipped` through `_sync_rerank_flag`.
- Any other error: raise. Phase 2 fails, closes everything and sends SIGTERM (D098).

Readiness becomes ready only after `open_serving_stack` returns (`_Loader._run`), so both warm-ups finish before `ok`.

### `KeepWarm` (`serving/keepwarm.py`, R12)

```python
class KeepWarm:
    def __init__(self, interval_s: float, embedder: Callable[[], LockedEmbedder | None],
                 reranker: Callable[[], LockedReranker | None], rerank_on: bool,
                 last_request: Callable[[], float], clock=time.monotonic) -> None: ...
    def start(self) -> None: ...        # no-op when interval_s == 0
    def run_once(self) -> KeepWarmRound: ...   # one decision; used by the loop and tests
    def stop(self, timeout_s: float = 2.0) -> None: ...
```

- The holder records `self._last_request = clock()` at the start of every `acquire()` (an answer request; the keep-warm does not call `acquire`).
- The loop waits on a stop `Event` for `interval_s − (now − max(last_request, last_warm))`. When it wakes, `run_once` decides:
  - Skip the whole round if a request started within `interval_s`.
  - Otherwise warm the embedder via `try_warm` if one is built (none on a BM25-only start).
  - Then warm the reranker via `try_warm` if reranking is on and the reranker is not `load_failed`.
  - A model whose `try_call` returns `SKIPPED` (lock held or abandoned call running) is skipped for this round and never waited for.
- Failures are logged at WARNING by class only. They are not fatal and do not change readiness or the breaker. `KeepWarmRound` reports what happened, for tests.
- `interval_s == 0`: `start` creates no thread (R12, R13).
- Shutdown order in `StackHolder.close()`: (1) `KeepWarm.stop()` sets the event and joins for at most 2 s (daemon thread, so a warm call that is still running cannot hold the process); (2) current stack; (3) drain retired stacks (5 s, D094); (4) embedder, reranker, generator. An abandoned stage call still running at shutdown is a daemon thread; the models are closed under it and process exit ends it, the same as abandoned generation (D095).

### Per-request timing (`serving/timing.py`, R14)

```python
@dataclass
class StageRecord:
    embed_ms: float | None = None
    embed_outcome: str = "not_run"   # ok | inference_timeout | inference_busy | not_run
    dense_search_ms: float | None = None
    bm25_ms: float | None = None
    rerank_ms: float | None = None   # guard wall time incl. lock wait; None if not called

current_record: ContextVar[StageRecord | None]
@contextmanager
def stage_record() -> Iterator[StageRecord]: ...
```

- The route opens `stage_record()` inside its sync handler. FastAPI runs that on a threadpool thread in its own context copy, and the guard's `call` runs on that same thread, so each request writes only its own record, also under concurrency.
- The guard writes `embed_ms` / `embed_outcome` and `rerank_ms`. The time includes lock waiting, because that is what counts against the cap.
- `RecordingRetriever(inner)` wraps the stack's top-level retriever (built in `_make_stack`, so also for a swapped stack). After `inner.retrieve` it reads `RetrievalResult.leg_latency_ms`:
  - `bm25_ms` = `legs["bm25"]`
  - `dense_search_ms` = `legs["dense"] − embed_ms` when the dense leg ran; `None` on a BM25 fallback
- `RetrievalResult`, `AnswerResponse`, `retrieval_identity` and all result files are unchanged (R7, R14).

### Readiness (R10)

- `DegradedReason.ABANDONED_INFERENCE = "abandoned_inference"`, listed after `abandoned_generation`.
- `Readiness.set_inference_provider(fn: Callable[[], bool])`. The holder registers `lambda: embed_guard.abandoned or rerank_guard.abandoned`.
- Phase `READY` with the provider true gives 200 `degraded` with the reason. No new body field. Not-ready semantics (D098) are unchanged, so the server is never 503 for this reason.

## Data flow

The route acquires a slot, then:
1. opens `stage_record()` and `holder.acquire()` (records the request start);
2. `AnswerService.answer(budget_s=request_s, ...)`;
3. `RecordingRetriever` → `FallbackRetriever` (breaker `admit`) → `RerankingRetriever` → `HybridRetriever`:
   1. dense leg: `LockedEmbedder.embed_query` (**embed cap**), then Qdrant search (`query_timeout_s`);
   2. BM25 leg;
   3. RRF;
   4. `LockedReranker.score` (**rerank cap**).
4. Context build, then the generator cap `min(deadline_s, request_s − elapsed)` (D095, unchanged).
5. Response, and the log line with `stages` and `embed`.

| Event | What serves | Breaker | Log | `/ready` |
|---|---|---|---|---|
| embed within cap | hybrid (+ rerank) | as today | `embed: ok` | — |
| embed cap reached | BM25, unreranked | unchanged; probe released | `fallback_reason: inference_timeout`, `embed: inference_timeout` | `abandoned_inference` until the call ends |
| embed lock not obtained in cap, or an abandoned embed running | BM25, unreranked | unchanged; probe released | `fallback_reason: inference_busy`, `embed: inference_busy` | (`abandoned_inference` if abandoned) |
| rerank cap reached | plain hybrid hits | none | `rerank: skipped:inference_timeout:query` | `abandoned_inference` until the call ends |
| rerank lock not obtained in cap, or an abandoned rerank running | plain hybrid hits | none | `rerank: skipped:inference_busy:query` | (as above) |
| breaker open (Spec 013) | BM25 | as today | `embed: not_run` | `dense_circuit_open` |

Public body: an existing status and reason in every row (normally `answered`). Contract 1.0 is unchanged (R9).

## Interfaces / models

### `config/serving.yaml` schema 1.1

```yaml
schema_version: "1.1"
request:      {max_query_chars: 1000, max_body_bytes: 16384}       # unchanged
concurrency:  {max_in_flight: 4, retry_after_busy_s: 1, retry_after_not_ready_s: 5}  # unchanged
budget:
  request_s: 45                # was 40; user decision 2026-11-28 (R18 derivation)
  min_generation_s: 2
  retrieval_s: 11              # >= qdrant.query_timeout_s + embed_cap_s + rerank_cap_s
  embed_cap_s: 2.0
  rerank_cap_s: 6.0
breaker:      {failure_threshold: 3, cooldown_s: 30}                # unchanged
warmup:
  idle_interval_s: 600         # 0 = off
```

Ranges (strict, `extra="forbid"`; only `"1.1"` is accepted):

| Key | Range |
|---|---|
| `retrieval_s` | > 0 and ≤ 120 |
| `embed_cap_s` | > 0 and ≤ 30 |
| `rerank_cap_s` | > 0 and ≤ 60 |
| `idle_interval_s` | 0, or 30 to 86400 |

Cross-file checks (`check_budget`, R2), with messages naming fields only:
1. `retrieval_s >= retrieval.qdrant.query_timeout_s + embed_cap_s + rerank_cap_s`
2. `request_s >= retrieval_s + generator_deadline_s(generation, provider) + min_generation_s` (the fake generator's deadline counts as 0, as today)

Check 2 together with check 1 implies the Spec 013 check, which is removed.

BM25 (SQLite, p95 about 1 ms, HISTORY Spec 007), fusion and context building are not budgeted. Each is milliseconds, and the generator cap absorbs any overrun from the real remaining time (D095).

### Log line (`logs.py`)

Two new keys:
- `"stages": {"embed_ms", "dense_search_ms", "bm25_ms", "rerank_ms"}`, each a float or null;
- `"embed"`: `ok` | `inference_timeout` | `inference_busy` | `not_run`.

`rerank` keeps the Spec 013 labels and gains the two new reasons. No query text or hash and no exception messages (D097 unchanged).

## R18 — cap derivation

**Rule.** `cap = round_up_to_0.5 s( max_in_flight × p95_stage × 1.25 + 1.0 s )`.
- `max_in_flight × p95`: the worst case at normal load. Every slot is in the same stage and the request is last in line for a model lock that serializes calls (D092).
- `× 1.25`: dev-machine variance between an evaluation run's p95 and the server (the only figures are from evaluation runs; see below).
- `+ 1.0 s`: thread start, lock hand-off, and contention on the shared `mps:0` device when one request embeds while another reranks (separate locks, one device). That contention has never been measured.

**Sources.**

| Stage | p95 used | Source | Status |
|---|---|---|---|
| rerank (depth 20) | 962.0 ms | D079: rerank leg p50 885.7 / p95 962.0 ms, `eval-retrieval`, `mps:0`, 2026-11-06 | measured (eval runs, serial, warm) |
| embed | 107.4 ms | Spec 011 requirements: dense leg p95 107.4 ms of the Spec 010 hybrid reference | **estimate**: no embed-only figure was ever recorded; the dense leg includes the Qdrant search, so it over-states embed (conservative) |
| Qdrant search | 3 s | `qdrant.query_timeout_s` | configured bound, not a p95 |

There is also a server observation: Spec 013 T8 smoke, two single requests with retrieval at 1726.0 and 1659.2 ms (embed + search + BM25 + rerank). That is about 0.6 s above the evaluation figure (hybrid p95 108.2 + rerank p95 962.0 ≈ 1.07 s). It is two samples, not a p95; the margin terms cover it, and the R14 timings will measure it.

**Arithmetic** (`max_in_flight` = 4):
- rerank: 4 × 0.962 = 3.848 s; × 1.25 = 4.810 s; + 1.0 = 5.810 s → **6.0 s**
- embed: 4 × 0.1074 = 0.4296 s; × 1.25 = 0.537 s; + 1.0 = 1.537 s → **2.0 s**

**R2 check 1:** `retrieval_s >= 3 + 2.0 + 6.0 = 11.0` → **`retrieval_s` = 11**.

**R2 check 2:** `request_s >= 11 + 30 (anthropic deadline_s) + 2 = 43`. With the old `request_s` 40 the check failed (43 > 40), so the R18 constraint applied and the user decided (below).

**Re-check with the decided values:**
- Check 1: 11 ≥ 3 + 2.0 + 6.0 = 11 ✓
- Check 2: 45 ≥ 11 + 30 + 2 = 43 ✓, with 2 s slack

**Sensitivity**, for the decision:
- Without the 1.0 s term: rerank 5.0, embed 1.0, retrieval 9, check 2 needs 41. It still fails.
- `max_in_flight` 3: rerank 5.0, embed 1.5, retrieval 9.5, check 2 needs 41.5. It still fails.
- `max_in_flight` 2: rerank 3.5, embed 1.5, retrieval 8, check 2 needs 40. It passes.

**R18 test margin.** In the normal-load test (fake rerank 1.0 s, 4 concurrent requests) the last request's rerank stage waits about 3 s and runs 1 s, so about 4.0 s against a 6.0 s cap. The fake embed of 0.1 s gives at most about 0.4 s against 2.0 s.

## Budget decision (recorded)

**User decision, 2026-11-28: option A.** `budget.request_s` goes from 40 to **45** in `config/serving.yaml`. The derived caps need a retrieval share of 11 s, and 11 + 30 + 2 = 43 > 40, so R18 required the user to decide. Both R2 checks pass (11 ≥ 11; 45 ≥ 43). The caps (2.0 / 6.0), `retrieval_s` (11), `deadline_s` (30) and `min_generation_s` (2) are unchanged by the decision. Only the server reads `config/serving.yaml`, so the CLIs and evaluation are untouched. The worst-case wait grows from 40 to 45 s; normal requests (about 4–6 s) are unaffected. R2 was amended to name 45 (`requirements.md` change log, 2026-11-28). T-docs writes this as a decision record (D095's 40 s budget amended).

Rejected options:
- **B**, lower `deadline_s` 30 → 27: it changes `make ask` and `make eval-generation` (conflicts with R7), and Spec 012 saw cases near 32 s.
- **C**, amend R2 check 2 to `retrieval_s + min_generation_s`: it weakens the static guarantee to `min_generation_s` and needs a requirements change; raising `request_s` keeps the full deadline guarantee instead.
- **D**, `max_in_flight` 4 → 2: it halves generation concurrency, so more 503 `busy`.
- **E**, `qdrant.query_timeout_s` 3 → 1: it still fails (needs 41), and it changes the CLIs and fallback eligibility.

## User-run smoke check (R15)

Added to `docs/project/COMMANDS.md` "HTTP API smoke check" by the docs task. Agents do not run it; the record goes in `task-reviews.md`.
1. **Startup:** time to `ok`, rerank warm-up included.
2. **Concurrent-load step (required, live R18 check; added 2026-11-28):** with the stack ready and the circuit closed, send 4 (`max_in_flight`) queries at the same time, once. For each, record the HTTP status, the public status, `stages` (`embed_ms`, `dense_search_ms`, `bm25_ms`, `rerank_ms`), the `embed` and `rerank` outcomes and `fallback_reason`, and compare them with `embed_cap_s` 2.0 and `rerank_cap_s` 6.0. Expected: no `inference_timeout` or `inference_busy`, and the largest `rerank_ms` (lock wait included) well under 6.0 s. A fallback, or a `rerank_ms` above about 4.8 s (80 % of the cap), is recorded as a finding for re-deriving the caps from server p95 figures; it is not hidden. A shell `&`-and-`wait` loop of four `curl` calls is enough; the docs give the exact commands.
3. **Qdrant stop/start step (required):** each `/ready` change with timestamps (`dense_circuit_open`, the probe or `dense_circuit_half_open` when seen, `ok`), plus one query while the circuit is open: BM25 served, public `answered`, and its log fields.
4. **Idle step (optional, recorded if run):** first query after an overnight idle period with the machine awake: stage timings, outcomes, whether generation was called, and `/ready` before and after.

## Error and failure behavior

| Situation | Behaviour |
|---|---|
| Embed cap reached | `RetrievalUnavailableError(inference_timeout)` → BM25; call abandoned; late result discarded; late exception logged by class |
| Embed busy (lock not obtained in cap, or abandoned call running) | `RetrievalUnavailableError(inference_busy)` → BM25 at once (when abandoned) or after at most the cap |
| Rerank cap reached or busy | `RerankerUnavailableError(inference_timeout / inference_busy)` → plain hybrid hits, `stage: query` |
| Model raises within the cap | as today: an eligible error is classified (`model_unavailable` → BM25 and counted, or a rerank skip); any other error propagates (500 through the route, fail closed) |
| `RerankerOutputError` (malformed scores) | as today: the query fails (fail closed) |
| Probe with embed timeout or busy | `release(PROBE)`; new cool-down; BM25 |
| Startup warm-up rerank fails, eligible | sticky skip, readiness `rerank_skipped` |
| Startup warm-up rerank fails, other | phase 2 fails → `failed`, SIGTERM (D098) |
| Keep-warm failure | WARNING log with class only; readiness and breaker unchanged |
| Keep-warm finds a lock busy | skip that model this round; never waits |
| Serving config 1.0, unknown key, out of range, or a failed check | phase 1 `StartupError` naming the field only |
| Shutdown during an abandoned call or a keep-warm round | keep-warm joined for at most 2 s; models closed; daemon threads end with the process |

## Security / authorization

No change to access resolution or `check_hit`.
- A BM25 fallback after a cap serves through the same `BM25Retriever` with the same access clause (D058 / Spec 008).
- A rerank skip serves fused hits that already passed `check_hit` in both legs, and `RerankingRetriever._recheck` is unchanged.
- An abandoned call's late result is discarded and never reaches a response.
- Log additions are numbers and fixed labels only (D097).
- Spec 013's breaker-open and reranked route security tests stay. One new route test checks that an embed-cap fallback serves only guest/public rows from the security index, reusing the Spec 013 T8 fixture.

## Observability

- Answer log line: `stages`, `embed`, and the new rerank skip labels.
- `/ready`: `abandoned_inference`.
- Keep-warm: one DEBUG line per round (models warmed or skipped) and WARNING on failure (class only).
- A guard abandonment logs one WARNING with the stage name only.
- Traces and metrics remain item 11.

## Testing / evaluation strategy

Deterministic fakes: slow fake models block on a `threading.Event` that the test controls, with small caps from a test serving config, so no test relies on a timing tolerance except where R18 names normal speed. Clocks are injected wherever the code reads time.

| Requirement case | Test |
|---|---|
| R13 embed cap hit | `test_time_bound.py::test_embed_cap_serves_bm25_and_generates`: the embedder blocks past `embed_cap_s` → BM25 hits, `fallback_reason` and `embed` = `inference_timeout`, breaker count unchanged, generator called |
| R13 rerank cap hit | `::test_rerank_cap_serves_plain_hybrid_and_generates`: label `skipped:inference_timeout:query`, generator called, `rerank_skipped` not set |
| R13 request during an abandoned call | `::test_request_during_abandoned_embed_falls_back_at_once` and the rerank variant: the second request returns before any cap elapses with `inference_busy`; `/ready` 200 `degraded` with `abandoned_inference`; after releasing the event, the next request is `ok` / `applied` and the reason is gone |
| R13 keep-warm skips when busy | `test_keepwarm.py::test_round_skips_a_held_lock_without_waiting` (the lock is held by a gated call; `run_once` returns promptly with that model `skipped`); plus a route-level check that a request concurrent with a gated keep-warm round is not delayed past its normal time |
| R13 keep-warm off at 0 | `::test_interval_zero_starts_no_thread` |
| R18 normal load | `test_time_bound.py::test_normal_load_triggers_no_cap_fallback`: committed caps (2.0 / 6.0), `max_in_flight` 4, fake reranker sleeping 1.0 s, fake embedder 0.1 s, 4 concurrent requests → every log record `embed: ok`, `rerank: applied`, no `fallback_reason`. Runs about 4–5 s and is the one real-time test, by R18's wording. |
| R3, R4, R5 | `test_guard.py`: timeout marks abandoned and keeps the lock; the worker clears the flag and releases; at most one abandoned call; an abandoned call means immediate busy; a lock-wait timeout means busy; late exception logged by class; the result-at-the-deadline race |
| R6 | `tests/retrieval/test_fallback_breaker.py`: non-counting on `DENSE` (count and state unchanged after `failure_threshold` + 1 timeouts); `release` on a probe; other reasons still counted |
| R7 | CLI open paths never construct `ModelGuard` (factory spy); an existing fake-embedder `eval-retrieval` and `eval-generation` run gives the same result as the committed golden output, ignoring timestamps, git state and latencies; `make eval-security` |
| R8 | `::test_models_slower_than_the_budget_still_generate`: both fakes block forever (released at teardown); response produced by the generator; total within `request_s` + 0.5 s |
| R9 | contract pin test unchanged; the body never contains `inference_` |
| R10 | `test_readiness.py`: provider true → `degraded` with the reason, status 200; false → reason gone |
| R11 | `test_stack.py`: warm-up scoring call counted before the readiness `ready`; eligible failure → sticky skip; other → open fails and everything is closed |
| R12 | `test_keepwarm.py`: skips when a request started within the interval; runs when idle; BM25-only start skips the embed; failure logged, readiness unchanged; `stop` joins within the bound; shutdown order |
| R14 | `test_timing.py` and route tests: fields present; nulls when a stage did not run; two concurrent requests with different gated timings get their own values; query text absent from the line |
| R2 | `test_config.py`: each range; check 1 and check 2 refusals; 1.0 refused; committed file (`request_s` 45) loads and passes both checks |
| R1 | `apps/api/tests/test_serving_startup.py` (or `test_answer_route.py`): parametrized embedder / enabled reranker refusals naming the provider; disabled fake reranker accepted; Pyright with `GenerationConfig` |

Verification: `make verify`, `make eval-security`, and the R15 user-run smoke check (startup, concurrent-load, Qdrant stop/start; idle optional).

## Phase 2 compatibility / migration

- The caps live in `config/serving.yaml`. Deployment (item 14) re-derives them with the same rule from server p95 figures on the target device (the R14 timings), together with `max_in_flight` and `request_s`.
- Guards are per model, so a later GPU, process or worker split keeps the same contract (timeout or busy → existing fallback).
- New `FallbackReason` and `RerankSkipReason` members are additive. Spec 008 R1's "closed set" is amended in the decision record. Earlier result files stay valid, because CLIs cannot produce the new values.
- Nothing here touches documents, indexes or Knowledge Releases.

## Alternatives / deferred decisions

- **A single retrieval deadline** instead of per-stage caps: it cannot say which fallback to take, and the user chose per-stage caps.
- **A process pool for the models** (killable): doubles model memory (about 4.5 GB fp32 per copy), adds IPC and a new lifecycle. Rejected for Phase 1.
- **An async rewrite**: rejected in D092.
- **Counting timeouts toward the breaker**: reversed by the user (Q3).
- **Reusing `model_timeout`**: it already means a hub timeout at load (D077), and `inference_timeout` keeps the two apart. The user's "model_timeout stays internal" is honoured in spirit: the new reasons are internal only.
- **A persistent worker per model** instead of a thread per call: no measurable gain, and a stuck call is harder to see.
- **Keep-warm inside `/ready`**: breaks "reads state only" (D098).
- **Deferred:** device pinning and fp16 (item 14); a cap on BM25; a hard wall-clock cap on Qdrant beyond httpx timeouts; reranking on the BM25 fallback.

## As-built notes

Recorded at T7 (2026-11-30) against the code on `spec/014`. Each note names where the implementation departs from, or adds to, the design above.

- **Stage timing writes live in `locks.py`, not `guard.py` (T6).** "Design summary" and "Per-request timing" say the guards write the embed and rerank times. As built, `LockedEmbedder.embed_query` and `LockedReranker.score` wrap `guard.call` in `perf_counter` and write the wall time (and the embed `GuardOutcome`) into the current record through `record_embed` / `record_rerank`. `perf_counter` outside `call` is exactly what makes the recorded time include the lock wait; `guard.py` itself knows nothing about the record, so an uncapped guard (`cap_s=None`, the CLI-equivalent path) writes nothing. `rerank_ms` comes from the wrapper's wall time rather than a `leg_latency_ms` key, so a `skipped` call still shows its capped wait.
- **Test file names differ from the package/file table.** The table names `test_config.py`, `test_readiness.py` and `test_fallback*.py`; the actual files are `test_serving_config.py`, `test_readiness_and_locks.py` and `test_breaker.py` (the R6 non-counting tests went into `test_breaker.py`, one of the two files the T4 box allowed). `apps/api/tests/test_concurrency.py` was listed as extended but was not touched: the concurrent-attribution coverage lives in `test_time_bound.py` (route level) and `test_timing.py` (two-thread record isolation).
- **`LockedEmbedder` / `LockedReranker` take an optional guard (T3).** The design constructs each "with a `ModelGuard`". As built the parameter is `guard: ModelGuard | None = None`, defaulting to `ModelGuard("embed" / "rerank", None)`, so `stack.py` compiled and behaved exactly as Spec 013 until T4 passed capped guards, and the Spec 013 lock-overlap test passes unchanged (`cap_s=None` delegates `call` to `call_uncapped`).
- **`TryResult` / `SKIPPED` shape (T3).** The design left the return type open. As built `try_call` returns `TryResult[T]` (`outcome: GuardOutcome`, `value: T | None`) and `SKIPPED` is the module-level constant `TryResult(GuardOutcome.BUSY)`; tests compare `result is SKIPPED`.
- **Guards share the holder's injected clock (T4).** `StackHolder` builds `ModelGuard("embed", budget.embed_cap_s, clock=inputs.clock)` and the rerank equivalent — the same clock the holder already injects into the breaker, keeping the design's injectable-clock convention.
- **Serving config 1.1 details (T2).** `warmup.idle_interval_s` is `ge 0, le 86400` plus a field validator refusing `0 < value < 30` (0 = off, else ≥ 30). `budget.request_s` keeps its Spec 013 range `>0, ≤600`. `apps/api/tests/test_serving_startup.py`'s invalid-config fixture now writes a literal `'1.1'` schema version so the test exercises the unknown-key refusal rather than the version refusal; the other fixtures (`test_answer_route.py::write_serving`, `test_serving_config.py::_write`, `test_stack.py::make_inputs`) derive their YAML from the committed file and picked up 1.1 automatically.
- **CLI snapshot generation needed a worktree `uv sync` (T4).** The amended T4 commands ran as written, plus one extra step: inside the base-commit worktree `python3 -m uv sync --all-packages --group dev` ran before `pytest`, because the worktree venv lacked the workspace members. Environment provisioning only — it ran at the base commit before any T4 code change and cannot affect snapshot content; both JSONs record `git_commit` `ac31060…` (the `git merge-base`). The compare mode strips `created_at`, `git_commit`, `git_dirty` and every `*_ms` key at any depth; no output or temporary path field existed in either snapshot, so nothing else is stripped. The five `ModelGuard`-spy tests `importorskip` `serving.guard`, so the module also runs at the base commit (5 skipped there).
- **Eligible warm-up failure path (T5).** The design says "an eligible error: `mark_failed(error)`, a sticky skip, and readiness `rerank_skipped` through `_sync_rerank_flag`". As built, `_preload_reranker` stores the failure via `mark_failed` and returns; the `open_retrieval` → `_load_reranker` re-load then re-raises the stored failure, which becomes `rerank_open_skip` (`stage: "open"`), and `_sync_rerank_flag` reports `rerank_skipped` — the existing load-failure machinery does the reporting, no new flag path was added. The eligible `load()` branch returns early so a failed load never reaches the warm-up.
- **`KeepWarm` details (T5).** `KeepWarmOutcome` (`warmed` / `skipped` / `failed` / `absent`) and `KeepWarmRound` (`ran`, `embed`, `rerank`) were added so tests and one DEBUG line per ran round can read each decision. `start()` is called as the last step of `StackHolder.start()` (inside `open_serving_stack`'s success path), satisfying "starts after `start()` succeeds" with one owner. `rerank_on` is `choices.rerank`; on a non-hybrid strategy `reranker()` returns `None`, so the round reports `absent`. `run_once` does not update `_last_warm` on a skipped round, so the next wake lands `interval_s` after the last request rather than after the skipped check. `clock` is keyword-only (the design's signature had it positional). No `thread_factory` seam was added; `stop`'s bound is exercised with a real 0.05 s interval in tests. `acquire()` records `_last_request` even when it then raises `ServingNotReadyError` — a refused request also postpones a round, harmless and consistent with "at the start of every acquire()".
- **Keep-warm route test drives `run_once` directly (T6).** Instead of waiting `idle_interval_s`, the R13 route test injects a test clock, advances it past the interval and runs `holder._keep_warm.run_once()` on a thread with a gated warm call, so the production skip check is exercised without sleeping.
- **Route composition order (T6).** The route is `with holder.acquire() as stack, stage_record() as stages` — one `with`, acquire first (so `_last_request` is recorded before the record opens); the design lists the two opens in the other order. No behavioral difference: the record only needs to cover `stack.service.answer`, which it does.
- **Embed-cap security test tolerates either cap reason (T6).** Over the Spec 013 security fixture, the test asserts `embed` / `fallback_reason` in `{inference_timeout, inference_busy}` per query — once an embed call is abandoned, later queries see `inference_busy` — while asserting only guest/public `document_id`s are served. The point is the authorization assertion, not which cap reason fired.
- **R18 normal-load test is one test with two phases (T6).** The T6 box allowed "a second phase of the same test": phase 1 is the 4-request burst, phase 2 the sustained variant (4 workers, 12 requests). It runs about 17 s of real time — the one sleep-based test R18 permits. The sustained variant passed as-is, so the lock-fairness options the amendment reserved were not needed.
- **Request-budget R8 test value (T4).** The service-level test uses a test serving config with `request_s` 6.0 and caps 0.2 s (both R2 checks still hold under the fake generator's 0 deadline), gating the embedder past the whole 6 s budget; the design did not fix the test values.
- **Uncapped probe-time embedder build (T4–T6, carried to the decision record).** The "Known limitation" in the breaker section is confirmed as built: after an embedder-outage start, the probe's `try_reopen_dense` → `_ensure_embedder` builds and warms the embedder through `call_uncapped`, without a cap — once, only in that start shape. Recorded in D103.
