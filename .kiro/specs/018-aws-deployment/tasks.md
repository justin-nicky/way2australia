# 018 — AWS Deployment Tasks

Status: implementing (branch spec/018, base 62155c4)

Implement the tasks in order, T1 to T14. Each depends on the ones before it. Requirements are in `requirements.md` and the design is in `design.md`, both approved 2026-12-29. Work happens on branch `spec/018`.

### Rules for every task

- **Who does what:** the implementer writes code, tests and exact instructions. Only Justin changes AWS resources, runs `terraform plan`/`apply`, configures GitHub, enters secrets, approves deployments and makes paid API calls. Agents never handle keys or passwords and never set `ANTHROPIC_API_KEY`. Steps marked **(Justin)** wait for him, and their results go in `task-reviews.md`.
- **Uncommitted work on the server:** task work is committed only after approval. To test it on the server, Justin uploads an archive as described in `design.md` sections 1 and 4.
- **Stop and ask:** if a gate in these tasks fails, or AWS, GitHub or Caddy behaves differently from the design in a way that affects security or an approved requirement, mark the task `> BLOCKED: spec issue`. Never weaken a check to get past it.
- **Unchanged:** `apps/api/src/way2australia_api/contract.py`, `generation/`, `config/generation.yaml`, `config/prompts/`, `config/ingestion.yaml`, `knowledge/`, `sources/`, `evaluation/`, `docker-compose.yml`, `.github/workflows/ci.yml`, and the Spec 014 snapshots in `packages/rag/tests/serving/fixtures/cli_unchanged/`. `config/serving.yaml` changes only in T2 and T3, and `config/retrieval.yaml` only in T2 to turn reranking off (D129).
- **Secrets:** no secret, password, bcrypt hash, alert email address or question text in committed files, logs or `task-reviews.md`. Tests use obviously fake values.
- **`make verify`** stays free of Docker, Terraform, network, credentials and models (D115).
- **Integration tests:** T2, T3, T4 and T14 run `W2A_REQUIRE_QDRANT=1 make test-integration` once per round and record the count.
- **Failing controls:** every new contract, content and preflight check has a test proving it fails on a violation.
- **Verify budget:** iterate with targeted `uv run pytest` and `make lint typecheck`; run `make verify` once at the end.
- **Commands:** each new `make` target is added to `docs/project/COMMANDS.md` in the task that creates it.
- **Graph:** implementers do not run `graphify update .` (D080).
- **Out of scope:** no web page, prompt changes, custom domain, Bedrock, GPU, load balancer, extra servers, logins, evaluation in deployment, or Phase 2 work.

---

## T1 — CPU benchmark on EC2 (gate)

**State:** approved (2026-12-30)
**Requirements:** R1

- [x] Source CPU-only `torch` on Linux for the `bge-m3` and `reranker` extras and refresh `uv.lock` (`design.md` §1).
- [x] Write `tools/bench/cpu_bench.py`, `startup_bench.py` and the report generator, with `make bench-bundle` and `make bench-report`. Take the `lote` code as an argument.
- [x] Unit-test cap derivation, ceiling marking, the stop rule, the swap and steadiness rules, and the credit-mode recommendation.
- [x] Write `tools/bench/README.md` with commands for setup, the full procedure, teardown and the optional depth comparison.
- [x] **(Justin)** Run the benchmark on `t3a.large`, and on `t3a.xlarge` if required. Delete the temporary resources.
- [x] Present the report. If the stop rule applies, or six questions cannot be accepted within a minute, stop for Justin's decision.
- [x] **(Justin)** If considering a lower depth, run the retrieval comparison. Then choose instance type, credit mode, slots, depth, `rerank_cap_s` and `request_s`. **Depth comparison:** not applicable — reranking disabled (D129). **Choices:** `t3a.large`, unlimited credits, `max_in_flight` 4, depth 20 (inactive while rerank off), `rerank.enabled` false, `rerank_cap_s` 6.0 (inactive), `request_s` 50.

### Verification

- `uv run pytest tests/deploy`
- `uv lock --check`; `uv.lock` resolves `torch` from the CPU index on Linux and from PyPI on macOS.
- `make verify`
- Measurements, recommendation, choices and confirmation of teardown recorded in `task-reviews.md`. The result JSON is kept under `experiments/results/`.

## T2 — Apply the chosen settings

**State:** approved (2026-12-30)
**Requirements:** R1

- [x] Write the chosen slots and budget into `config/serving.yaml`, and set `rerank.enabled: false` in `config/retrieval.yaml`, keeping depth 20, model and revision (D129).
- [x] Create `infra/deploy.json` with instance type, credit mode, `startup_s`, `proxy_timeout_s` and `tls_mode`.
- [x] Update tests that pin the old values; tests of reranked behavior opt in locally. Add a test that `proxy_timeout_s` exceeds `request_s`.
- [x] Record D129 in `DECISIONS.md`, the R1 outcome in the `requirements.md` change log, the as-built notes in `design.md` and the changed defaults in `COMMANDS.md`.

### Verification

- `uv run pytest packages/rag/tests/serving apps/api/tests tests/deploy`
- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration`
- `make eval-security`
- `git status --porcelain -- config` shows only the files named above.
- `git diff -- packages/rag/tests/serving/fixtures/cli_unchanged/` is empty.

## T3 — Rate limit and daily cap

**State:** approved (2026-12-30)
**Requirements:** R8

- [x] Add `LimitsConfig` and schema `1.2` to `serving/config.py` and `config/serving.yaml`; add the `tzdata` dependency.
- [x] Add the two overrides and the production startup check.
- [x] Implement `limits.py`, the admission call in `api/answer.py`, visitor identification and `GET /internal/limits` (`design.md` §7).
- [x] Update existing serving-config fixtures and add the tests listed in `design.md`.

### Verification

- `uv run pytest packages/rag/tests/serving apps/api/tests`
- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration`
- `git diff -- apps/api/src/way2australia_api/contract.py` is empty.

## T4 — Container image, content check and in-image tools

**State:** approved (2026-12-31)
**Requirements:** R2, R3, R9

- [x] Write `tools/deploy/check_content.py` and `content_rules.json`; add `make check-content` to `make verify`.
- [x] Implement `serving/deploy_tools.py` (`fetch-models`, `check-index`) with unit and integration tests. `fetch-models` skips the reranker while `rerank.enabled` is false (D129; `design.md` as-built notes).
- [x] Write `infra/image/Dockerfile` and `.dockerignore`, plus `make image-build` and `make image-check`. The `reranker` extra may stay in the image.

### Verification

- `uv run pytest tests/deploy packages/rag/tests/serving`
- `make image-build image-check` (record image size and result)
- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration`

## T5 — OIDC and approval-settings probe

**State:** approved (2026-12-31)
**Requirements:** R10

- [x] **(Justin)** Create the `production` environment with the settings in `design.md` §9. If that is impossible, stop.
- [x] Add `.github/workflows/oidc-probe.yml` with the token-claims job and the approval-settings job. It runs when this task is approved and pushed.

### Verification

- `docker run --rm -w /repo -v "$PWD/.github:/repo/.github:ro" rhysd/actionlint:1.7.7 .github/workflows/oidc-probe.yml`
- `make verify`

## T6 — Terraform infrastructure

**State:** approved (2026-12-31)
**Requirements:** R4, R5, R10, R12

- [x] Read the probe result and record it. If the approval settings could not be read, stop and present options. Then delete `oidc-probe.yml`; **(Justin)** deletes the `oidc-probe` environment.
- [x] Write `infra/terraform/` for all resources, roles, alarms, the metric filter, the budget and the `w2a-deploy` document. Ignore local Terraform files in `.gitignore`.
- [x] Add `make infra-bootstrap` and `make infra-check`, and contract tests for IAM scoping, network rules, alarms and the budget.
- [x] **(Justin)** Confirm costs in the AWS Pricing Calculator, then run bootstrap, `plan` and `apply`, and confirm the SNS subscription.

### Verification

- `make infra-check`
- `uv run pytest tests/deploy`
- `make verify`
- Probe result, cost figures and apply outcome recorded.

## T7 — Host setup, secrets and early HTTPS test

**State:** task review failed — round 1
**Requirements:** R4, R5, R6, R7

- [x] Write the `w2a` skeleton, installer, `compose.yaml`, `Caddyfile.tmpl` and `w2a.service`, including secret loading and hash validation.
- [x] Write `infra/host/check-reachability.sh` so DNS (`getent hosts api.anthropic.com`) and time (`chronyc tracking` shows `169.254.169.123`) can be checked on the server; on failure it stops for Justin and does not change security-group ports.
- [x] Add `make server-install`, `server-shell`, `secret-set-anthropic` and `secret-set-password`.
- [x] Record the official reference for Caddy's IP-certificate support.
- [ ] **(Justin)** Install on the server, store both secrets, and run Caddy alone. Confirm a verified HTTPS connection returns 401, repeat after stopping and starting the instance, and confirm only ports 80 and 443 are reachable. Use the fallback if the design's failure condition is met.

### Verification

- `uv run pytest tests/deploy`
- `caddy validate` and `docker compose config` on rendered sample files (recorded)
- `make verify`
- Certificate issuer, expiry and stop/start result recorded.
- Run `infra/host/check-reachability.sh` on the server during T7. On failure, stop and contact Justin.

## T8 — Monitoring, log shipping and alert pausing

**State:** not started
**Requirements:** R12

- [ ] Implement the one-minute monitor, `pause`/`resume` with the fail-safe schedules, and the boot rule.
- [ ] Install and configure the CloudWatch agent and point it at each new API container.
- [ ] Add `make server-start`, `server-stop` and `server-status`.
- [ ] Unit-test pausing, resuming, failure, expiry handling and the boot cases.

### Verification

- `uv run pytest tests/deploy`
- `make verify`

## T9 — Releases, index builds and deployment on the server

**State:** not started
**Requirements:** R9, R11, R12

- [ ] Implement the release store, operations lock, `index-build`, `deploy`, `rollback`, restart and `limits` in `w2a`, covering every failure in `design.md`.
- [ ] Add `make server-bootstrap`, `server-restart`, `server-rollback` and `server-index-build`.
- [ ] **(Justin)** Deploy the image for the approved T8 commit, then enable alerts with `make server-start`.
- [ ] **(Justin)** Confirm API logs reach CloudWatch and a sample error line increments `Http500`; run an index rebuild and a rollback; confirm the fail-safe schedules can be created and fire once in a controlled trial.

### Verification

- `uv run pytest tests/deploy`
- `make verify`
- Server results recorded in `task-reviews.md`.

## T10 — Security updates

**State:** not started
**Requirements:** R12

- [ ] Configure `unattended-upgrades` and `needrestart`, and implement `w2a-reboot.timer` with the pending marker.
- [ ] Unit-test the time window, busy lock, disabled alerts and marker handling.
- [ ] **(Justin)** Trigger one controlled reboot through this path and confirm alerts are paused and then resumed without an email.

### Verification

- `uv run pytest tests/deploy`
- `make verify`

## T11 — Deployment workflow

**State:** not started
**Requirements:** R10, R11

- [ ] Write `tools/deploy/preflight.py` and `.github/workflows/deploy.yml` (`design.md` §9).
- [ ] Add preflight unit tests and the workflow contract tests.
- [ ] **(Justin)** Set the repository variables the workflow needs.

### Verification

- `uv run pytest tests/deploy tests/test_ci_workflow.py`
- `docker run --rm -w /repo -v "$PWD/.github:/repo/.github:ro" rhysd/actionlint:1.7.7 .github/workflows/deploy.yml`
- `make verify`

## T12 — Runbook and privacy notice

**State:** not started
**Requirements:** R3, R5, R12, R13, R14, R15

- [ ] Write `docs/operations/RUNBOOK.md` covering everything R3, R5, R12, R13 and R15 require, including the stop-command warning and the live-check script with its expected cost.
- [ ] **(Justin)** Create the dedicated Anthropic workspace, its $35 limit and a workspace-scoped key, and store that key.
- [ ] Draft both privacy notices from what was built. **(Justin)** approves them.

### Verification

- Reviewer checks the runbook against each listed requirement.
- `make verify`
- Approval of both notices recorded.

## T13 — Live check

**State:** not started
**Requirements:** R15

- [ ] **Before this task starts (Justin):** merge the approved `spec/018` commits into `main` (D128).
- [ ] **(Justin)** Run the ten live-check steps in R15 and the 500-path check.
- [ ] Record each result. A needed fix goes through an approved fix and a further merge under D128.

### Verification

- The `deploy.yml` run id and the outcome of every step are in `task-reviews.md`.

## T14 — Final verification and handoff

**State:** not started
**Requirements:** R16

- [ ] Record as-built decisions after D128, including the chosen server settings.
- [ ] Update `TECH_STACK.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `CURRENT_STATE.md`, `COMMANDS.md` and `HISTORY.md`.
- [ ] Confirm no Spec 019 work was added.

### Verification

- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration`
- `make eval-security`
- `make infra-check`
- `git diff 62155c4 -- apps/api/src/way2australia_api/contract.py config/generation.yaml config/prompts knowledge .github/workflows/ci.yml docker-compose.yml` is empty.
