# 015 — Prompt v2 Task Reviews

## T1 — round 1

### Implementation
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST_MINUS_ONE = `SWE-2 High` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Files changed: `packages/rag/src/way2australia_rag/generation/errors.py`, `generation/claude.py`, `generation/service.py`, `generation/fake.py`, `packages/rag/tests/generation/test_bedrock.py`, `test_anthropic_api.py`, `test_service.py`, `test_ask_cli.py`, `packages/rag/tests/evaluation/test_generation_eval.py`, `.kiro/specs/015-prompt-v2/tasks.md`, `.kiro/specs/015-prompt-v2/task-reviews.md` (new)
- Verification run:
  - `python3 -m uv run pytest packages/rag/tests/generation packages/rag/tests/evaluation/test_generation_eval.py` → 329 passed, 2 skipped (no standalone `uv` binary; `python3 -m uv` is the Makefile's documented fallback)
  - `make lint typecheck` → clean (Ruff check, Ruff format, Pyright: 0 errors/warnings)
  - `HF_HUB_OFFLINE=1 make verify` → 2061 passed, 5 skipped (one run, as budgeted)
  - `git status --porcelain -- evaluation knowledge config` → empty; `git diff -- config/prompts/answer/v1` → empty
- Notes:
  - `GeneratorDeclinedError` and `GeneratorOutputError` gained keyword-only `usage` and `response_model` (None defaults), so existing raise sites and tests are unchanged; `GeneratorDeclinedError` now has an `__init__` (default message `"generator declined"`, only used when no message is passed — every raise site still passes its own). `GeneratorUnavailableError` is untouched.
  - `ClaudeMessagesAdapter._parse` builds `GeneratorUsage` and reads `message.model` before the stop-reason checks and passes both into all five raises (refusal, `max_tokens`, no-text-block `json`, invalid-JSON `json`, `schema`). The successful path reuses the same objects.
  - `AnswerService` records `error.usage`/`error.response_model` in the `model_declined` and `output_invalid` branches only; the outage branch still records nothing.
  - `FakeGenerator` raised modes (`REFUSAL`, `MALFORMED_JSON`, `SCHEMA_MISMATCH`, `MAX_TOKENS`) attach usage via a `_usage` helper shared with `_output` (input = prompt chars // 4, output = 0 since no answer text, attempts 1); `UNAVAILABLE` attaches none. `response_model` stays None on the fake, as on its outputs.
  - Adapter tests: `_RAISED_OUTCOMES` table in `test_bedrock.py` (imported by `test_anthropic_api.py`) covers all five raised paths through both generators, asserting the exact stubbed usage and `response_model`; a second parametrized test re-stubs different token counts (113/41) so a hardcoded or dropped usage fails. `make lint` required `_RaisedError` typing for Pyright (`caught.value` is the union, not bare `Exception`).
  - Service tests: raised fake modes record the exact computed usage (recomputed from the recorded prompt); `generator_unavailable` records `usage`/`response_model` None.
  - `test_generation_eval.py`: `_ScriptedGenerator` re-raises the fake's declined/output errors with `_fixed_usage()` so the crafted suite's figures stay exact — `cases_with_usage` 9 → 13, input 900 → 1300, output 360 → 520, `actual_cost_usd` 0.0081 → 0.0117. Wrong-value controls: the 1.1-era totals (`_CASES_WITH_USAGE_1_1 = 9`) must not match, plus per-row checks that raised rows carry usage while the outage and pre-gate rows carry none.
  - `make ask` test: a fake `max_tokens` run prints `tokens: in N out N attempts N` (asserted `!= "tokens: n/a"` and matched against a numeric regex) — the one intended v1 output change.
  - The Spec 014 CLI snapshots are unaffected: the all-fake `eval-generation` snapshot run has no raised outcomes (all 105 snapshot rows already carry usage), so no declared expected difference is needed for T1.
  - Not run: `make test-integration` — not required by T1's verification block.
- Usage: not measured

### Review
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST = `opus 5.5` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Verdict: PASS
- Commands:
  - `python3 -m uv run pytest packages/rag/tests/generation packages/rag/tests/evaluation/test_generation_eval.py` → pass (329 passed, 2 skipped; `python3 -m uv` is the Makefile's configured runner — no standalone `uv`)
  - `make lint typecheck` → pass (ruff check, ruff format --check, pyright 0 errors/0 warnings)
  - `HF_HUB_OFFLINE=1 make verify` → pass (2061 passed, 5 skipped, 2066 collected; no integration-marked tests collected — `make test-integration` not required by T1's verification block)
  - `git status --porcelain -- evaluation knowledge config` → empty; `git diff -- config/prompts/answer/v1` → empty
- Findings: none
- Summary for user (PASS only):
  - Changed: `ClaudeMessagesAdapter._parse` now builds the billed response's `GeneratorUsage` and reads `message.model` before the stop-reason checks and passes both into all five raises (refusal, `max_tokens`, no-text-block `json`, invalid-JSON `json`, `schema`); `GeneratorDeclinedError` and `GeneratorOutputError` gained keyword-only `usage`/`response_model` (None defaults, signatures exactly as tasked); `AnswerService` records them on `model_declined` and `output_invalid` responses (the `generator_unavailable` outage branch still records nothing); the four raised `FakeMode`s attach usage via a helper shared with `_output`.
  - Verified by: the commands above; adapter tests cover all five raised paths through both the Bedrock and direct-API generators with a different-token-count control; service tests pin the fake's computed usage and the outage's none; the crafted eval suite asserts exact totals (13 `cases_with_usage`, 1300/520 tokens, cost 0.0117) against 1.1-era wrong values (9, 900/360, 0.0081); a `make ask` test asserts a numeric `tokens:` line on `max_tokens`.
  - Worth your attention: this is the one intended v1 `make ask` output change — raised outcomes now print `tokens: in N out N attempts N` instead of `n/a` (R9 amendment). The Spec 014 CLI snapshots are unaffected (no raised outcomes in the fake snapshot run). `GeneratorDeclinedError` gained an `__init__` whose default message `"generator declined"` is only used when no message is passed; every raise site still passes its own, so messages are unchanged.
  - Reading order (follow the flow: entry point → core logic → models/errors/config → tests):
    1. `packages/rag/src/way2australia_rag/generation/claude.py` → `ClaudeMessagesAdapter._parse`: where a billed response ends in a raise — usage and model are now captured first and attached to every raised path.
    2. `packages/rag/src/way2australia_rag/generation/errors.py` → `GeneratorDeclinedError` / `GeneratorOutputError`: the new keyword-only `usage` and `response_model` carriers.
    3. `packages/rag/src/way2australia_rag/generation/service.py` → `AnswerService.answer`: the two `except` branches that record `error.usage`/`error.response_model` on the response.
    4. `packages/rag/src/way2australia_rag/generation/fake.py` → `FakeGenerator.generate` / `_usage`: raised fake modes attach the same usage `_output` computes; `UNAVAILABLE` none.
    5. `packages/rag/tests/generation/test_bedrock.py` → `_RAISED_OUTCOMES` table and its two parametrized tests (imported by `test_anthropic_api.py`): every raised path carries the stubbed message's exact usage and model, plus the re-stubbed control.
    6. `packages/rag/tests/generation/test_service.py` → `test_raised_outcomes_record_the_billed_usage` / `test_generator_unavailable_records_no_usage`: service-level recording and the outage stays None.
    7. `packages/rag/tests/evaluation/test_generation_eval.py` → `_ScriptedGenerator` re-raise and the crafted-suite assertions: exact token totals and cost with wrong-value controls and per-row usage checks.
    8. `packages/rag/tests/generation/test_ask_cli.py` → `test_a_raised_outcome_prints_numeric_tokens`: the intended v1 CLI output change.
- Usage: not measured

### User decision
- 2026-12-08 — "T1 approved. Commit with the Spec-Task: 015/T1 trailer (trailer block directly after the body, no blank line between Spec-Task and Co-Authored-By), push spec/015, then start T2."
