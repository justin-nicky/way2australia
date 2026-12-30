# 018 — AWS Deployment task reviews

## T1 — round 1

### Implementation
- Model: grok-4.7-medium
- Files changed: `packages/rag/pyproject.toml`, `pyproject.toml`, `uv.lock`, `Makefile`, `docs/project/COMMANDS.md`, `tools/bench/cpu_bench.py`, `tools/bench/startup_bench.py`, `tools/bench/report.py`, `tools/bench/rules.py`, `tools/bench/runtime.py`, `tools/bench/proc_sample.py`, `tools/bench/bundle.py`, `tools/bench/README.md`, `tests/deploy/test_bench_rules.py`, `tests/deploy/test_uv_lock_torch.py`, `.kiro/specs/018-aws-deployment/tasks.md`, `.kiro/specs/018-aws-deployment/task-reviews.md`
- Verification run: `uv run pytest tests/deploy` → pass (9 tests); `uv lock --check` → pass; Linux `torch` is `2.14.1+cpu` from `https://download.pytorch.org/whl/cpu`, macOS `torch` stays `2.14.1` from PyPI; `make verify` → pass (2292 passed, 5 skipped, 28 deselected)
- Notes: Agent scope only. No AWS resources, S3 buckets, EC2 instances or paid API calls. `startup_bench.py` uses `generator_provider="fake"` only under `tools/bench/`. `torch` is pinned to `2.14.1` so Linux takes the matching CPU wheel and macOS stays on the previously locked PyPI version. Result JSON path: `experiments/results/cpu-bench.json`. Justin still needs to run the EC2 benchmark, then the report can be presented. The "Present the report" checkbox stays open until those measurements exist. Integration tests were not required for T1.
- Usage: (orchestrator)

### Review
- Model: grok-4.7-high
- Verdict: FAIL
- Commands: `uv run pytest tests/deploy` → pass (9 collected / 9 passed); `uv lock --check` → pass (`Resolved 119 packages`); `uv.lock` inspection → Linux `torch` `2.14.1+cpu` from `https://download.pytorch.org/whl/cpu`, non-Linux `torch` `2.14.1` from PyPI, no `nvidia-` / `cuda-` / `triton` packages; `uv export --python-platform x86_64-unknown-linux-gnu` → not run (command rejected in this review environment); `make verify` → fail, twice (2325 collected / 28 deselected / 2297 selected: 2290 passed, 2 failed, 5 skipped, 28 deselected; both failures `packages/rag/tests/lexical/test_lexical_cli.py::test_relative_output_resolves_against_repo_root` and `test_relative_env_dir_resolves_against_repo_root` with `ERROR PermissionError`); `git status --porcelain -- evaluation/ knowledge/ config/` → empty; `W2A_REQUIRE_QDRANT=1 make test-integration` → not required for T1
- Findings:
  - F1 [MAJOR, NOT_VERIFIED, R1] `make verify` did not pass in this review (2 failed, 2290 passed, 5 skipped, 28 deselected). The two failures write under the repo `.local/lexical/` and report `ERROR PermissionError`. T1 did not change lexical code or those tests. Direct writes to `.local` were also rejected in this review environment, so a green `make verify` was not confirmed. → Re-run `make verify` where `.local` is writable; if the same two tests still fail, fix the cause before the next review.
  - F2 [MAJOR, IMPLEMENTATION, R1] `tools/bench/cpu_bench.py` `disk_usage` records `qdrant_storage_bytes` from `repo_root / "qdrant_storage"`, but `docker-compose.yml` stores Qdrant data in the named volume `qdrant_storage`, not that directory. After `docker compose up -d qdrant`, `make ingest` and `make index-lexical`, the recorded Qdrant index size will be 0, so R1's "disk used by the models and indexes" is incomplete. `docker-compose.yml` stays unchanged in this spec. → Measure the Compose named volume (or its mountpoint) and keep the README/result JSON field accurate.
  - F3 [MINOR, IMPLEMENTATION, R1] `tools/bench/README.md` host install runs `docker compose up -d qdrant` on Ubuntu 24.04 and does not include installing Docker Engine / Compose. A fresh Ubuntu 24.04 image does not provide those commands. → Add the host Docker install commands to the setup section.
  - F4 [MINOR, IMPLEMENTATION, R1] Each `cpu_bench.py` phase calls `merge_result` with `--credit-mode`, so the throttled phase (`--credit-mode standard`) overwrites the load-phase mode. The result JSON then no longer records that the long measurement ran in `unlimited`. → Keep the load-phase credit mode, and record the throttled mode separately.
- Usage: (orchestrator)

### User decision
- 2026-12-30 — changes requested: send T1 back for a second round. F2 (Qdrant disk) is a real bug: `cpu_bench.py` measures repo `qdrant_storage/` but Compose uses named volume `qdrant_storage` (`docker-compose.yml`); fix by measuring the volume (e.g. Docker mount) or report unmeasured. F1: `make verify` PermissionError on `.local/lexical` likely reviewer sandbox; round-2 implementer must run `make verify` and paste summary into task-reviews.md; if reviewer still cannot verify, orchestrator runs `make verify` outside sandbox and records. F3: add Docker install to README. F4: throttled credit mode separate from load-phase `credit_mode`. Paid EC2 waits until agent work passes review.

## T1 — round 2

### Implementation
- Model: grok-4.7-medium
- Files changed: `tools/bench/disk.py`, `tools/bench/cpu_bench.py`, `tools/bench/runtime.py`, `tools/bench/report.py`, `tools/bench/README.md`, `tests/deploy/test_bench_disk.py`, `tests/deploy/test_bench_credit_mode.py`, `.kiro/specs/018-aws-deployment/tasks.md`, `.kiro/specs/018-aws-deployment/task-reviews.md`
- Verification run: `uv run pytest tests/deploy` → pass (15 passed); `uv lock --check` → pass (`Resolved 119 packages`); Linux `torch` is `2.14.1+cpu` from `https://download.pytorch.org/whl/cpu`, macOS `torch` stays `2.14.1` from PyPI; `make verify` → pass. Exact pytest summary lines: `collected 2331 items / 28 deselected / 2303 selected` and `==== 2298 passed, 5 skipped, 28 deselected, 7 warnings in 279.02s (0:04:39) ====`
- Notes: Round 2 remediates F2–F4 only, plus the F1 re-run of `make verify`. Qdrant disk is measured from the Compose named volume: `docker exec way2australia-qdrant du -sb /qdrant/storage`, then the container/volume mountpoint if that path is readable. If neither works, `disk.qdrant_storage_bytes` is `null` with `qdrant_storage_source: unmeasured` and `qdrant_storage_unmeasured_reason`. The repository `qdrant_storage/` directory is not used. `docker-compose.yml` is unchanged. Load/idle still write top-level `credit_mode`; the throttled phase writes `throttled.credit_mode` and does not overwrite the load-phase value. README now includes Docker Engine + Compose install steps for Ubuntu 24.04. Agent checkboxes stay as in round 1; **(Justin)** boxes stay open. No AWS/EC2/S3/paid APIs. Integration tests were not required for T1.
- Usage: (orchestrator)

### Review
- Model: grok-4.7-high
- Verdict: PASS
- Commands: `uv run pytest tests/deploy` → pass (15 collected / 15 passed); `uv lock --check` → pass (`Resolved 119 packages`); `uv.lock` inspection → Linux `torch` `2.14.1+cpu` from `https://download.pytorch.org/whl/cpu`, non-Linux `torch` `2.14.1` from PyPI, no `nvidia-` / `cuda-` / `triton` packages; `git status --porcelain -- evaluation/ knowledge/ config/` → empty; `git status --porcelain -- docker-compose.yml` → empty; `make verify` → NOT_VERIFIED in this review environment (2331 collected / 28 deselected / 2303 selected: 2296 passed, 2 failed, 5 skipped, 28 deselected; both failures `packages/rag/tests/lexical/test_lexical_cli.py::test_relative_output_resolves_against_repo_root` and `test_relative_env_dir_resolves_against_repo_root` with `ERROR PermissionError`). A direct write probe to `.local/lexical` was rejected here. Round 2 instruction: do not FAIL solely for this sandbox PermissionError if F2–F4 are correct; orchestrator to re-run `make verify` and append confirmation. `W2A_REQUIRE_QDRANT=1 make test-integration` → not required for T1
- Findings: none on PASS. Round 1 F2–F4 remediated: `tools/bench/disk.py` `qdrant_disk` measures the Compose named volume (`docker exec` then mountpoint) and never the repo `qdrant_storage/` directory; `tools/bench/README.md` host install includes Docker Engine + Compose for Ubuntu 24.04; throttled phase stores `throttled.credit_mode` and `runtime.top_level_credit_mode` leaves load-phase `credit_mode` unchanged. F1 `make verify` remains NOT_VERIFIED in this reviewer environment (same two `.local/lexical` PermissionError tests as round 1). Justin EC2 / report / choice checkboxes stay open and are not findings.
- Summary for user (PASS only):
  - Changed: T1 now measures Qdrant disk from the Compose named volume `qdrant_storage` (`tools/bench/disk.py`), records the throttled credit mode separately from the load-phase `credit_mode`, and documents Docker Engine + Compose install on Ubuntu 24.04 in `tools/bench/README.md`. CPU-only Linux `torch`, the bench scripts, `make bench-bundle` / `make bench-report`, and `tests/deploy` from round 1 remain.
  - Verified by: `uv run pytest tests/deploy` (15 passed); `uv lock --check`; Linux `torch` CPU lock inspection; `docker-compose.yml` unchanged. `make verify` did not complete in this review environment (2 `.local/lexical` PermissionError failures); orchestrator confirmation still needed.
  - Worth your attention: Justin still needs to run the EC2 benchmark, present the report, and choose instance type / credit mode / slots / depth / caps. If Qdrant disk cannot be read, the result JSON records `qdrant_storage_bytes: null` with a reason rather than a silent 0. Paid EC2 waits on your approval of this task.
  - Reading order (follow the flow: entry point → core logic → models/errors/config → tests):
    1. `tools/bench/README.md` → host install, load/idle/throttled commands, disk and credit-mode fields
    2. `Makefile` → `bench-bundle`, `bench-report`
    3. `tools/bench/cpu_bench.py` → `run_load` / `run_throttled`; `disk_usage` after the load phase
    4. `tools/bench/disk.py` → `qdrant_disk`: container `du`, then volume mount, else unmeasured
    5. `tools/bench/runtime.py` → `top_level_credit_mode`, `merge_result`
    6. `tools/bench/report.py` → `render` (load `credit_mode` and `throttled.credit_mode`)
    7. `tools/bench/startup_bench.py`, `rules.py`, `bundle.py`, `proc_sample.py` → startup timing, D104 arithmetic, archive, `/proc` samples
    8. `pyproject.toml`, `packages/rag/pyproject.toml`, `uv.lock` → Linux CPU `torch`
    9. `tests/deploy/test_bench_disk.py`, `test_bench_credit_mode.py`, `test_bench_rules.py`, `test_uv_lock_torch.py`
    10. Supporting edits: `docs/project/COMMANDS.md`
- Orchestrator: attempted `make verify` confirmation after review; command blocked by this session’s permissions configuration. Round 2 implementer summary lines remain the on-repo confirmation (`2298 passed`, etc.).
- Usage: (orchestrator)

### User decision
- 2026-12-30 — approved. Justin re-checked: unit tests `2298 passed, 5 skipped, 28 deselected`; lexical CLI tests pass on Mac (round-1 reviewer sandbox failure); lint/format pass; pyright not run locally (`nodeenv` setup failure — CI on push). F2–F4 fixes confirmed. `tests/deploy` and lexical CLI: 41 passed. Paid EC2 benchmark is Justin’s next step; record measurements and teardown in this file when done.
