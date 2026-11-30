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
