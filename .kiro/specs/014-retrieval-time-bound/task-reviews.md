# 014 — Retrieval Time Bound Task Reviews

## T1 — round 1

### Implementation
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST_MINUS_ONE = `SWE-2 High` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Files changed: `apps/api/src/way2australia_api/lifespan.py`, `apps/api/tests/test_answer_route.py`, `.kiro/specs/014-retrieval-time-bound/tasks.md`, `.kiro/specs/014-retrieval-time-bound/task-reviews.md` (new)
- Verification run:
  - `python3 -m uv run pytest apps/api/tests` → 76 passed (no standalone `uv` binary; `python3 -m uv` is the Makefile's documented fallback)
  - `make lint typecheck` → clean (Ruff check, Ruff format, Pyright: 0 errors/warnings)
  - `make verify` → 1946 passed, 5 skipped (one run, as budgeted)
  - `git status --porcelain -- evaluation knowledge config` → empty
- Notes:
  - `test_fake_provider_outside_fake_mode_is_refused_at_startup` is now parametrized over the three provider branches (`embedder`, `reranker`, `generator`), each patching its own config loader in memory; the generator branch keeps its original patch and assertions. Each refusal also asserts the `StartupError` message contains the provider label and no path or key (`tmp_path`, sentinel key, sentinel URL).
  - `test_disabled_fake_reranker_is_not_refused_at_startup` sits beside it: `rerank.enabled: false` + `rerank.provider: fake` is not refused — phase 1 builds the generator (the step after `_refuse_fake_providers`), then fails on the real-provider (`bge_m3`) lexical identity check against the fake-identity `fake_lexical` fixture. Asserted via `"fake providers"` absent from the `StartupError`, exactly one generator built, and the built generator closed once by the failure path. A full start to `ready` is impossible under `api_fake=False` in tests: `_check_lexical` derives expected identity from the real provider while phase 2 binds the lexical file to the fake-identity in-memory index, so no single fixture file can satisfy both.
  - `_refuse_fake_providers`'s `generation` parameter is typed `GenerationConfig`; `from typing import Any` dropped (no other `Any` use remained in `lifespan.py`).
  - No protected-path changes; configs are patched in memory via `model_copy`, as the existing test did.
  - Spec 013 T7 review round 2 F2 carry-over is now closed by this task.
- Usage: not measured

### Review
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST = `opus 5.5` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Verdict: PASS
- Commands: `python3 -m uv run pytest apps/api/tests` → 76 passed (no standalone `uv` binary; `python3 -m uv` is the Makefile's documented fallback); `make lint typecheck` → clean (Ruff check, Ruff format 264 files, Pyright 0 errors/warnings); `make verify` → 1946 passed, 5 skipped (one run); `git status --porcelain -- evaluation knowledge config` → empty
- Findings: none
- Summary for user (PASS only):
  - Changed: `apps/api/src/way2australia_api/lifespan.py` — `_refuse_fake_providers`'s `generation` parameter is now typed `GenerationConfig` and the unused `typing.Any` import is gone. `apps/api/tests/test_answer_route.py` — `test_fake_provider_outside_fake_mode_is_refused_at_startup` is parametrized over the three provider branches (embedder / reranker / generator), each patching its own config loader in memory; every refusal asserts the `StartupError` names the provider ("fake embedder" / "fake reranker" / "fake generator") and carries no path or key (`tmp_path`, `SENTINEL_KEY`, `SENTINEL_URL`). Beside it, `test_disabled_fake_reranker_is_not_refused_at_startup` shows `rerank.enabled: false` + `provider: fake` passes the refusal: the generator is built (the step after `_refuse_fake_providers`), then phase 1 fails later on the real-provider lexical identity check, and the built generator is closed exactly once. `tasks.md` — the five T1 boxes checked.
  - Verified by: reading the diff (each parametrized branch maps to the committed config fields the check reads — `ingestion.embedder.provider`, `retrieval.rerank.provider` gated on `rerank.enabled` (committed `true`), `generation.default_generator`); `python3 -m uv run pytest apps/api/tests` (76); `make lint typecheck`; `make verify` (1946 passed, 5 skipped); protected paths clean. Reviewer ran every command itself; nothing taken from the Implementation block.
  - Worth your attention: two minor, non-blocking observations — in the parametrized test the `SENTINEL_KEY`/`SENTINEL_URL` absence assertions are vacuous (those values are never introduced into this test's environment; the refusal message is a fixed literal, so nothing can leak); and the disabled-reranker test proves "proceeds past the check" indirectly via `len(generators) == 1` plus `"fake providers"` absent from the `StartupError`, since a start to `ready` is impossible under `api_fake=False` with the fake-identity lexical fixture. Both are sound and consistent with this file's existing conventions.
  - Reading order (follow the flow: entry point → core logic → models/errors/config → tests):
    1. `apps/api/src/way2australia_api/lifespan.py` → `run_phase_one` / `_refuse_fake_providers`: the refusal runs at line 140 (before `build_generator` at 153); signature now `generation: GenerationConfig`.
    2. `apps/api/tests/test_answer_route.py` → `test_fake_provider_outside_fake_mode_is_refused_at_startup` (parametrized) and `test_disabled_fake_reranker_is_not_refused_at_startup`: the three refusal branches and the non-refusal case.
    3. Supporting edits: `tasks.md` T1 checkboxes and State line.
- Usage: not measured

### User decision
- 2026-11-30 — approved

## T2 — round 1

### Implementation
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST_MINUS_ONE = `SWE-2 High` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Files changed: `packages/rag/src/way2australia_rag/serving/config.py`, `config/serving.yaml`, `packages/rag/tests/serving/test_serving_config.py`, `apps/api/tests/test_serving_startup.py`, `.kiro/specs/014-retrieval-time-bound/tasks.md`, `.kiro/specs/014-retrieval-time-bound/task-reviews.md`
- Verification run:
  - `python3 -m uv run pytest packages/rag/tests/serving apps/api/tests` → 135 passed (no standalone `uv` binary; `python3 -m uv` is the Makefile's documented fallback)
  - `make lint typecheck` → clean (Ruff check, Ruff format, Pyright: 0 errors/warnings)
  - `make verify` → 1969 passed, 5 skipped (one run, as budgeted)
  - `git status --porcelain -- evaluation knowledge config` → ` M config/serving.yaml` only (the allowed protected-path change)
- Notes:
  - `ServingConfig.schema_version` is now `Literal["1.1"]`; `BudgetConfig` gained `retrieval_s` (gt 0, le 120), `embed_cap_s` (gt 0, le 30) and `rerank_cap_s` (gt 0, le 60); new `WarmupConfig.idle_interval_s` is `ge 0, le 86400` plus a field validator refusing `0 < value < 30`, so 0 means off and a real interval starts at 30. Strictness and `extra="forbid"` unchanged.
  - `check_budget` now runs the two R2 checks in order: `budget.retrieval_s` below `qdrant.query_timeout_s + embed_cap_s + rerank_cap_s` is refused first, then `budget.request_s` below `retrieval_s + generator_deadline_s(generation, provider) + min_generation_s` (fake deadline 0 via the existing `generator_deadline_s`). The Spec 013 `deadline + query_timeout + min_generation` check is removed; messages name fields only.
  - `config/serving.yaml` is schema 1.1 with `request_s: 45` (was 40; comment names the user decision of 2026-11-28), `retrieval_s: 11`, `embed_cap_s: 2.0`, `rerank_cap_s: 6.0` (comments name the R18 derivation arithmetic), and `warmup.idle_interval_s: 600`.
  - Test fixtures that produce a serving config: `apps/api/tests/test_serving_startup.py` wrote a literal `schema_version: '1.0'` file — updated to `'1.1'` so the test exercises the unknown-key refusal rather than the version refusal. `packages/rag/tests/serving/test_serving_config.py::_write` and `apps/api/tests/test_answer_route.py::write_serving` (also used by `test_concurrency.py`) derive their YAML from the committed file, so they pick up 1.1 automatically; no source change needed there. `packages/rag/tests/serving/test_stack.py::make_inputs` loads the committed file directly and is unchanged.
  - `test_serving_config.py`: the old `30 + 3 + 2` check test is replaced by `test_retrieval_share_below_query_timeout_and_stage_caps_is_refused` (retrieval_s 10.5 vs 3 + 2.0 + 6.0 = 11.0) and `test_request_budget_below_share_deadline_and_minimum_is_refused` (request_s 42.5 vs 11 + 30 + 2 = 43), docstrings naming R2; each asserts no path and no value in the message. Range edges are covered at the model level (`ServingConfig.model_validate`, 0/0.5/max/max+ε per new field; `idle_interval_s` covers 0/0.5/29/30/86400/86401/-1) and once through the loader (`embed_cap_s: 31`, asserting the refusal names only the field). New tests also refuse schema `1.0` and a missing `warmup.idle_interval_s`; `test_budget_at_the_minimum_is_accepted_and_fake_needs_no_deadline` now uses the new minima (43 for the anthropic deadline, 13 with provider `fake`).
  - Decisions/deviations: none; the only material choices were where to place the range-edge tests (model level, so the refusal is attributable to the range and not to a budget check) and naming the version-refused literal fixture — both small internal choices.
- Usage: not measured

### Review
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST = `opus 5.5` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Verdict: PASS
- Commands: `python3 -m uv run pytest packages/rag/tests/serving apps/api/tests` → 135 passed (no standalone `uv` binary; `python3 -m uv` is the Makefile's documented fallback); `make verify` → Ruff check/format clean (264 files), Pyright 0 errors/warnings, skill mirrors in sync, validate-knowledge and validate-evaluation OK, 1969 passed + 5 skipped (one run); `git status --porcelain -- evaluation knowledge config` → ` M config/serving.yaml` only (the allowed protected-path change)
- Findings: none
- Summary for user (PASS only):
  - Changed: `packages/rag/src/way2australia_rag/serving/config.py` — `ServingConfig.schema_version` is `Literal["1.1"]`; `BudgetConfig` gains `retrieval_s` (gt 0, le 120), `embed_cap_s` (gt 0, le 30) and `rerank_cap_s` (gt 0, le 60); new `WarmupConfig.idle_interval_s` accepts `0` (off) or 30–86400 via a field validator; `check_budget` now runs the two R2 checks (`retrieval_s >= query_timeout_s + embed_cap_s + rerank_cap_s`, then `request_s >= retrieval_s + deadline_s + min_generation_s`, fake deadline 0) replacing the Spec 013 check, with field-only messages. `config/serving.yaml` — schema 1.1 with the R18-derived values (`request_s: 45`, `retrieval_s: 11`, `embed_cap_s: 2.0`, `rerank_cap_s: 6.0`, `warmup.idle_interval_s: 600`); comments name the derivation arithmetic and the 2026-11-28 user decision. `packages/rag/tests/serving/test_serving_config.py` — edge tests for every new range, schema-1.0 / unknown-key / missing-key refusals, both check refusals at the spec'd values (10.5 vs 11; 42.5 vs 43), a committed-file load asserting every new value, and no-path/no-value assertions on refusal messages. `apps/api/tests/test_serving_startup.py` — the invalid-config fixture now writes `'1.1'` so it exercises the unknown-key refusal rather than the version refusal.
  - Verified by: reading the diff (every checkbox backed; the two checks match the design formulas and imply the old 30 + 3 + 2 check, which is gone; grep confirmed no fixture still writes a serving 1.0 config — `write_serving` in `test_answer_route.py`, `_write`/`_raw` in `test_serving_config.py` and `make_inputs` in `test_stack.py` all derive from the committed file); `python3 -m uv run pytest packages/rag/tests/serving apps/api/tests` (135); `make verify` (1969 passed, 5 skipped); protected paths show only `config/serving.yaml`. Reviewer ran every command itself; nothing taken from the Implementation block.
  - Worth your attention: one minor, non-blocking observation — the range-edge tests assert `ServingConfig.model_validate` accepts small in-range values (e.g. `retrieval_s` 0.5) that `check_budget` would still refuse; that split is deliberate (range vs cross-file check) and the loader-level refusals are covered by the dedicated check tests and one loader-level range test (`embed_cap_s: 31`).
  - Reading order (follow the flow: entry point → core logic → models/errors/config → tests):
    1. `packages/rag/src/way2australia_rag/serving/config.py` → `ServingConfig` / `BudgetConfig` / `WarmupConfig` (schema 1.1 models and ranges) and `check_budget` (the two R2 checks; called from `load_serving_config` at the end of the file).
    2. `config/serving.yaml` → the committed 1.1 values and their derivation comments; `apps/api/src/way2australia_api/lifespan.py` line 142 is the production caller, unchanged.
    3. `packages/rag/tests/serving/test_serving_config.py` → `test_committed_file_loads_and_passes_both_checks`, the two refusal tests for checks 1 and 2, and the parametrized range/schema/missing-key tests.
    4. Supporting edits: `apps/api/tests/test_serving_startup.py` (1.1 literal fixture) and `tasks.md` T2 checkboxes/State.
- Usage: not measured

### User decision
- 2026-11-30 — approved
