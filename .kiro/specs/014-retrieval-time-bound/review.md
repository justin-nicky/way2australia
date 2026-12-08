# 014 — Retrieval Time Bound Retrospective

## Round 1 — 2026-12-07

- **Spec:** `014-retrieval-time-bound`
- **Diff reviewed:** `main...spec/014` (head `3ab4a61`, base `ac31060`)
- **Reviewer host / model:** Devin subagent (in-session model id not visible to the subagent; intended tier BEST = `opus 5.5` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- **Outcome:** `PASS` (required for verification; FAIL = any BLOCKING or MAJOR finding)
- **Usage:** not measured (recorded by the orchestrator)

### Verification run

| Command/check | Result | Notes |
|---|---|---|
| `make verify` | PASS | Ruff check/format clean (272 files), Pyright 0 errors/warnings, skill mirrors in sync, validate-knowledge OK, validate-evaluation OK, **2035 passed + 5 skipped in 277.96s** (one run; `python3 -m uv` — no standalone `uv` on PATH) |
| `make eval-security` | PASS in 21262 ms | `experiments/results/tmp/security-evaluation-20261207T083610Z.json` (git-ignored); heading/structure/recursive chunkers, 93 queries each; deferred s001/s005/s006/s007/s009 and the excluded poisoned fixture unchanged |
| `git status --porcelain -- evaluation knowledge config` | clean | on the review head; the only protected-path change in the spec diff is `config/serving.yaml` (T2-allowed) |
| R15 smoke record (DoD) | recorded | `task-reviews.md` T7: run 1 (2026-11-30: startup ~35 s, 4-query burst no finding, full breaker cycle with timestamps); run 2 (2026-12-07: live dense re-open after a BM25-only start, Spec 013 F3 closed); step 4 optional idle not run |
| `git log --format=%(trailers)` | trailers present | `Spec-Task: 014/T1` … `014/T7`, one commit per task; plus the spec-approval commit and the two amendment commits |

### Requirements traceability

| Requirement | Implementation evidence | Test/verification evidence | Status |
|---|---|---|---|
| R1 fake-provider refusal | `lifespan.py` `_refuse_fake_providers(..., generation: GenerationConfig)`; `Any` import dropped | parametrized 3-branch refusal test + disabled-fake-reranker test in `test_answer_route.py`; Pyright clean | SATISFIED |
| R2 serving config 1.1 | `serving/config.py` `Literal["1.1"]`, `retrieval_s`/`embed_cap_s`/`rerank_cap_s`/`warmup.idle_interval_s` ranges, two `check_budget` checks; `config/serving.yaml` 45/11/2.0/6.0/600 | `test_serving_config.py`: ranges, 1.0/unknown/missing refusals, both checks at spec'd values, committed file | SATISFIED |
| R3 embed cap | `ModelGuard.call` + `LockedEmbedder.embed_query` → `RetrievalUnavailableError(INFERENCE_TIMEOUT)`; lock held by the abandoned worker | `test_guard.py`, `test_stack.py`, `test_time_bound.py::test_embed_cap_serves_bm25_and_generates` | SATISFIED |
| R4 rerank cap | `LockedReranker.score` → `RerankerUnavailableError(INFERENCE_TIMEOUT)` → per-query `skipped:…:query`; `load_failed` untouched | `test_guard.py`, `test_stack.py`, `test_rerank_cap_serves_plain_hybrid_and_generates` (readiness `rerank_skipped` absent) | SATISFIED |
| R5 no queueing | `abandoned` → immediate `StageBusy`; `lock.acquire(timeout=cap)` → `StageBusy`; recovery after the call ends | `test_guard.py` (immediate busy, lock-wait busy), route-level abandoned-embed/rerank tests | SATISFIED |
| R6 no breaker counting | `NON_COUNTING_REASONS` branch in `_retrieve_with_breaker`: nothing recorded on `DENSE`, `release(PROBE)` on a probe | `test_breaker.py` non-counting section; existing breaker tests unchanged | SATISFIED |
| R7 server only | `ModelGuard`/`KeepWarm`/`Locked*`/`RecordingRetriever` built only in `serving/stack.py`; CLI grep finds no `inference_*`/`ModelGuard` | `test_cli_unchanged.py` factory-spy parametrization + base-commit snapshot comparison (`ac31060`, both JSONs verified) | SATISFIED |
| R8 generation keeps its share | cap fallbacks land inside `retrieve`; `AnswerService` still computes `min(deadline_s, remaining)` | `test_stack.py::test_embedder_gated_past_the_budget_still_generates`; `test_models_slower_than_the_budget_still_generate` | SATISFIED |
| R9 contract 1.0 | no contract/`AnswerResponse`/`RetrievalResult` changes in the diff; `inference_*` internal only | contract pin test unchanged; `test_internal_cap_reasons_never_reach_the_response_body` | SATISFIED |
| R10 `abandoned_inference` | `DegradedReason.ABANDONED_INFERENCE` after `abandoned_generation`; `set_inference_provider` → `embed_guard.abandoned or rerank_guard.abandoned` | `test_readiness_and_locks.py` R10 tests; route-level 200 `degraded`, reason clears after release | SATISFIED |
| R11 startup warm-up | `_ensure_embedder` `warm()` + `_preload_reranker` `warm("warm-up", ["warm-up"])` uncapped; eligible failure → `mark_failed` → sticky skip; other → open fails | `test_stack.py` R11 section | SATISFIED |
| R12 idle keep-warm | `serving/keepwarm.py` via `try_warm`/`try_call`; skip within interval, `absent` handling, interval-0 no thread, `stop(2.0)`, close() order | `test_keepwarm.py` (9 tests) + `test_stack.py` | SATISFIED |
| R13 fake-model tests | all five named cases exist | embed cap, rerank cap, request-during-abandoned (×2), keep-warm busy skip, interval-0 | SATISFIED |
| R14 log stage timings | `serving/timing.py` ContextVar + `RecordingRetriever`; `logs.py` `stages` + `embed`; no text/hash/URL/message | `test_timing.py`, log-line field tests, `test_the_query_text_never_reaches_the_log_line` | SATISFIED |
| R15 user smoke | `COMMANDS.md` steps 1–4 rewritten (startup, required burst, required Qdrant stop/start, optional idle) | record under T7 in `task-reviews.md` (steps 1–3 + step 3b live re-open; step 4 not run, optional) | SATISFIED |
| R16 spec-wide verification | — | `make verify` and `make eval-security` re-run this round (above); R15 required steps recorded | SATISFIED |
| R17 docs and decisions | `DECISIONS.md` D102–D107 (D077/D093/D095/D098 amendments named); `ARCHITECTURE.md`, `COMMANDS.md`, `ROADMAP.md` item 13, `CURRENT_STATE.md`, `HISTORY.md`; 15 As-built notes | reviewed this round; two stale T7-state mentions in `CURRENT_STATE.md` reconciled (below) | SATISFIED |
| R18 normal load | caps derived in design (4 × p95 × 1.25 + 1.0 → 2.0/6.0, arithmetic shown); `request_s` 45 user decision | `test_normal_load_triggers_no_cap_fallback` (burst + sustained phases, passed as-is); live 4-query burst in the smoke record — no finding | SATISFIED |

### Protected-data check

`git diff --stat main...spec/014 -- evaluation/ knowledge/ config/` → only `config/serving.yaml` (12 lines: schema 1.0 → 1.1, `request_s` 40 → 45, `retrieval_s`/`embed_cap_s`/`rerank_cap_s`/`warmup.idle_interval_s` added with derivation comments). Required by T2/R2; `evaluation/` and `knowledge/` untouched. The CLI-snapshot fixtures under `packages/rag/tests/serving/fixtures/cli_unchanged/` are test fixtures named by T4, not the protected `evaluation/` tree.

### Findings

| ID | Severity | Class | Requirement/Task | Finding |
|---|---|---|---|---|
| F1 | MINOR | IMPLEMENTATION | R14 | Stage wall time is measured with `time.perf_counter` in `serving/locks.py` (`_ms`), while `ModelGuard` counts the cap against the holder's injected `time.monotonic` clock (`serving/stack.py:160-163`). Two clocks measure the same stage: the logged `embed_ms`/`rerank_ms` can drift slightly from the cap's own accounting, and the recorded value cannot be steered by an injected test clock. Log-only (the cap logic does not read the record), sub-millisecond in practice; noted so a future spec that consumes stage timings for decisions unifies the clock. |

No BLOCKING or MAJOR findings.

### Documentation reconciled

| File | Change | Reason |
|---|---|---|
| `docs/project/CURRENT_STATE.md` | spec-detail line: "T1–T6 approved, T7 in task review" → "T1–T7 approved" | T7 was approved 2026-12-07 (`task-reviews.md` user decision); the docs must say what the repo says |
| `docs/project/CURRENT_STATE.md` | "Next step" item 1: "T7 … implemented and awaiting user review" → "approved 2026-12-07" | same reconciliation |
| `docs/project/CURRENT_STATE.md` | Spec 014 known-issues block: added the F1 two-clock note | PASS rule: MINOR findings go under known issues |
| `.kiro/specs/014-retrieval-time-bound/review.md` | new file, this round | retrospective record |

`DECISIONS.md` D102–D107, `ARCHITECTURE.md`, `COMMANDS.md`, `ROADMAP.md`, `HISTORY.md` and the design `## As-built notes` were all checked against the code and needed no further edits — D102 matches `guard.py`/`locks.py` step for step; D103 matches `NON_COUNTING_REASONS` + probe `release`; D104's arithmetic (3 + 2.0 + 6.0 = 11; 11 + 30 + 2 = 43 ≤ 45) and ranges match `serving/config.py` and `config/serving.yaml`; D105–D107 match `readiness.py`, `keepwarm.py`, `timing.py` and `logs.py`; `TECH_STACK.md` correctly untouched (it names no serving-budget keys).

### Deviations from the approved plan

| Deviation | Where approved (change log / task-reviews round) or finding ID |
|---|---|
| R15 required concurrent-load smoke step; R2 `request_s` 45 | `requirements.md` change log 2026-11-28 (user decisions) |
| R18 sustained-variant phase added to the normal-load test | change log 2026-11-30 (user decision; passed as-is, fairness options unneeded) |
| T4 CLI snapshot commands rewritten (`OUT` captured before `cd`) | change log 2026-11-30 (user decision) |
| Stage timing writes in `locks.py`, not `guard.py` | design As-built notes (T6) |
| Test file names differ from the design's file table | As-built notes |
| `LockedEmbedder`/`LockedReranker` take `guard: ModelGuard \| None = None` | As-built notes (T3) |
| `TryResult`/`SKIPPED` concrete shape | As-built notes (T3) |
| Guards share the holder's injected clock | As-built notes (T4) |
| `idle_interval_s` range as field validator; `'1.1'` literal fixture | As-built notes (T2) |
| Worktree `uv sync` before the snapshot run | `task-reviews.md` T4 (recorded deviation) + As-built notes |
| Eligible warm-up failure reported via existing `mark_failed` → re-raise → `rerank_open_skip` machinery | As-built notes (T5) |
| `KeepWarm` outcome/round dataclasses, `start()` placement, no `thread_factory` seam | As-built notes (T5) |
| Keep-warm route test drives `run_once` directly | As-built notes (T6) |
| Route composition order (`acquire` before `stage_record`) | As-built notes (T6) |
| Embed-cap security test accepts either cap reason | As-built notes (T6) |
| R18 implemented as one two-phase test | As-built notes (T6; box allowed it) |
| R8 test config values (6.0 s budget, 0.2 s caps) | As-built notes (T4) |
| Uncapped probe-time embedder build after an embedder-outage start | design "Known limitation" + As-built notes + D103 |

All deviations are recorded; none is material and unrecorded.

### Cross-task consistency

- `GuardOutcome` values (`ok`/`inference_timeout`/`inference_busy`) built in T3 are the exact log labels T6 emits through `record_embed`; the `rerank` label renders `skipped:<reason>:query` from the same `RerankSkipReason` members — one naming scheme across `FallbackReason`, `RerankSkipReason` and `GuardOutcome`.
- `StackHolder` is the single composition root: it builds the capped guards (T4), registers the readiness provider (T6), owns and orders `KeepWarm` (T5), and wraps every stack's retriever in `RecordingRetriever` including probe-swapped stacks (T6) — no duplicated wiring.
- Error mapping is uniform: `StageTimeout`/`StageBusy` → `RetrievalUnavailableError`/`RerankerUnavailableError` with `from None`, so `classify_model_error` sees no cause chain and the mapped errors flow through the pre-existing fallback/skip machinery untouched.
- `NON_COUNTING_REASONS` is defined once in `retrieval/errors.py` and consumed only in `fallback.py`; the `breaker=None` CLI path is untouched and cannot produce the reasons (spy tests + grep confirm).
- Log additions are numbers and fixed labels only; late exceptions and keep-warm failures log class names only — D097 holds everywhere.
- `AnswerContract`, `AnswerResponse`, `RetrievalResult`, `retrieval_identity`, `AnswerService` and all CLI modules are byte-identical to `main`.
- Shutdown order verified in code: `KeepWarm.stop()` → current stack → retired drain → embedder/reranker/generator (`stack.py::close`).

### Scope-drift review

None. The diff contains only spec-named files: no BM25 cap, no Qdrant wall-clock cap beyond httpx timeouts, no reranking on the BM25 fallback, no `max_in_flight` retuning, no device pinning/fp16, no `fallback_stage` field, no rate limiting, no `verify_fresh` at re-open, no F4 corpus work, no contract 1.1. Commit trailers verified: T1–T7 each committed once with `Spec-Task: 014/<task-id>`.

### Remediation required

None — no RM tasks. The MINOR F1 is recorded in `CURRENT_STATE.md` known issues and as a note for the next spec below.

### Notes for the next spec

- **Re-derive caps from server p95s at deployment (item 14).** The committed caps came from evaluation-run p95s; the R14 `stages` timings now provide server figures. First observations (R15 record): uncontended embed after a pause ≈ 0.46–0.48 s vs the 107 ms estimate (the estimate was conservative — it included the Qdrant search); burst max `rerank_ms` 3.2 s vs the 6.0 s cap. Embed headroom is thinner than the design assumed (~45% of cap in the burst), so re-derive before raising `max_in_flight`.
- **Two clocks on one stage (F1).** `perf_counter` in `locks.py` vs the injected `monotonic` in the guards. If stage timings ever feed decisions rather than log lines, pass the holder's clock into the wrappers.
- **Uncapped probe-time embedder build (D103).** After an embedder-outage start, the probe's `_ensure_embedder` builds and warms the embedder with no cap — once, only in that start shape. If a future spec bounds model builds or re-tunes the embed cap, this is the gap to close.
- **Keep-warm cannot beat machine sleep; idle latency still unobserved.** Step 4 (overnight idle) was not run; the optional step stays in `COMMANDS.md` for whoever sees the next idle-latency incident.
- **Sustained-variant pattern worked.** For starvation at a non-FIFO `threading.Lock`, keeping `max_in_flight` requests in flight (12 total) is the right probe; the burst alone cannot show it. Reuse for any future serialized-resource test.
- **Generation latency observation (not a finding).** Run-2 answers spent 17.9/23.0 s in generation (Anthropic API latency on the day) under `deadline_s` 30 — input for the Bedrock switch's latency re-check; below `min_generation_s` remaining, the request still becomes `evidence_only` by design.
- **`make eval-security` writes to `experiments/results/tmp/`** (git-ignored) — safe to run in reviews.
- **Contract 1.0 stays pinned.** Any new public answer or `/ready` body field still needs contract 1.1 and user approval first.

### Final handoff

Outcome `PASS` (one MINOR finding, no BLOCKING or MAJOR, no RM tasks). `review.md` is new; the three `CURRENT_STATE.md` edits are the only doc changes this round. Nothing is committed: `review.md`, the `CURRENT_STATE.md` edits and the expected `graphify-out/` changes stay uncommitted for the orchestrator. Merging `spec/014` into `main` can proceed after the user approves this round.
