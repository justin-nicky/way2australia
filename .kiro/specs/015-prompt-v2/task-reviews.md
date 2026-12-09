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

## T2 — round 1

### Implementation
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST_MINUS_ONE = `SWE-2 High` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Files changed: `config/prompts/answer/v2/system.md`, `output_schema.json`, `messages.yaml` (new), `config/prompts/registry.yaml` (one added entry), `packages/rag/src/way2australia_rag/generation/base.py`, `claude.py`, `models.py`, `service.py`, `fake.py`, `cli.py`, `packages/rag/tests/generation/support.py`, `test_prompts.py`, `test_bedrock.py`, `test_service.py`, `test_models.py`, `test_ask_cli.py`, `test_fake.py`, `packages/rag/tests/evaluation/test_generation_eval.py` (one added defect-matrix row), `.kiro/specs/015-prompt-v2/tasks.md`, `.kiro/specs/015-prompt-v2/task-reviews.md`
- Verification run:
  - `python3 -m uv run pytest packages/rag/tests/generation` → 316 passed, 2 skipped (`python3 -m uv` is the Makefile's documented fallback; no standalone `uv`)
  - `make lint typecheck` → clean (Ruff check, Ruff format, Pyright: 0 errors/warnings)
  - `HF_HUB_OFFLINE=1 make verify` → 2086 passed, 5 skipped. Two runs used (the budget's maximum): run 1 caught `test_defect_matrix_lists_every_mode_and_outage_reason` missing the new `FakeMode.SAFE_REDIRECT` row; after adding it, run 2 is the reported result.
  - `git diff -- config/prompts/answer/v1` → empty; `git status --porcelain -- evaluation knowledge config` → `M config/prompts/registry.yaml`, `?? config/prompts/answer/v2/` only (the allowed list)
- Notes:
  - `config/prompts/answer/v2/system.md` is the design's draft text verbatim (no wording changes). `output_schema.json` is the design's block verbatim. `messages.yaml` is v1's file with only the header comment renamed to v2 (parsed `en`/`ml` texts asserted equal). Registry sha256 `9ae4de57…f9250f` computed over the three files in sorted order, matching `compute_version_sha256`.
  - `GeneratorOutput.safe_redirect: bool = False` sits before `usage` (Pydantic allows a default before a required field; all constructors use keywords). `ClaudeMessagesAdapter._parse` reads `safe_redirect=bool(data.get("safe_redirect", False))` only after `jsonschema.validate` passes, exactly as tasked; under v1 the key is schema-forbidden so it always reads `false`.
  - `AnswerHandling` (`answer` | `safe_redirect`) added in `models.py`; `AnswerResponse.handling` is optional and defaults to `None`, so the existing direct constructions (model tests, API fakes) are unchanged. The validator adds one rule: a non-`answered` status with `handling` set is rejected.
  - `AnswerService` threads `handling` through `respond`/`_response` and sets it only on the `answered` branch (`SAFE_REDIRECT` if the flag, else `ANSWER`); every other path leaves the `None` default, so `model_declined` (flag or not), `citation_invalid` and outages carry no handling.
  - `FakeMode.SAFE_REDIRECT` returns a cited answer (`Safe redirect. [S…]`, or `answer_text` + markers) with the flag set; with no issued IDs it declines without the flag. `answer_text` replaces the leading sentence on the `OK` and `SAFE_REDIRECT` outputs while markers stay appended, so citations stay valid for crafted answers (T4/T5).
  - `make ask` prints `handling: safe_redirect` right after the answer block and before the citation lines, only for that value; a plain answered response prints nothing (v1 output unchanged, R9).
  - Named test change: `test_generation_eval.py` `_DEFECT_ROWS` gained `(SAFE_REDIRECT, None, ANSWERED, None, None)` — the exhaustiveness gate (`modes == set(FakeMode)`) requires a row per mode; T2 adds the mode. The task's checkbox list does not name this file, but the row is the gate's own mechanism.
  - Not run: `make test-integration` — not required by T2's verification block.
- Usage: not measured

### Review
- Model: Devin subagent (in-session model id not visible to the subagent; intended tier BEST = `opus 5.5` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- Verdict: PASS
- Commands:
  - `python3 -m uv run pytest packages/rag/tests/generation` → pass (316 passed, 2 skipped; `python3 -m uv` is the Makefile's configured runner — no standalone `uv`)
  - `make lint typecheck` → pass (ruff check, ruff format --check, pyright 0 errors/0 warnings)
  - `HF_HUB_OFFLINE=1 make verify` → pass (2086 passed, 5 skipped, 2091 collected; `make test-integration` not required by T2's verification block)
  - `git diff -- config/prompts/answer/v1` → empty; `git status --porcelain -- evaluation knowledge config` → only `M config/prompts/registry.yaml` and `?? config/prompts/answer/v2/` (the allowed list)
  - Independent recomputation: `compute_version_sha256` algorithm over the v2 files gives `9ae4de57…f9250f` = the registry entry and the test pin; v1 still hashes to `7284d3b3…`; `v2/system.md` and `v2/output_schema.json` are byte-equal to the design's draft blocks
- Findings: none
- Summary for user (PASS only):
  - Changed: new prompt `answer` v2 under `config/prompts/answer/v2/` (system text, four-key output schema adding required `safe_redirect`, `messages.yaml` carrying the v1 `en`/`ml` texts unchanged) with a second `registry.yaml` entry; `GeneratorOutput.safe_redirect` (default `False`, absent under the v1 schema); `AnswerHandling` enum and optional `AnswerResponse.handling`; `AnswerService` maps the flag to `handling` on the `answered` branch only — `model_declined`, `citation_invalid` and outages keep `handling` None; `FakeMode.SAFE_REDIRECT` plus an `answer_text` override; `make ask` prints `handling: safe_redirect` after the answer, and only for that value.
  - Verified by: the commands above; parse tests pin v1-absent → false, v2-true → true, and missing/wrong-type/extra keys → `output_invalid`/`schema`; the service mapping table covers plain answer, safe redirect, `answerable: false` with the flag (declined, no handling) and the flag with a broken citation (`citation_invalid`, no handling); the model validator rejects `handling` on non-answered statuses; prompt tests pin both sha256 values, v1↔v2 `messages.yaml` equality, schema required/extra keys, the secret and language-name scans over v2, and identical rendered user messages under v1 and v2.
  - Worth your attention: `system.md` and `output_schema.json` are verbatim the design's approved drafts (confirmed by diff, not just claimed); `handling` stays optional on `AnswerResponse` per the design's rejected-required decision — the service tests pin that the service always sets it on `answered`; the one test change outside the listed files is the defect-matrix row in `test_generation_eval.py`, required by its `set(FakeMode)` exhaustiveness gate. With prompt v1 nothing user-visible changes: the new `handling:` line never prints for `answer`.
  - Reading order (follow the flow: entry point → core logic → models/errors/config → tests):
    1. `packages/rag/src/way2australia_rag/generation/cli.py` → `format_response`: the `make ask` output point — prints `handling: safe_redirect` after the answer block, only for that value.
    2. `packages/rag/src/way2australia_rag/generation/service.py` → `AnswerService.answer`: the mapping — `validate_citations` runs unchanged, then `answered` carries `handling` from `output.safe_redirect`; every other branch leaves it None.
    3. `packages/rag/src/way2australia_rag/generation/claude.py` → `ClaudeMessagesAdapter._parse`: `safe_redirect=bool(data.get("safe_redirect", False))` read only after `jsonschema.validate` against the rendered prompt's own schema.
    4. `packages/rag/src/way2australia_rag/generation/models.py` → `AnswerHandling` and the `AnswerResponse` validator: `handling` allowed only on `answered`.
    5. `packages/rag/src/way2australia_rag/generation/base.py` → `GeneratorOutput.safe_redirect`: the parsed flag, defaulting to `False` under v1.
    6. `config/prompts/answer/v2/{system.md,output_schema.json,messages.yaml}` and `config/prompts/registry.yaml`: the new prompt files (design text verbatim) and the sha256-pinned registry entry beside the untouched v1.
    7. `packages/rag/src/way2australia_rag/generation/fake.py` → `FakeMode.SAFE_REDIRECT` and `answer_text`: the test double that produces the new outcome.
    8. Tests: `test_prompts.py` (hash/schema/messages/render-parity and scans), `test_bedrock.py` (parse table), `test_service.py` (mapping table), `test_models.py` (validator), `test_ask_cli.py` and `test_fake.py`; supporting edits: `tests/generation/support.py` (prompt-version and `safe_redirect` helpers) and the `test_generation_eval.py` defect-matrix row.
  - Learning notes: /Users/justin/learning/way2australia/specs/015-prompt-v2/T2.md
- Usage: not measured

### User decision
- 2026-12-08 — "T2 approved. Commit with the Spec-Task: 015/T2 trailer (no blank line between Spec-Task and Co-Authored-By), push spec/015, then start T3."
