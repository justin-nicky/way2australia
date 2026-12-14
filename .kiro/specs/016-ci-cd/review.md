# 016 — CI/CD Spec Review (retrospective)

## Round 1 — 2026-12-14

- **Spec:** `016-ci-cd`
- **Diff reviewed:** `main...spec/016` (head `2619e77`; 49 files, excluding the regenerated `graphify-out/`)
- **Reviewer host / model:** Devin CLI / `Gemini 4 Neon High` (intended tier BEST = `opus 5.5` per `agent-skills/MODEL_PREFERENCES.md` — mismatch noted per the skill's model-check rule; updating `MODEL_PREFERENCES.md` is a recorded post-merge `chore/` carry-over; non-interactive orchestrator session with no user to ask)
- **Outcome:** `PASS` (no BLOCKING or MAJOR finding; two MINOR findings — one accepted T1 carry-over and one doc accuracy cleanup reconciled in this round)
- **Usage:** not measured (recorded by the orchestrator)

### Verification run

| Command/check | Result | Notes |
|---|---|---|
| `make verify` | **pass** — `2183 passed, 5 skipped, 28 deselected, 8 warnings in 236.44s (0:03:56)` | 2216 collected / 2188 selected; ruff check, ruff format --check (282 files), pyright (0/0/0), skills-check (6 skills), validate-knowledge (OK, 0 problems), validate-evaluation (OK, 0 problems) all clean inside the run; matches T7's counts |
| `W2A_REQUIRE_QDRANT=1 make test-integration` | **pass** — `28 passed, 2188 deselected, 1 warning in 14.90s` | 28 collected, 0 skips; local Docker Qdrant `qdrant/qdrant:v1.19.2` healthy on `:6333`; matches local and CI counts |
| `HF_HOME=<empty> HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 make validate-evaluation` | **pass** — `OK, 0 problems` | scratch `HF_HOME` directory remained empty |
| `HF_HOME=<empty> HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 make eval-security EVAL_ARGS="--output <scratch>/security.json"` | **pass** — `eval-security: PASS in 19326 ms; result: security.json` | 3 chunkers, 93 queries each, 2 lote modes; scratch `HF_HOME` remained empty (`ls -la` → 0 files); scratch dirs removed afterwards |
| `python3 -m uv run python tools/ci/check_model_free_env.py` | **pass** — exit 0 (`model-free check: no heavy model modules importable`) | confirms local `.venv` matches the model-free `make setup` state |
| `git diff --stat main...spec/016 -- evaluation/ knowledge/ config/ docker-compose.yml apps/*/src packages/*/src` | empty | zero protected-path changes and zero production-code changes across the entire spec |
| `git log --format='%h %s \| %(trailers:key=Spec-Task,valueonly,separator=,)' main..spec/016` | clean | every task commit T1–T7 (`d25e74e`..`2619e77`) carries a parsed `Spec-Task: 016/T<n>` trailer |
| Depth-1 shallow clone check (R6 DoD) | verified in T7 (implementer + independent T7 reviewer) | no code/test/workflow file changed after T6 (`bc0e70a`), and T7's independent depth-1 clone (`06b1af9` absent) passed `make verify` (2183 passed, 5 skipped — `-rs` confirmed only opt-in/optional-extra skips, zero commit skips) and `W2A_REQUIRE_QDRANT=1 make test-integration` (28 passed, 0 skips) |

### Requirements traceability

| Requirement | Implementation evidence | Test/verification evidence | Status |
|---|---|---|---|
| R1 — CI workflow shape | `.github/workflows/ci.yml`: `name: ci`, push `[main, "spec/**", "chore/**"]` + PR `[main]`, concurrency `ci-${{ github.head_ref \|\| github.ref }}` (`cancel-in-progress: true`), top-level `permissions: contents: read`, independent `verify` (25 m) and `integration` (15 m) on `ubuntu-24.04`, SHA-pinned actions with tag comments, no secrets/keys/forbidden targets/deploy | `tests/test_ci_workflow.py` rules 1–6 + controls (27 tests pass inside `make verify`); Docker `rhysd/actionlint:1.7.7` exit 0 (T4r2, T6); three green user-reported Actions runs (`48855117769`, `48948074260`, `49234071194`) | SATISFIED |
| R2 — Verify job | `.github/workflows/ci.yml` `verify` job (`make setup`, `HF_HUB_OFFLINE`/`TRANSFORMERS_OFFLINE` = `"1"`, "Empty HF cache" step setting `HF_HOME` via `$GITHUB_ENV` per 2026-12-11 amendment, `tools/ci/check_model_free_env.py`, `make verify`, `make validate-evaluation`, `make eval-security` to `runner.temp`, default depth-1 checkout with `persist-credentials: false`) | Contract rules 7–8 + 6 controls; `TestModelFreeCheck` (4 tests); local hub-offline `validate-evaluation`, `eval-security` and `check_model_free_env.py` re-verified clean in this round; green `verify` job in all three Actions runs | SATISFIED |
| R3 — Integration job | `.github/workflows/ci.yml` `integration` job (`qdrant/qdrant:v1.19.2` service matching `docker-compose.yml`, port 6333, compose `bash -lc` health command, `make setup`, hub-offline env, `make test-integration` with `W2A_REQUIRE_QDRANT: "1"`) | Contract rule 9 + 2 controls; local `W2A_REQUIRE_QDRANT=1 make test-integration` re-verified (`28 passed` in 14.90s); green `integration` job with matching 28 collected/passed count in all three Actions runs | SATISFIED |
| R4 — Required-Qdrant mode | `packages/rag/tests/live_qdrant.py` (`REQUIRE_VARIABLE`, `qdrant_required()` exact `"1"`, `ensure_live_qdrant`); all four integration files (`test_store_integration.py`, `test_recursive_integration.py`, `test_retrieval_integration.py`, `test_security_integration.py`) use it with unchanged client setup/bodies; `Makefile` `INTEGRATION_ARGS` and exit-5 mapping gated on `W2A_REQUIRE_QDRANT != "1"` | `packages/rag/tests/test_live_qdrant.py` (5 tests incl. subprocess e2e control) and `test_integration_exit_rule.py` (2 tests), unmarked and passing in `make verify`; T1 stopped-Qdrant run recorded (15 errors with flag, 15 skips without); T1 F1 (`MAKEFLAGS`) accepted as MINOR carry-over | SATISFIED |
| R5 — Caching (amended 2026-12-10, 2026-12-14) | `.github/workflows/ci.yml`: pinned `astral-sh/setup-uv` (`v10.4.2`, `version: "0.13.0"`), `enable-cache: true`, `cache-dependency-glob: uv.lock`, `cache-local-path: ${{ github.workspace }}/.uv-cache` matching workflow `UV_CACHE_DIR` and `Makefile` default; no `.uv-python`, `.pyright-cache` or HF cache (`actions/cache` removed 2026-12-14) | Contract rules 10–12 + 5 controls; cold (`48855117769`), warm (`48948074260`, setup-uv cache hit in both jobs) and post-T6 (`49234071194`, setup-uv cache hit, zero cache warnings) recorded in `task-reviews.md` | SATISFIED |
| R6 — Shallow-clone fix for v1 reference | Five raw `06b1af9` snapshots under `tests/fixtures/evaluation-v1-base-06b1af9/` + `.gitattributes` `-text`; `packages/rag/tests/evaluation/test_suite_v2.py` (`BASE_FIXTURES`, `BASE_SHA256`, `base_reference`, `pin_problems`; no `git`/`subprocess`/skip) | T3 `git show 06b1af9:<path> \| shasum -a 256` evidence (independently verified by T3 reviewer); 5 pin tests + missing-file + byte-change control pass in `make verify`; `test_seed_corpus.py` passes; T7 depth-1 clone run passed `make verify` (no commit skips) and `W2A_REQUIRE_QDRANT=1 make test-integration` | SATISFIED |
| R7 — Workflow contract test | `tests/test_ci_workflow.py` (`load_workflow`, `workflow_problems` rules 1–12, `TestControls`, `TestModelFreeCheck`) | 27 tests pass in `make verify` with no network, Docker or GitHub access; at least one failing control per rule (20 controls total) | SATISFIED |
| R8 — `make verify` scope and D080 chore | `Makefile` `verify` depends on `test-unit` (`test` unchanged); `packages/rag/tests/evaluation/test_security_eval.py` module-scoped `pass_run` fixture (`PassRun`, `_PASS_RUN_CLI_CALLS`, `MonkeyPatch.context()`, `apply_hub_offline_empty_cache`, `redirect_stdout`) shared by the two pass tests; clause-less test keeps its own run | `make verify` runs 2188 selected / 28 deselected; `test_verify_budget_hook.py` passes unchanged; `_PASS_RUN_CLI_CALLS` counter test verified to fail `3 == 1` under function scope (T2r2); before/after wall times recorded (`280.2 s → 269.8 s`, pytest `269.49 s → 259.18 s`) | SATISFIED |
| R9 — Skills and workflow | `agent-skills/{spec-implementer,task-reviewer,spec-reviewer}/SKILL.md`, `task-review-template.md`, `tasks-template.md`, mirrors (`.claude/`, `.agents/`, `.kiro/`), `docs/project/WORKFLOW.md` | `make skills-check` passes (`6 skills`, inside `make verify`); all three skills and `WORKFLOW.md` carry the `W2A_REQUIRE_QDRANT=1 make test-integration` rule and trigger path list | SATISFIED |
| R10 — Documentation, decisions and user-run CI check | `COMMANDS.md`, `DECISIONS.md` (D113–D116), `ROADMAP.md` item 15, `CURRENT_STATE.md`, `HISTORY.md`, `TECH_STACK.md`, `design.md` As-built notes; three user-run Actions reports in `task-reviews.md` | All docs cross-read against the implemented code in this round; minor inaccuracies (T7 F1 `274.84 s` → `269.49 s`, stale Spec 010 shallow-clone reference) reconciled below | SATISFIED |

### Protected-data check

`git diff --stat main...spec/016 -- evaluation/ knowledge/ config/` → **empty** (0 files changed). `docker-compose.yml` and all production code (`apps/*/src/`, `packages/*/src/`) also have an empty diff. The five `06b1af9` snapshot files sit under `tests/fixtures/evaluation-v1-base-06b1af9/` (not `evaluation/`), as required by R6.

### Findings

| ID | Severity | Class | Requirement/Task | Finding |
|---|---|---|---|---|
| F1 | MINOR | IMPLEMENTATION | R4 / T1 | Open carry-over from T1 review F1: `packages/rag/tests/test_integration_exit_rule.py` strips `W2A_REQUIRE_QDRANT` from `os.environ` but not `MAKEFLAGS`/`MAKEOVERRIDES`, so passing `W2A_REQUIRE_QDRANT=1` as a `make` argument (`make verify W2A_REQUIRE_QDRANT=1`) leaks into the nested `make` and fails `test_empty_collection_still_exits_zero_without_flag`. The environment form (`W2A_REQUIRE_QDRANT=1 make ...`, used by CI and the skills) works. Accepted by the user at T1 approval as a carry-over; recorded in D114 and `CURRENT_STATE.md` known issues; no RM task. |
| F2 | MINOR | IMPLEMENTATION | R10 / T7 | Two minor doc discrepancies found and reconciled directly in this round: `.kiro/specs/016-ci-cd/design.md:325` cited T1's `274.84 s` pytest time instead of T2's `269.49 s` (T7 review F1), and `docs/project/CURRENT_STATE.md:217` (under Spec 010 known issues) still listed `shallow-clone test skip` as an unchanged Spec 009 carry-over after D116 closed it. Reconciled below; no code/test change. |

### Documentation reconciled

| File | Change | Reason |
|---|---|---|
| `.kiro/specs/016-ci-cd/design.md` | Fixed `274.84 s` → `269.49 s` in As-built notes (`:325`); updated Gemini reviewer note to `T5–T7 reviews and the retrospective`; added As-built bullet for `workflow_problems`'s 3-arg signature and `test_live_qdrant.py`'s `1 failed` assertion | Closes T7 review F1 and records the remaining minor sketch-vs-code differences without editing approved design text |
| `docs/project/CURRENT_STATE.md` | Updated `Last updated`, spec-table row and Next-step item 0 for retrospective round 1 PASS; added `Spec 016 known issues and carry-overs` block under `## Known issues / deferred`; updated line 217 so Spec 010's reference to Spec 009 carry-overs no longer lists `shallow-clone test skip` as unchanged | Keeps auto-loaded current state aligned with implemented reality and places MINOR findings/carry-overs under known issues per `spec-reviewer` rules |
| `docs/project/TECH_STACK.md` | Expanded `## CI/CD` (`- GitHub Actions`) with the implemented Spec 016 workflow shape (`ci.yml`, pinned actions/uv `0.13.0`, `ubuntu-24.04`, Qdrant `v1.19.2` service, uv-only `.uv-cache`, `test_ci_workflow.py`, no new Python dependency, D113) | Brings the CI/CD section of `TECH_STACK.md` to the same implemented-reality standard as the other completed stack sections |

All other project documentation was checked and already matches the code as built: `DECISIONS.md` (D113–D116 plus D074/D080 cross-references), `COMMANDS.md` (Quality, Tests, CI section, local reproduction, Docker actionlint `-w /repo`, optional branch protection), `WORKFLOW.md` (task-review template, Integration checks, CI section), `ROADMAP.md` (item 15), `HISTORY.md` ("Closed by Spec 016"), `ARCHITECTURE.md` (no production/RAG component added), `README.md` and `agent-skills/README.md`.

### Deviations from the approved plan

All deviations are recorded in `requirements.md` `## Change log`, `task-reviews.md` and `design.md` `## As-built notes` — none material and unrecorded:

| Deviation | Where approved (change log / task-reviews round) or finding ID |
|---|---|
| Explicit single uv cache location (`UV_CACHE_DIR` + `setup-uv` `cache-local-path` + `Makefile` default) and contract rule 11 + 3-arg `workflow_problems` | `requirements.md` change log 2026-12-10 (design approval clarification); T4 box 4; As-built notes |
| `HF_HOME` set via `$GITHUB_ENV` in "Empty HF cache" step instead of job-level `env` (`runner.` forbidden by GitHub in `jobs.<job_id>.env`); amended rule 7 + F2 controls + required Docker `actionlint` run | `requirements.md` change log 2026-12-11 (T4 review round 1 F1 BLOCKING SPEC_DEFECT, user-approved); T4 round 2; As-built notes |
| `.uv-python` and `.pyright-cache` `actions/cache` steps and `PYRIGHT_PYTHON_CACHE_DIR` removed (uv uses runner's Python 3.12.3; pyright never wrote there); `UV_PYTHON_INSTALL_DIR` kept; uv-only cache | `requirements.md` change log 2026-12-14 (post-warm-run finding, user-approved); T6; As-built notes |
| Contract rule 12 (no `actions/cache` step in any job) + `test_rule12_actions_cache_step` control added beyond design's rules 1–11 | User T6 brief; `task-reviews.md` T6 Implementation, Review note and User decision (2026-12-14); As-built notes |
| `_PASS_RUN_CLI_CALLS` appended before `cli.main` in `pass_run` rather than on spied `build_security_index`; `clean_env` restored on "never overwritten" exit-2 test | `task-reviews.md` T2 round 1 F1/F2, T2 round 2 review MINOR F1 and User decision (2026-12-11); As-built notes |
| Qdrant service health command uses `bash -lc` (matching `docker-compose.yml`) rather than design sketch `bash -c` | `task-reviews.md` T4 round 1/2 notes; As-built notes |
| Docker `actionlint` command requires `-w /repo` because image default workdir is `/` | `task-reviews.md` T4 round 2 F1 (MINOR SPEC_DEFECT) and User decision (2026-12-11); `COMMANDS.md`; As-built notes |
| `test_live_qdrant.py` subprocess check asserts `1 failed` (test-body call) rather than `1 error` (fixture call) | `task-reviews.md` T1 Implementation notes; As-built notes |
| T5–T7 task reviews and retrospective ran on `Gemini 4 Neon High` instead of `MODEL_PREFERENCES.md`'s `opus 5.5` | `task-reviews.md` T5–T7 reviews and T5 user decision (2026-12-12); As-built notes (`MODEL_PREFERENCES.md` chore deferred after merge) |

### Cross-task consistency

- **Required-Qdrant contract (T1 → T4 → T5 → T7):** `W2A_REQUIRE_QDRANT == "1"` is enforced identically in `packages/rag/tests/live_qdrant.py` (`qdrant_required()`), `Makefile` (`test-integration` exit-5 guard), `.github/workflows/ci.yml` (`integration` step env), `tests/test_ci_workflow.py` (rule 9 + `"0"` control), all three skills + `WORKFLOW.md` (T5) and `COMMANDS.md` / D114 (T7). All four integration files import `ensure_live_qdrant` uniformly while preserving each file's own client construction and timeouts.
- **Verify vs integration split (T2 → T4 → T5 → T7):** `Makefile` `verify` runs `test-unit` (`pytest -m "not integration"`); `test` stays unchanged; `verify_budget.py` still budgets `make verify` and `make test`; CI splits `verify` and `integration` into two parallel jobs matching the local split; skills, `WORKFLOW.md`, `COMMANDS.md` and `CURRENT_STATE.md` all describe the same split consistently.
- **Cache path single source of truth (T4 → T6 → T7):** `Makefile` (`UV_CACHE_DIR ?= $(CURDIR)/.uv-cache`), `.github/workflows/ci.yml` (`env.UV_CACHE_DIR` and `setup-uv` `cache-local-path`), and `tests/test_ci_workflow.py` (rule 11 + rule 12) agree on one `.uv-cache` directory with zero `actions/cache` steps.
- **Shallow-clone independence (T3 → T4 → T7):** `tests/fixtures/evaluation-v1-base-06b1af9/` (protected by `.gitattributes` `-text` and `BASE_SHA256` pins in `test_suite_v2.py`) supports CI's default depth-1 checkout with no `git` call or skip, verified end to end by T7's depth-1 clone run and three green Actions runs.
- **Skill mirrors (T5):** `agent-skills/` and all three mirrors (`.claude/`, `.agents/`, `.kiro/`) match (`make skills-check` passes inside `make verify`).

### Scope-drift review

None. Every modified or added file under `main...spec/016` (excluding the D080 `graphify-out/` rebuild) maps directly to an approved task box (T1–T7). Zero production files under `apps/*/src/` or `packages/*/src/` changed. Zero protected files (`evaluation/`, `knowledge/`, `config/`, `docker-compose.yml`) changed. No out-of-scope work crept in: no deployment/Terraform/Docker image build, no real-model or paid API CI step, no Hugging Face cache, no repository-setting change, no pytest-xdist or matrix build, no frontend CI, no new evaluation case. Every post-approval spec edit has a dated `## Change log` line in `requirements.md`.

### Architecture and security notes

- **Boundaries:** No production code touched; `tools/ci/check_model_free_env.py` is stdlib-only and uses `importlib.util.find_spec` without importing heavy modules; test helpers (`live_qdrant.py`) and snapshot fixtures (`tests/fixtures/evaluation-v1-base-06b1af9/`) live strictly under `tests/` and are excluded from production indexing and evaluation validation (`test_seed_corpus.py`, `validate-knowledge`, `validate-evaluation` all clean).
- **CI supply-chain and token security:** Top-level `permissions: contents: read` (never widened per job), `persist-credentials: false` on every checkout, no `pull_request_target`, no `secrets.*`, no API keys or AWS/HF tokens, every `uses:` pinned to a 40-char commit SHA with release tag comment — all mechanically pinned by `tests/test_ci_workflow.py`.
- **Authorization gates:** Application authorization is untouched; `make eval-security` runs in CI's `verify` job on every push/PR (hub offline, result written to `runner.temp`), and the Docker Qdrant authorization integration tests run under `W2A_REQUIRE_QDRANT=1` in CI's `integration` job.

### `task-reviews.md` patterns

- **Rounds & findings:** 7 tasks across 9 rounds. Two round-1 FAILs caught real defects before merge: T2 round 1 F1 (MAJOR: counter test read a per-fixture list and passed tautologically under function scope) + F2 (MINOR: missing `clean_env` on exit-2 check); T4 round 1 F1 (BLOCKING `SPEC_DEFECT`: `runner.` context forbidden in `jobs.<job_id>.env`, caught by running Docker `actionlint` independently). T1, T3, T5, T6, T7 all passed round 1.
- **No escalations or repeated findings.** Every commit T1–T7 has a clean `Spec-Task: 016/T<n>` trailer (an improvement over Spec 013/015 trailer slips).
- **Models & usage:** Implementer ran as Devin subagents (exact ID not exposed; BEST_MINUS_ONE intended; usage not measured). Task reviewers: T1–T2r1 Claude Code (`claude-opus-5-5`, 739K + 623K tokens), T2r2–T4r2 Devin CLI (`claude-opus-5-5`, 1.6M + 1.8M + 1.3M + 3.0M tokens), T5–T7 Devin CLI (`Gemini 4 Neon High`, 1.7M + 1.4M + 3.5M tokens; total ~15.7M recorded reviewer tokens across 9 rounds).

### Remediation required

None — no BLOCKING or MAJOR finding, so no RM tasks. `tasks.md` `Status:` remains `all tasks approved (2026-12-14)`.

### Notes for the next spec

- **Carry-overs from Spec 016 (all minor / chore-sized):**
  1. **T1 F1 (`MAKEFLAGS`/`MAKEOVERRIDES`):** `packages/rag/tests/test_integration_exit_rule.py` should also pop `MAKEFLAGS` and `MAKEOVERRIDES` from the subprocess env so `make verify W2A_REQUIRE_QDRANT=1` (make-argument form) does not leak into the nested `make`.
  2. **Add `-rs` to CI pytest calls:** CI `verify` reports 7 skipped vs 5 locally (almost certainly the two case-sensitive filesystem skips in `packages/rag/tests/lexical/test_lexical_cli.py:289-305`), but the CI log currently prints only the count. Adding `-rs` in a later chore/spec makes every skip reason auditable from Actions logs.
  3. **`MODEL_PREFERENCES.md` chore (own `chore/` branch after merge):** update Devin BEST tier (`opus 5.5` → `gemini-4-neon-high`) so reviewer sessions no longer record an expected model mismatch.
  4. **Optional branch protection / required status checks (user repository setting):** once satisfied with the green runs on `main`, enable branch protection for `main` requiring `verify` and `integration` (`COMMANDS.md`).
- **Process lessons worth keeping:**
  - **Lint CI workflows with Docker `actionlint` before pushing (`-w /repo`):** T4 review's Docker `rhysd/actionlint:1.7.7` run caught a real GitHub parse-time error (`runner.` in `jobs.<job_id>.env`) that pure YAML contract tests cannot see, saving broken pushes. Keep `actionlint` in the verification plan of any future spec that edits `.github/workflows/` (such as roadmap item 14 deployment).
  - **Verify caches on real cold + warm runs, not just YAML:** Both `.uv-python` and `.pyright-cache` looked reasonable on paper and passed `actionlint`, yet both were dead no-ops on `ubuntu-24.04`. Requiring cold + warm cache-line records in `task-reviews.md` exposed them immediately.
  - **Failing controls catch tautological tests:** T2's round-1 mutation probe (switching `pass_run` to function scope) proved why the task rule "every new check has a failing control" matters — keep requiring mutation-tested controls for harness/meta-tests.
- **Local loop discipline going forward:** `make verify` now runs `test-unit` only (~236 s locally, zero Qdrant contact). Future specs touching `ingestion/`, `retrieval/`, `lexical/`, `rerank/`, `serving/`, `apps/api/` or integration tests/helpers must run `W2A_REQUIRE_QDRANT=1 make test-integration` per the updated skills and `WORKFLOW.md`; CI enforces both jobs on every push.
- **Action/uv version maintenance:** `actions/checkout` (`v7`), `astral-sh/setup-uv` (`v10.4.2`, uv `0.13.0`) and `ubuntu-24.04` are all pinned. Any future `uv` bump across the `uv_build<0.14.0` bound or action refresh should re-run `tests/test_ci_workflow.py` and Docker `actionlint`.
- **Deployment spec (roadmap item 14) boundary:** keep `.github/workflows/ci.yml` secret-free and read-only (`contents: read`); add deployment, Docker image build/push and Terraform plan/apply in a separate workflow with its own permissions and secrets.

### Final handoff

- Round 1 outcome: **PASS** — Definition of Done met; all ten requirements (R1–R10) SATISFIED with evidence; protected paths and production code untouched; whole-spec checks (`make verify`, `W2A_REQUIRE_QDRANT=1 make test-integration`, hub-offline `make validate-evaluation` and `make eval-security`, `check_model_free_env.py`) all green; docs reconciled (`design.md` As-built notes, `CURRENT_STATE.md`, `TECH_STACK.md`).
- Nothing committed, pushed or merged: `review.md`, the three reconciled documentation files, the orchestrator's `tasks.md` status line and the uncommitted `graphify-out/` rebuild remain in the working tree for the orchestrator to commit after user approval.
- Merging can proceed once the user approves this retrospective round (and confirms that both jobs of the T7-push Actions run passed, per the T7 user decision).
