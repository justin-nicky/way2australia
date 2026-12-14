# 016 — CI/CD Design

Status: approved (2026-12-14)

## Design summary

One GitHub Actions workflow, `.github/workflows/ci.yml`, with two independent jobs on a pinned Ubuntu runner:

```text
push (main, spec/**, chore/**) / pull_request (main)
        │  concurrency: ci-<head_ref or ref>, cancel-in-progress
        ├── verify       make setup → no-model-extras check → make verify
        │                → make validate-evaluation → make eval-security
        │                (HF hub offline, empty HF_HOME, no secrets)
        └── integration  service qdrant/qdrant:v1.19.2 (health-checked)
                         make setup → make test-integration
                         (W2A_REQUIRE_QDRANT=1, HF hub offline, no secrets)
```

Repository changes around it:

- **Required-Qdrant mode** (R4): one test helper replaces the four duplicated `live_client` reachability checks; with `W2A_REQUIRE_QDRANT=1` an unreachable Qdrant fails the test, and `make test-integration` no longer turns "no tests collected" into success.
- **`make verify` scope** (R8): `verify` depends on `test-unit` instead of `test`; the security CLI pass run is shared by two tests.
- **v1 reference fixtures** (R6): the five `06b1af9` files are committed under `tests/fixtures/evaluation-v1-base-06b1af9/`, pinned by sha256; `test_suite_v2.py` reads them instead of running `git show`.
- **Workflow contract test** (R7): `tests/test_ci_workflow.py` parses the workflow and checks the R1–R3 rules, each with a failing control.
- **Skills and docs** (R9, R10).

No production code under `apps/` or `packages/*/src/` changes.

## Package / file placement

| Path | Change |
|---|---|
| `.github/workflows/ci.yml` | new: the workflow (R1–R3, R5) |
| `tools/ci/check_model_free_env.py` | new: exits 1 if `torch` or `sentence_transformers` is importable (R2) |
| `tests/test_ci_workflow.py` | new: workflow contract test (R7) and the tests of `check_model_free_env.py` |
| `packages/rag/tests/live_qdrant.py` | new: shared reachability helper (R4) |
| `packages/rag/tests/test_live_qdrant.py` | new: required-mode tests, not `integration`-marked (R4 a–c) |
| `packages/rag/tests/test_integration_exit_rule.py` | new: `make test-integration` exit rule under the flag (R4 d) |
| `packages/rag/tests/{ingestion/test_store_integration,ingestion/test_recursive_integration,retrieval/test_retrieval_integration,evaluation/test_security_integration}.py` | use the helper; nothing else changes |
| `Makefile` | `verify` uses `test-unit`; `test-integration` exit rule and an `INTEGRATION_ARGS` variable (R4, R8) |
| `packages/rag/tests/evaluation/test_security_eval.py` | shared pass run (R8) |
| `tests/fixtures/evaluation-v1-base-06b1af9/` | new: five snapshot files at their repository-relative paths (R6) |
| `.gitattributes` | new or extended: `tests/fixtures/evaluation-v1-base-06b1af9/** -text` so bytes are never normalized |
| `packages/rag/tests/evaluation/test_suite_v2.py` | reads the fixtures; sha256 pins; no `git` (R6) |
| `agent-skills/{spec-implementer,task-reviewer,spec-reviewer}/SKILL.md` + mirrors | R9 |
| `docs/project/{WORKFLOW,COMMANDS,DECISIONS,ROADMAP,CURRENT_STATE,HISTORY}.md` | R9, R10 |

`tools/` is already in `PYTHON_TARGETS` (lint and format) but not in pyright's `include`; `tools/ci/check_model_free_env.py` is plain standard library and is covered by its tests. Root `tests/` already holds hook tests (`test_verify_budget_hook.py`), so the workflow test sits beside them.

## Components / boundaries

### Workflow (`.github/workflows/ci.yml`)

Top level:

```yaml
name: ci
on:
  push:
    branches: [main, "spec/**", "chore/**"]
  pull_request:
    branches: [main]
concurrency:
  group: ci-${{ github.head_ref || github.ref }}
  cancel-in-progress: true
permissions:
  contents: read
env:
  HF_HUB_OFFLINE: "1"
  TRANSFORMERS_OFFLINE: "1"
  UV_CACHE_DIR: ${{ github.workspace }}/.uv-cache
  UV_PYTHON_INSTALL_DIR: ${{ github.workspace }}/.uv-python
```

`HF_HOME` is not set in the workflow-level or any job-level `env`: GitHub does not allow the `runner` context in `jobs.<job_id>.env` (amended 2026-12-11, T4 review round 1 F1). Instead, in both jobs, the "Empty HF cache" step runs before `make setup`:

```bash
mkdir -p "$RUNNER_TEMP/hf-empty"
echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"
```

so every later step of the job sees `HF_HOME` pointing at that empty directory. It is never cached.

Shared steps of both jobs (duplicated in each job; no composite action, to keep the file self-contained and the contract test simple):

1. `actions/checkout` (default depth 1, `persist-credentials: false`).
2. `astral-sh/setup-uv` with a pinned `version: "0.13.0"` (the version used locally on 2026-12-10, inside the `uv_build>=0.9.0,<0.14.0` bound), `enable-cache: true`, `cache-dependency-glob: uv.lock`, and `cache-local-path: ${{ github.workspace }}/.uv-cache`. The uv cache location is explicit in two places that must agree (design approval clarification, 2026-12-10): the workflow-level `UV_CACHE_DIR` (which `make` keeps, because the `Makefile`'s `UV_CACHE_DIR ?= $(CURDIR)/.uv-cache` lets the environment win) and setup-uv's `cache-local-path` (the directory the action saves and restores). Both name `${{ github.workspace }}/.uv-cache`, the `Makefile` default for a checkout at the workspace root, so `make`, uv and the action's cache use one directory. Contract rule 11 checks this. The action's post step prunes the cache for CI.
3. "Empty HF cache": the two lines above (`mkdir -p "$RUNNER_TEMP/hf-empty"`, then `echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"`).
4. `make setup`.

Caching covers **only** `uv` packages in `.uv-cache` (amended 2026-12-14, R5): the `.uv-python` and `.pyright-cache` `actions/cache` steps and the workflow-level `PYRIGHT_PYTHON_CACHE_DIR` env variable are removed, because on `ubuntu-24.04` `uv` uses the runner's own Python 3.12.3 (`.uv-python` is never filled) and pyright never writes to `.pyright-cache`. `UV_PYTHON_INSTALL_DIR` stays set to `${{ github.workspace }}/.uv-python` (matching the `Makefile` default `UV_PYTHON_INSTALL_DIR ?= $(CURDIR)/.uv-python`), so `uv` still installs managed Pythons there if ever needed (a no-op today with the runner's 3.12.3).

Job `verify` (`runs-on: ubuntu-24.04`, `timeout-minutes: 25`):

5. `uv run python tools/ci/check_model_free_env.py` — step name "No model extras".
6. `make verify`.
7. `make validate-evaluation`.
8. `make eval-security EVAL_ARGS="--output ${{ runner.temp }}/security.json"` (nothing written into the checkout).

Job `integration` (`runs-on: ubuntu-24.04`, `timeout-minutes: 15`):

```yaml
services:
  qdrant:
    image: qdrant/qdrant:v1.19.2
    ports: ["6333:6333"]
    options: >-
      --health-cmd "bash -c ': > /dev/tcp/127.0.0.1/6333'"
      --health-interval 5s --health-timeout 5s --health-retries 12
```

The health command is the one `docker-compose.yml` uses (the image has `bash`, not `curl`). GitHub waits for the service to be healthy before the steps run.

5. `make test-integration` with step env `W2A_REQUIRE_QDRANT: "1"`.

Action pins: the implementer resolves each action's current release tag to its commit SHA with `git ls-remote https://github.com/<owner>/<repo> refs/tags/<tag>` (dereferenced `^{}` for annotated tags) and writes `uses: owner/repo@<40-hex> # <tag>`. The resolved tags and SHAs are recorded in `task-reviews.md`.

### Model-free check (`tools/ci/check_model_free_env.py`)

```python
HEAVY = ("torch", "sentence_transformers")
def main() -> int: ...  # 1 and a message naming the importable modules, else 0
```

Uses `importlib.util.find_spec` only (never imports the module). Run with `uv run` so it sees the project environment.

### Required-Qdrant helper (`packages/rag/tests/live_qdrant.py`)

```python
REQUIRE_VARIABLE = "W2A_REQUIRE_QDRANT"

def qdrant_required() -> bool:
    return os.environ.get(REQUIRE_VARIABLE) == "1"

def ensure_live_qdrant(client: QdrantClient, url: str) -> QdrantClient:
    """Probe with get_collections(); return the client, or close it and skip / fail."""
```

The helper takes an already-built client because the four files build theirs differently (three call `QdrantClient(url=..., timeout=5 or 30)`; `test_retrieval_integration.py` uses `retrieval_client_factory` with bounded `QdrantTimeouts`), and that construction stays as it is.

- Reachable → returns the client (the caller's fixture yields and closes it, as today).
- Unreachable, not required → `pytest.skip` with today's text: ``Qdrant is not reachable at {url} ({ErrorType}); run `docker compose up -d qdrant` ``.
- Unreachable, required → closes the client and calls `pytest.fail(..., pytrace=False)` with ``Qdrant is not reachable at {url} ({ErrorType}) and W2A_REQUIRE_QDRANT=1 requires it``. A failure in a module-scoped fixture is reported as an error on every test that uses it, so pytest exits non-zero.

Each of the four files keeps its own module-scoped `live_client` fixture and its own client construction; the `try / except / skip` block becomes `client = ensure_live_qdrant(client, QDRANT_URL)`. The helper is imported as `from live_qdrant import ensure_live_qdrant`, the same way tests already import `from conftest import REPO_ROOT`.

### `Makefile`

```make
INTEGRATION_ARGS ?=

test-integration:
	$(UV_ENV) $(UV) run pytest -m integration $(INTEGRATION_ARGS); code=$$?; \
	if [ $$code -eq 5 ] && [ "$$W2A_REQUIRE_QDRANT" != "1" ]; then exit 0; else exit $$code; fi

verify: lint typecheck skills-check validate-knowledge validate-evaluation test-unit
```

`make test` is unchanged (every test). `INTEGRATION_ARGS` exists so a test can force "nothing collected" (`-k` on a name that matches nothing) without Qdrant.

### Shared security CLI run (`test_security_eval.py`)

`test_cli_pass_writes_a_result_and_exits_zero` and `test_cli_lexical_file_is_removed_after_a_pass` run the same CLI input (the spy in the second only records lexical paths; it does not change behaviour). They share one run:

```python
@dataclass(frozen=True)
class PassRun:
    code: int
    output: Path
    stdout: str
    lexical_paths: list[Path]

@pytest.fixture(scope="module")
def pass_run(tmp_path_factory) -> PassRun: ...
```

- The fixture uses `pytest.MonkeyPatch.context()` (a module-scoped fixture cannot use the function-scoped `monkeypatch`) to apply the `clean_env` settings, `apply_hub_offline_empty_cache(mp)` from `conftest` (the autouse fixture is function-scoped and has not run yet when a module fixture is set up), and the lexical-path spy; it captures stdout with `contextlib.redirect_stdout` (not `capsys`, which is function-scoped).
- Both tests keep every current assertion and read them from `PassRun`. The "never overwritten" second call (exit 2 on an existing output) stays in the pass test; it refuses before building anything.
- `test_cli_clause_less_lexical_store_exits_one_naming_strategies` has a different input (the clause-dropping wrapper) and keeps its own run (R8 allows this). Saving: one full CLI gate run (≈19–20 s on the development machine).

### v1 reference fixtures (R6)

Directory `tests/fixtures/evaluation-v1-base-06b1af9/`, mirroring repository paths:

```text
evaluation/suites/public-eval-v1.json
evaluation/candidates/006-candidates.jsonl
evaluation/datasets/golden_public.jsonl
evaluation/datasets/unanswerable_public.jsonl
evaluation/datasets/security_public.jsonl
```

Each file is created with `git show 06b1af9:<path> > <fixture path>` (raw bytes; never re-serialized). `test_suite_v2.py`:

- `BASE_FIXTURES = REPO_ROOT / "tests/fixtures/evaluation-v1-base-06b1af9"` and `BASE_SHA256: dict[str, str]` (five pins, full 64-hex digests).
- `committed(path)` becomes `base_reference(path)`: reads the fixture as UTF-8 and returns its text; it raises (never skips) on a missing file.
- A new parametrized test asserts `sha256(fixture bytes) == BASE_SHA256[path]` for each of the five.
- The module no longer imports `subprocess` or `shutil` (if `shutil` is unused after the change) and its docstring no longer mentions a shallow-clone skip.
- All other test functions keep their bodies, with `committed` renamed.

One-time evidence (R6): for each path, the implementer runs `git show 06b1af9:<path> | shasum -a 256` and `shasum -a 256 tests/fixtures/evaluation-v1-base-06b1af9/<path>` and records both outputs in `task-reviews.md`; the two must equal each other and the pin.

`.gitattributes` marks the directory `-text` so no checkout setting rewrites line endings. Nothing reads the directory except `test_suite_v2.py`: `validate-evaluation` reads `evaluation/`, ingestion reads the manifest's `knowledge/` roots, and `test_seed_corpus.py::test_no_fixture_file_sits_under_a_production_root` still passes (the directory is under `tests/`).

### Workflow contract test (`tests/test_ci_workflow.py`)

Pure functions over a parsed mapping plus the raw text, so each rule has a crafted failing control:

```python
def load_workflow(text: str) -> dict[str, Any]   # yaml.safe_load; maps the YAML 1.1 key True back to "on"
def workflow_problems(text: str, compose_image: str) -> list[str]
```

Rules checked (each returns a named problem; the real file must give none):

1. Triggers: `push.branches == ["main", "spec/**", "chore/**"]`, `pull_request.branches == ["main"]`, no other event.
2. `concurrency.group` contains `github.head_ref || github.ref`; `cancel-in-progress` is `true`.
3. Top-level `permissions == {"contents": "read"}`; no job has `permissions`.
4. Jobs are exactly `verify` and `integration`; neither has `needs`; each `runs-on` is a named image (not ending `-latest`); each has `timeout-minutes`.
5. Every `uses:` matches `owner/repo@<40 hex>`.
6. The raw text has no `secrets.`, no `ANTHROPIC_API_KEY`, `AWS_`, `HF_TOKEN`, and no forbidden make target from R1 (`ask`, `eval-generation`, `eval-retrieval`, `ingest`, `index-lexical`, `api`, `setup-bge-m3`, `setup-anthropic`, `setup-bedrock`), matched as `make <target>` word-bounded.
7. Hub offline: `HF_HUB_OFFLINE == "1"` and `TRANSFORMERS_OFFLINE == "1"` in effect for both jobs (workflow or job env). Each job has the "Empty HF cache" step, whose `run` contains `mkdir -p "$RUNNER_TEMP/hf-empty"` and `echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"`, before its first step whose `run` contains `make `. No value in the workflow-level `env` or in any job's `env` contains `runner.` (GitHub rejects the `runner` context there). Controls (amended 2026-12-11): the step removed from a job, and the step moved after `make setup`, each fail; a job-level `HF_HOME: ${{ runner.temp }}/hf-empty` fails; the step without its `echo "HF_HOME=…" >> "$GITHUB_ENV"` line fails.
8. Verify job: its `run` steps contain, in this order, `make setup`, `check_model_free_env.py`, `make verify`, `make validate-evaluation`, `make eval-security`.
9. Integration job: service image equals the `docker-compose.yml` `services.qdrant.image`; a health option is present; the `make test-integration` step has `W2A_REQUIRE_QDRANT: "1"` in its env (step or job).
10. No HF cache: no `actions/cache` `path` mentions `huggingface` or `HF_HOME` (kept under the 2026-12-14 R5 amendment even though `ci.yml` uses no `actions/cache` step of its own).
11. uv cache location: the workflow-level `env.UV_CACHE_DIR` equals `${{ github.workspace }}/.uv-cache`; in each job the setup-uv step has `enable-cache: true` and `cache-local-path` equal to that same string; and the `Makefile` still contains `UV_CACHE_DIR ?= $(CURDIR)/.uv-cache` (read from the file), so its default and the cached directory name the same `.uv-cache` under the checkout. Controls: a differing `cache-local-path`, a missing `UV_CACHE_DIR`, and a `Makefile` text with another default each fail. (No contract rule pins `.uv-python` or `.pyright-cache`, and no rule forbids `UV_PYTHON_INSTALL_DIR` remaining in workflow `env`, amended 2026-12-14.)

Controls: one test per rule mutates the real workflow's parsed form (or text) to break exactly that rule and asserts the problem is reported (rules 7 and 11 have the several controls listed with them; rule 9 also has a control with `W2A_REQUIRE_QDRANT: "0"` on the integration step, T4 review round 1 F2). The test reads `docker-compose.yml` for the image tag. No network, no Docker.

The contract test cannot see what GitHub itself rejects (for example a context used where it is not allowed). T4 therefore records one `actionlint` run on the workflow through Docker (`rhysd/actionlint` image, pinned tag recorded), which must report no error. It is a recorded check only: it is not part of `make verify` (amended 2026-12-11).

The same module tests `check_model_free_env.main()` with `importlib.util.find_spec` monkeypatched (present → 1 and the module name in the message; absent → 0).

### Required-mode tests

`packages/rag/tests/test_live_qdrant.py` (unmarked; runs in `make verify`), against `http://127.0.0.1:<free port>` (a port obtained by binding and closing a socket), with a 1 s timeout:

- (a) `W2A_REQUIRE_QDRANT=1` → `ensure_live_qdrant` (with a `QdrantClient` built for that URL) raises pytest's `Failed` (`pytest.fail.Exception`), message names the URL and the variable; not `Skipped`.
- (b) variable unset → raises `Skipped` with the existing reason text.
- (c) `W2A_REQUIRE_QDRANT=true` and `0` → `Skipped`.
- An end-to-end check through pytest itself: `pytester` is not enabled in this repo, so the test runs `subprocess.run([sys.executable, "-m", "pytest", <tiny generated test file>, "-p", "no:cacheprovider"])` in `tmp_path` with the flag and an unreachable URL, and asserts exit code 1 and "1 error"/"failed" in the output, never "skipped". The generated file imports `ensure_live_qdrant` via `sys.path`.

`packages/rag/tests/test_integration_exit_rule.py` (unmarked) runs `make test-integration INTEGRATION_ARGS="-k w2a_no_such_test"`:

- with `W2A_REQUIRE_QDRANT=1` → non-zero exit;
- without it → exit 0.

pytest collects with `-m integration -k w2a_no_such_test` → exit 5 without touching Qdrant. Each run costs one collection (≈2–4 s).

## Data flow

CI is a consumer only: checkout → install → run make targets → exit codes. No artifact is uploaded, nothing is committed, and the only network access is GitHub, PyPI (packages), the npm registry (pyright's runtime) and Docker Hub (Qdrant image). The Hugging Face hub is never contacted (offline variables plus no extras).

## Interfaces / models

- Environment variable `W2A_REQUIRE_QDRANT` (`"1"` enables; anything else does not) — read by the test helper and the `Makefile`.
- `Makefile` variable `INTEGRATION_ARGS` (extra pytest arguments for `test-integration`).
- `tools/ci/check_model_free_env.py`: exit 0 / 1.
- No change to any public contract, result schema, config file or CLI.

## Error and failure behavior

| Situation | Outcome |
|---|---|
| Qdrant service unhealthy | GitHub fails the job before the steps (service health) |
| Qdrant unreachable during tests, flag set | each test using `live_client` errors; job fails |
| No integration test collected, flag set | `make test-integration` exits 5; job fails |
| `torch`/`sentence_transformers` installed | "No model extras" step fails |
| A test tries the HF hub | offline mode raises; the test fails (the conftest fixture already forces this locally) |
| Cache miss / cache service down | slower run, same commands, same result |
| Newer push on the same branch | the older run is cancelled |
| Fixture bytes changed | the sha256 pin test fails |

## Security / authorization

- `permissions: contents: read`; `persist-credentials: false` on checkout; no `pull_request_target`, so fork PRs run without secrets and with a read-only token.
- No secret is referenced; the contract test enforces it.
- Actions pinned to commit SHAs (supply-chain).
- Application authorization is unchanged; the authorization gate `make eval-security` runs on every push, and the route- and Qdrant-level authorization tests run in the integration job.

## Observability

GitHub's job logs and durations. `task-reviews.md` records the user-run CI run (URL, job durations, cold/warm cache) and the before/after local `make verify` wall time. No metrics or tracing (roadmap item 11).

## Testing / evaluation strategy

- Unit: the contract test and its controls; `check_model_free_env` tests; required-mode helper tests; the `make test-integration` exit-rule test; the fixture sha256 pins; the refactored `test_suite_v2.py` and `test_security_eval.py`.
- Local integration: `W2A_REQUIRE_QDRANT=1 make test-integration` with Docker Qdrant (collected count recorded); and with Qdrant stopped, the same command must fail (observed once and recorded).
- Depth-1 check (R6): `git clone --depth 1 file://$PWD <scratch>/w2a-shallow`, copy the working tree's changed and untracked non-ignored files over it (`git ls-files -mo --exclude-standard`), then in the clone `make setup` (sharing the main checkout's `UV_CACHE_DIR`) and `make verify` and `W2A_REQUIRE_QDRANT=1 make test-integration`; record skip counts (expected: the existing opt-in smoke-test skips only; no skip mentioning a commit).
- Hub-offline evidence: `make eval-security` and `make validate-evaluation` with an empty `HF_HOME` and `HF_HUB_OFFLINE=1`.
- User-run: the real GitHub Actions run on `spec/016` (R10). The R5 cold/warm record copies, for each job, the setup-uv step's cache log line (its "cache hit" / "No GitHub Actions cache found" line, or whatever the pinned version prints for restore), so a silent miss on a warm run is visible (amended 2026-12-14: the earlier cold/warm records also captured the `.uv-python` and `.pyright-cache` misses that motivated removing those two caches). A warm run that reports a miss for the uv cache is a finding to investigate before approval, not an observation.

## Phase 2 compatibility / migration

- A later deployment spec (item 14) adds its own workflow or jobs (image build, Terraform plan) with its own permissions and secrets; this workflow stays secret-free.
- A later real-model CI job (retrieval regression on a real index) would be a separate, opt-in or scheduled workflow with an HF cache; it is deliberately not here.
- Required status checks are a repository setting the user can turn on once the jobs are stable (documented in `COMMANDS.md`).

## Alternatives / deferred decisions

- **One job running everything with Qdrant:** simpler, but runs the integration tests twice and couples the fast gate to a service; rejected.
- **A composite action for the shared setup steps:** less duplication, but a second file the contract test must follow; rejected for two jobs.
- **`fetch-depth: 0` instead of fixtures:** keeps a git-history dependency; rejected by the user.
- **HF model cache:** no gate needs it; rejected by the user.
- **`ubuntu-latest`, floating action tags:** rejected for reproducibility and supply-chain safety.
- **pytest-xdist / matrix builds:** out of scope (D074).
- Deferred: required status checks (user setting), CI for the frontend, real-model and scheduled jobs, deployment.

## Decisions to record (T5)

- **D113** — CI shape: two secret-free jobs, model-free gates enforced (hub offline, no extras), triggers and concurrency, pinned actions and runner.
- **D114** — `W2A_REQUIRE_QDRANT`: required-Qdrant mode for the helper and `make test-integration`.
- **D115** — `make verify` runs `test-unit`; integration tests run through `make test-integration` (CI, and locally per the skills rule); shared security CLI run (closes the D080 follow-up chore).
- **D116** — The v1 reference for `test_suite_v2.py` is committed fixtures pinned by sha256 (closes the Spec 007 shallow-clone carry-over).

## As-built notes

Recorded at T7 (2026-12-14) against the code on `spec/016`. Each note names where the implementation departs from, or adds to, the design above. See `task-reviews.md` for the per-task disclosure trail.

- **`HF_HOME` reaches the jobs through `$GITHUB_ENV`, not `env` (T4 round 2; 2026-12-11 amendment).** The designed `HF_HOME: ${{ runner.temp }}/hf-empty` job-level `env` never parsed — GitHub does not allow the `runner` context in `jobs.<job_id>.env` (T4 review round 1 F1, found by the Docker actionlint run). Each job's "Empty HF cache" step runs `mkdir -p "$RUNNER_TEMP/hf-empty"` then `echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"` before `make setup`; contract rule 7 checks that step, its position before the first `make` step, and that no workflow-level or job-level `env` value contains `runner.`.
- **The `actions/cache` steps are gone (T6; 2026-12-14 amendment).** The design's `.uv-python` and `.pyright-cache` caches and the workflow-level `PYRIGHT_PYTHON_CACHE_DIR` were removed after the cold and warm runs both warned `Path Validation Error: Path(s) specified in the action for caching do(es) not exist` — `uv` uses the `ubuntu-24.04` runner's own Python 3.12.3 so `.uv-python` is never filled, and pyright never writes to `.pyright-cache`. `UV_PYTHON_INSTALL_DIR` stays in the workflow `env`: it matches the `Makefile` default and is a no-op today (the planner's first amendment draft removed it too; the user kept it). Caching is uv-only (`setup-uv` on `.uv-cache`).
- **Contract rule 12 is a user instruction, not a planned rule (T6).** The design's contract-rule list above ends at rule 11. Rule 12 — no `actions/cache` step in any job, with its `test_rule12_actions_cache_step` failing control — came from Justin's T6 brief so the contract test pins the post-amendment shape (the planner's T6 box asked only to ensure no existing rule pinned the removed caches). Its provenance is recorded in the rule's comment, the `TestControls` docstring and the T6 Implementation notes.
- **The shared security CLI run matches the designed mechanism, with two as-built details (T2).** `pass_run` is module-scoped and applies the `clean_env` settings plus `apply_hub_offline_empty_cache` itself because the autouse conftest fixture is function-scoped (as designed). The "the CLI ran once" proof is the module-level `_PASS_RUN_CLI_CALLS` list that `pass_run` appends to just before its `cli.main` call — not a counter on the spied `build_security_index` as the task box worded it (T2 round 2 review F1: either place catches a lost share; scoping the fixture to function makes the test fail `3 == 1`). The "never overwritten" call regained `clean_env` in round 2 (T2 round 1 review F2): `_security` loads runtime settings before `check_output_free`, so without the tenant env it exits 2 for a settings error, not the refusal.
- **The speed-up is about 10–20 s, not the ~38 s the D080 chore estimated (T2).** `time make verify` before and after: 280.2 s → 269.8 s wall (pytest 269.49 s → 259.18 s; 2176 → 2149 passed, 28 deselected). The chore's estimate assumed one run shared across all three `test_cli_*` tests and ~45 s of Docker tests; the built shape shares one ~19–20 s run across the two pass tests (the clause-less test keeps its own) and the 28 deselected integration tests cost ~19 s locally while Qdrant was up.
- **The Qdrant service health command is `bash -lc` (T4).** `ci.yml` copies `docker-compose.yml`'s health command byte for byte (`bash -lc ': > /dev/tcp/127.0.0.1/6333'`); the sketch above shows `bash -c`. The compose file is authoritative and `bash -lc` was verified healthy in the `qdrant/qdrant:v1.19.2` image.
- **The recorded actionlint command needs `-w /repo` (T4 round 2, review note).** Mounting `$PWD/.github` at `/repo/.github` is not enough: the `rhysd/actionlint` image's default workdir is `/`, so `.github/workflows/ci.yml` exits 3 ("could not read"). The recorded form adds `-w /repo` (exit 0, `rhysd/actionlint:1.7.7`) and is the one `COMMANDS.md` documents.
- **`workflow_problems` takes `makefile_text` and the subprocess required-mode check asserts `1 failed` (T4, T1).** `workflow_problems(text, compose_image, makefile_text)` adds the third parameter (per the 2026-12-10 R5/R7 clarification and T4 box 4) to check rule 11 against the `Makefile` default rather than only the design's two-argument sketch. In `test_live_qdrant.py`, the generated end-to-end test calls `ensure_live_qdrant` in the test body and therefore asserts `1 failed` (while a `live_client` fixture failure surfaces as `1 error` — both exit non-zero; T1 Implementation notes).
- **The task reviewers ran on Gemini 4 Neon High from T5.** `MODEL_PREFERENCES.md` names `opus 5.5` as the Devin BEST tier; the T5–T7 reviews and the retrospective ran on Gemini 4 Neon High (mismatch recorded per the skill model-check rule; the T5 user decision noted it). Updating `MODEL_PREFERENCES.md` is a carry-over for its own `chore/` branch after the merge, not part of this spec.
