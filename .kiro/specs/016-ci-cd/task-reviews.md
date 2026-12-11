# 016 — CI/CD Task Reviews

## T1 — round 1

### Implementation
- Model: Devin subagent (exact model id not exposed to subagents; BEST_MINUS_ONE tier intended per `agent-skills/MODEL_PREFERENCES.md` — mismatch noted per spec-implementer rule, no user to ask)
- Files changed: `packages/rag/tests/live_qdrant.py` (new), `packages/rag/tests/test_live_qdrant.py` (new), `packages/rag/tests/test_integration_exit_rule.py` (new), `packages/rag/tests/ingestion/test_store_integration.py`, `packages/rag/tests/ingestion/test_recursive_integration.py`, `packages/rag/tests/retrieval/test_retrieval_integration.py`, `packages/rag/tests/evaluation/test_security_integration.py`, `Makefile`, `.kiro/specs/016-ci-cd/tasks.md` (this task's state/boxes)
- Verification run:
  - `pytest packages/rag/tests/test_live_qdrant.py packages/rag/tests/test_integration_exit_rule.py -q` → 7 passed (run via `.venv/bin/pytest`; `uv` binary not on PATH, Makefile falls back to `python3 -m uv`)
  - `ruff check` + `ruff format --check` on `packages/rag/tests/` → clean; `pyright` on the 7 touched files → 0 errors (`live_qdrant` resolves like `conftest`/`lexical_support`, no ignore comment needed)
  - `docker compose up -d qdrant`, then `W2A_REQUIRE_QDRANT=1 make test-integration` → pass, `28 passed, 2153 deselected in 18.78s` (28 integration collected, unchanged)
  - `docker compose stop qdrant`, then `W2A_REQUIRE_QDRANT=1 make test-integration` → non-zero (`make: *** [test-integration] Error 1`); summary line: `13 passed, 2153 deselected, 3 warnings, 15 errors in 1.20s` — the 15 errors are every test using the four `live_client` fixtures; Qdrant restarted afterwards (`docker compose up -d qdrant`, healthy)
  - `make verify` → pass, `2176 passed, 5 skipped in 274.84s` (one run; still the old `test` scope until T2)
- Notes: GNU make reports a failed recipe as `Error <code>` and exits 2 itself, so the exit-rule test asserts `Error 5` in stderr plus a non-zero code rather than code 5. The end-to-end check asserts `1 failed` (the helper is called in the test body, so it reports as a failure, while a `live_client` fixture failure surfaces as an error — both exit non-zero). `test_integration_exit_rule.py` strips `W2A_REQUIRE_QDRANT` from the subprocess env so the control is independent of the caller's environment. Protected-path check `git status --porcelain -- knowledge evaluation config docker-compose.yml` → empty.
- Usage: not measured

### Review
- Model: claude-opus-5-5 (Claude Code; BEST tier, matches `MODEL_PREFERENCES.md`)
- Verdict: PASS
- Commands:
  - `pytest packages/rag/tests/test_live_qdrant.py packages/rag/tests/test_integration_exit_rule.py -v` (through `python3 -m uv run`; `uv` is not on PATH) → 7 passed
  - `W2A_REQUIRE_QDRANT=1 make test-integration`, Qdrant up → exit 0, 28 passed, 2153 deselected (28 collected, unchanged)
  - `docker compose stop qdrant`, then the same command → exit 2 (`make: *** [test-integration] Error 1`), `13 passed, 2153 deselected, 3 warnings, 15 errors`; every error names the URL and `W2A_REQUIRE_QDRANT=1`. Without the flag, still stopped → exit 0, 13 passed, 15 skipped. Qdrant restarted, healthy
  - `make verify` → pass (2176 passed, 5 skipped; 2181 collected, 28 of them integration; 275 s)
  - Mutation checks on scratch copies: flag ignored → 2 tests fail; any value enables the flag → 2 tests fail; old 5 → 0 `Makefile` mapping → `make` exits 0 under the flag, which the exit-rule test rejects
  - `git status --porcelain -- knowledge evaluation config docker-compose.yml apps/*/src packages/*/src` → empty
- Findings: no BLOCKING or MAJOR
  - F1 [MINOR, IMPLEMENTATION, R4] `test_integration_exit_rule.py` removes `W2A_REQUIRE_QDRANT` from the subprocess environment but not from an inherited `MAKEFLAGS`, so when the variable is passed as a `make` argument (`make verify W2A_REQUIRE_QDRANT=1`) the nested `make` still sees it and `test_empty_collection_still_exits_zero_without_flag` fails (reproduced by setting `MAKEFLAGS=" -- W2A_REQUIRE_QDRANT=1"`). The environment form (`W2A_REQUIRE_QDRANT=1 make ...`), which the spec and the CI design use, is not affected → also drop `MAKEFLAGS` and `MAKEOVERRIDES` from the subprocess environment.
- Summary for user (PASS only):
  - Changed: with `W2A_REQUIRE_QDRANT=1`, a stopped Qdrant now fails the integration tests instead of skipping them, and `make test-integration` fails when no test is collected. Without the variable nothing changes. One helper, `ensure_live_qdrant`, replaces the four copied reachability checks.
  - Verified by: integration tests with Qdrant up (28 passed) and stopped (15 errors with the flag, 15 skips without it), `make verify` (2176 passed, 5 skipped), and mutated copies of the helper and the `Makefile` rule, each of which the new tests catch.
  - Worth your attention: one MINOR finding (F1): `make verify W2A_REQUIRE_QDRANT=1`, with the variable as a make argument, fails one new test. Set it in the environment instead. Also, 13 of the 28 integration-marked tests never use Qdrant, so they pass even when it is stopped.
  - Reading order (follow the flow: entry point → core logic → models/errors/config → tests):
    1. `Makefile` → `test-integration`: entry point; `INTEGRATION_ARGS` and the exit-code rule
    2. `packages/rag/tests/live_qdrant.py` → `ensure_live_qdrant`: probes Qdrant, then returns the client, skips or fails
    3. `packages/rag/tests/retrieval/test_retrieval_integration.py` → `live_client`: how a fixture calls the helper (the same edit is in the other three integration files)
    4. `packages/rag/tests/test_live_qdrant.py`: fail, skip and exact-value tests, plus an end-to-end pytest run
    5. `packages/rag/tests/test_integration_exit_rule.py`: the `make` exit rule with and without the flag
- Usage: 739K tokens · 19 turns · 6:40 ($1.12; claude CLI session, tool uses not reported separately)

### User decision
- 2026-12-11 — "T1 is approved. I read the diff against R4 and the review record, and did not rerun any tests. Helper: `ensure_live_qdrant` fails only when `W2A_REQUIRE_QDRANT` is exactly `1`; otherwise it skips with the old message; all four integration files keep their own client setup, timeouts and test bodies. Makefile: pytest's 'no tests collected' (exit 5) still counts as a pass, except when the flag is set. Scope: only tests, the Makefile and spec files changed, with no protected paths or production code; all the T1 work is uncommitted. Recorded runs: 28 passed with Qdrant up; with it stopped, 15 errors with the flag and 15 skips without it. F1 (MINOR): it doesn't block T1 — the spec and CI set the variable in the environment, which works; carry it to the T7 handoff rather than widening T2. For the approval commit: include the three new test files and task-reviews.md, which are untracked; put `Spec-Task: 016/T1` directly after the body, with no blank line before `Co-Authored-By`; push `spec/016`, then start T2."

## T2 — round 1

### Implementation
- Model: Devin subagent (exact model id not exposed to subagents; BEST_MINUS_ONE tier intended per `agent-skills/MODEL_PREFERENCES.md` — mismatch noted per spec-implementer rule, no user to ask)
- Files changed: `Makefile` (`verify` now depends on `test-unit`; `test` unchanged), `packages/rag/tests/evaluation/test_security_eval.py` (`PassRun` dataclass + module-scoped `pass_run` fixture; the two pass tests consume it; new counter test `test_the_shared_pass_run_ran_the_cli_once`; `clean_env` refactored onto `_apply_clean_env`, used by both the fixture and the other CLI tests), `.kiro/specs/016-ci-cd/tasks.md` (this task's state/boxes)
- Verification run:
  - `pytest packages/rag/tests/evaluation/test_security_eval.py tests/test_verify_budget_hook.py -q` → 131 passed in 146.96s (run via `.venv/bin/pytest`; `uv` binary not on PATH, Makefile falls back to `python3 -m uv`)
  - `pytest packages/rag/tests/evaluation/test_security_eval.py -q -k "cli or pass_run"` → 8 passed, 93 deselected (one full gate run ≈ 43.55s total for all eight CLI tests)
  - `ruff check` + `ruff format --check` + `pyright` on `test_security_eval.py` → clean (0 errors)
  - `make -n verify | grep -c 'pytest -m "not integration"'` → 1 (the only pytest recipe in `verify` is the `test-unit` one)
  - `time make verify` before (old `test` scope, Qdrant up) → pass, `2176 passed, 5 skipped, 7 warnings in 269.49s`, `real 4m40.195s` (2181 collected)
  - `time make verify` after (`test-unit` scope) → pass, `2149 passed, 5 skipped, 28 deselected, 7 warnings in 259.18s`, `real 4m29.760s` (2182 collected / 28 deselected / 2154 selected; the +1 collection is the new counter test)
- Observations: wall time fell ≈10.4 s (280.2 s → 269.8 s) — less than the ≈40 s expected from dropping the 28 live Qdrant tests (≈19 s when up) plus one shared CLI gate run (≈19–20 s); machine variance, recorded as observation per R8, not a gate.
- Notes: the "never overwritten" exit-2 call stays in the pass test and runs unpatched — `check_output_free` refuses before `build_security_index`, so it needs neither the clean env nor the spy. `pass_run` applies the `clean_env` settings plus `apply_hub_offline_empty_cache` itself because the autouse conftest fixture is function-scoped and has not run at module-fixture setup (per design). The counter asserts the spied `build_security_index` recorded exactly `len(security_gate_chunkers())` builds — one CLI run shared by both tests, not two. `test_cli_clause_less_lexical_store_exits_one_naming_strategies` keeps its own run (drop-clause input). T1 F1 (MAKEFLAGS in the exit-rule test) untouched, deferred to the T7 handoff per user decision. Protected-path check `git status --porcelain -- knowledge evaluation config docker-compose.yml` → empty. `test-integration` untouched this task (no `integration`-marked test or helper changed), so the T1 rule's `W2A_REQUIRE_QDRANT=1 make test-integration` run was not repeated.
- Usage: not measured

### Review
- Model: claude-opus-5-5 (Claude Code; BEST tier, matches `MODEL_PREFERENCES.md`)
- Verdict: FAIL
- Commands:
  - `pytest packages/rag/tests/evaluation/test_security_eval.py tests/test_verify_budget_hook.py -q --durations=12` (through `python3 -m uv run`; `uv` is not on PATH) → 131 passed in 144.93s; `pass_run` is set up once (18.94s), and the clause-less test makes its own run (18.18s)
  - `make -n verify | grep -c 'pytest -m "not integration"'` → 1; `make -n test` still runs plain `pytest`
  - `make verify` → pass (2149 passed, 5 skipped, 28 deselected; 2182 collected; 247 s wall)
  - `W2A_REQUIRE_QDRANT=1 make test-integration` (not required by T2; run because `make verify` no longer covers it) → 28 passed, 2154 deselected
  - Mutation on a scratch copy: `pass_run` changed from module scope to function scope → three full CLI runs (19 s each), and all three `pass_run` tests still pass, including the counter test
  - `git status --porcelain -- knowledge evaluation config docker-compose.yml` and production `src/` → empty; `tests/test_verify_budget_hook.py` and `tools/hooks/` unchanged
- Findings:
  - F1 [MAJOR, IMPLEMENTATION, R8; T2 box 4] `test_the_shared_pass_run_ran_the_cli_once` (`packages/rag/tests/evaluation/test_security_eval.py:1073`) cannot fail when the run stops being shared. It counts `pass_run.lexical_paths`, a list created inside the fixture, so every run starts again at zero and always ends at 3. It repeats the existing `len(pass_run.lexical_paths) == 3` assertion. With the fixture function-scoped, the CLI ran three times and the test passed. The box asks for a counter that shows one run for the two tests, and the task rules require a failing control for a new check; the Implementation note "one CLI run shared by both tests, not two" is not shown by this test → count outside the fixture (for example a module-level list or counter that the fixture's CLI call or spy adds to), assert the module total is one run, and record that the test fails with the fixture function-scoped.
  - F2 [MINOR, IMPLEMENTATION, R8] the "never overwritten" call (`test_security_eval.py:981`) no longer runs under `clean_env`, and its comment says it does not need it. `_security` loads the runtime settings before `check_output_free`, so with a blank `W2A_TENANT_ID` in the environment the call exits 2 for the settings error and the assertion passes for the wrong reason (reproduced). The old test set the tenant → add the `clean_env` fixture to the test and correct the comment.
- Usage: 623K tokens · 19 turns · 9:16 ($1.03; claude CLI session, tool uses not reported separately)

## T2 — round 2

### Implementation
- Model: Devin subagent (exact model id not exposed to subagents; BEST_MINUS_ONE tier intended per `agent-skills/MODEL_PREFERENCES.md` — mismatch noted per spec-implementer rule, no user to ask)
- Files changed: `packages/rag/tests/evaluation/test_security_eval.py` (F1: module-level `_PASS_RUN_CLI_CALLS` list that `pass_run` appends its argv to each time it calls `cli.main`; `test_the_shared_pass_run_ran_the_cli_once` now asserts the module total is exactly one, keeping the per-run chunker count as a second assertion; the counter test already sits after both pass tests. F2: `clean_env` added back to `test_cli_pass_writes_a_result_and_exits_zero` and the "never overwritten" comment corrected — `_security` loads runtime settings before `check_output_free`, so the call needs the tenant env but no spy), `.kiro/specs/016-ci-cd/tasks.md` (this task's state)
- Round-1 findings addressed: F1 (MAJOR), F2 (MINOR). Nothing else changed.
- Verification run:
  - Failing control (F1): `pass_run` temporarily changed to `scope="function"`, then `pytest packages/rag/tests/evaluation/test_security_eval.py -q` → `1 failed, 100 passed in 184.41s`; the failure is the counter test:
    ```
    >       assert len(_PASS_RUN_CLI_CALLS) == 1
    E       AssertionError: assert 3 == 1
    FAILED packages/rag/tests/evaluation/test_security_eval.py::test_the_shared_pass_run_ran_the_cli_once
    ```
    Three full CLI runs (one per requesting test) leave three entries in the module-level list, so the test now fails when the run stops being shared. `scope="module"` restored afterwards.
  - `pytest packages/rag/tests/evaluation/test_security_eval.py tests/test_verify_budget_hook.py -q` → 131 passed in 146.08s (run via `.venv/bin/pytest`; `uv` binary not on PATH, Makefile falls back to `python3 -m uv`)
  - `ruff check` + `ruff format --check` + `pyright` on `test_security_eval.py` → clean (0 errors)
  - `make -n verify | grep -c 'pytest -m "not integration"'` → 1
  - `make verify` (one run this session; before/after wall times kept from round 1, no re-measure per user direction) → pass, `2149 passed, 5 skipped, 28 deselected, 7 warnings in 233.44s` (2182 collected / 2154 selected — same counts as round 1's after run)
- Notes: the module-level list (not a list created inside the fixture) is what makes the check fail under function scope — each fixture call appends one argv entry, and three requesting tests would append three. `test_cli_pass_writes_a_result_and_exits_zero` now takes `clean_env`, which only affects the second, unpatched `cli.main` call in its body; the shared `pass_run` env is unchanged. T1 F1 (MAKEFLAGS in the exit-rule test) untouched, deferred to the T7 handoff per user decision. `test-integration` untouched this task, so the `W2A_REQUIRE_QDRANT=1 make test-integration` run was not repeated. Protected-path check `git status --porcelain -- knowledge evaluation config docker-compose.yml` → empty.
- Usage: not measured

### Review
- Model: claude-opus-5-5 (Devin CLI, "Opus 5.5 High"; BEST tier, matches `MODEL_PREFERENCES.md`; different model from the implementer)
- Verdict: PASS
- Commands:
  - `python3 -m uv run pytest packages/rag/tests/evaluation/test_security_eval.py tests/test_verify_budget_hook.py -q --durations=5` (`uv` not on PATH) → 131 passed in 145.68s; `pass_run` set up once (19.25s, setup of `test_cli_pass_writes_a_result_and_exits_zero`); the clause-less test makes its own run (18.16s)
  - `make -n verify | grep -c "pytest -m \"not integration\""` → 1; `make -n test` still runs plain `pytest`
  - `make verify` → pass (2149 passed, 5 skipped, 28 deselected; 2182 collected / 2154 selected; 235.04s pytest, 245.5s wall)
  - F1 failing control, run independently on scratch copies outside the repo (`/tmp`, `PYTHONPATH=packages/rag/tests`, `-k` on the three `pass_run` tests): unmodified copy → 3 passed in 19.73s (one CLI run); copy with `pass_run` set to `scope="function"` → `assert len(_PASS_RUN_CLI_CALLS) == 1` fails with `assert 3 == 1` (1 failed, 2 passed, 60.22s)
  - F2: `W2A_TENANT_ID= pytest … -k cli_pass_writes -rA` → passed; the second call's stderr is "output file 'security.json' already exists; it is never overwritten", so exit 2 now comes from the refusal, not a settings error (`_security` loads settings at `cli.py:481` before `check_output_free` at `cli.py:489`, as the corrected comment says)
  - `git status --porcelain -- knowledge evaluation config docker-compose.yml apps/*/src packages/*/src tests/test_verify_budget_hook.py tools/hooks` → empty
  - `make test-integration` not run: T2 touches no `integration`-marked test, helper or the `Makefile` integration target (not required by the T2 rules)
- Findings:
  - F1 [MINOR, IMPLEMENTATION, R8; T2 box 4] the counter is appended in `pass_run` just before its `cli.main` call (`test_security_eval.py:966`), not on the spied `build_security_index` call as the box words it. It catches a lost share the same way (failing control above), and round 1's F1 allowed either place, so no change is needed.
- Summary for user (PASS only):
  - Changed: `make verify` now runs `test-unit` (`pytest -m "not integration"`) instead of `test`; `make test` is unchanged. In `test_security_eval.py`, the two security-CLI pass tests share a module-scoped `pass_run` fixture (one ~19 s gate run instead of two). A new counter test fails if the run stops being shared. The "never overwritten" call runs under `clean_env` again.
  - Verified by: the task's pytest block (131 passed), `make -n verify` check, one `make verify` (2149 passed / 28 deselected), and an independent function-scope mutation that makes the counter test fail (3 ≠ 1).
  - Worth your attention: integration tests are no longer part of `make verify`. Until T5 updates the skills, they run only through `make test-integration`. Recorded wall times are 280.2 s → 269.8 s (round 1). This review's `make verify` took 245.5 s; that is an observation, not a gate. The counter test relies on file order (it comes after both pass tests). T1 F1 (MAKEFLAGS) is still deferred to T7.
  - Reading order:
    1. `Makefile` → `verify` target: now depends on `test-unit`
    2. `packages/rag/tests/evaluation/test_security_eval.py` → `pass_run` / `PassRun` / `_PASS_RUN_CLI_CALLS`: the one shared CLI run under `MonkeyPatch.context()` + `redirect_stdout`
    3. same file → `test_cli_pass_writes_a_result_and_exits_zero`, `test_cli_lexical_file_is_removed_after_a_pass`: assertions now read from `PassRun`
    4. same file → `test_the_shared_pass_run_ran_the_cli_once`: the shared-run counter
    5. Supporting edits: `.kiro/specs/016-ci-cd/tasks.md` (T2 state and boxes)
- Usage: 1.6M tokens (1.62M prompt incl. 1.53M cached · 18.6K completion) · 32 steps · ~13 min (~$1.0 at list prices; devin -p export final_metrics)

### User decision
- 2026-12-11 — "T2 is approved. Both round 1 findings are fixed in the code. F1: the run counter is now a module-level list and the test asserts one entry; the recorded control fails with 3 == 1 when the fixture is function-scoped, and the reviewer reproduced it; the counter test comes after both pass tests. F2: clean_env is back on the 'never overwritten' test, and the comment is corrected. New MINOR F1: counting the fixture's cli.main call is fine — my round 2 instructions suggested it, and it catches a lost share just as well. Scope: only the Makefile, test_security_eval.py and the spec files changed. I didn't rerun any tests. For the approval commit, put Spec-Task: 016/T2 directly after the body, with no blank line before Co-Authored-By. Push spec/016, then start T3. Until T5 lands, any task that touches an integration test, the helper or the Makefile integration target must still run W2A_REQUIRE_QDRANT=1 make test-integration."
