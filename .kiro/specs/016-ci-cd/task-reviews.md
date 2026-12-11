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
