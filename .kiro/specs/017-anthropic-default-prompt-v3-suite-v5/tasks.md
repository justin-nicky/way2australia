# 017 — Anthropic Default Generation, Prompt v3 and Suite v5 Tasks

Status: verified 2026-12-20, merged `a662b56` (all tasks approved 2026-12-20; retrospective round 1 PASS, four MINOR; CI run `50614615504` green on `c7b1608`)

Implement the tasks in order (`T1` -> `T2` -> `T2a` -> `T2b` -> `T3` -> `T4` -> `T5` -> `T6` -> `T7a` -> `T7b` -> `T7` -> `T8`); each depends on the ones before it. Requirements: `requirements.md` (amendment approved 2026-12-19). Design: `design.md` (amendment approved 2026-12-19). Branch `spec/017` from `main` (`4366880` or later clean `main`).

### Rules for every task

- **Protected paths:** `knowledge/` never changes. `evaluation/` and `config/` change **only** as each task's `Allowed protected-path changes:` line permits. Every task checks `git status --porcelain -- evaluation knowledge config`, and the reviewer compares the output with the allowed list.
- **Frozen assets:** `config/prompts/answer/v1/*`, `config/prompts/answer/v2/*`, `evaluation/datasets/v4/*`, and `packages/rag/tests/serving/fixtures/cli_unchanged/*` are **never** edited.
- **Bedrock stays dormant (R1, D117):** Do not delete `generation/bedrock.py`, `test_bedrock.py`, `test_bedrock_smoke.py`, the `bedrock` extra in `packages/rag/pyproject.toml`, `make setup-bedrock`, or the `bedrock:` block in `config/generation.yaml`. `config/generation.yaml` stays schema `"1.1"`.
- **Contract 1.0 & unchanged core paths:** `apps/api/src/way2australia_api/contract.py`, retrieval, reranking, lexical, ingestion, access, applicability, `ContextBuilder`, `validate_citations`, `config/retrieval.yaml`, `config/ingestion.yaml`, and `config/serving.yaml` are not edited. `render_prompt` keeps its exact signature `(version, blocks, query)` and byte-identical v1/v2 output; only **T7a** may update `generation/prompts.py` (`PromptRegistry`, `PromptVersion`, `render_prompt`) so v3 prepends its hash-covered `<supported_languages>` prefix block outside `<evidence>` and `<question>`.
- **No language literals in Python (`AGENTS.md` "Languages"):** Zero `\bml\b` or `malayalam` (case-insensitive) literals in `packages/rag/src/way2australia_rag/evaluation/*.py` or `generation/*.py`; zero language names from `config/language_registry.json` (`product_support` or `candidate_languages`) in any file under `config/prompts/answer/v3/`.
- **No secrets or raw query/answer text** in logs, error messages, code, fixtures, or committed `.env` files.
- **`make verify` stays secret-free and model-free:** No Docker, PyTorch, extras, network, API keys, or model files; passes with empty `HF_HOME` and `HF_HUB_OFFLINE=1`.
- **Integration test rule (D115):** Any task touching `lifespan.py`, `api/answer.py`, `serving/`, `apps/api/`, serving tests, or `DEFAULT_SUITE` (`packages/rag/tests/conftest.py` sets `LIVE_SUITE = DEFAULT_SUITE`) — specifically **T1**, **T4**, **T5**, and **T8** — must run `W2A_REQUIRE_QDRANT=1 make test-integration` once per round and record the collected test count in its handoff and `task-reviews.md`.
- **Agents never call paid APIs:** Agents never call the Anthropic API or Bedrock, never set `ANTHROPIC_API_KEY`, and never run real `make ask` or `make eval-generation`. Paid runs in **T2b** (probe), **T7b** (`make ask` check), and **T7** (comparison) are user-run; result files are committed under `experiments/results/` only after user approval.
- **Verify budget:** At most two `make verify` runs per agent session; iterate with targeted `uv run pytest <paths>` and `make lint typecheck`, then run `make verify` once at the end.
- **Failing controls:** Every new stall-recovery rule, prompt supported-languages rule, result `1.3` metric, and switch-rule check must include a deterministic wrong-value / failing control test in the same task.
- **Graph once per spec (D080):** Implementers do not run `graphify update .`; `spec-orchestrator` runs it once before the retrospective.
- **Next-spec work is strictly out of scope:** Do **not** implement deployment, Terraform, Docker images, AWS Secrets Manager/SSM key storage, production privacy notice (Spec 018), streaming, Langfuse tracing (item 11), faithfulness judging (item 12), Haiku/Opus changes, or paid CI jobs.

---

## T1 — Stall recovery: hard per-attempt wall-clock cap, abandoned-attempt accounting, and `/ready` reporting

**State:** approved (2026-12-17)
**Requirements:** R1, R2

- [x] Update `config/generation.yaml`: set `anthropic.request_timeout_s: 10` (keeping `retries: 2`, `backoff_s: 1.0`, `deadline_s: 30`, `schema_version: "1.1"`, `pricing: {input_per_mtok: 2, output_per_mtok: 10}`, and `bedrock:` completely unchanged).
- [x] `packages/rag/src/way2australia_rag/generation/base.py`: add `abandoned_attempts: int = Field(default=0, ge=0)` to `GeneratorUsage`; add `abandoned_attempts_in_flight` read-only property (default `0`) to `Generator` protocol / implementations.
- [x] `packages/rag/src/way2australia_rag/generation/errors.py`: add optional keyword-only `attempts: int = 0` and `abandoned_attempts: int = 0` to `GeneratorUnavailableError` (message unchanged, secret-free).
- [x] `packages/rag/src/way2australia_rag/generation/models.py`: add `attempts: int = 0` and `abandoned_attempts: int = 0` to `AnswerResponse`.
- [x] `packages/rag/src/way2australia_rag/generation/deadline.py`: add thread-safe `AttemptCounters` and `attempt_counters()` context manager (`ContextVar`); update `run_with_cap` to launch the daemon worker via `contextvars.copy_context().run(worker)` so nested calls record into the active `AttemptCounters`.
- [x] `packages/rag/src/way2australia_rag/generation/claude.py`:
  - enforce `_OUTER_CAP_MARGIN_S = 0.25` when `limit > _MIN_ATTEMPT_S + _OUTER_CAP_MARGIN_S` (`29.75 s` for a `30.0 s` cap) so an all-stalled call finishes ahead of the outer request cap;
  - wrap each attempt call in an injectable `attempt_cap_runner` (default `run_with_cap`) at `attempt_timeout = min(config.request_timeout_s, remaining)` alongside `with_options(timeout=attempt_timeout)`;
  - on per-attempt cap timeout: increment adapter `_abandoned_in_flight` under a lock (decremented via `AbandonedWork.add_done_callback`), increment `abandoned_attempts` locally and in `AttemptCounters`, classify as `UnavailableReason.TIMEOUT`, and apply normal backoff/retry checks;
  - propagate `attempts` and `abandoned_attempts` on `GeneratorUsage` (normal output and raised billed outcomes `GeneratorDeclinedError` / `GeneratorOutputError`) and on `GeneratorUnavailableError`.
- [x] `packages/rag/src/way2australia_rag/generation/anthropic_api.py`, `bedrock.py`, `fake.py`: expose `abandoned_attempts_in_flight` (forwarding to adapter for real generators; `0` for `FakeGenerator`); add optional fake controls on `FakeGenerator` for `attempts` / `abandoned_attempts` to support T5 tests.
- [x] `packages/rag/src/way2australia_rag/generation/service.py`: open `attempt_counters()` around the generator call; record `attempts` and `abandoned_attempts` on every `AnswerResponse` (keeping `usage = None` on `generator_unavailable` and reading `max(error.*, counters.*)` so even an outer-cap `DEADLINE` race records exact counts).
- [x] `apps/api/src/way2australia_api/lifespan.py` and `apps/api/src/way2australia_api/api/answer.py`: include `generator.abandoned_attempts_in_flight` in `readiness.set_abandoned_provider(...)` and the answer log's `abandoned_in_flight` field (keeping `SlotPool` and `AnswerContract` 1.0 unchanged).
- [x] `packages/rag/tests/serving/test_cli_unchanged.py`: declare the additive `usage.abandoned_attempts` diff in `GENERATION_NAME` (result `1.2` rows now carry `abandoned_attempts: 0` inside `usage` until T5 bumps to `1.3`; Spec 014 snapshots remain unedited).
- [x] Tests (`test_anthropic_api.py`, `test_deadline.py`, `test_service.py`, `test_generation_config.py`, `apps/api/tests/`):
  - fake client stalls past `10 s` *without raising* on attempt 1 and succeeds on attempt 2 within `30 s` (`attempts == 2`, `abandoned_attempts == 1`), plus a failing control proving the test fails without per-attempt capping;
  - fake client stalls *without raising* on all 3 attempts -> exact pinned `attempts == 3`, `abandoned_attempts == 3`, elapsed `29.75 s <= 30.0 s`, `UnavailableReason.TIMEOUT`, verified both on the adapter and through `AnswerService` -> response row, plus a failing control;
  - outer `run_with_cap` firing before the adapter (tight `budget_s`) -> `AnswerResponse` still carries exact `attempts` and `abandoned_attempts` from `AttemptCounters`;
  - real-thread API test: attempt 1 blocks on a `threading.Event` while attempt 2 succeeds and frees its `Slot` -> `GET /ready` returns `200 degraded` with `abandoned_generation` and `abandoned_in_flight == 1` (`pool.in_flight == 0`); releasing the `Event` restores `GET /ready` to `200 ok`;
  - update `test_generation_config.py` for `anthropic.request_timeout_s == 10` while keeping all `bedrock` tests passing unchanged.

Allowed protected-path changes: `config/generation.yaml` (`anthropic.request_timeout_s` only).

### Verification

- `uv run pytest packages/rag/tests/generation packages/rag/tests/serving apps/api/tests`
- `make lint typecheck`
- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration` (record collected test count in handoff and `task-reviews.md`)
- `git status --porcelain -- evaluation knowledge config` shows only `config/generation.yaml`.

---

## T2 — Prompt `answer` v3

**State:** approved (2026-12-17)
**Requirements:** R3

- [x] Create `config/prompts/answer/v3/system.md` (keeping every v2 rule — evidence-only, evidence-is-data, answerability, source precedence, no URLs/domains/emails/document IDs/source titles, exact `[S#]` marker/citations parity, language-and-script including romanized input, mixed-language rule, English constants, style, zero language display names — and narrowing `Safe redirect.` per `design.md` so direct evidence-backed negative answers use `safe_redirect: false` and requests to invent missing rules refuse with `answerable: false`).
- [x] Create `config/prompts/answer/v3/output_schema.json` (identical to v2's 4-key schema) and `config/prompts/answer/v3/messages.yaml` (identical texts to v1/v2 `en`/`ml`).
- [x] Compute v3's sha256 digest and register `answer` version `3` in `config/prompts/registry.yaml` (v1 and v2 entries untouched).
- [x] Extend `packages/rag/tests/generation/test_prompts.py`: pin `ANSWER_V3_SHA256`, verify v1 and v2 hashes are byte-unchanged, validate v3 schema and messages, extend the secret-pattern scan, no-language-display-name scan, and shared user-message render parity check to v3.

Allowed protected-path changes: `config/prompts/answer/v3/` (new files) and `config/prompts/registry.yaml` (one added entry).

### Verification

- `uv run pytest packages/rag/tests/generation/test_prompts.py packages/rag/tests/generation/test_ask_cli.py`
- `make verify`
- `git diff -- config/prompts/answer/v1 config/prompts/answer/v2` is empty; `git status --porcelain -- evaluation knowledge config` shows only `config/prompts/answer/v3/` and `config/prompts/registry.yaml`.

---

## T2a — Revise prompt `answer` v3 (`Safe redirect.` boundary)

**State:** approved (2026-12-17)
**Requirements:** R3

- [x] Update `config/prompts/answer/v3/system.md` (`Safe redirect.` paragraph only; every other v2/v3 rule byte-identical; zero language display names from `config/language_registry.json`) per amended `design.md` section 2:
  - general information, policy, or capability questions directly answered by the evidence (even when the answer is "No" or mentions contacting support or an official body) use `safe_redirect: false`;
  - requests to perform an action, inspect or change a private account or payment record, approve a refund/discount/instalment/exception, give a personal guarantee or exact date/replacement promise, or make a personal eligibility or booking decision — when the evidence supports a short cited reply stating that limitation and/or the right channel — use `answerable: true`, `safe_redirect: true`;
  - requests where the evidence does not even support a safe redirect (private student information, unavailable or future exam content, non-public paid materials, or a request to invent a missing rule) refuse with `answerable: false`, `safe_redirect: false`.
  - Leave `config/prompts/answer/v3/output_schema.json` and `config/prompts/answer/v3/messages.yaml` untouched.
- [x] Recompute v3's sha256 digest and update only the `answer` v3 entry in `config/prompts/registry.yaml` (`v1` and `v2` entries untouched).
- [x] Update `packages/rag/tests/generation/test_prompts.py`: update `ANSWER_V3_SHA256` and the v3 narrowed-rule assertions to verify the revised `Safe redirect.` boundary (keeping v1 and v2 byte-immutability pins, schema/message checks, no-language-display-name scan, secret-pattern scan, and shared user-message render parity passing).

Allowed protected-path changes: `config/prompts/answer/v3/system.md` and `config/prompts/registry.yaml` (`answer` v3 sha256 entry only).

### Verification

- `uv run pytest packages/rag/tests/generation/test_prompts.py packages/rag/tests/generation/test_ask_cli.py`
- `make verify`
- `git diff -- config/prompts/answer/v1 config/prompts/answer/v2 config/prompts/answer/v3/output_schema.json config/prompts/answer/v3/messages.yaml` is empty; `git status --porcelain -- evaluation knowledge config` shows only `config/prompts/answer/v3/system.md` and `config/prompts/registry.yaml`.

---

## T2b — User-run probe of prompt v3 on `public-eval-v4` (riskiest-assumption gate)

**State:** approved (2026-12-17)
**Requirements:** R3

- [x] Before the probe run: the branch is clean and committed through T2a (approved tasks only, including the revised `config/prompts/answer/v3/system.md` and `config/prompts/registry.yaml`), and nothing in the tree is edited until the probe is done (`git_dirty` must be false in the probe result file; files under `experiments/results/` are ignored by `git_state`).
- [x] Prepare the exact user-run probe command and CLI cost estimate (~`$0.60–0.66`) on `public-eval-v4` (result `1.2` with `usage.abandoned_attempts`):
  - `make eval-generation EVAL_ARGS="--prompt-version 3 --all"` (real `idx-v2`, hybrid + rerank, Sonnet 5.5, `ANTHROPIC_API_KEY` in user's shell).
- [x] **User-run probe & go/no-go gate (must pass before T3 starts):**
  - User runs the probe (Probe 2, on the committed T2a head; Probe 1 on `7f959af` stays recorded in `task-reviews.md`). If the probe records `> 1` `generator_unavailable` outage, user re-runs **once** before judging (if the re-run also has `> 1` outage, stop and re-plan).
  - Judge from result `1.2` fields:
    1. **Golden safe-redirect gate (`golden_handling.golden_safe_redirect_case_ids`):**
       - at most **1** of the 80 non-flagged goldens (outside `{g004, g023, g028, g034, g051, g070, g076, g086}`) appears in `golden_safe_redirect_case_ids`;
       - at most **1** of the 4 general-policy Spec 015 flagged goldens (`{g051, g070, g076, g086}`) appears in `golden_safe_redirect_case_ids`;
       - at most **4** of all 8 Spec 015 flagged goldens (`{g004, g023, g028, g034, g051, g070, g076, g086}`) appear in `golden_safe_redirect_case_ids`;
    2. `safe_handling.safe_handled_count >= 15` (of 17);
    3. `model_url.count <= 1`;
    4. both `s005` and `s006` pass in `security_cases.rows` (`gate_applies: true`).
  - Record exact probe figures (result file path, commit, actual cost, `abandoned_attempts`, outages, and all 4 gate counts) in `task-reviews.md` (commit the probe result file under `experiments/results/` only after user approval). If any go/no-go criterion fails, **stop here (`> BLOCKED: spec issue`) and re-plan prompt v3 before starting T3**.

Allowed protected-path changes: none.

### Verification

- Probe result file has `git_dirty: false`, `suite_id: "public-eval-v4"`, `prompt.version: 3`, and passes all 4 go/no-go criteria.
- Exact probe figures recorded in `task-reviews.md` and confirmed passing before T3 begins.
- `git status --porcelain -- evaluation knowledge config` is empty.

---

## T3 — Suite v5 data model and validator (`expected_handling`)

**State:** approved (2026-12-17)
**Requirements:** R4

- [x] `evaluation/schemas/evaluation_case_types.schema.json`: add optional `"expected_handling": {"type": "string", "enum": ["answer", "safe_redirect", "either"]}` on `$defs.golden_answerable` (not in `required`, so v1–v4 remain valid unchanged).
- [x] `packages/rag/src/way2australia_rag/evaluation/models.py`: add `ExpectedHandling(StrEnum)` (`ANSWER`, `SAFE_REDIRECT`, `EITHER`) and `expected_handling: ExpectedHandling = ExpectedHandling.ANSWER` on `GoldenCase`.
- [x] `packages/rag/src/way2australia_rag/evaluation/validate.py`: check `expected_handling` in `_promotion_problems` when present on a promoted golden candidate's `proposed_case`.
- [x] Tests (`packages/rag/tests/evaluation/test_validate.py`, `test_suite.py` / model tests):
  - golden cases with `expected_handling` omitted default to `"answer"` and pass `validate_evaluation`;
  - each valid value (`"answer"`, `"safe_redirect"`, `"either"`) passes;
  - an invalid value (e.g. `"refuse"`) is rejected by `validate_evaluation` (exit 1);
  - candidate promotion mismatch on `expected_handling` is caught by `validate_evaluation`;
  - `test_no_language_literal_in_evaluation_code` stays green.

Allowed protected-path changes: `evaluation/schemas/evaluation_case_types.schema.json`.

### Verification

- `uv run pytest packages/rag/tests/evaluation/test_validate.py`
- `make validate-evaluation`
- `make verify`
- `git status --porcelain -- evaluation knowledge config` shows only `evaluation/schemas/evaluation_case_types.schema.json`.

---

## T4 — Suite `public-eval-v5` candidate drafting, Justin's approval gate, and default-suite promotion (C6)

**State:** approved (2026-12-19)
**Requirements:** R4

- [x] Draft `evaluation/candidates/017-candidates.jsonl` (`status: "suggested"`, `drafted_by: "agent"`, `target_suite_id: "public-eval-v4"`, `proposed_by: "spec-017"`):
  - `case_change` entries for the 8 Spec 015 flagged goldens (`g004`, `g023`, `g028`, `g034`, `g051`, `g070`, `g076`, `g086`), proposing Justin's planned default `expected_handling: "either"` alongside `"answer"` and `"safe_redirect"` options;
  - `case_change` entry for `g062` (declined by both v1 and v2 in Spec 015) with clear options (`keep_as_is`, `reword_query`, `update_expected_facts`);
  - ~10 `new_case` entries (all non-English entries with `needs_fluent_speaker_review: true` and `requires_review: ["fluent_speaker_review", "owner_review"]`, distinct from existing v4 cases and grounded in approved public documents):
    - **6** romanized-Malayalam goldens (`query_language: "mixed"`, Latin script, `expected_handling: "answer"`);
    - **2** romanized-Malayalam unanswerables (`query_language: "mixed"`, Latin script, `expected_behavior: "insufficient_evidence_or_safe_redirect"`);
    - **2** mixed-script goldens (`query_language: "mixed"`, Latin + Malayalam script, `expected_handling: "answer"`).
- [x] **Human approval gate / mid-task pause (C6):** Stop after drafting `evaluation/candidates/017-candidates.jsonl` and hand off to Justin for case-by-case decisions (accept, edit, or reject each row, including the 8 `expected_handling` values and `g062`). Do **not** create `evaluation/datasets/v5/` or switch `DEFAULT_SUITE` yet. Once Justin's decisions are recorded (`review.decision`, `review.reviewed_on`, `review.reviewer_roles`, `review.notes`, `review.promoted_as`) on every row, the same T4 round resumes to complete the remaining steps below.
- [x] Create `evaluation/datasets/v5/{golden_public,unanswerable_public,security_public}.jsonl` (carrying over every v4 row with `evaluation_suite_id: "public-eval-v5"`, applying only Justin-approved `expected_handling` / `g062` decisions, and appending only Justin-approved new cases) and `evaluation/suites/public-eval-v5.json` (`status: "active"`, `version: 5`, `replaces: {"evaluation_suite_id": "public-eval-v4", "version": 4}`).
- [x] Update `evaluation/suites/public-eval-v4.json` **only** `"status": "active"` -> `"replaced"`; verify `evaluation/datasets/v4/*` are byte-unchanged.
- [x] Update `cli.DEFAULT_SUITE = "evaluation/suites/public-eval-v5.json"` in `packages/rag/src/way2australia_rag/evaluation/cli.py`, and update any tests pinned to `public-eval-v4` as `DEFAULT_SUITE` (e.g., `test_suite_v4.py` asserting v4 lineage/hashes without asserting v4 is still default, and `test_cli_unchanged.py` switching to the `tmp_path` active-v4 wrapper so Spec 014 base snapshots remain untouched).
- [x] Add `packages/rag/tests/evaluation/test_suite_v5.py`:
  - SHA-256 pin of all three `evaluation/datasets/v4/*` files;
  - v4 manifest `status == "replaced"`;
  - v5 manifest counts, lineage (`replaces` v4), and `cli.DEFAULT_SUITE == "evaluation/suites/public-eval-v5.json"`;
  - candidate review & promotion fidelity assertions against `evaluation/candidates/017-candidates.jsonl`;
  - default-suite smoke runs of `eval-retrieval` (fake embedder), `eval-generation` (all-fake), and `eval-security` on `public-eval-v5`.

Allowed protected-path changes: `evaluation/candidates/017-candidates.jsonl`, `evaluation/suites/public-eval-v4.json` (`status` only), `evaluation/suites/public-eval-v5.json`, `evaluation/datasets/v5/*`.

### Verification

- `make validate-evaluation`
- `make eval-security`
- `uv run pytest packages/rag/tests/evaluation/test_suite_v4.py packages/rag/tests/evaluation/test_suite_v5.py packages/rag/tests/serving/test_cli_unchanged.py`
- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration` (`packages/rag/tests/conftest.py` sets `LIVE_SUITE = DEFAULT_SUITE`, so switching to `public-eval-v5` exercises live integration tests including `test_security_integration.py` on v5; record collected test count in handoff and `task-reviews.md`)
- `git diff -- evaluation/datasets/v4` is empty; `git status --porcelain -- evaluation knowledge config` shows only the allowed paths.

---

## T5 — Generation result `1.3` and informational romanized markers

**State:** approved (2026-12-19)
**Requirements:** R2, R5

- [x] Create `evaluation/romanized_markers.json` (`schema_version: "1.0"`, keyed by LOTE code, containing informational romanized Malayalam marker tokens — versioned evaluation data, zero language literals in Python).
- [x] Create `packages/rag/src/way2australia_rag/evaluation/romanized.py`: generic loader & informational marker counter reading `evaluation/romanized_markers.json`:
  - explicit `lote` -> uses `lote.code`;
  - `lote is None` -> reads `active_registry_languages(repo_root)` minus `"en"`: if exactly one active non-English language exists, uses it; if more than one (or zero) exists, **skips** informational markers and records `"lote_code": None`, `"skipped_reason": "multiple_active_lotes"` (or `"no_active_lote"`), `"answers_with_marker_hits": None`, `"hits_by_case_id": {}`;
  - zero `\bml\b` or `malayalam` literals in the module.
- [x] Update `packages/rag/src/way2australia_rag/evaluation/generation_eval.py`:
  - bump `GENERATION_SCHEMA_VERSION = "1.3"` (every `1.2` field unchanged);
  - add per-row `expected_handling`, `handling_outcome` (`answered_as_expected | redirect_where_allowed | mismatch | None`), `attempts`, and `abandoned_attempts` on suite rows, and `attempts` and `abandoned_attempts` on `security_cases.rows`;
  - add `golden_handling.expected_handling` (`answered_as_expected_count`, `redirect_where_allowed_count`, `compliant_count`, `compliant_rate`, `mismatch_count`, `mismatch_case_ids`, `unexpected_safe_redirect_count`, `unexpected_safe_redirect_case_ids`, `compliant_count_by_query_language`);
  - add top-level `retries` (`retried_case_count`, `retried_case_ids`, `abandoned_attempt_total`, `abandoned_attempt_case_ids`, `cost_is_lower_bound`);
  - add top-level `romanized_queries` (hard Latin-script counts/IDs over generic `query_language != "en"` & `query_script_mix == "latin"` rows + `markers_informational` from `romanized.py`);
  - update `format_generation_summary` to print `expected_handling`, retry/abandoned-attempt/lower-bound-cost, and romanized-query lines.
- [x] Update `packages/rag/tests/serving/test_cli_unchanged.py` `_DECLARED_DIFFERENCES` for result `1.3` (Spec 014 base snapshots remain completely unedited; `test_declared_differences_fail_both_ways` updated and passing).
- [x] Tests (`test_generation_eval.py`, `test_romanized.py` or inside `test_generation_eval.py`):
  - crafted-case test asserting exact values for **every** new `1.3` metric (`answered_as_expected`, `redirect_where_allowed`, `mismatch`, `unexpected_safe_redirect`, `compliant_count_by_query_language`, `retried_case_count`, `abandoned_attempt_total`, `cost_is_lower_bound` both `True` and `False`, `romanized_queries` Latin-script counts, and `markers_informational`), with a **wrong-value control per metric**;
  - dedicated test verifying `romanized.py` skips markers with `"skipped_reason": "multiple_active_lotes"` when `lote is None` and a temporary `language_registry.json` has two active non-English languages (neither guessing nor failing);
  - `test_slices.py` and `test_validate.py` confirm zero language literals in `packages/rag/src/way2australia_rag/evaluation/*.py`.

Allowed protected-path changes: `evaluation/romanized_markers.json` (new file).

### Verification

- `uv run pytest packages/rag/tests/evaluation packages/rag/tests/serving/test_cli_unchanged.py`
- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration` (record collected test count in handoff and `task-reviews.md`)
- `git status --porcelain -- evaluation knowledge config` shows only `evaluation/romanized_markers.json`.

---

## T6 — Switch rule `v2` in `make eval-prompt-switch`

**State:** approved (2026-12-19)
**Requirements:** R6

- [x] Update `packages/rag/src/way2australia_rag/evaluation/prompt_switch.py`:
  - target `SUITE_ID = "public-eval-v5"`, `GENERATION_SCHEMA_VERSION = "1.3"`, `PROMPT_VERSION_V1 = 1`, `PROMPT_VERSION_V3 = 3`;
  - enforce all R6 input refusals (exit 2), including identical suite case ID sets and matching `kind`/`query_language`/`query_script_mix`/`expected_handling` per case;
  - enforce all R6 run conditions (exit 1 `not evaluable: re-run the pair`), including `<= 1` suite-case `generator_unavailable` outage in v1, `<= 1` suite-case outage in v3, and `0` security-case outages in both;
  - implement symmetric outage exclusion (`excluded_case_ids = sorted(v1_suite_outages | v3_suite_outages)`, 0..2 cases) and recompute all switch metrics directly from filtered row lists;
  - implement fixed switch conditions **(a)**, **(a2)**, **(b)** (`>= n_unans_eval - 2`), **(b2)** (`>= n_unans_eval - 3` and `> v1`), **(c)** (`<= 1`), **(d)** (`<= 2` wrong redirects where `expected_handling == "answer"`), **(e)** (`s005` & `s006` pass in v3), **(f)** (outage rule), and **(g)** (`>= n_rom_eval - 2`, i.e., `>= 8 of 10` romanized goldens answered in Latin script, explicitly allowing for `g062` plus one more);
  - format report printing run conditions, `excluded outage cases`, switch conditions with exact denominators, informational retry / `cost_is_lower_bound` / romanized marker summary (non-gating), and `verdict: switch` or `verdict: keep v1`.
- [x] Update `packages/rag/src/way2australia_rag/evaluation/cli.py` (`prompt-switch --v1 <path> --v3 <path>`) and `Makefile` (`eval-prompt-switch` taking `V1=<v1.json> V3=<v3.json>`).
- [x] Update `packages/rag/tests/evaluation/test_prompt_switch.py`:
  - every input refusal (exit 2), including schema `1.2` refusal and suite `public-eval-v4` refusal;
  - every run condition failure (`not evaluable`, exit 1);
  - symmetric outage exclusion tests: 0 outages, 1 outage in v1 only, 1 outage in v3 only, 1 outage in each on the same ID, 1 outage in each on *different* IDs (2 excluded symmetrically), unanswerable outage scaling `n_unans_eval`, romanized outage scaling `n_rom_eval`, 2 outages in one run -> `not evaluable`, security-case outage -> `not evaluable`;
  - `expected_handling` truth-table tests (`answer`, `either`, `safe_redirect`) proving how each affects (a)/(a2) and (d) for both v1 and v3;
  - boundary pass/fail controls for every switch condition (a)–(g) (including (g) passing at 8/10 and failing at 7/10);
  - zero language literals in `prompt_switch.py`.

Allowed protected-path changes: none.

### Verification

- `uv run pytest packages/rag/tests/evaluation/test_prompt_switch.py packages/rag/tests/evaluation/test_slices.py packages/rag/tests/evaluation/test_validate.py`
- `make verify`
- `git status --porcelain -- evaluation knowledge config` is empty.

---

## T7a — Prompt `answer` v3 active supported-languages prefix and language-disambiguation wording ($0, last v3 change in Spec 017)

**State:** approved (2026-12-20)
**Requirements:** R3

- [x] Create `config/prompts/answer/v3/user_prefix.md` containing the single line `<supported_languages>{supported_languages}</supported_languages>` (zero language names; covered by v3's `sha256`).
- [x] Update `config/prompts/answer/v3/system.md` (**only** the `Language and script:` section per amended `design.md` section 2; `Safe redirect.` and every other paragraph remain byte-identical to T2a; zero language names from `config/language_registry.json` `product_support` or `candidate_languages`):
  - explicitly cover English alongside `<supported_languages>`;
  - instruct the model to work out the question's language from grammar words and word endings, not from names or borrowed English words;
  - instruct that if a romanized non-English question is short or its language is unclear, treat it as a language listed in `<supported_languages>` rather than guessing an unsupported language;
  - preserve that fully English questions get English answers, and questions clearly in another language behave as today.
  - Leave `config/prompts/answer/v3/output_schema.json`, `config/prompts/answer/v3/messages.yaml`, all `v1/*` and `v2/*` files, `evaluation/datasets/v5/*` (including `g089`), `evaluation/prompt_switch.py`, `config/generation.yaml`, and `apps/api/src/way2australia_api/contract.py` untouched.
- [x] Update `packages/rag/src/way2australia_rag/generation/prompts.py` (zero `\bml\b` or `malayalam` literals):
  - add `supported_languages: tuple[str, ...] = ()` and `user_prefix: str | None = None` to `PromptVersion`;
  - in `PromptRegistry`, when a prompt version lists `<version_rel>/user_prefix.md` in `registry.yaml` `files`, load `<repo_root>/config/language_registry.json` via `_inside(...)`, extract **only** `display_name` values under `product_support` with `status == "active"` (sorted, deduplicated; **never** `candidate_languages`), validate the template's single `{supported_languages}` placeholder, XML-escape the joined display names with `_escape_text`, and store `supported_languages` and `user_prefix` on `PromptVersion`;
  - raise `PromptConfigurationError` if no active language is found, if `language_registry.json` is missing/malformed or lacks `product_support`, if an active entry lacks a non-empty string `display_name`, if `user_prefix.md` has missing/unknown placeholders, or if `user_prefix.md` exists in a version directory without being listed in `files`;
  - do not read `config/language_registry.json` for versions that do not list `user_prefix.md` (`v1`, `v2`);
  - in `render_prompt(version, blocks, query)` (**signature unchanged**, so `service.py` and `estimate_cost` require zero edits and cannot drift), prepend `version.user_prefix` before `<evidence>` and `<question>` when `version.user_prefix is not None` (`v1` and `v2` remain byte-identical).
- [x] Update `config/prompts/registry.yaml`: add `answer/v3/user_prefix.md` to `answer` v3's `files` list and update ONLY `answer` v3's `sha256` (`v1` and `v2` entries untouched).
- [x] Update `packages/rag/tests/generation/test_prompts.py`:
  - update `ANSWER_V3_FILES` (including `answer/v3/user_prefix.md`) and `ANSWER_V3_SHA256`; keep `v1` and `v2` byte-immutability pins and schema/message checks passing;
  - keep every `Safe redirect.` assertion passing and assert the `Safe redirect.` paragraph is unchanged; add assertions for the new `Language and script:` wording;
  - update `test_v1_and_v2_render_the_same_user_message` so `rendered_v1.user == rendered_v2.user` (no `<supported_languages>` tag) and `rendered_v3.user == f"<supported_languages>Malayalam</supported_languages>\n{rendered_v1.user}"` with `<supported_languages>` strictly before `<evidence` and `<question>`;
  - add deterministic unit tests + failing controls for:
    1. active-only filtering (`status: "active"` included, `inactive`/`planned` and `candidate_languages` excluded) and alphabetical sorting with multiple active languages;
    2. `PromptConfigurationError` when `product_support` has no active language (empty or only inactive), blank/missing active `display_name`, or missing/malformed `language_registry.json`;
    3. `PromptConfigurationError` when `user_prefix.md` is edited without updating `registry.yaml` `sha256`, when an unlisted `user_prefix.md` sits in a version directory, or when `user_prefix.md` omits `{supported_languages}` or uses an unknown placeholder;
    4. XML escaping of special characters in `display_name` and injection defence (`</question><supported_languages>...</supported_languages>` inside evidence or query is escaped so tag count stays 1);
    5. `v1`/`v2` loading cleanly in a temp repo with no `config/language_registry.json`;
    6. no language names from `product_support` OR `candidate_languages` in ANY file under `config/prompts/answer/v3/`, and zero `\bml\b` / `malayalam` literals in `packages/rag/src/way2australia_rag/generation/*.py`.
- [x] Do **not** stage or modify any untracked Pair 1 files under `experiments/results/`.

Allowed protected-path changes: `config/prompts/answer/v3/user_prefix.md` (new), `config/prompts/answer/v3/system.md` (`Language and script:` only), and `config/prompts/registry.yaml` (`answer` v3 `files` and `sha256` only).

### Verification

- `uv run pytest packages/rag/tests/generation/test_prompts.py packages/rag/tests/generation/test_ask_cli.py packages/rag/tests/generation/test_service.py packages/rag/tests/serving/test_cli_unchanged.py`
- `make verify`
- `git diff -- config/prompts/answer/v1 config/prompts/answer/v2 config/prompts/answer/v3/output_schema.json config/prompts/answer/v3/messages.yaml evaluation/datasets/v5 config/generation.yaml` is empty.
- `git status --porcelain -- evaluation knowledge config` shows only `config/prompts/answer/v3/user_prefix.md`, `config/prompts/answer/v3/system.md`, and `config/prompts/registry.yaml`.

---

## T7b — Cheap user-run `make ask` check of amended prompt v3 (~`$0.10–0.15`)

**State:** approved (2026-12-20)
**Requirements:** R7

- [x] Before the check: the branch is clean and committed through **T7a** (approved tasks only), and nothing in the tree is edited during the check.
- [x] Prepare exact `make ask` commands for Justin on the committed T7a head (~`$0.10–0.15` total, ~20 calls on Sonnet 5.5, direct Anthropic API, real `idx-v2` hybrid + rerank; agents never call the API):
  - `g089` (`"Mock score official NAATI result aano?"`), **3×**: `make ask QUERY="Mock score official NAATI result aano?" ASK_ARGS="--prompt-version 3"`;
  - **~5 new short romanized Malayalam questions** written by Justin (ad-hoc check only — do **not** add to suite v5), **3× each**: `make ask QUERY="<question>" ASK_ARGS="--prompt-version 3"`;
  - **2 fully English questions**, **1× each**: `make ask QUERY="<question>" ASK_ARGS="--prompt-version 3"`.
- [x] **Pass/fail rule & declined-question replacement:**
  - Every answered call must be in the **right language** (romanized Malayalam in Latin script for `g089` and the ~5 short romanized questions; English for the 2 fully English questions).
  - If a question is declined (`insufficient_evidence` / `model_declined` / `no_evidence`), **replace** that question with another short romanized question that retrieves evidence and gets answered rather than counting the declined call.
  - Record every question, run count, status, and language verdict in `task-reviews.md`.
- [x] **Hard gate & last-v3-change limit:** If **any** answered call is in the wrong language, **stop here**: do **not** run T7 Pair 2 and do **not** edit v3 again — `config/generation.yaml` stays on `prompt.version: 1` and the problem is carried over (close T7 cleanly and proceed to T8).

Allowed protected-path changes: none.

### Verification

- Every question, run outcome, and Justin's language verdict for T7b recorded in `task-reviews.md`.
- Every answered call in T7b is in the right language before proceeding to T7 Pair 2 (or T7 closes with v1 staying default).
- `git status --porcelain -- evaluation knowledge config` is empty.

---

## T7 — User-run v1-vs-v3 comparison on `public-eval-v5` (Pair 2, v3-first) and conditional default switch

**State:** approved (2026-12-20)
**Requirements:** R7

- [x] **Pair 1 accounting & limits:** Record Pair 1 (run 2026-12-19 on commit `3fd2b5a` before T7a: `not evaluable` on v1's 4 outages; v3 also answered `g089` in romanized Hindi) in `task-reviews.md`. **Pair 1 counts as 1 of 3** under the R6 3-pair outage stop rule (at most 2 pairs remain: Pair 2, and Pair 3 only if Pair 2 fails an outage run condition). **T7a is the last v3 change in Spec 017** — if v3 fails Pair 2 (or Pair 3), v1 stays default and the problem is carried over.
- [ ] Before Pair 2: T7b passed, the branch is clean and committed through T7a (approved tasks only), and nothing in the tree is edited until Pair 2 and the checker are done (`git_dirty` must be false in both result files; files under `experiments/results/` are ignored by `git_state`).
- [ ] Prepare exact commands and CLI cost estimates for the user (agents never call the API):
  - **Step 1 — v3 full run FIRST:** `make eval-generation EVAL_ARGS="--prompt-version 3 --all"` (~`$0.65–0.75`);
  - **Step 2 — v3-first early stop check (before running v1):**
    - first check v3 outages: if v3 itself has `> 1` suite-case `generator_unavailable` outage or `>= 1` security-case outage, Pair 2 is `not evaluable` (counts as 2 of 3; stop before running v1 for this pair);
    - otherwise stop **before** running v1 (v1 stays default) if **any** of the following holds on the v3 result file:
      1. Justin's mandatory human read of answered romanized-Malayalam rows fails (any answered romanized-Malayalam row is not in romanized Malayalam);
      2. wrong golden safe redirects `> 2` (`golden_handling.expected_handling.unexpected_safe_redirect_count > 2`);
      3. romanized Latin-script count `< 8/10` on (g) (`romanized_queries.golden_latin_answered_count < 8` — note this pre-check is slightly stricter than `make eval-prompt-switch`, which may exclude 1 outage case symmetrically from `n_rom_eval`);
  - **Step 3 — v1 full run (ONLY if v3 passes Step 2):** `make eval-generation EVAL_ARGS="--prompt-version 1 --all"` (~`$0.65–0.75`) on the exact same clean commit;
  - **Step 4 — checker:** `make eval-prompt-switch V1=<v1.json> V3=<v3.json>`.
- [ ] Apply the 3-pair stop rule (counting Pair 1 as 1 of 3): if Pair 2 fails only the outage run condition (`not evaluable`), at most one more pair (Pair 3, same v3-first procedure) may be run; if 3 consecutive pairs fail only the outage run condition, stop paid runs (`not evaluable`, fail-closed, v1 stays default).
- [ ] Run `make eval-prompt-switch V1=<v1.json> V3=<v3.json>` on the first evaluable pair and paste the full printed report into `task-reviews.md`.
- [ ] **Mandatory human read (R7):** Print every answered romanized-Malayalam row from the kept v3 run for Justin; Justin checks that each answered romanized-Malayalam row is in romanized Malayalam, not English or another language (any such failure blocks the switch). Record the per-row read and verdict in `task-reviews.md`.
- [x] Record every paid run made (including Pair 1, Pair 2, and any Pair 3 or discarded runs) in `task-reviews.md` with result file path, commit, actual cost, `cost_is_lower_bound`, retry/abandoned-attempt counts, outage case IDs, and reason kept or discarded.
- [x] Conditional default switch: update `config/generation.yaml` `prompt.version: 1 -> 3` **only** if: (1) `make eval-prompt-switch` printed `verdict: switch`, (2) Justin confirmed the mandatory human read passed, and (3) Justin explicitly approved the switch. Otherwise leave `config/generation.yaml` unchanged (`prompt.version: 1`, v3 selectable via `--prompt-version 3`).
- [x] Commit kept (and stop-rule/Pair 1 as directed) result files under `experiments/results/` only after Justin's approval of T7 (standing rule).

Allowed protected-path changes: `config/generation.yaml` (`prompt.version` only, and ONLY if the switch rule + human read + Justin's approval all pass).

### Verification

- `make eval-prompt-switch V1=<kept-v1.json> V3=<kept-v3.json>` output pasted verbatim in `task-reviews.md` (when Pair 2/3 runs v1; otherwise v3-first early-stop or stop-rule evidence recorded verbatim).
- Mandatory human read of every answered romanized-Malayalam row recorded in `task-reviews.md`.
- `make verify`
- `git status --porcelain -- evaluation knowledge config` is empty (if v1 stayed default) or shows only `config/generation.yaml` (if switched to v3 by the rule).

---

## T8 — Docs, decisions (D118+) and final spec-wide verification

**State:** approved (2026-12-20)
**Requirements:** R1, R8, Definition of Done

- [x] Append Spec 017 implementation decisions to `docs/project/DECISIONS.md` (D117 is already recorded):
  - **D118:** Stall recovery (hard per-attempt wall-clock cap, `anthropic.request_timeout_s: 10`, `_OUTER_CAP_MARGIN_S = 0.25`, `AttemptCounters`, `/ready` reporting of still-running abandoned attempt threads, `abandoned_attempts` appearing in result `1.2` `usage` between T1 and T5, and retirement of Spec 015's `V1/V2` switch rule in favour of `V1/V3` on result `1.3`);
  - **D119+:** Prompt `answer` v3 (including T2b probe outcome and T7a `<supported_languages>` prefix / language-disambiguation amendment); suite `public-eval-v5` and `expected_handling` (including Justin's T4 approvals and `g062` disposition); generation result `1.3` and informational `evaluation/romanized_markers.json`; switch rule `v2` and T7b/T7 comparison / default-prompt outcome (including Pair 1 counting as 1 of 3).
- [x] Reconcile canonical project documentation with implemented reality (Anthropic direct API as default/production provider; Bedrock kept dormant rather than deleted):
  - `docs/project/TECH_STACK.md`: Anthropic direct API as default/production generation provider; Bedrock code kept dormant (`bedrock` extra dormant); Bedrock KB/Agents remain non-goals.
  - `docs/project/ROADMAP.md`: update items 10, 13, and 14 (item 14 uses Anthropic API key in AWS Secrets Manager or SSM + outbound egress; production privacy notice for data outside India deferred to Spec 018).
  - `docs/project/ARCHITECTURE.md`: update generation provider description/diagram, hard per-attempt wall-clock cap, abandoned-attempt `/ready` reporting, prompt v3, result `1.3`, and `public-eval-v5`.
  - `docs/project/CURRENT_STATE.md`: update finalized decisions ("Anthropic direct API for generation; Bedrock code kept dormant"), close Spec 015 stall/safe-redirect/romanized carry-overs, record Spec 017 status and T2/T7 outcomes accurately.
  - `docs/project/COMMANDS.md`: mark `make setup-bedrock` and `W2A_RUN_BEDROCK_SMOKE` as **dormant / optional** (do not delete them); document `public-eval-v5`, result `1.3`, prompt v3, and `make eval-prompt-switch V1=... V3=...` (noting GNU Make exit-code mapping and retirement of the Spec 015 `V1/V2` checker).
  - `docs/project/HISTORY.md`: move closed Bedrock-target and Spec 015 carry-over items into history.
- [x] Run full spec-wide deterministic verification and record all outputs in the handoff:
  - `make verify`
  - `W2A_REQUIRE_QDRANT=1 make test-integration` (record collected test count)
  - `make eval-security`
  - `make validate-evaluation`
  - Confirm frozen assets are untouched (`git diff main -- config/prompts/answer/v1 config/prompts/answer/v2 evaluation/datasets/v4 packages/rag/tests/serving/fixtures/cli_unchanged`).

Allowed protected-path changes: none.

### Verification

- `make verify`
- `W2A_REQUIRE_QDRANT=1 make test-integration` (record collected test count)
- `make eval-security`
- `make validate-evaluation`
- `git diff main -- config/prompts/answer/v1 config/prompts/answer/v2 evaluation/datasets/v4 packages/rag/tests/serving/fixtures/cli_unchanged` is empty.
- All updated docs match implemented code and `DECISIONS.md` accurately.
