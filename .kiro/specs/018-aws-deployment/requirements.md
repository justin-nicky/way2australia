# 018 — AWS Deployment Requirements

Status: approved (2026-12-29)

## Goal

Run the existing Way2Australia HTTP API on **one** low-cost Amazon EC2 server in Mumbai (`ap-south-1`), deploy it from `main` after Justin's approval click, and keep it password-protected until Spec 019 (the web page). This is roadmap item 14.

The API answers questions about NAATI CCL preparation from approved public knowledge. It retrieves passages with hybrid search (Qdrant vectors from the BGE-M3 embedding model plus BM25 keyword search in a SQLite file), reranks them with `bge-reranker-v2-m3`, and asks Claude through the direct Anthropic API to write a cited answer.

This spec delivers:

- a CPU benchmark on real EC2, run first, that decides the server size and the serving time limits;
- a CPU-only container image, with model files kept on the server disk;
- Terraform for one server, its network, image store, permissions, logs and alerts;
- HTTPS on a fixed IP address through the Caddy reverse proxy, with a password gate;
- a per-visitor rate limit and a daily cap that survives restarts;
- one command that builds and checks the search indexes, plus a rollback;
- a deployment workflow that needs Justin's approval, checks readiness and rolls back on failure;
- start/stop commands, budget and health alerts, and an operations runbook;
- an approved privacy notice draft in English and Malayalam;
- a live check run by Justin.

### Repository baseline (checked 2026-12-29 on `main` `62155c4`)

- **Repository:** `github.com/justin-nicky/way2australia`, public. Specs 001–017 are merged. There is no Dockerfile, no `infra/` directory (reserved in `docs/project/ARCHITECTURE.md`) and no deployment workflow.
- **HTTP API (`apps/api/src/way2australia_api/`):** `GET /health`, `GET /ready` and `POST /v1/answer`. `AnswerContract` 1.0 (`contract.py`, D096) defines the 200 body. Error bodies are `{request_id, error, ...}` (`errors.py`): 413 for an oversized body, 422 for invalid input, 503 `busy` or `not_ready` with `Retry-After`, and 500 `internal_error`.
- **Request order (`api/answer.py`):** body size (413) and JSON shape (422) are checked first. The handler then checks readiness (503), takes a slot (503 `busy`), checks the query and `lote` (422), leases the serving stack (503 `not_ready` during shutdown) and calls `AnswerService`. Any uncaught error becomes 500 and is logged as `answer failed: request_id=... error=<class>`.
- **Settings (`config.py`):** `APP_ENV` accepts `development` (default), `staging` and `production`; `API_HOST` defaults to `0.0.0.0`; `W2A_API_FAKE` replaces the embedder, reranker and generator together with fakes (D101).
- **Startup and readiness (D098, D105):** phase 1 loads configuration, prompts and the lexical file and stops the process on failure. Phase 2 loads the models in the background. `GET /ready` returns 503 while `starting` or `failed`, and 200 for `ok` or `degraded`. A start with Qdrant or the embedding model unavailable (`dense_circuit_open`) or with the reranker skipped (`rerank_skipped`) is `degraded` and still 200. `abandoned_in_flight` appears only when above 0, together with the reason `abandoned_generation`.
- **Serving limits (`config/serving.yaml`, schema `1.1`, D104):** `max_in_flight: 4`, `request_s: 45`, `retrieval_s: 11`, `embed_cap_s: 2.0`, `rerank_cap_s: 6.0`, `min_generation_s: 2`. The loader (`packages/rag/src/way2australia_rag/serving/config.py`) allows at most 600, 120, 30 and 60 seconds for `request_s`, `retrieval_s`, `embed_cap_s` and `rerank_cap_s`. Rules: `cap = round_up_to_0.5 s(max_in_flight × p95 × 1.25 + 1.0 s)`; `retrieval_s >= 3 + embed_cap_s + rerank_cap_s`; `request_s >= retrieval_s + 30 + 2`. The current caps come from an Apple GPU (`mps:0`). Only the server reads this file.
- **Retrieval and models:** `config/retrieval.yaml` has reranking on at `depth: 20` (`BAAI/bge-reranker-v2-m3` @ `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`). D079 measured quality only at depths 20 and 50. `config/ingestion.yaml` pins `BAAI/bge-m3` @ `5617a9f61b028005a4858fdac845db406aefb181` and `index_version: idx-v2`. `config/generation.yaml` uses `top_k: 5`, which may not exceed `rerank.depth`.
- **Indexes:** `make ingest` builds the Qdrant collection `<QDRANT_COLLECTION_BASE>-<index_version>`; `make index-lexical` builds the BM25 file (location set by `W2A_LEXICAL_INDEX_DIR`). Startup refuses a lexical file that does not match the knowledge and configuration. `LocalDocumentRepository` needs `knowledge/public/`, `knowledge/manifest/document_manifest.jsonl` and `knowledge/schemas/document_metadata.schema.json`.
- **Generation:** `default_generator: anthropic`, `claude-sonnet-5-5`, prompt `answer` v1, 30 s deadline (D117, D122). `PromptRegistry` needs every listed prompt and `config/language_registry.json` at startup. Stalls are reduced but still happen (D118). `generation/claude.py` retries 408, 429, 500, 502, 503, 504 and 529 and then serves `evidence_only`; 400, 401, 403, 404 and 413 are configuration errors and 402 is re-raised, and both end as HTTP 500.
- **Logging (D097):** no question text, question hash, answer text, evidence text or keys.
- **Dependencies and CI:** `uv.lock` pulls CUDA packages for PyTorch on Linux. Qdrant is `qdrant/qdrant:v1.19.2` in `docker-compose.yml` and CI. `.github/workflows/ci.yml` is secret-free and read-only (D113) and is guarded by `tests/test_ci_workflow.py`. `make verify` needs no Docker, network, keys or models (D115).
- **Content:** `sources/raw/owner_approved_faq_and_guidelines.md` and `sources/raw/website_snapshot_extracted.txt` are tracked. `docs/knowledge/CONTENT_BOUNDARIES.md` excludes paid libraries, mock-pool content and hidden answers. The approved document `business_006_mock_assessments.md` describes mock assessments and is allowed.

## Dependencies

- Specs 013–014 (API, readiness, slots, caps), Spec 016 (CI) and Spec 017 (Anthropic as production provider, stall reporting).
- Justin provides a paid AWS account ($140 in credits, expiring 2027-03-10), admin access to the GitHub repository, and an Anthropic Console account.
- **Justin alone** runs the benchmark, `terraform plan` and `apply`, GitHub environment setup, secret entry, deployment approvals and the live check. Agents prepare commands and never change AWS resources, make paid API calls or handle keys and passwords.
- Official references, checked 2026-12-29:
  - GitHub environments and required reviewers: https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments
  - GitHub OIDC: https://docs.github.com/en/actions/reference/security/oidc and https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws
  - Let's Encrypt IP certificates: https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability and https://letsencrypt.org/docs/profiles/
  - Caddy TLS: https://caddyserver.com/docs/caddyfile/directives/tls
  - EC2 burst credits: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-credits-baseline-concepts.html and https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-unlimited-mode-concepts.html
  - AWS prices: https://calculator.aws/, https://aws.amazon.com/ec2/pricing/on-demand/, https://aws.amazon.com/ebs/pricing/, https://aws.amazon.com/vpc/pricing/
  - Anthropic: https://platform.claude.com/docs/en/api/rate-limits, https://platform.claude.com/docs/en/api/errors, https://platform.claude.com/docs/en/manage-claude/workspaces, https://platform.claude.com/docs/en/manage-claude/api-keys
  - Terraform S3 backend: https://developer.hashicorp.com/terraform/language/backend/s3

## Decisions resolved before drafting

Approved by Justin on 2026-12-29 in the Decision Brief and its revisions:

- **Budget and speed:** about $35/month for the server; speed is not a priority. The server is stopped when unused until the link is shared.
- **Reranking:** stays on, on CPU. Slower inference is handled by raising time limits with the D104 rule. Raising the 60 s ceiling on `rerank_cap_s` or turning reranking off needs Justin's approval.
- **Benchmark first:** T1 runs on real EC2 before any other work, and Justin chooses the settings.
- **Runtime:** one Ubuntu EC2 server with Docker Compose, a 40 GB gp3 disk, `qdrant/qdrant:v1.19.2`, SSM access without SSH, and model files on disk.
- **HTTPS:** Caddy with a Let's Encrypt certificate for a fixed Elastic IP; `sslip.io` is the fallback. CloudFront was rejected because its 120 s origin timeout could be too short.
- **Terraform state:** private, encrypted, versioned S3 bucket in `ap-south-1` with native locking.
- **Deployment:** only exact `main` commits of this repository that passed CI on a push, and never without Justin's approval click. If the approval environment is unavailable, work stops.
- **Contract:** HTTP 401 and 429 are added; contract 1.0 is unchanged. A new decision adds this to D096.
- **Limits:** 5 questions per minute per visitor and 200 per day, counted only for valid questions that got a slot, reset at midnight India time, off locally and enforced in production.
- **Password hash:** the bcrypt hash lives in one SSM SecureString and is installed on the server at boot. The plain password is never stored.
- **Anthropic limits:** a separate $35/month limit for the live server. Today's HTTP 500 behaviour stays, with an email alert on 500 errors.
- **Alerts:** email through SNS; AWS budget $45 at 80% and 100% before credits; 30-day logs. Alerts are quiet after a deliberate stop and during planned restarts, and fire for a frozen or silent running server.
- **Public repository:** the two tracked raw sources may stay public. Training documents, mock-pool documents and secrets must never be committed or exposed.
- **Evaluation:** `make eval-generation` stays out of CI and deployment because it is paid (D113).
- **Prompt:** v1 stays live; prompt v4 is deferred.

---

## R1 — CPU benchmark on real EC2 (gate)

The first task measures how the real models perform on EC2 CPUs. No other task starts until Justin has chosen the settings.

### Acceptance criteria

- An agent prepares the commands and a benchmark script; Justin runs them. The benchmark uses the real embedding model, reranker and Qdrant `v1.19.2` on CPU, makes no Anthropic calls and needs no Anthropic key. It may use a temporary setup on a temporary server, which is removed afterwards. Production code gains no way to mix real models with a fake generator (D101).
- The first server is `t3a.large` (2 vCPU, 8 GB, x86) with 4 GB of swap. If it swaps regularly, a 16 GB x86 size is also tested. `design.md` defines "regularly".
- Measurements are taken without the current 2 s and 6 s caps cutting them off, and record:
  - peak memory and swap use at startup and under load, including Qdrant;
  - startup time until `/ready` returns 200;
  - embed and rerank p50 and p95 at rerank depths 20, 10 and 5;
  - disk used by the models and indexes.
- The run is long enough to show steady speed beyond the initial CPU burst. It records the CPU credit mode (`standard` or `unlimited`) and any extra CPU charges. `design.md` fixes the duration and sample count, and how the measurements support a choice between the two modes.
- `design.md` sets out how to recommend `standard` or `unlimited` from T1's cost figures. The T1 report applies that and gives one recommendation.
- The report gives, for each depth and for candidate slot counts including 1, the D104-derived `embed_cap_s`, `rerank_cap_s`, `retrieval_s` and `request_s`, and marks any value above its ceiling.
- **Stop rule:** if at depth 20 even one slot needs `rerank_cap_s` above 60, or another derived value above its ceiling, work stops and Justin receives the options, including the results for depths 10 and 5. No ceiling is raised and reranking is not turned off without his approval.
- Justin chooses the server size, CPU credit mode, `max_in_flight`, rerank depth, `rerank_cap_s` and `request_s`. The remaining budget values follow the D104 rules. Terraform sets the production server to the chosen credit mode.
- Depth 20 remains the default. Before a lower depth is adopted, Justin sees retrieval-quality results for that depth against depth 20 from the free `make eval-retrieval`.
- The chosen values are written to the committed configuration, which local and production serving share. Tests that pin the old values are updated. Results and choices are recorded in `task-reviews.md`.

## R2 — Container image and model files

### Acceptance criteria

- The image runs the API on x86 Linux with CPU-only PyTorch and contains no CUDA or NVIDIA packages. Dependency versions are pinned. Local development on macOS keeps working.
- The image contains everything startup needs: application code, runtime configuration, every prompt listed in `config/prompts/registry.yaml`, `config/language_registry.json`, and the approved knowledge with its manifest and schema.
- The image excludes `.env` files, secrets, `evaluation/`, `tests/` and security fixtures, `sources/`, `experiments/`, `docs/`, `.git` and model weights.
- Models are downloaded once to the server disk at exactly the revisions pinned in configuration, and are reused across restarts and deployments. A missing model is fetched by a documented step.
- The API runs as a single process, so slots and limits are counted in one place.
- An automated check of a built image verifies the included and excluded content and the CPU-only PyTorch.

## R3 — Content check for commits and the image

### Acceptance criteria

- A deterministic check fails when the repository or the built image contains training or mock-pool documents as excluded by `docs/knowledge/CONTENT_BOUNDARIES.md`.
- The two tracked `sources/raw/` files pass in the repository. Approved `knowledge/public/` documents pass in both, including `business_006_mock_assessments.md`, so the check does not rely on the word "mock" alone.
- The repository check runs in CI on every push without secrets or models. The image check runs before an image is pushed to ECR.
- Each rule has a failing control. `design.md` defines the rules and states what they cannot detect. A check that runs in CI after a push cannot remove a file already pushed to the public repository; the runbook says so.

## R4 — Infrastructure

### Acceptance criteria

- Terraform under `infra/` defines one Ubuntu EC2 server of the chosen size in `ap-south-1`, a 40 GB gp3 disk (changed only if R1 shows it is too small), a fixed Elastic IP, one private ECR repository, IAM roles, networking, logs, alerts and the budget.
- Docker Compose runs Caddy, the API and `qdrant/qdrant:v1.19.2`. Only ports 80 and 443 are open to the internet. The API and Qdrant are reachable only from the server itself. The existing local `docker-compose.yml` is unchanged.
- There is no SSH port and no SSH key. Operators use AWS Systems Manager (SSM).
- The server can reach `api.anthropic.com`, ECR, SSM, CloudWatch, Let's Encrypt and the model download host.
- Models, indexes, the limits store and Caddy's certificate data persist on the disk across restarts, stop/start and deployments. Services come back by themselves after the server boots.
- Each container rotates its logs with `json-file`, `max-size: 10m`, `max-file: 3`.
- ECR deletes untagged images after 1 day and keeps the 10 most recent tagged images.
- Terraform state is in an S3 bucket in `ap-south-1` using native S3 locking (`use_lockfile`). The bucket is private, encrypted and versioned, with public access blocked. A one-time documented step creates it.
- State and committed files hold no secret values. The alert email address is supplied outside Git.
- `terraform fmt` and `terraform validate` pass. Only Justin runs `plan` and `apply`.
- Before the first `apply`, Justin confirms monthly costs in the AWS Pricing Calculator for continuous running and while stopped, covering compute, extra CPU charges, disk, public IPv4, ECR, logs and traffic. The figures are recorded in `task-reviews.md`.

## R5 — Secrets

### Acceptance criteria

- The Anthropic key and the bcrypt password hash are each stored as an SSM Parameter Store SecureString, created by Justin outside Terraform.
- Among the roles this spec creates, only the server role can read them, and that role can read no other parameters. The deployment role cannot read them, directly or through the command it is allowed to run.
- The server loads both at boot. The API receives the key as `ANTHROPIC_API_KEY`, and the existing credential rules (D086) still apply.
- Neither value appears in Git, GitHub, the image, Terraform state, logs, SSM command output or process arguments.
- The runbook explains how to create, rotate and revoke each secret.

## R6 — HTTPS endpoint

### Acceptance criteria

- The API is served at `https://<elastic-ip>/` with a publicly trusted Let's Encrypt certificate for that IP address (`shortlived` profile, valid 160 hours), renewed automatically by Caddy.
- The Caddy version is pinned, and official Caddy documentation or release notes confirming its support are recorded. Caddy marks its ACME `profile` option experimental, so upgrades are deliberate.
- Port 80 serves only certificate validation and redirects to HTTPS. Credentials are never accepted over plain HTTP.
- The proxy waits longer than the chosen `request_s`, and a test fails if it does not.
- HTTPS is proven on the real server soon after it exists, including after a stop and start. The start command reports when a valid certificate is being served, which covers a certificate that expired while the server was stopped.
- If IP certificates do not work reliably, the fallback is Caddy with a standard Let's Encrypt certificate for `<a-b-c-d>.sslip.io`. The switch and its reason are recorded.

## R7 — Password gate

### Acceptance criteria

- Until Spec 019, every public HTTPS request needs HTTP Basic Auth at Caddy. Missing or wrong credentials get 401 and never reach the API.
- `/health` and `/ready` remain available on the server without a password for deployment and monitoring.
- Justin generates a bcrypt hash locally and stores only the hash in the one SSM SecureString. That parameter is the single lasting copy.
- At every boot the server installs the hash from SSM into a restricted runtime location that only Caddy's configuration uses. A rebuilt server therefore gets the same password without re-entry.
- The plain password is never stored anywhere: not in SSM, Git, the image, logs, Terraform state, files or shell history.
- If the hash is missing or invalid, Caddy does not serve the API.
- Removing the gate in Spec 019 requires only a proxy configuration change.

## R8 — Rate limit and daily cap

### Acceptance criteria

- `config/serving.yaml` becomes schema `1.2` (1.1 is refused) with a `limits` block: `enabled: false`, `per_visitor_per_minute: 5` (1–60), `daily_cap: 200` (1–10000), `daily_reset_timezone: Asia/Kolkata`, `store_path: .local/rate-limit.sqlite`.
- With limits off, local use, tests and CI behave as before and no store is created.
- **One production mechanism:** the API container's Compose environment sets `APP_ENV=production`, `W2A_LIMITS_ENABLED=true` and `W2A_LIMITS_STORE_PATH=/var/lib/way2australia/rate-limit.sqlite`. These two variables are the only overrides of `limits`.
- With `APP_ENV=production`, the API refuses to start unless limits are enabled and the store path is `/var/lib/way2australia/rate-limit.sqlite`.
- A question counts once toward both limits only after it passes all input checks, holds a slot and is accepted for processing, whether or not it reaches Anthropic. Responses 413, 422 and 503 (`busy`, `not_ready`, including the shutdown case) are not counted. A refused 429 counts toward neither limit and frees its slot.
- Over a limit, the API returns 429 with `{"request_id", "error": "rate_limited" | "daily_cap_reached"}`, `X-Request-ID` and `Retry-After` in seconds.
- The daily count is shared by all visitors, resets at midnight in `Asia/Kolkata`, and survives API restarts, deployments, rollbacks and stop/start. Concurrent requests cannot exceed either limit.
- If the limits store fails while limits are on, the API does not process unlimited questions. `design.md` defines the response using an existing error.
- The visitor is identified by the address Caddy observed. The API trusts a forwarded address only from Caddy, and Caddy discards forwarding headers sent by clients.
- Stored visitor identifiers are kept only as long as the one-minute window needs and are then deleted. The daily count holds no visitor identifier. The API's logs gain no visitor address.
- An operator on the server can read today's count.
- `AnswerContract` 1.0 and the existing error bodies are unchanged.
- Deterministic tests with a controllable clock cover each rule above.
- `design.md` records the rule for Spec 019: browsers keep calling Caddy directly, or a web server on the same machine forwards the visitor address in a header trusted only from that machine. A web server elsewhere would need Spec 019 to add an authenticated way to pass the address.

## R9 — Index build, check and rollback

### Acceptance criteria

- One command builds the Qdrant collection and the BM25 file from the approved knowledge in the image and checks that both are valid and match.
- The command stops the API before loading the embedding model and starts it afterwards, so two copies of the model are never loaded together.
- The previous collection and BM25 file are kept until the new pair is checked and the API is ready on it. A failed build restores the previous pair.
- A rollback command restores the previous pair. The knowledge and configuration served with a restored pair always match it, including when the rebuild followed a knowledge change.
- Index commands and deployments cannot run at the same time.
- Indexing uses the existing ingestion path, so only approved public knowledge is indexed and retrieval authorization is unchanged.

## R10 — Deployment trigger, approval and access

### Acceptance criteria

- Deployment lives in a separate `.github/workflows/deploy.yml`. `ci.yml` stays secret-free, read-only and free of image builds.
- An automatic run proceeds only if the finished CI run succeeded, was triggered by a `push`, ran on branch `main`, and came from `justin-nicky/way2australia` itself. Pull requests and forks are refused, including a fork branch named `main`. The run builds and deploys exactly that commit.
- A manually started run is allowed only from `main`, for a `main` commit of this repository whose push CI run succeeded, and needs the same approval.
- Every job that can reach AWS uses one GitHub environment that allows only `main` and requires Justin's approval. "Prevent self-review" is off and administrator bypass is disabled. The environment is configured before the workflow can run, because GitHub would otherwise create it unprotected.
- If that environment or its protection is unavailable, work stops for Justin's decision. No path deploys without approval.
- AWS access uses GitHub OIDC with short-lived credentials. The trust policy accepts only that environment of this repository. Before the policy is written, the subject format is confirmed from a real token, since GitHub issues either `repo:OWNER/REPO:environment:NAME` or `repo:OWNER@ID/REPO@ID:environment:NAME`. Any probe used for this has no AWS access, reveals only non-secret claims, is removed afterwards, and does not open the production environment to other branches.
- The deployment role may only push to the one ECR repository, run the one predefined deployment command on the one server, and start and stop that server. It may also pause and resume this server's alarms if R12 needs that. Actions AWS cannot restrict to one resource (such as obtaining an ECR login) are listed individually in `design.md` and kept to the minimum.
- Only one deployment runs at a time, using one concurrency group with `cancel-in-progress: false`.
- Actions are pinned to commit SHAs, jobs have timeouts, and workflow permissions are minimal. `actionlint` passes.
- A contract test in `make verify` covers each trigger, approval, OIDC and concurrency rule, with a failing control for each.

## R11 — Deployment, readiness and rollback

### Acceptance criteria

- The image is tagged with the commit SHA, pushed to ECR, and started on the server through SSM.
- The deployment waits for `/ready` up to the startup time measured in R1 plus 60 seconds. Success requires HTTP 200, `fake: false`, and none of the startup degradations `dense_circuit_open`, `dense_circuit_half_open`, `rerank_skipped` or `dense_reopen_refused`.
- After startup, a separate check confirms that the running API has limits enabled, and fails the deployment otherwise. This check adds nothing to the public contract.
- On failure the previous image is restored and checked for readiness, and the workflow run fails. The previous image stays available on the server for this. `design.md` defines the outcome when there is no previous image or the rollback also fails.
- If the new commit's knowledge or configuration does not match the live index, the deployment follows one defined path chosen in `design.md`: it rebuilds the index through R9, or refuses before stopping the running API. A rollback always restores a matching image and index.
- If the server was stopped, the approved deployment starts it, deploys, and stops it again, on success and on failure.
- An operator can roll back to the previous image with a documented command.

## R12 — Operations and alerts

### Acceptance criteria

- Documented start and stop commands control the server. All alerts go by email through SNS.
- An AWS monthly budget of $45 alerts at 80% and 100% of actual cost, excluding credits.
- API logs go to CloudWatch Logs with 30-day retention. D097 applies to every log this spec adds. Caddy logs never contain request bodies or `Authorization` headers.
- **API down and silent server:** once a minute a check on the server reads `/ready` and publishes `ApiReady` = 1 for HTTP 200 (`ok` or `degraded`) and 0 otherwise. The alarm fires after 3 consecutive minutes of 0 or missing readings.
- **AWS health check:** `StatusCheckFailed` >= 1 for 2 minutes fires; missing data does not.
- **Server errors:** one or more HTTP 500 responses from the API within 5 minutes fires. The metric uses only the status or the existing error log line.
- **Anthropic stalls:** `abandoned_generation` or `abandoned_in_flight` present continuously for 5 minutes fires.
- **Deliberate stop:** the stop command disables alarm actions before stopping the server. The start command enables them after `/ready` passes.
- **Planned restarts:** deployments, rollbacks, index builds, index rollbacks and reboots for security updates pause the API-down and silent-server alerts before stopping the API and resume them once `/ready` passes. The 3-minute window is unchanged.
- **Security updates:** the server installs operating-system security updates automatically. Any reboot they need follows the planned-restart rules above and the fail-safe below. `design.md` defines when such a reboot may happen and how it avoids overlapping a deployment or index command.
- **Fail-safe:** if a start or planned restart on a server meant to be running fails to reach readiness, or is abandoned, the alerts are resumed within a bounded time set in `design.md` and the outage produces an email. A deployment to a server that was stopped beforehand leaves alerts disabled when it stops that server again.
- Resuming alerts works even if an alarm changed state while paused: the next failure, or one still present, sends an email, and a successful restart sends none. A later `terraform apply` does not silently re-enable alerts on a stopped server.
- Any role permission to pause or resume alarms covers only this server's alarms.
- The runbook covers first setup, start and stop, deployment and rollback, index rebuild and rollback, secrets, costs, and the response to each alert. It states: always stop the server with the documented stop command; a stop from the AWS console will send one alert email.

## R13 — Anthropic spend limit

### Acceptance criteria

- The runbook tells Justin to create a dedicated Anthropic workspace for the live server with a $35 monthly spend limit and an API key scoped to that workspace only.
- Error handling in `claude.py` is unchanged. The runbook records what visitors see:

| Situation | Anthropic status | Visitor sees |
|---|---|---|
| Spend limit set by Justin | 400 | HTTP 500 `internal_error` |
| Empty credit balance or billing problem | 402 documented; 400 widely reported | HTTP 500 `internal_error` |
| Anthropic tier monthly cap | 429 | HTTP 200 `evidence_only` / `generator_unavailable` |

- The runbook notes that `/ready` stays healthy in these cases and that the HTTP 500 alert covers the first two.

## R14 — Privacy notice draft

### Acceptance criteria

- A draft in English and Malayalam is committed under `docs/`. It matches what was built and covers: questions being sent to Anthropic and processed outside India (D117); that question text is not logged; visitor addresses used for rate limiting and how long they are kept; any proxy and server logs and their retention; hosting in Mumbai; and the temporary password gate.
- It advises visitors not to include sensitive personal information.
- Justin approves both texts, and the approval is recorded in `task-reviews.md`. Spec 019 will display the notice.

## R15 — Live check

### Acceptance criteria

- The deployment workflow can run only from `main`. As a one-time exception for this spec, after the implementation tasks are approved and before the live-check task starts, Justin merges the approved `spec/018` commits into `main`. If the live check needs a fix, the approved fix is merged the same way. The normal retrospective and final merge still follow.
- Justin runs the check against the public HTTPS endpoint and records results in `task-reviews.md`:
  1. requests without valid credentials get 401; the API and Qdrant ports are unreachable from outside;
  2. an English question and a Malayalam question return cited answers, and an out-of-scope question is refused;
  3. exceeding 5 questions in a minute returns 429 `rate_limited`;
  4. 413, 422 and 503 responses leave the daily count unchanged, using a safe trigger chosen in `design.md`;
  5. the daily count survives an API restart and a stop/start;
  6. after a deliberate stop, no alert arrives within longer than the alarm windows; after start, HTTPS works and alerts are enabled;
  7. with the server running, stopping the one-minute check produces an alert email, and restoring it recovers;
  8. with the server running, stopping only the API container produces an alert email;
  9. an approved deployment through `deploy.yml` succeeds, sends no alert email, and leaves alerts enabled;
  10. a rollback restores the previous version and `/ready` passes.
- The HTTP 500 alert path is documented and its metric and alarm are confirmed to exist, without exhausting Anthropic credit. `design.md` may add a harmless way to trigger it.
- The runbook lists the expected Anthropic cost of the check beforehand.

## R16 — Decisions and documentation

### Acceptance criteria

- Immediately after these requirements are approved, `docs/project/DECISIONS.md` records:
  - **D123** — HTTP 401 and 429 added beside unchanged contract 1.0 (adds to D096), with the limit rules;
  - **D124** — single-server deployment on EC2, HTTPS by IP certificate, and Terraform state in S3;
  - **D125** — approval-gated deployment from `main` through GitHub OIDC, without generation evaluation;
  - **D126** — secrets in SSM SecureString, including the bcrypt hash as the single stored form of the password, installed at boot;
  - **D127** — alerting policy: quiet on deliberate stop, paused during planned restarts, alerting on silence and on HTTP 500;
  - **D128** — one-time early merge of approved `spec/018` commits into `main` before the live check, so the `main`-only deployment workflow can be tested (R15).
- After implementation, further decisions record the chosen server size and limits and any significant as-built choices, and `TECH_STACK.md`, `ROADMAP.md` (items 14 and 15), `ARCHITECTURE.md`, `CURRENT_STATE.md`, `COMMANDS.md` and `HISTORY.md` are updated. Every new command is listed in `COMMANDS.md`.

---

## Out of scope

- The web page, displaying the privacy notice, and removing the password gate (Spec 019).
- Prompt changes, including prompt v4 and the known v1 defects.
- Custom subdomains and DNS.
- Bedrock, GPUs, load balancers, CloudFront, autoscaling, multiple servers and Kubernetes.
- Streaming, Langfuse and user logins.
- Generation or retrieval evaluation in CI or deployment, and automated `terraform apply`.
- Changing contract 1.0, Anthropic error handling, or adding knowledge content.
- Phase 2 features.
- The optional minor fixes in `prompts.py` and `claude.py` noted by Spec 017.

## Definition of Done

- R1–R16 are implemented and verified on `spec/018`, with every task reviewed and approved by Justin.
- The benchmark gate was passed and Justin's choices are in the committed configuration.
- `make verify`, `W2A_REQUIRE_QDRANT=1 make test-integration` and `make eval-security` pass, and `ci.yml` remains secret-free.
- No secrets, plain password, or excluded content are in the repository, image, state or logs.
- The live check passed and the privacy notice is approved.
- Decisions and documentation match what was built, and the `spec-reviewer` retrospective passes.

## Traceability

| Requirement | Task(s) | Verification |
|---|---|---|
| R1 | T1, T2 | Benchmark report and recorded choices; `uv run pytest tests/deploy`; `make verify` |
| R2 | T4 | `make image-build image-check` |
| R3 | T4, T12 | `make check-content`; content-rule tests; runbook review |
| R4 | T6, T7 | `make infra-check`; contract tests; recorded costs and apply |
| R5 | T6, T7, T12 | IAM contract tests; secret-loading tests; runbook review |
| R6 | T7 | `caddy validate`; timeout test; recorded HTTPS check before and after stop/start |
| R7 | T7 | Hash-validation tests; recorded 401 on the server |
| R8 | T3 | `uv run pytest packages/rag/tests/serving apps/api/tests`; `W2A_REQUIRE_QDRANT=1 make test-integration` |
| R9 | T4, T9 | `check-index` integration tests; `w2a` tests; recorded rebuild and rollback |
| R10 | T5, T6, T11 | Recorded probe; preflight and workflow contract tests; `actionlint` |
| R11 | T9, T11 | `w2a` deployment tests; recorded server deployment |
| R12 | T6, T8, T9, T10, T12 | Alarm contract tests; pause and boot tests; recorded server trials |
| R13 | T12 | Runbook review; recorded workspace setup |
| R14 | T12 | Recorded approval of both notices |
| R15 | T12, T13 | Recorded live-check results and deployment run id |
| R16 | T14 | D123–D128 and later decisions; updated docs; final `make verify` |

## Change log

<!-- Approved amendments only, one dated line each:
- YYYY-MM-DD — <R#/T#>: <what changed and why>. Re-opened <T#>. -->
- 2026-12-30 — R1/T1/T2/T4: the T1 benchmark on `t3a.large` triggered the stop rule (rerank p95 61.8 s at depth 20, one-slot `rerank_cap_s` 78.5). Justin approved turning reranking off (D129): `t3a.large`, `unlimited` credits, `max_in_flight` 4, `rerank.enabled: false` with depth 20 kept inactive, `embed_cap_s` 4.5, `rerank_cap_s` 6.0 (inactive), `retrieval_s` 14, `request_s` 50. T2 writes these values and D129; T4's model fetch skips the reranker while it is off. No task re-opened.
