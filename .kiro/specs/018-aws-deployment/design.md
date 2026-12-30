# 018 — AWS Deployment Design

Status: approved (2026-12-29)

## Design summary

One EC2 server runs three containers under Docker Compose. Caddy is the only public entry point. A small host program, `w2a`, handles boot, deployment, index builds, restarts and monitoring. Justin controls the server from his own machine with `make server-*` commands, which call AWS through SSM.

```text
visitor --HTTPS--> Caddy :443 (Basic Auth) --private bridge--> API :8000 --> Qdrant :6333
                                                                 |
                                                                 +--> api.anthropic.com
host: w2a (systemd units, one-minute monitor) --> SSM, CloudWatch, ECR
GitHub deploy.yml --OIDC--> ECR push, SSM document w2a-deploy, EC2 start/stop
```

Values that depend on the T1 benchmark (instance type, credit mode, slots, caps, startup time) are written into `config/serving.yaml` and `infra/deploy.json` once Justin chooses them. Nothing else in this design depends on their exact numbers.

### Riskiest assumption and how T1 tests it

**Riskiest assumption:** CPU reranking on a low-cost EC2 server fits inside the D104 ceilings with reranking on. At one slot, `rerank_cap_s <= 60` requires a rerank p95 of at most 47.2 s; at two slots, 23.6 s. The current 0.96 s figure was measured on an Apple GPU.

T1 measures this on real EC2 before any other work (section 1). The second risk, IP certificates from Caddy, is tested on the real server in the task right after the infrastructure exists (section 6).

## Package / file placement

| Path | Contents |
|---|---|
| `tools/bench/` | T1 benchmark, report generator and setup instructions |
| `tools/deploy/` | Content check, image check, deployment preflight, operator commands |
| `infra/image/Dockerfile`, `.dockerignore` | API image |
| `infra/deploy.json` | Chosen instance type, credit mode, measured startup time, timeouts |
| `infra/terraform/` | AWS resources |
| `infra/host/` | `w2a` host program, Compose file, Caddyfile, systemd units, installer |
| `apps/api/src/way2australia_api/limits.py`, `api/internal.py` | Rate limits and the internal status route |
| `packages/rag/src/way2australia_rag/serving/deploy_tools.py` | In-image commands: fetch models, check index |
| `.github/workflows/deploy.yml` | Deployment workflow |
| `tests/deploy/` | Unit and contract tests for the above |
| `docs/operations/RUNBOOK.md` | Operations runbook |
| `docs/privacy/privacy-notice.en.md`, `privacy-notice.ml.md` | Privacy notice |

Directory names avoid `build/`, `env/` and `models/`, which `.gitignore` excludes. Python under `tools/` is covered by lint and typecheck. `infra/host/` is added to `PYTHON_TARGETS` in the `Makefile`.

## Components / boundaries

### 1. Benchmark (R1)

**Setup.** `tools/bench/README.md` gives Justin every command. Because T1's work is uncommitted, `make bench-bundle` packs the working tree (tracked and new non-ignored files) into an archive. Justin uploads it to a temporary private S3 bucket and the server downloads it through a short-lived presigned URL. The server is Ubuntu 24.04 with a 40 GB gp3 disk, a 4 GB swap file, no inbound ports and SSM access. It installs uv 0.13.0 and runs `make setup-bge-m3`, the repository's Qdrant container, `make ingest` and `make index-lexical`. The instance, volume, bucket and temporary role are deleted afterwards. The whole run is expected to take two to three hours per instance type.

**CPU-only PyTorch.** T1 adds `torch` to the `bge-m3` and `reranker` extras and sources it from the PyTorch CPU index for `sys_platform == 'linux'` only. macOS resolution is unchanged, and the same `uv.lock` later serves the image.

**Measurement.** `tools/bench/cpu_bench.py` opens hybrid retrieval with `open_retrieval`, sharing one `LockedEmbedder` and one `LockedReranker` built without caps across three retrievers at depths 20, 10 and 5. It reads `embed_ms` and `rerank_ms` through `stage_record()`. Queries are the `public-eval-v5` goldens with `lote` `ml` and `top_k` 5. A fallback or skipped rerank invalidates the run. No generator is involved.

Startup time is measured in a fresh process by `tools/bench/startup_bench.py`: from process start until `open_serving_stack` returns with a ready stack. That is the same model loading `/ready` waits for. The script passes `generator_provider="fake"` through the existing `ServingInputs`, and this exists only under `tools/bench/`. It runs three times; the slowest is used.

**Procedure.**

1. Launch in `unlimited` mode, install, build indexes, measure startup.
2. Load phase: at least 45 minutes of continuous queries, cycling through the three depths, and at least 40 samples per depth. Speed is steady when the rerank p50 at depth 20 in the last third is within 15% of the middle third. Otherwise extend by 15 minutes, at most twice, and report the result either way.
3. Idle phase: 10 minutes with the models loaded, to measure idle CPU.
4. Throttled phase: switch to `standard`, confirm `CPUCreditBalance` is near zero (keep loading until it is, for up to 30 minutes), then measure 10 queries at depth 20. This shows the cost in speed of `standard`. If credits cannot be drained, the report says so.

Memory, swap activity and CPU time are sampled every 5 seconds from `/proc`. The server "swaps regularly" if swap-in or swap-out occurs in more than 10% of load-phase samples, if available memory falls below 512 MiB, or if a process is killed for lack of memory. In that case the procedure repeats on `t3a.xlarge` (4 vCPU, 16 GB).

**Report.** `make bench-report` turns the result JSON into a table. For each depth and for 1, 2, 3 and 4 slots:

- `embed_cap_s`, `rerank_cap_s` = `ceil_0.5(slots × p95 × 1.25 + 1.0)`;
- `retrieval_s` = `ceil(3 + embed_cap_s + rerank_cap_s)`;
- `request_s` = `max(45, ceil_5(retrieval_s + 30 + 2 + 2))`, keeping the 2 s margin D104 used.

Values above 30, 60, 120 or 600 are marked. The stop rule in R1 applies to the depth-20, one-slot row.

**Credit-mode recommendation.** For each depth the report computes, from measured vCPU-seconds per query `q`, startup vCPU-seconds `s` and idle vCPU use `i`:

- `used(n, h)` = `n × q + s + i × h × 3600`;
- `earned(h)` = credits earned per hour × 60 × `h`;
- `extra(n, h)` = `max(0, used − earned) / 3600 × surplus price`.

Two scenarios, each for 30 days: continuous running with 200 questions a day (`n=200, h=24`), and a short session of 20 questions in one hour followed by a stop (`n=20, h=1`), where unpaid surplus is billed at stop. The surplus price is an input Justin reads from the AWS pricing page.

Recommend `unlimited` when the larger monthly figure at depth 20 is at most $3. Otherwise recommend `standard`. The report shows both scenarios at every depth and the throttled p95, so Justin can weigh cost against speed.

**Lower depth.** If Justin considers depth 10 or 5, he runs `make eval-retrieval` locally at depth 20 and at the candidate depth (`--retrieval-config` pointing at a temporary copy, `--lote ml`) and compares them with `make eval-compare COMPARE_ARGS=--cross-rerank`.

**Applying choices.** The chosen values go into `config/serving.yaml`, `config/retrieval.yaml` (only if depth changes) and `infra/deploy.json`. If a lower depth changes output pinned by `test_cli_unchanged.py`, that test pins its own retrieval config to depth 20 so the Spec 014 snapshots stay unedited.

### 2. Image and models (R2)

- Multi-stage build on `python:3.12-slim-bookworm` pinned by digest, for `linux/amd64`. Dependencies install with `uv sync --locked --no-dev --no-editable --package way2australia-api --extra bge-m3 --extra reranker --extra anthropic`.
- `.dockerignore` excludes everything and then allows only `pyproject.toml`, `uv.lock`, the workspace `pyproject.toml` files and `src/` trees, `config/`, `knowledge/public/`, `knowledge/manifest/document_manifest.jsonl` and `knowledge/schemas/document_metadata.schema.json`.
- Runtime files live in `/app`, owned by root. The process runs as uid 10001 with `REPO_ROOT=/app`.
- Command: `uvicorn way2australia_api.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-proxy-headers --no-access-log --timeout-graceful-shutdown 20`.
- `HF_HOME=/models`. The API runs with `HF_HUB_OFFLINE=1`. `python -m way2australia_rag.serving.deploy_tools fetch-models` downloads the two pinned revisions (skipping the unused `onnx/` files) in a one-off online container. `w2a fetch-models` runs it, and every deployment runs it before touching the running API; with files present it downloads nothing.
- `make image-build` and `make image-check`. The check exports the image filesystem and verifies the required files, the absence of excluded paths, `.env` files, model weights and `nvidia`/`cuda` packages, that `torch.version.cuda` is `None`, that the configuration and prompt registry load inside the container, and the content rules in section 3.

### 3. Content check (R3)

`tools/deploy/check_content.py` with rules in `tools/deploy/content_rules.json`. `make check-content` joins `make verify`, so CI runs it without editing `ci.yml`; any test pinning the `verify` prerequisites is updated. It scans files from `git ls-files --cached --others --exclude-standard`.

| Rule | Fails when |
|---|---|
| C1 sources | `sources/` holds anything except `.gitkeep` and the two approved files |
| C2 knowledge | a file under `knowledge/public/` is not listed in the manifest with `approval_status: approved` and `access_scope: public`, or another `knowledge/` file is not on the allow-list |
| C3 file types | a document, archive, audio or video file (`.pdf`, `.doc(x)`, `.ppt(x)`, `.xls(x)`, `.odt`, `.rtf`, `.epub`, `.zip`, `.tar`, `.gz`, `.7z`, `.mp3`, `.wav`, `.m4a`, `.ogg`, `.flac`, `.aac`, `.mp4`, `.mov`, `.mkv`, `.webm`) is present |
| C4 names | a non-code file path contains `mock-pool`, `mockpool`, `answer-key`, `hidden-answers`, `training-material`, `training-doc`, `paid-content` or `question-bank` (hyphen, underscore, space or nothing as separator) |

Approved manifest documents are exempt from C4. The check never inspects prose, because approved documents discuss mock tests. For the image, the same rules apply to `/app`, plus the allow-list of top-level paths.

**Limits:** it cannot recognise excluded text pasted into an approved document, a Markdown or text file with an innocent name outside `knowledge/` and `sources/`, or renamed binaries. Review of changes remains necessary.

### 4. Infrastructure (R4)

**State.** `make infra-bootstrap` creates bucket `w2a-tfstate-<account-id>` in `ap-south-1` with versioning, SSE-S3 encryption, all public access blocked and a TLS-only policy. The backend uses `use_lockfile = true` and Terraform >= 1.10. The bucket name comes from a git-ignored `backend.hcl`.

**Resources** in `infra/terraform/`, reading instance type and credit mode from `infra/deploy.json`:

- a VPC with one public subnet and an internet gateway (no NAT gateway);
- a security group allowing inbound TCP 80 and 443 and outbound TCP 80 and 443;
- one Ubuntu 24.04 LTS instance, AMI pinned in a variable, `credit_specification` set explicitly, encrypted 40 GB gp3 root volume, IMDSv2 required with hop limit 1, no key pair;
- an Elastic IP;
- ECR repository `w2a-api` with immutable tags and the lifecycle rules from R4;
- log group `/w2a/api` (30 days), SNS topic `w2a-alerts` with an email subscription, the alarms in section 10, and an AWS Budget of $45 with `include_credit = false` and `include_refund = false`;
- SSM document `w2a-deploy` and the roles in "Security / authorization".

`alert_email` is set in git-ignored `terraform.tfvars`. `make infra-check` runs `terraform fmt -check` and `terraform validate` through a pinned `hashicorp/terraform` container, keeping Terraform out of `make verify`.

**Host layout.** `/opt/w2a` (host program and templates), `/srv/w2a/{hf-cache,qdrant,lexical,caddy-data,state}`, `/var/lib/way2australia` (limits store), `/run/w2a` (secrets, in memory).

**Compose** (`infra/host/compose.yaml`) uses a bridge network `172.30.0.0/24`: Caddy `172.30.0.2` publishing 80 and 443, API `172.30.0.3` publishing only `127.0.0.1:8000`, Qdrant `172.30.0.4` with no published port. All services use the required `json-file` rotation, `restart: on-failure`, and `no-new-privileges`. The API drops all capabilities. A systemd unit `w2a.service` loads secrets and starts Qdrant, waits for it, then starts the API and Caddy, so boot order does not depend on Docker.

**Installing host files.** `make server-install REF=<commit>` has the server download that commit's `infra/host/` and `infra/deploy.json` from GitHub. Deployments do not update host files, so the deployment role cannot change what runs as root. Before the merge, `REF` is an approved commit on `spec/018`; uncommitted work under test is uploaded as an archive to a `transfer/` prefix in the state bucket.

### 5. Secrets (R5, R7)

Parameters: `/w2a/prod/anthropic-api-key` and `/w2a/prod/basic-auth-hash`, standard tier, encrypted with the AWS-managed `aws/ssm` key.

- `make secret-set-anthropic` reads the key with hidden input and passes it to `aws ssm put-parameter --cli-input-json file:///dev/stdin`, so it never appears in arguments.
- `make secret-set-password` runs `caddy hash-password` in the pinned Caddy container, which prompts without echo, and sends only the hash to SSM the same way. The username is fixed as `w2a`.
- At boot `w2a` writes `/run/w2a/api.env` (mode 600, root) for Compose `env_file`. It validates the hash against `^\$2[aby]\$\d\d\$[./A-Za-z0-9]{53}$` and renders the Caddyfile with the hash into `/run/w2a/caddy/Caddyfile` (mode 400).
- Caddy mounts that directory read-only. `persist_config off` keeps the hash out of Caddy's on-disk autosave. If the hash is missing or invalid, Caddy is not started.
- Rotation: set the new value, then `make server-restart`.

### 6. Caddy and HTTPS (R6, R7)

Image `caddy:2.11.9` pinned by digest (or a later 2.11 patch current at implementation). The implementer records the official reference for IP-certificate support. `w2a` fills the `<...>` values when rendering `infra/host/Caddyfile.tmpl`.

```caddyfile
{
	admin off
	persist_config off
	default_sni <public-host>
	servers {
		protocols h1 h2
	}
}

<public-host> {
	tls {
		issuer acme {
			profile shortlived
		}
	}
	basic_auth {
		w2a <hash>
	}
	@api path /v1/answer /health /ready
	handle @api {
		reverse_proxy 172.30.0.3:8000 {
			header_up -Authorization
			header_up -Forwarded
			header_up X-W2A-Client-IP {remote_host}
			transport http {
				response_header_timeout <proxy-timeout>s
			}
		}
	}
	handle {
		respond 404
	}
}
```

- `default_sni` is needed because clients send no SNI for an IP address and EC2 hides the public IP from the container. With no `trusted_proxies`, Caddy ignores client-supplied `X-Forwarded-For`, and `header_up` overwrites any `X-W2A-Client-IP`.
- The fallback (`"tls_mode": "sslip"` in `infra/deploy.json`) serves `<a-b-c-d>.sslip.io` with a plain `issuer acme`.
- Caddy's automatic HTTPS answers ACME challenges and redirects everything else on port 80.
- `proxy_timeout_s` = `request_s + 30`; a unit test compares it with `config/serving.yaml`.
- No access log is enabled. Caddy redacts `Authorization` in its error logs by default.
- Certificate check: `curl` without `-k` or `-f` against the public URL. `make server-start` polls this for up to 3 minutes and prints the expiry date.
- Early test: right after `terraform apply`, Caddy runs alone with the gate in place. A 401 over a verified connection passes. Repeat after stop/start. Three failed issuance attempts, or failure to recover after a restart, trigger the fallback.

### 7. Limits (R8)

**Config.** `LimitsConfig` in `serving/config.py`; `schema_version: Literal["1.2"]`. `daily_reset_timezone` must be a valid IANA zone. The `tzdata` package is added so zones resolve in slim images.

**Overrides.** `Settings` gains `limits_enabled: bool | None` (`W2A_LIMITS_ENABLED`) and `limits_store_path: str | None` (`W2A_LIMITS_STORE_PATH`). `resolve_limits(config, settings)` applies them in phase 1 and raises `ServingConfigurationError` when `app_env == "production"` and the result is disabled or the path differs.

**Counting.** In `post_answer`, inside `with holder.acquire()` and before `stack.service.answer`, the handler calls `limiter.admit(visitor)`. Being inside the lease means the shutdown 503 cannot follow a counted request. A refusal returns 429 through `error_response`; the existing `finally` frees the slot.

`RateLimiter.admit`, under one lock:

1. Compute today's date in the configured zone.
2. Drop this visitor's timestamps older than 60 s.
3. If the daily count has reached `daily_cap`, refuse with `daily_cap_reached` and `Retry-After` = seconds to the next midnight.
4. If the visitor has `per_visitor_per_minute` timestamps, refuse with `rate_limited` and `Retry-After` = seconds until the oldest expires.
5. Otherwise increment the daily count in SQLite, then record the timestamp.

`Retry-After` is rounded up and at least 1.

**Storage.** SQLite table `daily(day TEXT PRIMARY KEY, count INTEGER NOT NULL)`, updated in a `BEGIN IMMEDIATE` transaction that also deletes earlier days. Visitor timestamps stay in memory only, keyed by an HMAC-SHA256 of the address with a random per-process key. A daemon thread purges expired entries every 10 seconds, so an identifier lives at most about 70 seconds. An API restart clears visitor windows.

**Store failure.** A SQLite error propagates to the existing handler and becomes 500 `internal_error`, which also raises the 500 alert. If the store cannot be opened at startup, startup fails.

**Visitor address.** In production the API uses `X-W2A-Client-IP` only when the connection comes from `172.30.0.2` and the value is a valid IP. Otherwise it uses the connection's own address. `--no-proxy-headers` stops uvicorn rewriting that address.

**Internal status.** `GET /internal/limits` exists only when limits are enabled, is excluded from OpenAPI, and returns 404 to requests from the proxy address. It returns `{"enabled": true, "day", "count", "daily_cap", "per_visitor_per_minute"}`. `w2a limits` prints it.

**Spec 019.** Preferred: browsers call Caddy directly, and nothing changes. Alternative on the same server: the web container joins the bridge at its own fixed address, forwards `X-W2A-Client-IP`, and that address is added to the trusted set. A web server on another machine needs a new authenticated mechanism designed in Spec 019.

### 8. Releases and indexes (R9)

A **release** is a pair `(commit SHA, index generation)`. A generation is an id such as `g20270105t101500`, used as `QDRANT_COLLECTION_BASE`, giving its own collection and lexical file. `/srv/w2a/state/releases.json` holds `current` and `previous`, replaced atomically. Because image and index always move together, a restored index is always served with matching knowledge.

In-image check: `python -m way2australia_rag.serving.deploy_tools check-index` runs the startup lexical checks, opens the dense index and runs `open_bound_lexical`. It loads no model weights. Exit 0 compatible, 3 incompatible or missing, 2 Qdrant unreachable or other error.

`w2a index-build`:

1. Take the operations lock and pause alerts.
2. Stop the API and confirm its container is gone.
3. In one-off containers without the Anthropic key, run `ingestion.cli`, then `lexical.cli`, then `check-index` for a new generation. Any non-zero exit fails.
4. Start the API on the new generation and apply the strict readiness check.
5. On success, record the new release and delete generations no longer referenced. On failure, delete the new generation and restart the old release.

`w2a rollback` swaps `current` and `previous`. It serves as both the index rollback and the deployment rollback.

The operations lock is an exclusive `flock` on `/run/w2a/ops.lock`, shared by deploy, rollback, index build, restart and reboot.

### 9. Deployment (R10, R11)

**Workflow** `.github/workflows/deploy.yml`:

- Triggers: `workflow_run` (`workflows: [ci]`, `types: [completed]`, `branches: [main]`) and `workflow_dispatch` with optional input `sha`.
- Top-level `permissions: {}`. The `deploy` job has `concurrency: {group: deploy-production, cancel-in-progress: false}` and `timeout-minutes: 90`. Putting the group on that job keeps unrelated CI completions from displacing a queued deployment.
- Job `preflight` (`contents: read`, `actions: read`) has a job-level `if` requiring, for `workflow_run`: `conclusion == 'success'`, `event == 'push'`, `head_branch == 'main'`, `head_repository.full_name == 'justin-nicky/way2australia'`; for dispatch: `github.ref == 'refs/heads/main'`. It then runs `tools/deploy/preflight.py` from `main`, which rechecks those fields and confirms through the GitHub API that:
  - a successful `push` run of `ci.yml` on `main` exists for the SHA in this repository;
  - for an automatic run, the SHA is still the current head of `main` (`compare/main...<sha>` status `identical`). Otherwise the run stops before asking for approval, with the message `<sha> is no longer the head of main (<head>); not deploying. Use a manual run to deploy it on purpose.`;
  - for a manual run, the SHA is on `main` (status `identical` or `behind`), so an older commit can be chosen on purpose;
  - environment `production` has `justin-nicky` as its only required reviewer, `prevent_self_review` and `can_admins_bypass` false, and exactly one deployment branch policy, `main`. A missing field or a failed request fails the run.
- Job `deploy` needs `preflight`, uses `environment: production` and `permissions: {contents: read, id-token: write}`. For an automatic run it first repeats the head-of-`main` check with `git ls-remote`, because `main` may move while approval is pending. It then checks out the exact SHA, assumes the role, builds the image with `--provenance=false` and checks it unless that tag already exists, pushes it, and drives the server.

Role ARN, instance id and registry come from repository variables. Actions are limited to the pinned `actions/checkout` and `aws-actions/configure-aws-credentials`.

**OIDC probe.** An early task adds `.github/workflows/oidc-probe.yml`, triggered by pushes to `spec/018`, in a separate environment `oidc-probe`. It requests a token with audience `w2a-probe` and prints only `sub`, `aud`, `repository_id` and `repository_owner_id`. It runs when that task is approved and pushed. The next task writes the trust policy with `production` substituted and deletes the probe.

**Approval-settings probe.** Before the probe runs, Justin creates and configures the `production` environment. A second job in the same probe workflow, with exactly the preflight permissions (`contents: read`, `actions: read`), reads `GET /repos/justin-nicky/way2australia/environments/production` and its `/deployment-branch-policies` using the workflow's own `GITHUB_TOKEN`. It prints the reviewer, `prevent_self_review`, `can_admins_bypass` and the branch rule, and fails unless all four are present with the expected values. The result is recorded in `task-reviews.md`. If any of them cannot be read, work stops and Justin is given the options. The check is never skipped or weakened without his decision.

**Server side.** The workflow reads the instance state, starts it if stopped, and sends `w2a-deploy` with `Sha` (pattern `^[0-9a-f]{40}$`) and `RestoreStopped` (`true|false`). A final `if: always()` step stops the instance if it was stopped before.

`w2a deploy <sha>`:

1. Wait up to 10 minutes for the lock.
2. Pull the image and fetch models.
3. Run `check-index` with the new image against the current generation. Exit 2 aborts here, leaving the API untouched.
4. Pause alerts (skipped when `RestoreStopped`) and stop the API.
5. If incompatible or absent, build a new generation as in section 8. Automatic rebuild is chosen because the corpus is small (14 documents) and it also covers the first deployment.
6. Start the API and wait up to `startup_s + 60` seconds. The first 200 decides: `fake` must be false and none of the four startup degradations present. A container that exits fails at once.
7. Require `enabled: true` from `/internal/limits`.
8. Commit the release, resume alerts, and remove local images other than `current` and `previous`.

Redeploying the current SHA with a compatible index and healthy API succeeds without a restart.

**Before the merge,** `make server-bootstrap REF=<approved sha>` builds the image on Justin's machine, pushes it and runs the same `w2a deploy` over SSM.

### 10. Operations and alerts (R12)

| Alarm | Metric | Condition | Missing data |
|---|---|---|---|
| `w2a-api-down` | `W2A/ApiReady` | Minimum < 1, 3 of 3 one-minute periods | breaching |
| `w2a-status-check` | `AWS/EC2 StatusCheckFailed` | Maximum >= 1, 2 of 2 one-minute periods | notBreaching |
| `w2a-http-500` | `W2A/Http500` | Sum >= 1 in 300 s | notBreaching |
| `w2a-generation-stall` | `W2A/GenerationStall` | Minimum >= 1, 5 of 5 one-minute periods | notBreaching |

`w2a-monitor.timer` runs every minute and publishes `ApiReady` and `GenerationStall` (1 when `abandoned_generation` is listed or `abandoned_in_flight > 0`). `Http500` is a metric filter on `?"answer failed: request_id=" ?"request failed: request_id="`. Alarms are created with `actions_enabled = false` and `ignore_changes = [actions_enabled]`. The runbook has Justin run `make server-status` after any later apply.

**Logs.** R4 requires the `json-file` driver, which rules out Docker's `awslogs` driver. Two ways to ship those files were compared:

| | CloudWatch agent | Custom `w2a-logs` service |
|---|---|---|
| Delivery | AWS-maintained batching, retries, read positions and rotation handling | All of this written and tested here |
| Choosing the API's file | Docker names the file by container id, and a wildcard tails only the newest matching file by default, so the path must be set per container | Follows the container by name |
| Format in CloudWatch | Docker's wrapper `{"log": ..., "stream": ..., "time": ...}` around each line | The bare line |
| Footprint | One extra AWS package on the host | No extra package |

The **CloudWatch agent** is used. Its drawbacks are minor: `w2a` already creates every API container, so after creating one it writes that container's log path (`docker inspect --format '{{.LogPath}}'`) into the agent's config and restarts the agent. The wrapper does not affect the `Http500` filter, whose terms contain no quotes. In return there is no custom delivery code behind the 500 alert.

The installer fetches a pinned version of the agent `.deb` from AWS. Its config (`infra/host/cloudwatch-agent.json.tmpl`) collects logs only, into `/w2a/api`, with `timestamp_format` `%Y-%m-%dT%H:%M:%S.%f` and `timezone` `UTC`. Retention stays in Terraform. The implementation task confirms on the server that lines arrive after a deployment and that a sample error line increments `Http500`.

**Pausing.** `pause(deadline)` first creates three one-time EventBridge Scheduler schedules in group `w2a`, then disables actions on `w2a-api-down`. The schedules run outside the server:

1. at the deadline, `EnableAlarmActions` for all four alarms;
2. one minute later, `SetAlarmState` OK on `w2a-api-down`;
3. two minutes later, `SetAlarmState` ALARM on `w2a-api-down`.

Steps 2 and 3 guarantee a notification even if the alarm was already in ALARM.

**Resuming.** Publish `ApiReady=1`, set the alarm to OK, enable actions, delete the schedules. On a failed operation, enable actions, force the OK-to-ALARM transition, and delete the schedules.

| Operation | Pause limit |
|---|---|
| `server-start`, restart, rollback, reboot | 10 min + `startup_s + 60` |
| deploy, index build | 45 min + 2 × (`startup_s + 60`) |

Each operation enforces its own timeout inside that limit, with index builds capped at 30 minutes. The three schedules have fixed names and are replaced on each pause.

**Alerts at boot.** A normal boot never re-enables alerts. `w2a.service` leaves alarm state exactly as it found it. This covers a deployment that starts a stopped server and a start from the AWS console. After a boot, alerts are resumed only by `make server-start` or by `w2a.service` finding the pending security-reboot marker. That marker is stored on disk with its deadline and is removed when used. `make server-stop` and `make server-start` also remove any leftover marker. To keep a console start from re-enabling alerts indirectly, deploy, rollback, restart and index build pause and resume alerts only if `w2a-api-down` actions were enabled when the operation began. `make server-start` also works on an already running server. The runbook uses it to enable alerts after first setup, and notes that a server started from the console after a deliberate stop runs without alerts until it is used.

**Operator commands** (`tools/deploy/server.py`, using Justin's AWS profile):

- `make server-stop`: delete pending schedules, disable all four alarms, stop the instance.
- `make server-start`: create the fail-safe schedules, start the instance, wait for `/ready` 200 through SSM, resume all alarms, report certificate status. Remote steps use `AWS-RunShellScript`, available only to Justin's own credentials.
- `make server-status`, `server-restart`, `server-rollback`, `server-index-build`, `server-shell`.

**Security updates.** `unattended-upgrades` installs Ubuntu security updates daily with `Automatic-Reboot "false"`. `needrestart` is set to list services only, so updates do not restart Docker unannounced. Docker comes from Ubuntu's `docker.io` and `docker-compose-v2` packages. `w2a-reboot.timer` fires every 15 minutes between 03:00 and 04:00 IST. If `/var/run/reboot-required` exists, alerts are active, and the lock is free, it pauses alerts, records a pending marker and reboots. After boot `w2a.service` waits for readiness and resumes. A stop/start also applies pending updates.

## Data flow

**Answer request:** Caddy authenticates → replaces forwarding headers → API checks size, shape, readiness, slot, query and `lote` → leases the stack → counts against limits → existing retrieval and generation.

**Deployment:** push to `main` → CI → preflight → approval → ECR → SSM → `w2a deploy`.

## Interfaces / models

```yaml
# config/serving.yaml
schema_version: "1.2"
limits:
  enabled: false
  per_visitor_per_minute: 5
  daily_cap: 200
  daily_reset_timezone: Asia/Kolkata
  store_path: .local/rate-limit.sqlite
```

```json
{
  "instance_type": "<from T1>",
  "cpu_credits": "<standard|unlimited>",
  "startup_s": 0,
  "proxy_timeout_s": 0,
  "tls_mode": "ip"
}
```

```python
class RateLimiter:
    def admit(self, visitor: str) -> Refusal | None: ...
    def today(self) -> tuple[str, int]: ...

@dataclass(frozen=True)
class Refusal:
    error: Literal["rate_limited", "daily_cap_reached"]
    retry_after_s: int
```

`create_app` gains optional test seams for the limits clock and for opening the store, so production-mode tests need not write to `/var/lib`. Existing tests that build serving config inline are updated for schema 1.2. `w2a` is standard-library Python that calls the `aws` and `docker` CLIs through one injectable runner. Its output is limited to step names, SHAs, generation ids and reason codes.

## Error and failure behavior

| Failure | Outcome |
|---|---|
| Pull, model fetch or Qdrant check fails | Deployment aborts; running API untouched |
| New release fails readiness or limits check | Old release restarted and checked; exit non-zero |
| First deployment fails | API left stopped, no release recorded, alerts fire if they were enabled beforehand |
| Rollback also fails | Old release left in place for inspection; alerts fire |
| `w2a` killed or server hangs mid-operation | Fail-safe schedules re-enable alerts and notify; `releases.json` still names the last good release |
| Workflow cancelled on a previously stopped server | `always()` step stops it; if the runner itself dies, the server may keep running with alerts off, which the runbook covers |
| Anthropic key missing at boot | API not started |
| Lock busy | Deploy waits 10 minutes then fails; operator commands fail at once; reboot retries at the next tick |
| CloudWatch unreachable | Monitor logs and retries next minute; silence raises the alarm |

## Security / authorization

**Deployment role** `w2a-deploy`. Trust: `token.actions.githubusercontent.com`, `aud = sts.amazonaws.com`, exact `sub`.

| Actions | Resource |
|---|---|
| `ecr:BatchCheckLayerAvailability`, `InitiateLayerUpload`, `UploadLayerPart`, `CompleteLayerUpload`, `PutImage`, `DescribeImages` | `w2a-api` repository |
| `ssm:SendCommand` | `w2a-deploy` document and the one instance |
| `ec2:StartInstances`, `ec2:StopInstances` | the one instance |
| `ecr:GetAuthorizationToken` | `*` (not restrictable) |
| `ec2:DescribeInstances` | `*` (not restrictable), limited to `ap-south-1` |
| `ssm:GetCommandInvocation` | `*` (not restrictable) |

It has no alarm permissions, because `w2a` handles pausing on the host.

**Server role** `w2a-server`:

- SSM agent and Session Manager actions from `AmazonSSMManagedInstanceCore`, **without** its `ssm:GetParameter*` grant, plus an explicit deny on reading any other parameter;
- `ssm:GetParameter` on the two parameters;
- pull from `w2a-api`;
- `logs:CreateLogStream`, `logs:PutLogEvents` and `logs:DescribeLogStreams` on `/w2a/api` for the CloudWatch agent; `cloudwatch:PutMetricData` in namespace `W2A`;
- `DescribeAlarms`, `EnableAlarmActions`, `DisableAlarmActions`, `SetAlarmState` on the four alarms;
- create, get and delete schedules in group `w2a`, and `iam:PassRole` for the scheduler role only.

**Scheduler role:** `EnableAlarmActions` and `SetAlarmState` on the four alarms.

**Residual risk.** The API container must hold the Anthropic key, so a malicious image that Justin approved could read that key. It cannot obtain the server role (hop limit 1), the password hash, or root on the host. The approval step and review of `main` are the control.

Retrieval authorization is untouched: indexing and serving use the existing guest/public path.

## Observability

- A 429 writes one line `{"event": "limited", "request_id", "error"}` with no address.
- Uvicorn access logs are off in production.
- `w2a` logs to the systemd journal, capped at 100 MB.
- The runbook's Anthropic section follows R13 and explains that `error=GeneratorConfigurationError` in the logs after a 500 alert points to the spend limit, balance or key.

## Testing / evaluation strategy

- **Unit (`make verify`):** limits config and overrides; limiter boundaries, midnight reset, persistence, concurrency, purge and store failure; route tests for 413, 422, each 503 and 429; spoofed headers; benchmark arithmetic and recommendation; each content rule; `w2a` flows with a fake runner; preflight cases.
- **Specific cases:** an automatic run for a commit behind the head of `main` stops with the message, while a manual run for the same commit proceeds; preflight fails when any approval setting is missing or unreadable; a normal boot with alerts disabled makes no call that enables them, including a following deployment with `RestoreStopped`; a boot with the pending reboot marker does resume them.
- **Contract (`make verify`):** `deploy.yml` rules, each with a mutation that must fail; Compose ports, images, logging and environment; Caddyfile gate and timeout; IAM scoping and alarm settings read from the Terraform files.
- **Integration:** `check-index` against live Qdrant with the fake embedder, for compatible, stale and missing indexes.
- **Manual, recorded:** `make image-build image-check`, `make infra-check`, `caddy validate`, `actionlint`.

**Live check.** The runbook gives exact commands. About 10 paid questions are expected, under $0.25 at the configured prices.

- Refusal: a question such as "What will the weather be in Paris tomorrow?".
- 429: six short valid questions in a row; if a 503 `busy` intervenes, retry. If T1 shows the server cannot accept six questions within a minute, this step is brought back to Justin with the T1 results.
- 503: run `make server-restart` and send one valid question while `/ready` reports `starting`.
- Alerts off: wait 10 minutes after stopping. For the silent and API-down cases, stop `w2a-monitor.timer` or the API container from `make server-shell`.
- Deployment: the bootstrap image is the previous release and the early-merge commit is deployed. Confirm no email after 5 minutes and that `make server-status` shows alerts enabled.
- 500 path: `aws logs test-metric-filter` against a sample line in Docker's wrapper format, then `aws cloudwatch set-alarm-state` on `w2a-http-500` to prove delivery.

## Phase 2 compatibility / migration

- Spec 019 removes the `basic_auth` block from the template and can add a hostname.
- Knowledge still enters only through `LocalDocumentRepository`; an S3 repository would not change releases or deployment.
- Limits and slots assume one process on one server.

## Alternatives / deferred decisions

- **Deferred to T1:** instance type, credit mode, slots, depth, caps, `startup_s`.
- **Longer alert window:** rejected in favour of pausing.
- **Refusing deployments that need a new index:** rejected because it would need a manual step for every knowledge change.
- **Host networking:** rejected because containers could reach instance metadata.
- **`awslogs` driver:** incompatible with the required `json-file` rotation.
- **Visitor windows in SQLite:** rejected to keep identifiers off disk.

## As-built notes

Recorded in T2 (2026-12-30) after Justin's T1 decision (D129). These notes take precedence over the approved text above where they differ.

- **§1 Benchmark outcome:** `t3a.large` measured rerank p95 61.8 s at depth 20, so the riskiest assumption failed and the stop rule applied (one-slot `rerank_cap_s` 78.5). Depths 10 and 5 (p95 31.8 s and 15.5 s) could not be evaluated because `make eval-retrieval` requires depth 17. Justin chose to turn reranking off. T2 therefore changes `config/retrieval.yaml` although depth is unchanged: `rerank.enabled: false`, with depth 20, model and revision kept. `config/serving.yaml` has `max_in_flight` 4, `embed_cap_s` 4.5 (from embed p95 0.673 s), `rerank_cap_s` 6.0 (inactive), `retrieval_s` 14 and `request_s` 50. `infra/deploy.json` has `t3a.large`, `unlimited`, `startup_s` 61 (measured with reranking on, rounded up), `proxy_timeout_s` 80 and `tls_mode` `ip`. `test_cli_unchanged.py` runs on a copy of the retrieval config with `rerank.enabled: true`, and other tests of reranked behavior opt in locally.
- **§2 Image and models:** while `rerank.enabled` is false, `fetch-models` downloads only the pinned embedding model and skips the reranker. The `--extra reranker` package may stay in the image.
- **Live check, 429:** send six short valid questions as two waves of three parallel questions, both waves within 60 seconds. Each wave fits inside the four slots. If a 503 `busy` intervenes, retry that question.
