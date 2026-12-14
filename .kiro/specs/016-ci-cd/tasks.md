# 016 — CI/CD Tasks

Status: implementing (branch spec/016, base f9c9958)

Implement the tasks in order; each depends on the ones before it (T1–T3 are independent of each other but stay in order; T4's contract test needs the T1 `Makefile` variable; T6 records the runs from the T4 and T5 approval pushes). Requirements: `requirements.md` (approved 2026-12-10; R5 and R7 amended at design approval, R5 amended 2026-12-14 for T6, see its change log). Design: `design.md` (approved 2026-12-10; `HF_HOME` mechanism and contract rule 7 amended 2026-12-11 for T4, caching section and contract-rule list amended 2026-12-14 for T6, see the requirements change log). Branch `spec/016` from `main` (base recorded by the orchestrator).

Rules for every task:
- **Protected paths.** `knowledge/`, `evaluation/`, `config/` and `docker-compose.yml` never change. Every task checks `git status --porcelain -- knowledge evaluation config docker-compose.yml` and the reviewer confirms it is empty.
- **No production code.** Nothing under `apps/*/src/` or `packages/*/src/` changes. Changes are limited to tests, test fixtures, `Makefile`, `.gitattributes`, `.github/`, `tools/ci/`, `agent-skills/` (+ mirrors) and `docs/`.
- **Existing tests keep their assertions.** A task that moves or refactors a test names it and keeps every assertion's meaning.
- **`make verify` needs no Docker, PyTorch, extras, network, API keys or model files**, and passes with an empty `HF_HOME` and `HF_HUB_OFFLINE=1`.
- **Integration tests.** From T1 on, any task that touches an `integration`-marked test, the `Makefile` integration target or the helper runs `W2A_REQUIRE_QDRANT=1 make test-integration` once against Docker Qdrant (`docker compose up -d qdrant`) and records the collected count (the rule T5 writes into the skills).
- **Agents never** open pull requests, trigger or re-run GitHub Actions, change repository settings, set secrets, call the Anthropic API or Bedrock, or set `ANTHROPIC_API_KEY`. The only pushes are the orchestrator's normal pushes after the user's approval (`WORKFLOW.md`). Reading and reporting the Actions runs is the user's (T6).
- **Verify budget.** At most two `make verify` runs per agent session: iterate with targeted `uv run pytest <paths>` and `make lint typecheck`, then run `make verify` once at the end of the task.
- **Every new rule check has a failing control** in the same task: a test that only checks a key exists does not tick a box.
- **Graph once per spec (D080).** Tasks do not run `graphify update .`.
- **Amendments.** Any task box or design edit added after approval gets a dated `## Change log` line in `requirements.md`.
- **`task-reviews.md`** is edited only by exact, targeted edits.
- **Next-spec work is out.** No deployment, Terraform, image build, real-model or paid step, HF cache, branch-protection change, xdist or matrix build, frontend CI, or new evaluation case (requirements "Out of scope"). Findings there go to the T7 handoff as carry-overs.

## T1 — Required-Qdrant mode

**State:** approved (2026-12-11)
**Requirements:** R4

- [x] `packages/rag/tests/live_qdrant.py`: `REQUIRE_VARIABLE`, `qdrant_required()` (exact value `"1"` only) and `ensure_live_qdrant(client, url)` per design (reachable → client; unreachable → close, then `pytest.skip` with today's reason text, or `pytest.fail(..., pytrace=False)` naming the URL and `W2A_REQUIRE_QDRANT` when required).
- [x] The four integration files (`ingestion/test_store_integration.py`, `ingestion/test_recursive_integration.py`, `retrieval/test_retrieval_integration.py`, `evaluation/test_security_integration.py`) replace their `try / except / skip` block with `ensure_live_qdrant`; client construction, timeouts, scope and every test body unchanged.
- [x] `Makefile`: `INTEGRATION_ARGS ?=`; `test-integration` passes it to pytest and maps exit 5 to 0 only when `W2A_REQUIRE_QDRANT` is not `1`.
- [x] `packages/rag/tests/test_live_qdrant.py` (unmarked, no Qdrant; unreachable URL on a freshly freed local port, 1 s timeout): (a) flag `1` → `pytest.fail.Exception`, message names URL and variable, not `Skipped`; (b) unset → `Skipped` with the existing reason text; (c) `true` and `0` → `Skipped`; (d) a generated one-test file run through `subprocess` pytest with the flag set exits 1 with an error/failure and no "skipped" in the summary; control: the same run without the flag exits 0 with "1 skipped".
- [x] `packages/rag/tests/test_integration_exit_rule.py` (unmarked): `make test-integration INTEGRATION_ARGS="-k w2a_no_such_test"` exits non-zero with `W2A_REQUIRE_QDRANT=1` and 0 without it.
- [x] Observed once and recorded: with Qdrant stopped, `W2A_REQUIRE_QDRANT=1 make test-integration` exits non-zero with errors on the Qdrant-using tests (paste the summary line).

Allowed protected-path changes: none.

### Verification

- `uv run pytest packages/rag/tests/test_live_qdrant.py packages/rag/tests/test_integration_exit_rule.py -q`
- `docker compose up -d qdrant` then `W2A_REQUIRE_QDRANT=1 make test-integration` → pass, collected count recorded (expect 28, unchanged)
- `docker compose stop qdrant` then `W2A_REQUIRE_QDRANT=1 make test-integration` → non-zero (recorded); restart Qdrant afterwards
- `make verify` once (still the old scope until T2)

## T2 — `make verify` scope and the shared security CLI run

**State:** approved (2026-12-11)
**Requirements:** R8

- [x] Before any edit, record the `make verify` wall time on the development machine (`time make verify`; this is the task's first verify run).
- [x] `Makefile`: `verify: lint typecheck skills-check validate-knowledge validate-evaluation test-unit`; `test` unchanged.
- [x] `packages/rag/tests/evaluation/test_security_eval.py`: a module-scoped `pass_run` fixture (design "Shared security CLI run": `pytest.MonkeyPatch.context()` applying the `clean_env` settings, `apply_hub_offline_empty_cache` and the lexical-path spy; `tmp_path_factory`; `contextlib.redirect_stdout`) used by `test_cli_pass_writes_a_result_and_exits_zero` and `test_cli_lexical_file_is_removed_after_a_pass`; every current assertion kept, including the "never overwritten" exit-2 call. `test_cli_clause_less_lexical_store_exits_one_naming_strategies` keeps its own run.
- [x] Test: the shared fixture runs the CLI once (a counter on the spied `build_security_index` call shows one run for the two tests).
- [x] `tests/test_verify_budget_hook.py` passes unchanged (the hook still counts `make verify` and `make test`).
- [x] After the edits, record `time make verify` again (second and last verify run) and the collected/deselected counts; both times go in `task-reviews.md` as observations.

Allowed protected-path changes: none.

### Verification

- `uv run pytest packages/rag/tests/evaluation/test_security_eval.py tests/test_verify_budget_hook.py -q`
- `make -n verify | grep -c "pytest -m \"not integration\""` → 1
- `time make verify` before and after (recorded)

## T3 — v1 reference fixtures for `test_suite_v2.py`

**State:** approved (2026-12-11)
**Requirements:** R6

- [x] Create `tests/fixtures/evaluation-v1-base-06b1af9/` with the five files at their repository-relative paths, each written by `git show 06b1af9:<path> > <fixture path>` (raw bytes; never re-serialized): `evaluation/suites/public-eval-v1.json`, `evaluation/candidates/006-candidates.jsonl`, `evaluation/datasets/golden_public.jsonl`, `evaluation/datasets/unanswerable_public.jsonl`, `evaluation/datasets/security_public.jsonl`.
- [x] `.gitattributes`: `tests/fixtures/evaluation-v1-base-06b1af9/** -text`.
- [x] One-time evidence in `task-reviews.md`: for each path, the output of `git show 06b1af9:<path> | shasum -a 256` and of `shasum -a 256 tests/fixtures/evaluation-v1-base-06b1af9/<path>`; the two match each other and the pin.
- [x] `test_suite_v2.py`: `BASE_FIXTURES`, `BASE_SHA256` (five full digests), `base_reference(path)` replacing `committed` (reads the fixture; raises on a missing file, never skips); a parametrized pin test; no `subprocess`/`git`; docstring updated; every other test body unchanged apart from the rename.
- [x] Control: a test that copies one fixture to `tmp_path`, changes one byte and shows the pin check reports a mismatch (the check is a small function the pin test and the control share).
- [x] Tests: nothing outside `test_suite_v2.py` refers to the fixture directory (`git grep -n evaluation-v1-base-06b1af9` lists only that module, `.gitattributes` and docs); `test_seed_corpus.py` passes unchanged.

Allowed protected-path changes: none (the fixtures live under `tests/fixtures/`, not `evaluation/`).

### Verification

- `uv run pytest packages/rag/tests/evaluation/test_suite_v2.py packages/rag/tests/test_seed_corpus.py -q` → no skip
- `grep -n "subprocess\|git show\|pytest.skip" packages/rag/tests/evaluation/test_suite_v2.py` → no match
- `make validate-evaluation` → OK
- `make verify` once

## T4 — Workflow, model-free check and contract test

**State:** approved (2026-12-11)
**Requirements:** R1, R2, R3, R5, R7

- [x] Resolve each action's current release tag to a commit SHA with `git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>` (`^{}` for annotated tags): `actions/checkout`, `astral-sh/setup-uv`, `actions/cache`. Record tags and SHAs in `task-reviews.md`.
- [x] `tools/ci/check_model_free_env.py` per design (`importlib.util.find_spec` on `torch`, `sentence_transformers`; exit 1 naming the importable ones, else 0; never imports them).
- [x] `.github/workflows/ci.yml` per design: triggers, concurrency, `permissions: contents: read`, workflow env (`HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE`, `UV_CACHE_DIR: ${{ github.workspace }}/.uv-cache`, `UV_PYTHON_INSTALL_DIR`, `PYRIGHT_PYTHON_CACHE_DIR`), no `HF_HOME` in workflow-level or job-level `env` (no `runner.` there); jobs `verify` (ubuntu-24.04, 25 min) and `integration` (ubuntu-24.04, 15 min, Qdrant `v1.19.2` service with the compose health command); shared steps (checkout depth 1 with `persist-credentials: false`; setup-uv `version: "0.13.0"`, `enable-cache: true`, `cache-dependency-glob: uv.lock`, `cache-local-path: ${{ github.workspace }}/.uv-cache`; `actions/cache` for `.uv-python`; the "Empty HF cache" step running `mkdir -p "$RUNNER_TEMP/hf-empty"` then `echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"`; `make setup`); verify steps (pyright cache, "No model extras", `make verify`, `make validate-evaluation`, `make eval-security EVAL_ARGS="--output ${{ runner.temp }}/security.json"`); integration step `make test-integration` with `W2A_REQUIRE_QDRANT: "1"`. Every `uses:` pinned to a SHA with the tag comment.
- [x] `tests/test_ci_workflow.py`: `load_workflow` (maps the YAML 1.1 `True` key to `on`) and `workflow_problems(text, compose_image, makefile_text)` checking design rules 1–11; the real workflow gives no problem; one failing control per rule (11 at least, rule 11 with its three controls: differing `cache-local-path`, missing `UV_CACHE_DIR`, a `Makefile` text with another default).
- [x] Tests of `check_model_free_env.main()` with `find_spec` monkeypatched: present → 1 and the name in the message; absent → 0.
- [x] Local equivalents of the jobs, recorded: `uv run python tools/ci/check_model_free_env.py` after `make setup` → 0 (if the local venv has the extras, run it in a scratch environment or after `make setup`, and say which); `HF_HOME=<empty dir> HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 make eval-security EVAL_ARGS="--output <scratch>/security.json"` → PASS; the same environment for `make validate-evaluation` → OK.
- [x] If `actionlint` is available locally, run it on the workflow and record the output; if not, say so (not required).
- [x] Contract rule 7 as amended (2026-12-11): each job has the "Empty HF cache" step (`mkdir -p "$RUNNER_TEMP/hf-empty"` and `echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"`) before its first `make` step, and no workflow-level or job-level `env` value contains `runner.`; failing controls: the step removed from a job, the step moved after `make setup`, and a job-level `HF_HOME: ${{ runner.temp }}/hf-empty`.
- [x] Review round 1 F2 failing controls: `W2A_REQUIRE_QDRANT: "0"` on the integration step fails rule 9; the "Empty HF cache" step without its `echo "HF_HOME=…" >> "$GITHUB_ENV"` line fails rule 7.
- [x] One recorded `actionlint` run through Docker, required regardless of a local binary: `docker run --rm -v "$PWD/.github:/repo/.github:ro" rhysd/actionlint:<tag> .github/workflows/ci.yml` → exit 0, no error; the image tag and the output go in `task-reviews.md`. actionlint is not part of `make verify`.

**Handoff:** `ci.yml` first lands on GitHub with T4's approval push. After that push, the orchestrator asks the user to check that run's result (both jobs) before T5 starts, so a broken workflow re-opens T4 early. The user's report of that run is also T6's cold run.

Allowed protected-path changes: none.

### Verification

- `uv run pytest tests/test_ci_workflow.py -q`
- the local job equivalents above (recorded)
- the Docker `actionlint` run above → no error (recorded)
- `make verify` once

## T5 — Skills and `WORKFLOW.md`: integration tests in the local loop

**State:** approved (2026-12-12)
**Requirements:** R9

- [x] `agent-skills/spec-implementer/SKILL.md`: run `W2A_REQUIRE_QDRANT=1 make test-integration` (Docker Qdrant up) once per round when the task touches Qdrant, indexing, retrieval, the lexical store or serving code (`ingestion/`, `retrieval/`, `lexical/`, `rerank/`, `serving/`, `apps/api/`, their tests, the integration helper or the `Makefile` integration target); record command, result and collected count. Replace the "exits 0 when nothing is collected" note with the flag rule (without the flag an empty collection still exits 0; with it, non-zero). `make verify` no longer includes integration-marked tests.
- [x] `agent-skills/task-reviewer/SKILL.md`: the same rule for the review run.
- [x] `agent-skills/spec-reviewer/SKILL.md`: whole-spec checks are `make verify` **and** `W2A_REQUIRE_QDRANT=1 make test-integration`.
- [x] Any other skill text that says `make verify` runs the integration tests is corrected (search `agent-skills/` for `test-integration` and `integration`).
- [x] `docs/project/WORKFLOW.md`: the same rule; the handoff template line (`make verify → pass (N tests, M collected integration)`) gains the separate `make test-integration` result; CI runs both jobs on every push to `main`, `spec/**`, `chore/**` and on pull requests into `main`.
- [x] `make skills-sync`, then `make skills-check` passes.

Allowed protected-path changes: none.

### Verification

- `make skills-check`
- `grep -rn "test-integration" agent-skills/spec-implementer/SKILL.md agent-skills/task-reviewer/SKILL.md agent-skills/spec-reviewer/SKILL.md docs/project/WORKFLOW.md` shows the rule in each
- `make verify` once

## T6 — User-run GitHub Actions check

**State:** approved (2026-12-14)
**Requirements:** R5, R10 (user-run check)

User-run: the agent prepares the instructions and records the results; the user pushes and reads the runs.

- [x] **Cold run** = the Actions run from T4's approval push (the workflow's first run on `spec/016`). The user reports: the run URL; per job the result and duration; per job the setup-uv cache log line (cache hit or miss) and the `actions/cache` restore lines for `.uv-python` and `.pyright-cache`.
- [x] **Warm run** = the run from T5's approval push (or a user re-run on the same `uv.lock`), recorded the same way. A uv cache **miss** on the warm run is a finding: investigate (cache key, `cache-local-path`, `UV_CACHE_DIR`) and fix in this task before approval.
- [x] Both jobs green on both runs; the integration job's collected count (from the pytest summary in its log) matches the local count.
- [x] Results recorded in `task-reviews.md` under T6. If a run fails, the failure log excerpt is recorded and the fix stays in this task (a fix that changes an earlier task's files names that task).
- [x] `.github/workflows/ci.yml` (R5 amendment, 2026-12-14): remove the `.uv-python` and `.pyright-cache` `actions/cache` steps from `verify` and `integration`, and remove `PYRIGHT_PYTHON_CACHE_DIR` from workflow-level `env`; keep `UV_CACHE_DIR: ${{ github.workspace }}/.uv-cache`, `UV_PYTHON_INSTALL_DIR: ${{ github.workspace }}/.uv-python`, `astral-sh/setup-uv` caching, and every other line unchanged (changes T4's file; name T4 in `task-reviews.md`).
- [x] `tests/test_ci_workflow.py` (R5 amendment, 2026-12-14): align with the amended design contract-rule list — ensure no rule pins `.uv-python`, `.pyright-cache`, `UV_PYTHON_INSTALL_DIR` or `PYRIGHT_PYTHON_CACHE_DIR` (keep rule 10 no-HF-cache and rule 11 uv-cache location and all controls intact), confirm `workflow_problems` reports no problem on the updated `ci.yml`, and update any comment or test as needed (changes T4's file if edited; name T4 in `task-reviews.md`).
- [x] Record the two extra CI skips in `verify` (7 skipped in the warm CI run vs 5 locally) in `task-reviews.md` under T6, with their reasons from the warm-run log (if the warm-run `SKIPPED` lines are not yet in `task-reviews.md`, record the candidate `skipif`/`pytest.skip` conditions from the test suite for Justin to confirm against the warm-run log at handoff).

Allowed protected-path changes: none.

### Verification

- The recorded runs in `task-reviews.md` (URL, durations, cache lines, collected count) show two green runs, the second with a uv cache hit.
- `uv run pytest tests/test_ci_workflow.py -q` passes against the updated `ci.yml`.
- Docker `actionlint` run (`docker run --rm -w /repo -v "$PWD/.github:/repo/.github:ro" rhysd/actionlint:1.7.7 .github/workflows/ci.yml`) → exit 0, no error (recorded).
- `make verify` once.
- The two extra CI skips (7 vs 5) and their reasons are recorded in `task-reviews.md` under T6.

## T7 — Documentation, decisions and final verification

**State:** approved (2026-12-14)
**Requirements:** R6 (depth-1 check), R10, Definition of Done

- [x] `docs/project/COMMANDS.md`: what CI runs per job; the hub-offline environment; `W2A_REQUIRE_QDRANT` and `INTEGRATION_ARGS`; `make verify` no longer includes integration-marked tests (fix the existing lines that say it does); how to reproduce each job locally; optional branch protection / required checks as a user action in repository settings.
- [x] `docs/project/DECISIONS.md`: D113 (CI shape, model-free gates, triggers, concurrency, pinned actions and runner, explicit uv cache location), D114 (`W2A_REQUIRE_QDRANT`), D115 (`make verify` runs `test-unit`; shared security CLI run; closes the D080 follow-up chore), D116 (fixture-based v1 reference; closes the Spec 007 shallow-clone carry-over).
- [x] `docs/project/ROADMAP.md` item 15 status; `docs/project/CURRENT_STATE.md` (implemented reality: CI exists, what it runs; "Not yet implemented" loses CI/CD; Next-step item 3 (D080 chore) closed; the shallow-clone carry-over closed); `docs/project/HISTORY.md` for the closed items; `design.md` As-built notes for any deviation.
- [x] Depth-1 check (design "Testing / evaluation strategy"): `git clone --depth 1 file://$PWD <scratch>/w2a-shallow`, copy `git ls-files -mo --exclude-standard` over it, then in the clone `make setup` (sharing `UV_CACHE_DIR`), `make verify` and `W2A_REQUIRE_QDRANT=1 make test-integration`; record pass/fail and every skip reason (expected: only the opt-in smoke tests; no skip naming a commit).
- [x] Spec-wide checks: `make verify` (counts the depth-1 run toward the budget if run in the same session), `W2A_REQUIRE_QDRANT=1 make test-integration` in the main checkout, and `make eval-security` / `make validate-evaluation` with an empty `HF_HOME` and `HF_HUB_OFFLINE=1`.
- [x] Handoff: carry-overs (for example required status checks not yet enabled, any action version bump policy) listed for the retrospective.

Allowed protected-path changes: none.

### Verification

- All commands above pass; results and skip reasons recorded in the implementer handoff and `task-reviews.md`.
- The push of T7 also gives a green Actions run (user-reported; noted under T7).
