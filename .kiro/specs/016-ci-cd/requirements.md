# 016 — CI/CD Requirements

Status: approved (2026-12-14)

## Goal

Run the repository's deterministic gates on GitHub Actions for every push to `main`, `spec/**` and `chore/**` and for every pull request into `main`, with no secret, no paid model call, no model download and no deployment (roadmap item 15, "CI/CD + regression gates"; `CURRENT_STATE.md` "Not yet implemented: CI/CD"). Concretely:

- a workflow with two jobs: **verify** (`make verify`, `make validate-evaluation`, `make eval-security`, hub offline, no extras) and **integration** (`make test-integration` against a Qdrant service container);
- a required-Qdrant mode so the integration job fails, instead of passing on skipped tests, when Qdrant is unreachable;
- caching for `uv` packages only (in `.uv-cache`); no Hugging Face cache, because no gate needs a model (amended 2026-12-14; see R5 and Change log);
- `make verify` no longer runs integration-marked tests (they run through `make test-integration`), plus the D080 chore that shares one CLI gate run in `test_security_eval.py`;
- the shallow-clone skip in `test_suite_v2.py` removed by committed snapshot fixtures of the base-commit files;
- the spec skills and `WORKFLOW.md` updated so agents still run the integration tests locally when a task touches Qdrant-facing code.

Repository facts that shape the scope (checked 2026-12-10 on `main` `f9c9958`):

- There is no `.github/` directory; the repository is `github.com/justin-nicky/way2australia`.
- `make verify` = `lint typecheck skills-check validate-knowledge validate-evaluation test`; `make test` runs every test, including the 28 `integration`-marked ones (of 2174 collected), which skip when Qdrant at `localhost:6333` is unreachable. `make test-integration` runs `pytest -m integration` and maps pytest exit 5 ("no tests collected") to 0.
- Four integration test files each define their own `live_client` fixture that calls `pytest.skip` when Qdrant is unreachable: `ingestion/test_store_integration.py`, `ingestion/test_recursive_integration.py`, `retrieval/test_retrieval_integration.py`, `evaluation/test_security_integration.py` (all under `packages/rag/tests/`).
- No deterministic gate needs a Hugging Face model: an autouse fixture in `packages/rag/tests/conftest.py` forces `HF_HUB_OFFLINE=1` and an empty cache for every test unless a smoke opt-in is set; the integration tests and `make eval-security` use the fake embedder, tokenizer and reranker. Checked 2026-12-10: `make eval-security` passed (≈20 s) and `make validate-evaluation` passed with an empty `HF_HOME`, `HF_HUB_OFFLINE=1` and no `ANTHROPIC_API_KEY`. `COMMANDS.md` states that `make verify` never needs the `bge-m3` / `reranker` extras or any model.
- `packages/rag/tests/evaluation/test_suite_v2.py` reads v1 reference files from base commit `06b1af9` with `git show` and skips when that commit is absent (shallow clone). Two of those files have changed since that commit (`evaluation/suites/public-eval-v1.json`, `evaluation/candidates/006-candidates.jsonl`); the three v1 dataset files under `evaluation/datasets/` are unchanged.
- The `Makefile` keeps the `uv` cache in `.uv-cache/` and managed Pythons in `.uv-python/` (both overridable); `.python-version` is `3.12`; `uv.lock` is committed.
- The D080 proposal (`HISTORY.md`): keep Docker tests out of `make verify` and share one CLI gate run across `test_cli_pass_writes_a_result_and_exits_zero`, `test_cli_lexical_file_is_removed_after_a_pass` and `test_cli_clause_less_lexical_store_exits_one_naming_strategies` (about 238 → 155 s together).

## Dependencies

- Specs 001–015 verified on `main` (last merge `11289e4`, verified `f9c9958`).
- Spec 003 / D080 skills and hooks: `agent-skills/` mirrored by `make skills-sync`, checked by `make skills-check`; the verify-budget hook (`tools/hooks/verify_budget.py`) counts `make verify` and `make test`.
- The GitHub repository and the user's GitHub account: only the user can push, watch a real Actions run and change repository settings.

## Decisions resolved before drafting

Decision Brief approved by the user on 2026-12-10, with these choices and additions:

- **Hugging Face models:** no cache; CI enforces the model-free gates instead (hub offline, empty `HF_HOME`, the heavy extras absent).
- **`make verify` scope:** integration-marked tests move out of `make verify` into `make test-integration` only; the D080 shared-CLI-run chore is included.
- **Shallow-clone fix:** committed snapshot fixtures of the needed `06b1af9` files under `tests/fixtures/`, each pinned by sha256; the implementer checks each pin once against `git show 06b1af9:<path> | shasum -a 256` and records the output in `task-reviews.md`.
- **Triggers:** push to `main`, `spec/**`, `chore/**`; pull requests into `main`; one concurrency group per branch with `cancel-in-progress`.
- **Skills:** `spec-implementer` and `task-reviewer` run `make test-integration` locally when a task touches Qdrant, indexing, retrieval, the lexical store or serving code; `spec-reviewer` keeps it in its spec-wide checks; `WORKFLOW.md` says the same.
- **`W2A_REQUIRE_QDRANT`:** a test shows integration tests fail, not skip, when it is set and Qdrant is unreachable.
- Agents never push, never trigger a GitHub run and never change repository settings; the real CI run is user-run.

## R1 — CI workflow shape

One GitHub Actions workflow runs the deterministic gates.

### Acceptance criteria

- One workflow file, `.github/workflows/ci.yml`, with exactly two jobs: `verify` (R2) and `integration` (R3). The jobs do not depend on each other and run in parallel.
- Triggers: `push` to `main`, `spec/**` and `chore/**`; `pull_request` into `main`. No `pull_request_target`, no `schedule`, no `workflow_run`.
- One concurrency group per workflow and branch (head ref for pull requests, ref for pushes) with `cancel-in-progress: true`, so a newer push cancels the older run of the same branch.
- Top-level `permissions: contents: read`; no job widens it.
- Every third-party action is pinned to a full commit SHA, with the release tag in a trailing comment.
- Runners are pinned to a named image (not `*-latest`); each job has a `timeout-minutes`.
- The workflow references no `secrets.*`, sets no `ANTHROPIC_API_KEY`, AWS credential or Hugging Face token, and runs no `make ask`, `make eval-generation`, `make eval-retrieval`, `make ingest`, `make index-lexical`, `make api`, `make setup-bge-m3`, `make setup-anthropic` or `make setup-bedrock`.
- No deployment, image build or push, artifact publishing or Terraform step.

## R2 — Verify job

The `verify` job proves the fast gates pass from a clean checkout without models, keys or network access to the model hub.

### Acceptance criteria

- Installs the environment with `make setup` only (no optional extras).
- Job-wide environment: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `HF_HOME` pointing at an empty directory created by the job.
- A step fails the job if `torch` or `sentence_transformers` is importable in the project environment.
- Runs, as separately named steps in this order: `make verify`, `make validate-evaluation`, `make eval-security`. A failure in any step fails the job.
- The checkout is the action's default (shallow, depth 1): no step depends on git history beyond `HEAD` (R6).
- `make eval-security` writes its result only to the git-ignored `experiments/results/tmp/` (or an `--output` path under the runner's temporary directory); nothing is committed or uploaded.

## R3 — Integration job

The `integration` job runs the integration-marked tests against a real Qdrant server.

### Acceptance criteria

- A Qdrant service container with the same image tag as `docker-compose.yml` (`qdrant/qdrant:v1.19.2`), port 6333 mapped to the runner's `localhost:6333`, with a health check so tests start only after Qdrant answers.
- Installs with `make setup` only; the same hub-offline environment as R2.
- Runs `make test-integration` with `W2A_REQUIRE_QDRANT=1` (R4).
- The job fails if any integration test fails, if Qdrant is unreachable, or if no integration test is collected.
- The same image tag is used in `docker-compose.yml` and the workflow; a test (R7) fails if they differ.

## R4 — Required-Qdrant mode

When Qdrant is required, an unreachable Qdrant is a failure, not a skip.

### Acceptance criteria

- One shared test helper (or fixture) replaces the four duplicated `live_client` reachability checks; each of the four integration files uses it. Without `W2A_REQUIRE_QDRANT`, behaviour is unchanged: an unreachable Qdrant skips with the existing reason naming the URL and `docker compose up -d qdrant`.
- With `W2A_REQUIRE_QDRANT=1`, an unreachable Qdrant makes the test fail (an error naming the URL and the variable), never skip.
- Only the exact value `1` enables the mode; any other value or an unset variable keeps the skip behaviour.
- With `W2A_REQUIRE_QDRANT=1`, `make test-integration` exits non-zero when pytest collects no integration test (exit 5 is no longer mapped to 0 under the flag); without the flag, the existing 5 → 0 mapping stays.
- Tests prove: (a) flag set + Qdrant unreachable (an unused local port) → the helper fails, not skips; (b) flag unset + unreachable → skip with the existing reason; (c) a non-`1` value → skip; (d) the `make test-integration` exit-code rule under the flag (no collected test → non-zero). These tests are not `integration`-marked and need no Qdrant, so they run in `make verify`.

## R5 — Caching

Dependency installation is cached; results never depend on a cache hit.

### Acceptance criteria

- Caching covers **only** `uv` packages, in `.uv-cache`, keyed on the runner OS, Python version and `uv.lock` via `astral-sh/setup-uv` (amended 2026-12-14).
- The two other caches originally planned are removed (amended 2026-12-14): on `ubuntu-24.04`, `uv` uses the runner's own Python 3.12.3 so `.uv-python` is never filled, and pyright never writes to `.pyright-cache` (both cold and warm runs warned that neither path existed and saved nothing). Neither `.uv-python` nor `.pyright-cache` is cached in CI.
- The pinned `uv` version is installed by a pinned action; the version is recorded in the workflow, not floating.
- No Hugging Face cache is created, restored or saved.
- A cold run (no cache) and a warm run run the same commands and must give the same outcome; the cache only changes time.
- The uv cache location is explicit and single: the workflow-level `UV_CACHE_DIR` and setup-uv's `cache-local-path` both name `.uv-cache` under the checkout, the `Makefile` default (`UV_CACHE_DIR ?= $(CURDIR)/.uv-cache`), so `make`, uv and the action's cache use one directory (checked by R7).
- The R10 cold/warm record includes each job's setup-uv cache log line ("cache hit" or miss), so a silent miss shows up; a uv cache miss on a warm run is investigated before approval.

## R6 — Shallow-clone fix for the v1 reference

`test_suite_v2.py` reads its v1 reference from committed fixtures, not git history.

### Acceptance criteria

- The base-commit files the tests read (`evaluation/suites/public-eval-v1.json`, `evaluation/candidates/006-candidates.jsonl` and the three v1 dataset files under `evaluation/datasets/`, as they were at `06b1af9`) are committed under `tests/fixtures/` (one directory for this snapshot, keeping each file's relative path), never under `evaluation/`.
- Each fixture is pinned by sha256 in the test module (or a manifest beside the fixtures); a test fails if any fixture's bytes differ from its pin.
- When creating the fixtures, the implementer runs `git show 06b1af9:<path> | shasum -a 256` for each file once, checks that each output equals its pin (the original base-commit bytes, not today's files) and records the command output in `task-reviews.md`.
- `test_suite_v2.py` no longer calls `git` and never skips for a missing commit; every assertion it makes today keeps the same meaning (v2 against the v1 reference, unchanged v1 dataset files in the tree equal their v1 reference).
- No production code, `make validate-evaluation`, `make validate-knowledge` or ingestion reads the new fixture directory; it is not an indexed knowledge root.
- No other test in `make verify` or `make test-integration` skips or fails because of a shallow (depth 1) checkout; checked by running both in a depth-1 clone of the branch.

## R7 — Workflow contract test

A deterministic test keeps the workflow honest.

### Acceptance criteria

- A test, run by `make verify`, parses `.github/workflows/ci.yml` and fails unless: the triggers, concurrency and permissions match R1; every `uses:` is pinned to a 40-character SHA; no `secrets.` reference appears; the verify job sets the hub-offline environment and runs the R2 steps in order; the integration job sets `W2A_REQUIRE_QDRANT=1`, uses the `docker-compose.yml` Qdrant image tag and runs `make test-integration`; no forbidden target from R1 appears; the uv cache location rule of R5 holds (workflow `UV_CACHE_DIR`, setup-uv `cache-local-path` and the `Makefile` default name the same `.uv-cache`).
- Each rule has a failing control: a crafted workflow text that breaks the rule makes the check fail.
- The test needs no network, no Docker and no GitHub access.

## R8 — `make verify` scope and the D080 chore

Local `make verify` stays fast; the integration tests have one home.

### Acceptance criteria

- `make verify` runs `make test-unit` (`pytest -m "not integration"`) in place of `make test`; its other steps are unchanged. `make test` still runs every test.
- The verify-budget hook still counts `make verify` and `make test` (its tests pass; behaviour unchanged).
- In `packages/rag/tests/evaluation/test_security_eval.py`, `test_cli_pass_writes_a_result_and_exits_zero`, `test_cli_lexical_file_is_removed_after_a_pass` and `test_cli_clause_less_lexical_store_exits_one_naming_strategies` share CLI gate runs (a module- or session-scoped fixture) where their inputs are the same, with every current assertion kept; tests needing a different input keep their own run.
- The `make verify` wall time on the development machine is recorded before and after in `task-reviews.md` (observation, not a gate).

## R9 — Skills and workflow: integration tests stay in the local loop

Moving integration tests out of `make verify` must not drop them from task work.

### Acceptance criteria

- `agent-skills/spec-implementer/SKILL.md` and `agent-skills/task-reviewer/SKILL.md` say: run `make test-integration` (with a local Qdrant, `docker compose up -d qdrant`) once per round whenever the task touches Qdrant, indexing, retrieval, the lexical store or serving code (naming the paths: `ingestion/`, `retrieval/`, `lexical/`, `rerank/`, `serving/`, `apps/api/`, and their tests), and record the command, result and collected count; recommend `W2A_REQUIRE_QDRANT=1` for that run so a stopped Qdrant fails instead of skipping.
- `agent-skills/spec-reviewer/SKILL.md` keeps `make test-integration` in its whole-spec checks alongside `make verify`.
- `docs/project/WORKFLOW.md` states the same rule and that CI runs both jobs on every push.
- The mirrors are updated with `make skills-sync`; `make skills-check` passes.

## R10 — Documentation, decisions and the user-run CI check

The repository describes what CI does and the real run is recorded.

### Acceptance criteria

- `docs/project/COMMANDS.md`: what CI runs per job, the hub-offline environment, `W2A_REQUIRE_QDRANT`, how to reproduce each job locally, and that `make verify` no longer includes integration-marked tests.
- `docs/project/DECISIONS.md`: new entries (from D113) for the CI shape and model-free gates, the required-Qdrant mode, the `make verify` scope change, and the fixture-based v1 reference.
- `docs/project/ROADMAP.md` item 15 status, `CURRENT_STATE.md` (implemented reality, the D080 follow-up chore closed, the Spec 007 shallow-clone carry-over closed) and `HISTORY.md` where closed items move.
- Branch protection / required status checks are documented as an optional user action (repository settings), not done by an agent.
- **User-run check:** the user pushes `spec/016`; both jobs pass on GitHub; the run URL, both job durations, and whether the caches were cold or warm are recorded in `task-reviews.md`. If a second push is made, its warm-cache durations are recorded as well (observation).

## Out of scope

- Deployment, Terraform, AWS, Docker image builds or registries (roadmap item 14).
- Any real-model, paid-API or network-model step in CI: `make eval-retrieval` and retrieval-quality regression (needs a real BGE-M3 index), `make eval-generation`, smoke tests (`W2A_RUN_*`), Bedrock.
- A Hugging Face model cache.
- Branch protection, required checks, environments, secrets or any other GitHub repository setting (documented only).
- Release automation, versioning, changelogs, coverage reporting, matrix builds over several Python versions or operating systems, and pytest-xdist (D074 stays).
- Frontend (Next.js) CI: no frontend code exists yet.
- New evaluation cases or suite changes.

## Definition of Done

- All tasks approved; every requirement satisfied with evidence in `task-reviews.md`.
- `make verify` passes locally; `make test-integration` passes locally against Docker Qdrant with `W2A_REQUIRE_QDRANT=1`; both pass in a depth-1 clone.
- `make eval-security` and `make validate-evaluation` pass with the hub offline and an empty `HF_HOME`.
- The user-run GitHub Actions run on `spec/016` is green for both jobs and recorded.
- `make skills-check` passes; docs and decisions updated; `CURRENT_STATE.md` describes implemented reality.

## Traceability

| Requirement | Task(s) | Verification |
|---|---|---|
| R1 | T4, T6 | `tests/test_ci_workflow.py` rules 1–6 with controls; green user-run Actions runs (T6) |
| R2 | T4, T6 | contract rules 7–8; `check_model_free_env` tests; local hub-offline `make eval-security` / `make validate-evaluation`; green `verify` job (T6) |
| R3 | T1, T4, T6 | contract rule 9; `W2A_REQUIRE_QDRANT=1 make test-integration` locally; green `integration` job with matching collected count (T6) |
| R4 | T1 | `test_live_qdrant.py` (a–d with control), `test_integration_exit_rule.py`; stopped-Qdrant run fails (recorded) |
| R5 | T4, T6 | contract rules 10–11 with controls; cold and warm run cache lines recorded, warm uv cache hit (T6) |
| R6 | T3, T7 | `test_suite_v2.py` pin test and byte-change control, no skip; `git show … \| shasum -a 256` evidence; depth-1 clone run (T7) |
| R7 | T4, T6 | `uv run pytest tests/test_ci_workflow.py` (real workflow clean; one failing control per rule) |
| R8 | T2 | `make -n verify` uses `test-unit`; shared-run counter test; `test_security_eval.py` and hook tests pass; before/after times recorded |
| R9 | T5 | `make skills-check`; rule present in the three skills and `WORKFLOW.md` |
| R10 | T6, T7 | docs and D113–D116 reviewed; user-run CI record in `task-reviews.md` |

## Change log

<!-- Approved amendments only, one dated line each:
- YYYY-MM-DD — <R#/T#>: <what changed and why>. Re-opened <T#>. -->
- 2026-12-10 — R5, R7 (design approval clarification, before tasks): the uv cache location is explicit (workflow `UV_CACHE_DIR` and setup-uv `cache-local-path` both `.uv-cache`, matching the `Makefile` default), a contract-test rule checks the match, and the cold/warm record includes the setup-uv cache-hit line. No task re-opened (tasks not yet written).
- 2026-12-11 — R2, R3, R7 / T4 (T4 task review round 1, F1 BLOCKING SPEC_DEFECT and F2; approved by Justin): GitHub does not allow the `runner` context in `jobs.<job_id>.env`, so the design's job-level `HF_HOME: ${{ runner.temp }}/hf-empty` is removed; in both jobs the "Empty HF cache" step runs `mkdir -p "$RUNNER_TEMP/hf-empty"` and `echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"` before `make setup`. Contract rule 7 now checks that each job has that step before its first `make` step and that no workflow-level or job-level `env` uses `runner.`, each with a failing control. T4 also adds the F2 failing controls (`W2A_REQUIRE_QDRANT`, `HF_HOME`) and one recorded actionlint run through Docker (`rhysd/actionlint`), kept out of `make verify`. Re-opened T4 (boxes 3 and 4 unticked; three boxes added).
- 2026-12-14 — R5, design, T6 (post-warm-run finding; approved by Justin): R5 caching now covers only `uv` packages in `.uv-cache` with the existing location rule. The `.uv-python` and `.pyright-cache` `actions/cache` steps and the workflow-level `PYRIGHT_PYTHON_CACHE_DIR` env var are removed because `uv` uses the `ubuntu-24.04` runner's own Python 3.12.3 so `.uv-python` is never filled, and pyright never writes to `.pyright-cache` (both cold and warm runs warned that neither path existed and saved nothing); `UV_PYTHON_INSTALL_DIR` (`${{ github.workspace }}/.uv-python`) is kept because it matches the `Makefile` default (`UV_PYTHON_INSTALL_DIR ?= $(CURDIR)/.uv-python`). Design caching section and contract-rule list updated to match (keep rule 10 no-HF-cache and rule 11 uv-cache location; no rule pins the two removed caches or forbids `UV_PYTHON_INSTALL_DIR`). T6 gains boxes for the `ci.yml` edit, the contract-test edit, and recording the two extra CI skips (7 in CI vs 5 locally) with their reasons from the warm-run log. No earlier task re-opened (T6 stays not started).
