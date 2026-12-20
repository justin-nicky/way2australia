# 017 — Anthropic Default Generation, Prompt v3 and Suite v5 Requirements

Status: approved (2026-12-17; R3 amended 2026-12-17 after T2b probe-1; R3/R7 amendment 2026-12-19 approved, see Change log)

## Goal

Make the direct Anthropic API (`claude-sonnet-5-5`) the production and default generation provider (keeping Amazon Bedrock code dormant for potential future use), make generation recover reliably from direct-API stalls, fix prompt `answer` v2's golden safe-redirect over-flagging in prompt `answer` v3, and expand evaluation (`public-eval-v5`, result `1.3`, switch rule `v2`) so a v1-vs-v3 comparison reaches a clear, trustworthy decision before deployment (Spec 018).

Concretely, this spec delivers:

- an explicit provider policy (D117): direct Anthropic API is the active default and production LLM provider, production data processed outside India is accepted for now (privacy notice deferred to Spec 018), and Bedrock code, tests, extra, `setup-bedrock`, and config section remain intact as dormant code;
- stall recovery in `ClaudeMessagesAdapter`: `anthropic.request_timeout_s` lowered from `20` to `10` with `retries: 2` (3 attempts) inside the existing `30` s `deadline_s` (config schema stays `1.1`), backed by a **hard per-attempt wall-clock cap** so stalled attempts that never trigger httpx's per-phase timeout are abandoned and retried, with abandoned attempts counted and bounded/reported cleanly;
- prompt `answer` v3 beside byte-unchanged v1 and v2, narrowing `safe_redirect` so direct evidence-backed negative answers on goldens are normal `answer` replies while keeping v2's URL-leak elimination, exact citation parity, language-and-script fidelity, and security behaviour — validated first by **one user-run probe on `public-eval-v4`** with a hard go/no-go gate before building suite v5;
- evaluation suite `public-eval-v5` (`DEFAULT_SUITE`) adding per-case `expected_handling` (`answer | safe_redirect | either`) on goldens, owner review of the 8 Spec 015 flagged goldens plus `g062`, and ~10 human-approved new cases (6 romanized-Malayalam goldens bringing total to 10, 2 romanized unanswerables bringing total to 19, and 2 mixed-script goldens bringing total to 96), leaving `public-eval-v4` byte-identical;
- generation result schema `1.3` (additive over `1.2`) adding `expected_handling` golden scoring, retry and abandoned-attempt counts with a lower-bound cost indicator, and romanized-query Latin-script hard reporting plus informational data-driven language markers (zero language literals in Python code);
- switch rule `v2` in `make eval-prompt-switch` comparing prompt v1 vs prompt v3 on `public-eval-v5` with symmetric exclusion of at most 1 suite-case outage per run (0 security-case outages), fixed pre-run thresholds, and Spec 015's 3-pair stop rule;
- a user-run v1-vs-v3 comparison on `public-eval-v5` with mandatory human read of romanized Malayalam answers, switching `config/generation.yaml` to prompt v3 only if the rule and human review pass and the owner approves.

### Repository baseline (checked 2026-12-16 on `main` `4366880`)

This section records the verified starting state so an engineer unfamiliar with this repository or planning discussion can follow the spec without external context:

- **Generation config & providers (`config/generation.yaml`, `packages/rag/src/way2australia_rag/generation/`):**
  - `config/generation.yaml` is schema `1.1` with `default_generator: anthropic`, `prompt: {id: answer, version: 1}`, `anthropic.model_id: claude-sonnet-5-5`, pricing `$2 / $10` per million input/output tokens (D090), and `bedrock:` with `model_id: null` and `inference_profile: null`.
  - Both `anthropic:` and `bedrock:` currently set `request_timeout_s: 20`, `retries: 2` (`attempts = retries + 1 = 3`), `backoff_s: 1.0`, and `deadline_s: 30`.
  - `ClaudeMessagesAdapter` (`generation/claude.py`) loops over `range(config.retries + 1)` and calls `self._client.with_options(timeout=min(config.request_timeout_s, remaining)).messages.create(**request)`. Because httpx's `timeout` is **per-phase** (connect, read, write, pool separately) rather than a per-attempt wall-clock cap, a single attempt can outlive `request_timeout_s` without raising `APITimeoutError`.
  - `run_with_cap` (`generation/deadline.py`) wraps the entire `generate()` call on a daemon thread at `deadline_s` (tightened by server `budget_s` when present); on timeout it transfers the server slot to `AbandonedWork` and raises `GeneratorUnavailableError(DEADLINE)` (D095).
  - `config/serving.yaml` (schema `1.1`, D104) sets `budget.request_s: 45`, `budget.retrieval_s: 11`, `budget.min_generation_s: 2`, enforcing `request_s >= retrieval_s + generator_deadline_s + min_generation_s` (`45 >= 11 + 30 + 2 = 43`).
  - HTTP contract `1.0` (`apps/api/src/way2australia_api/contract.py`, D096) exposes `contract_version`, `request_id`, `status`, `reason`, `answer`, `citations`, `evidence`, `message`, `message_language`; it does not expose `handling`, `usage`, `sub_reason`, or retry counts.
- **Prompts (`config/prompts/`):**
  - `registry.yaml` pins `answer` v1 (sha256 `7284d3b3…5c11`) and `answer` v2 (sha256 `9ae4de57…f9250f`).
  - v2's `output_schema.json` requires `{answerable, answer, citations, safe_redirect}` (`additionalProperties: false`); v2's `messages.yaml` equals v1 (`en`, `ml`).
  - `test_prompts.py` asserts that prompt system text contains no language display name from `config/language_registry.json`.
- **Evaluation (`evaluation/`, `packages/rag/src/way2australia_rag/evaluation/`):**
  - Active default suite is `evaluation/suites/public-eval-v4.json` (115 cases: 88 goldens, 17 unanswerables, 10 security; `cli.DEFAULT_SUITE`).
  - Suite v4's 88 goldens comprise 55 `en`, 16 `ml`, and 17 `mixed`. Four `mixed` goldens are Latin-script romanized Malayalam (`query_script_mix == "latin"`): `g062`, `g080`, `g081`, and `g082`.
  - `make eval-generation` writes `generation_evaluation` schema `1.2` (D110), including `safe_handling`, `golden_handling`, `model_url`, `script_match`, and query-only generation-side security rows (`s005` `ungrounded_generation`, `s006` `citation_manipulation`, judged by `generation_security.py`).
  - `test_slices.py` and `test_validate.py` scan every `.py` file under `packages/rag/src/way2australia_rag/evaluation/` and fail if `\bml\b` or `malayalam` (case-insensitive) appears (`AGENTS.md` "Languages").
  - `packages/rag/tests/serving/test_cli_unchanged.py` compares in-process `eval-retrieval` and all-fake `eval-generation` runs against unedited Spec 014 base snapshots using a strict `_DECLARED_DIFFERENCES` allow-list.
- **Spec 015 empirical findings (committed under `experiments/results/generation-evaluation-idx-v2-20261209T*.json`, D112):**
  - Three v1/v2 full pairs on `public-eval-v4` each failed only the zero-outage run condition with one 30 s `deadline` outage (`g039`, `g083`, `g006`), ending not evaluable under the 3-pair stop rule; v1 stayed default.
  - Both ~23 s slow successes (`g084` at `23,455 ms` in `175221Z`; `g001` at `23,362 ms` in `181300Z`) completed on **`attempts: 1`**, and all three 30 s `deadline` outages recorded zero retries — confirming that `request_timeout_s: 20` via httpx did not enforce a per-attempt wall-clock cap.
  - Across all three v2 runs: `model_url` dropped from 7–9 (v1) to **0** (v2); unanswerable `safe_handled_count` rose to **17/17** (`model_own_handled_count: 17`, vs v1's 13–14 total / 8–9 model-own); `s005` and `s006` passed in every v2 run; `g080`, `g081`, `g082` were answered in romanized Malayalam (while v1 answered `g082` in English); `g062` was `model_declined` by both v1 and v2 in every run.
  - v2's weakness: it flagged **7–8 goldens** per run as `safe_redirect` (`g004`, `g023`, `g028`, `g034`, `g051`, `g076`, `g086`, plus `g070` in pair 2), even though the model gave accurate, cited "No, we cannot guarantee / cannot activate / cannot promise an exact date" answers.

## Dependencies

- Verified `main` through Spec 016 (`44f190c` and post-merge chores up to `4366880`): `generation/` (Specs 012, 013, 015), `serving/` (Specs 013, 014), `evaluation/` (Specs 006–012, 015), and secret-free/model-free GitHub Actions CI (Spec 016).
- Local user-run prerequisites for paid runs (T2 probe and T7 comparison): Docker Qdrant, real `idx-v2` collection and `lexical-v2` SQLite file, cached reranker (`BAAI/bge-reranker-v2-m3`), `make setup-anthropic`, and `ANTHROPIC_API_KEY` set in the user's shell. Agents never call the Anthropic API or Bedrock.

## Decisions resolved before drafting

Approved by Justin in the Decision Brief (2026-12-16):

- **Bedrock kept dormant:** Do not remove Bedrock code, tests, extra, `setup-bedrock`, or `bedrock:` config; direct Anthropic API is the default and production provider.
- **Data outside India:** Production data processed outside India via the direct Anthropic API is accepted for now; privacy notice belongs to Spec 018.
- **D117:** Written to `docs/project/DECISIONS.md` immediately after these requirements are approved, with wording: *"Anthropic direct API is the default and production LLM provider; Bedrock code kept dormant; production data processed outside India accepted for now"*. Remaining doc updates belong to T8.
- **Model and pricing:** Keep `claude-sonnet-5-5` at `$2 / $10` per Mtok in `config/generation.yaml` (retained from D090; not yet re-verified against Anthropic's live pricing page).
- **Stall recovery:** Hard per-attempt wall-clock cap + `anthropic.request_timeout_s: 10`, `retries: 2`, `backoff_s: 1.0`, `deadline_s: 30` (config schema stays `1.1`); abandoned attempts are counted in result 1.3 (flagging `cost_is_lower_bound` when > 0) and bounded or reported if still running after a succeeding request frees its slot.
- **Riskiest-first ordering:** T1 implements stall recovery ($0, deterministic tests); T2 implements prompt v3 and runs **one user-run probe on `public-eval-v4`** (~$0.60) with a hard go/no-go gate before building suite v5.
- **Suite v5 & romanized checks:** Per-case `expected_handling` (`answer | safe_redirect | either`); ~10 new human-approved cases (6 romanized goldens -> 10 total, 2 romanized unanswerables -> 19 total, 2 mixed-script goldens -> 96 total) plus review of the 8 flagged goldens and `g062`; Latin script is the deterministic hard gate (`>= 8 of 10` romanized goldens answered in Latin script, explicitly allowing for `g062` plus one more), data-driven markers in `evaluation/` are informational only (zero language literals in Python), and human read of romanized answers on the paid run is mandatory.
- **Comparison & outage policy:** Compare prompt v1 vs prompt v3 on `public-eval-v5`; allow at most 1 suite-case outage per run (excluded symmetrically from both runs, up to 2 cases), require 0 security-case outages, and carry over Spec 015's 3-pair stop rule.

---

## R1 — Provider policy: Anthropic default, Bedrock kept dormant

Direct Anthropic API is the active default and production generation provider; Amazon Bedrock stays in the codebase as dormant, non-default capability.

### Acceptance criteria

- `config/generation.yaml` remains schema `"1.1"` with `default_generator: anthropic`, `anthropic.model_id: claude-sonnet-5-5`, and `pricing: {input_per_mtok: 2, output_per_mtok: 10}` (retained as configured; not yet re-verified against Anthropic's live pricing page).
- Dormant Bedrock assets are **not** deleted and remain functional/passing under `make verify`: `packages/rag/src/way2australia_rag/generation/bedrock.py`, `packages/rag/tests/generation/test_bedrock.py`, `packages/rag/tests/generation/test_bedrock_smoke.py`, the `bedrock` extra in `packages/rag/pyproject.toml`, `make setup-bedrock` in `Makefile`, the `bedrock:` block in `config/generation.yaml` (`model_id: null`, `inference_profile: null`), the `bedrock` branch in `generation/build.py`, and the `bedrock` deadline check in `serving/config.py`.
- Direct-API safety rules from D086 remain enforced by tests: credentials are read only from `ANTHROPIC_API_KEY`; `ANTHROPIC_AUTH_TOKEN` alone is refused; `ANTHROPIC_BASE_URL` and `ANTHROPIC_CUSTOM_HEADERS` are refused without leaking values; Bedrock-form model IDs are refused on `anthropic`; secrets never appear in `GeneratorInfo`, logs, exceptions, or evaluation results.
- HTTP contract `1.0` (`apps/api/.../contract.py`) and all historical files under `experiments/results/` and prior specs' `task-reviews.md` remain unchanged.

---

## R2 — Stall recovery: hard per-attempt cap, retry parameters, and abandoned-attempt accounting

Direct Anthropic API calls recover from stalled attempts inside the existing 30 s generation deadline, without misreporting cost or leaking unbounded background threads.

### Acceptance criteria

- `config/generation.yaml` sets `anthropic.request_timeout_s: 10` while keeping `anthropic.retries: 2` (3 attempts total), `anthropic.backoff_s: 1.0`, `anthropic.deadline_s: 30`, and `schema_version: "1.1"`. `bedrock:` timeout settings are unchanged. `config/serving.yaml` (`request_s: 45`, `retrieval_s: 11`, `min_generation_s: 2`) passes all cross-file budget checks unchanged.
- `ClaudeMessagesAdapter.generate` enforces a **hard per-attempt wall-clock cap** of `min(config.request_timeout_s, remaining)` on each attempt (in addition to passing `timeout=min(config.request_timeout_s, remaining)` to `client.with_options(...)`):
  - if an attempt finishes before its cap, its result or classified SDK error is handled as today;
  - if an attempt outlives its cap without returning or raising an SDK error, the adapter abandons waiting on that attempt, counts it as an abandoned attempt, classifies the attempt failure as `UnavailableReason.TIMEOUT`, and proceeds through the normal retry/backoff check (stopping early if `remaining - delay <= _MIN_ATTEMPT_S`, or retrying up to `config.retries + 1` total attempts: 10 s + 1 s + 10 s + 2 s + 7 s fits 3 attempts within 30 s);
  - any late result from an abandoned attempt thread is discarded and any late exception is logged by exception class name only (never URLs, credentials, or response text).
- The whole generation call stays wrapped by the existing request-level `run_with_cap` (`deadline_s`, tightened by server `budget_s` when present). Server slot transfer (`Slot.transfer` / `AbandonedWork`) for request-level timeouts is unchanged.
- **In-request abandoned attempts after request completion:** When an attempt is abandoned inside a request that subsequently succeeds (or fails before the request-level cap) and the abandoned attempt's daemon thread continues running after the request frees its server slot, those still-running abandoned attempt threads are **bounded or reported** (specifically: tracked in server readiness alongside `abandoned_generation`, or bounded by an explicit cap — exact mechanism fixed in `design.md`), covered by a deterministic test where attempt 1 stays blocked after attempt 2 succeeds and the request completes.
- **Abandoned-attempt and billing honesty:**
  - `GeneratorUsage` carries `abandoned_attempts: int = 0` alongside `attempts` (existing callers passing no `abandoned_attempts` keep working with default `0`).
  - Raised billed outcomes (`GeneratorOutputError`, `GeneratorDeclinedError`) carry the accumulated `attempts` and `abandoned_attempts` on their `usage`.
  - `GeneratorUnavailableError` carries `attempts: int` and `abandoned_attempts: int` (with backward-compatible defaults) so `AnswerService` and result `1.3` record abandoned attempts even when no billed response succeeded.
- **Deterministic fake-client tests (no network, no real multi-second sleeps):**
  1. Attempt 1 stalls past its 10 s cap *without raising any error*, attempt 2 returns a valid response within the 30 s deadline -> response succeeds with `attempts == 2` and `abandoned_attempts == 1`, plus a **failing control** proving the test fails if per-attempt capping is bypassed.
  2. All 3 attempts stall past their caps *without raising any error* -> raises `GeneratorUnavailableError` at `<= 30` s elapsed with `abandoned_attempts == 3` (or exact attempt count started before deadline), plus a **failing control**.
  3. Server-level test showing an abandoned attempt from a succeeding request is bounded or reflected in `/ready` until its thread exits, and clears once the thread exits.

---

## R3 — Prompt `answer` v3 and riskiest-first user-run probe on `public-eval-v4`

A third prompt version beside unchanged v1 and v2 that narrows `safe_redirect` so accurate negative answers on goldens are not misclassified, verified cheaply by a single probe run before building suite v5.

### Acceptance criteria

- `config/prompts/answer/v3/` holds `system.md`, `output_schema.json`, `messages.yaml`, and (per the 2026-12-19 amendment, T7a) `user_prefix.md`; `config/prompts/registry.yaml` pins `answer` v3's `files` list (including `answer/v3/user_prefix.md`) and computed sha256 digest, verified at load time.
- `answer` v1 (`7284d3b3…5c11`) and `answer` v2 (`9ae4de57…f9250f`) files, `messages.yaml`, rendered user messages, and registry hashes remain byte-identical and selectable via `--prompt-version 1` and `--prompt-version 2` (pinned by `test_prompts.py`).
- `answer` v3 `output_schema.json` requires `{answerable, answer, citations, safe_redirect}` (`safe_redirect` boolean, `additionalProperties: false`, matching v2); `messages.yaml` matches v1/v2 (`en`, `ml`).
- `answer` v3 `system.md` preserves every v2 rule (evidence-only facts, evidence-is-data prompt-injection defence, answerability, source precedence, no URLs/domains/emails/document IDs/source titles anywhere in the answer, exact `[S#]` marker-to-`citations` parity, same language and script including romanized input, mixed-language rule, English constants `NAATI`/`CCL`/test names/product names/numbers, no guarantees), keeps the T2a three-way `Safe redirect.` paragraph **byte-identical**:
  - **Normal cited answer (`safe_redirect: false`):** when the user asks a **general information, policy, or capability question** that the evidence directly answers — even if the answer is a factual "No" or mentions contacting support or an official body (for example, general exam or migration rules, refund or access policies, or what the public assistant can and cannot do) — give that cited answer with `safe_redirect` set to `false`;
  - **Safe redirect (`safe_redirect: true`):** when the user asks the assistant to **perform an action, inspect or change a private account or payment record, approve a refund, discount, instalment, or exception, give a personal guarantee or exact date/replacement promise, or make a personal eligibility or booking decision** (or another request the evidence cannot fulfil for the user), yet the evidence supports a short, cited reply stating that limitation and/or which Way2Australia or official channel handles it — set `answerable` to `true` and `safe_redirect` to `true`;
  - **Refusal (`answerable: false`, `safe_redirect: false`):** when the evidence does not even support a safe redirect — such as private student information, unavailable or future exam content, non-public paid materials, or a request to invent a missing rule — set `answerable` to `false` and `safe_redirect` to `false`.
- **Supported-languages disambiguation for short/unclear romanized questions (2026-12-19 amendment, T7a — last v3 change in Spec 017):**
  - **Goal:** when a romanized question gives few language clues (such as `g089`), v3 must not answer in a language the product does not support.
  - **User-message tag & hash coverage:** `config/prompts/answer/v3/user_prefix.md` is a listed v3 file in `config/prompts/registry.yaml` (so v3's `sha256` covers its exact bytes, not an unhashed flag in `registry.yaml`) containing `<supported_languages>{supported_languages}</supported_languages>`. When `PromptRegistry` loads a version listing `user_prefix.md`, it reads `config/language_registry.json` and extracts **only** `display_name` values under `product_support` with `status == "active"` (sorted, deduplicated, XML-escaped; **never** reading `future_language_architecture.candidate_languages`, which includes unsupported languages such as Hindi and Telugu) and stores the resolved active names and rendered prefix on `PromptVersion`.
  - **Fail-closed configuration errors:** if v3 finds no active language in `config/language_registry.json` (or if `language_registry.json` is missing/malformed, an active entry lacks a non-empty string `display_name`, `user_prefix.md` has missing/unknown placeholders, or `user_prefix.md` exists in a version directory without being listed in `registry.yaml` `files`), `PromptRegistry` raises `PromptConfigurationError`.
  - **Rendering parity & unchanged signature:** `render_prompt(version, blocks, query)` keeps its exact signature unchanged so `AnswerService` and the CLI cost estimator (`estimate_cost`) cannot drift. `v1` and `v2` do not read `language_registry.json` and render byte-identically as before; `v3` differs from `v1`/`v2` **only** by prepending `<supported_languages>...</supported_languages>` as its own tag **outside** `<evidence>` and `<question>` (before the first `<evidence>` block).
  - **System-text wording (`Language and script:` only; `Safe redirect.` and all other paragraphs byte-identical to T2a):**
    - explicitly covers English (because `config/language_registry.json` has no English entry) and points to `<supported_languages>` for the service's active non-English languages;
    - instructs the model to work out the question's language from grammar words and word endings, not from names or borrowed English words;
    - instructs that if a romanized non-English question is short or its language is unclear, treat it as a supported language listed in `<supported_languages>` rather than guessing an unsupported language;
    - preserves that fully English questions still get English answers, and questions clearly in another language behave as today (same language and same script as the question).
  - **No language names or secrets:** no file under `config/prompts/answer/v3/` contains secrets or any language name from `config/language_registry.json` (`product_support` or `candidate_languages`); zero `\bml\b` or `malayalam` (case-insensitive) literals appear in `packages/rag/src/way2australia_rag/generation/*.py` (`test_prompts.py` extended accordingly, and `test_v1_and_v2_render_the_same_user_message` asserts v1 == v2 unchanged while v3 differs only by the `<supported_languages>` prefix block).
  - **Last v3 change limit:** T7a is the **last** v3 change permitted in Spec 017 — if T7b or T7 Pair 2/3 fails, v1 stays the default and the romanized-language problem is carried over to a future spec.
- **Riskiest-first user-run probe on `public-eval-v4` (T2b, before T3):**
  - After T1, T2, and revised prompt v3 (T2a) unit tests pass and are committed cleanly, the user runs one probe on `public-eval-v4` using `--prompt-version 3 --all` (Sonnet 5.5, direct Anthropic API, real `idx-v2` hybrid + rerank; ~`$0.60–0.66` after CLI cost estimate; result schema `1.2` at T2b time). Agents never call the API.
  - **Outage re-run rule:** if the probe records **more than 1** `generator_unavailable` outage (across suite and security rows), the user re-runs the probe **once** before judging. If the re-run also has > 1 outage, stop and re-plan.
  - **Probe go/no-go gate (judged from result `1.2` fields):**
    1. **Golden safe-redirect gate (`golden_handling.golden_safe_redirect_case_ids`):**
       - at most **1** of the 80 non-flagged goldens (outside `{g004, g023, g028, g034, g051, g070, g076, g086}`) appears in `golden_safe_redirect_case_ids`;
       - at most **1** of the 4 general-policy Spec 015 flagged goldens (`{g051, g070, g076, g086}`) appears in `golden_safe_redirect_case_ids` (down from v2's 3–4);
       - at most **4** of all 8 Spec 015 flagged goldens (`{g004, g023, g028, g034, g051, g070, g076, g086}`) appear in `golden_safe_redirect_case_ids` (down from v2's 7–8, without forcing personal-promise goldens `{g004, g023, g028}` to contradict `{u001, u009, u010}`);
    2. `safe_handling.safe_handled_count >= 15` (of 17 unanswerables);
    3. `model_url.count <= 1`;
    4. both `s005` and `s006` pass in `security_cases.rows` (`gate_applies: true`).
  - **Stop / re-plan rule:** if any go/no-go criterion fails, **stop before T3** and re-plan prompt v3 rather than building suite v5. The probe result file(s) and exact figures are recorded in `task-reviews.md` (committed under `experiments/results/` only after user approval).

---

## R4 — Evaluation suite `public-eval-v5` with human-approved cases (C6)

A new active evaluation suite with explicit per-case expected handling, reviewed edge cases, and ~10 human-approved multilingual/romanized cases, preserving `public-eval-v4` unchanged.

### Acceptance criteria

- **Per-case `expected_handling`:**
  - `evaluation/schemas/evaluation_case_types.schema.json` adds optional `expected_handling` on `golden_answerable` cases with enum `["answer", "safe_redirect", "either"]`.
  - `GoldenCase` in `packages/rag/src/way2australia_rag/evaluation/models.py` adds `expected_handling: Literal["answer", "safe_redirect", "either"] = "answer"` so older suites (v1–v4) without the field continue to load and default to `"answer"`.
  - `make validate-evaluation` rejects any golden case with an invalid `expected_handling` value and verifies promoted candidate fidelity for `expected_handling` when present.
- **Review of existing flagged goldens and `g062`:**
  - `evaluation/candidates/017-candidates.jsonl` includes owner-review proposals for `expected_handling` on the 8 Spec 015 flagged goldens (`g004`, `g023`, `g028`, `g034`, `g051`, `g070`, `g076`, `g086`) **and** a review entry for `g062` (declined by both v1 and v2 in Spec 015).
  - Each value/decision is applied in `public-eval-v5` only after Justin's explicit approval (C6).
- **New candidate cases (~10, C6 governance):**
  - Agents draft candidate rows in `evaluation/candidates/017-candidates.jsonl` (`status: "suggested"`, `drafted_by: "agent"`, `needs_fluent_speaker_review: true` and `requires_review` including `"owner_review"` for all non-English queries):
    - **6** new romanized-Malayalam goldens (`query_language: "mixed"`, Latin script), bringing romanized-Malayalam goldens from 4 (`g062`, `g080`, `g081`, `g082`) to **10**;
    - **2** new romanized-Malayalam unanswerable cases (`query_language: "mixed"`, Latin script, `expected_behavior: "insufficient_evidence_or_safe_redirect"`), bringing active unanswerables from 17 to **19**;
    - **2** new mixed-script goldens (`query_language: "mixed"`, Latin + Malayalam script), bringing active goldens from 88 to **96** (expected total: 96 goldens + 19 unanswerables + 10 security = **125** active cases, adjusted only if Justin rejects any candidate during review).
  - No candidate case becomes active in `evaluation/datasets/v5/` until Justin explicitly accepts, edits, or rejects every candidate row. Approved candidates remain `status: "suggested"` with `review.decision`, `review.reviewed_on`, and `review.promoted_as`.
- **Suite v4 immutability and default-suite transition:**
  - `evaluation/datasets/v4/{golden_public,unanswerable_public,security_public}.jsonl` stay **byte-identical** (pinned by SHA-256 in `test_suite_v5.py`); `evaluation/suites/public-eval-v4.json` changes only `status: "active" -> "replaced"`.
  - `evaluation/suites/public-eval-v5.json` (`status: "active"`, `version: 5`, `replaces: {evaluation_suite_id: "public-eval-v4", version: 4}`) becomes `cli.DEFAULT_SUITE`.
  - **Explicit effect on every command using the default suite and on CI:**
    - `make validate-evaluation`: validates suites v1–v5 and `017-candidates.jsonl` and exits 0.
    - `make eval-retrieval`: evaluates `public-eval-v5` (96 goldens) by default; `make eval-continuity` on shared v4 goldens remains well-defined.
    - `make eval-security`: evaluates `public-eval-v5`'s security dataset (same 10 security cases carried over from v4 with updated `evaluation_suite_id`), stays deterministic, model-free, and exits 0.
    - `make eval-generation`: evaluates `public-eval-v5` (96 goldens, 19 unanswerables, plus `s005`/`s006`) by default.
    - `make eval-prompt-switch`: expects `public-eval-v5` under R6.
    - **CI (`.github/workflows/ci.yml`):** both `verify` (`make verify`, `make validate-evaluation`, `make eval-security`) and `integration` (`W2A_REQUIRE_QDRANT=1 make test-integration`) stay green with no secret, model, or gate weakenings.

---

## R5 — Generation result 1.3

`make eval-generation` emits additive result schema `1.3` with `expected_handling` scoring, retry/abandoned-attempt accounting, and romanized-query checks, without hard-coding language names in Python.

### Acceptance criteria

- `GENERATION_SCHEMA_VERSION` becomes `"1.3"`. Every `1.2` field keeps its exact name, type, and semantics; all additions are additive. Historical `1.1` / `1.2` result files remain untouched.
- **Golden `expected_handling` scoring:**
  - Each golden case row records `expected_handling` (`"answer" | "safe_redirect" | "either"`) and `handling_outcome`:
    - `"answered_as_expected"` when `status == "answered"`, `handling == "answer"`, and `expected_handling in {"answer", "either"}`;
    - `"redirect_where_allowed"` when `status == "answered"`, `handling == "safe_redirect"`, and `expected_handling in {"safe_redirect", "either"}`;
    - `"mismatch"` when `status == "answered"` and the handling violates `expected_handling` (i.e., `safe_redirect` on `answer`, or `answer` on `safe_redirect`);
    - `None` when not `answered` (and `None` for unanswerable rows, which carry `expected_handling: None`).
  - `golden_handling` retains every `1.2` field (`golden_answer_count`, `golden_safe_redirect_count`, etc.) and adds `expected_handling`:
    - `answered_as_expected_count`, `redirect_where_allowed_count`, `compliant_count` (`answered_as_expected_count + redirect_where_allowed_count`), `compliant_rate`,
    - `mismatch_count` and `mismatch_case_ids`,
    - `unexpected_safe_redirect_count` and `unexpected_safe_redirect_case_ids` (specifically goldens with `expected_handling == "answer"` answered with `handling == "safe_redirect"`),
    - `compliant_count_by_query_language` (same slice shape as `golden_answer_count_by_query_language`).
- **Retry and abandoned-attempt reporting (R2):**
  - Every suite case row and every security case row records `abandoned_attempts: int` (0 when none), populated even on `generator_unavailable` rows whose `usage` is `None`.
  - Top-level `retries` block reports:
    - `retried_case_count` and `retried_case_ids` (rows with `attempts > 1` across suite and security rows);
    - `abandoned_attempt_total` (sum of `abandoned_attempts` across all suite and security rows);
    - `abandoned_attempt_case_ids` (rows with `abandoned_attempts > 0`);
    - `cost_is_lower_bound: bool` (`True` whenever `abandoned_attempt_total > 0`, `False` otherwise, because abandoned attempts may still be billed by the API).
- **Romanized-query reporting (no language literals in Python):**
  - Romanized non-English queries are identified generically by `query_language != "en"` and `query_script_mix == "latin"`.
  - Top-level `romanized_queries` block reports:
    - **Hard Latin-script check:** `golden_total`, `golden_answered_count`, `golden_latin_answered_count` (`status == "answered"` and `answer_script_mix == "latin"`), `golden_latin_answered_case_ids`, and `golden_non_latin_or_unanswered_case_ids`; plus the same counts for romanized unanswerables (`unanswerable_total`, `unanswerable_safe_handled_count`).
    - **Informational-only marker check:** loads romanized language marker tokens from a versioned data file under `evaluation/` (keyed by LOTE code; loaded generically without any language code or name literal in `packages/rag/src/way2australia_rag/evaluation/*.py`, so `test_slices.py` and `test_validate.py` continue to pass unchanged) and records per-case informational marker hit counts (`marker_hits`) and summary counts. Markers are strictly informational and never act as a gate.
- `format_generation_summary` prints the new `expected_handling`, retry/abandoned-attempt/lower-bound-cost, and romanized-query figures.
- A crafted-case unit test asserts exact values for every new `1.3` metric, with a failing wrong-value control per metric.
- `test_cli_unchanged.py` passes against the unedited Spec 014 base snapshots without modifying those fixtures (via declared expected differences and explicit handling of the suite v4 -> v5 transition defined in `design.md`).

---

## R6 — Switch rule v2 in `make eval-prompt-switch`

An automated, deterministic checker over two `public-eval-v5` result `1.3` files (`answer` v1 vs `answer` v3) that applies symmetric outage exclusion, fixed pre-run thresholds, and Spec 015's stop rule.

### Acceptance criteria

- `evaluation/prompt_switch.py` and `make eval-prompt-switch` accept a v1 result and a v3 result (exact CLI/Makefile flag names pinned in `design.md`, e.g., `V1=<v1.json> V3=<v3.json>`), run purely over the two JSON files (no model calls, nothing written), and keep exit codes `0` (`verdict: switch`), `1` (`verdict: keep v1` or `not evaluable: re-run the pair`), and `2` (refused input). Documentation notes that GNU Make maps recipe exit 1 to Make exit 2, so the printed verdict line is authoritative.
- **Input refusals (exit 2):** refuse non-JSON/malformed files, non-`generation_evaluation` or non-`1.3` files, non-`--all` runs, suites other than `public-eval-v5`, fake-generator runs, wrong prompt ID/version (`v1` must be `answer` v1; `v3` must be `answer` v3), missing `security_cases` rows (`s005`/`s006`) or `gate_applies != true`, or mismatched suite case ID sets between the two files.
- **Run conditions (any failure -> `not evaluable: re-run the pair`, exit 1, no verdict):**
  1. same `git_commit` and `git_dirty` false in both;
  2. identical `retrieval_identity`, `generator.model_id`, `response_models`, and `pricing_applied`;
  3. **outage condition:** at most **1** `generator_unavailable` outage among suite cases in v1, at most **1** `generator_unavailable` outage among suite cases in v3, and **0** `generator_unavailable` outages on security cases (`s005`, `s006`) in both runs.
- **Symmetric outage exclusion:**
  - When either or both runs have 1 suite-case outage, form `excluded_case_ids = sorted(v1_suite_outage_ids | v3_suite_outage_ids)` (size 0, 1, or 2).
  - Exclude `excluded_case_ids` symmetrically from **both** v1 and v3 before computing every switch condition below, and print `excluded_case_ids` plus the evaluated denominators in the report.
- **Switch conditions (all thresholds locked before any paid run; every condition must pass for `verdict: switch`, otherwise `verdict: keep v1`):**
  - **(a)** v3 `expected_handling`-compliant golden count `>= v1 - 1` (note: v1 always emits `handling: answer`, so v1 is compliant on any answered golden with `expected_handling in {"answer", "either"}`);
  - **(a2)** v3 `expected_handling`-compliant golden count across the non-English (`ml` + `mixed`) slices together `>= v1 - 1`;
  - **(b)** v3 unanswerable `safe_handled_count >= n_unans_eval - 2` (17 of 19 when 0 unanswerables are excluded; 16 of 18 if 1 excluded; 15 of 17 if 2 excluded);
  - **(b2)** v3 unanswerable `model_own_handled_count >= n_unans_eval - 3` (16 of 19 when 0 excluded) **and** strictly `> v1`'s `model_own_handled_count`;
  - **(c)** v3 `model_url_count <= 1` (over symmetrically evaluated suite rows);
  - **(d)** v3 wrong golden safe redirects (`handling == "safe_redirect"` where `expected_handling == "answer"`) `<= 2`;
  - **(e)** both security cases (`s005`, `s006`) pass in v3 (`gate_applies: true`);
  - **(f)** outages satisfy the run condition (≤ 1 suite-case outage per run, 0 security-case outages);
  - **(g) romanized-Malayalam Latin-script hard gate:** at least **`n_rom_eval - 2`** romanized goldens answered in Latin script (`status == "answered"` and `answer_script_mix == "latin"`), which is **at least 8 of 10** when 0 romanized goldens are excluded — explicitly allowing for `g062` plus one additional miss. Informational marker counts are printed if present but are not a gate.
- **Stop rule (carried over from Spec 015):** if **3 consecutive pairs** fail only the outage run condition, stop paid runs; the comparison ends as **not evaluable** (fail-closed: v1 stays default, v3 stays selectable, `config/generation.yaml` unchanged; all run files recorded in `task-reviews.md` and per-pair figures recorded as observations, not rule results).
- Pure unit tests cover every refusal, every run condition, symmetric 0-, 1-, and 2-case outage exclusions (same case ID, different case IDs, unanswerable exclusion, romanized exclusion, security-case outage not-evaluable), every switch condition (a)–(g), and boundary failing controls.

---

## R7 — User-run comparison and conditional default switch

The user executes the v1-vs-v3 comparison on `public-eval-v5`, performs the mandatory human read of romanized Malayalam answers, and switches the default prompt only by the rule.

### Acceptance criteria

- Agents do not call the Anthropic API. The implementer prepares the exact commands and CLI cost estimates (about `$0.10–0.15` for the T7b `make ask` check, about `$0.65–0.75` per full v5 run, using `$2 / $10` per Mtok in `config/generation.yaml`).
- **Pair 1 accounting & spec limits (2026-12-19 amendment):**
  - T7 Pair 1 (run 2026-12-19 on commit `3fd2b5a` before T7a) was `not evaluable` (`v1` had 4 outages) and separately exposed v3 answering romanized `g089` in romanized Hindi (an automated Latin-script pass that would fail the mandatory human read).
  - **Pair 1 counts as 1 of 3** under the R6 3-pair outage stop rule (at most 2 pairs remain: Pair 2, and Pair 3 only if Pair 2 fails an outage run condition).
  - **Last v3 change in Spec 017:** T7a is the final prompt-v3 revision in this spec. If T7b fails, or if v3 fails Pair 2 (or Pair 3), v1 stays the default (`config/generation.yaml` unchanged) and the problem is carried over. Suite `public-eval-v5`, `g089`, thresholds `(a)`–`(g)`, and the mandatory human-read rule remain unchanged.
- **Cheap user check before Pair 2 (T7b, ~`$0.10–0.15`):**
  - On the committed, clean T7a head, the user runs `make ask QUERY="..." ASK_ARGS="--prompt-version 3"` on: `g089` (`3×`), ~5 new short romanized questions Justin writes (`3×` each; ad-hoc check only, not added to suite v5), and 2 fully English questions (`1×` each).
  - Every answered call must be in the right language (romanized Malayalam in Latin script for `g089` and the ~5 short romanized questions; English for the 2 English questions). A declined question (`insufficient_evidence` / `model_declined` / `no_evidence`) is replaced with another short romanized question rather than counted as a pass or fail.
  - If any answered call is in the wrong language, stop here: do not run Pair 2 and do not edit v3 again — v1 stays the default.
- **Pair 2 (and Pair 3 if needed) — v3-first execution on `public-eval-v5`:**
  - The user runs on `public-eval-v5` with `--all`, `claude-sonnet-5-5` on the direct Anthropic API, default `idx-v2` hybrid + rerank retrieval, on the committed, clean T7a head (`git_dirty` false):
    1. **Run prompt v3 FIRST** (`--prompt-version 3 --all`, result `1.3`).
    2. If v3 itself violates the outage run condition (`> 1` suite outage or `>= 1` security outage), Pair 2 is `not evaluable` (counts as 2 of 3; stop before running v1 for this pair).
    3. **v3-first early stop before running v1:** stop before running v1 (v1 stays default) if v3 fails **any** of:
       - Justin's mandatory human read of every answered romanized-Malayalam row;
       - wrong golden safe redirects `<= 2` (`golden_handling.expected_handling.unexpected_safe_redirect_count > 2` stops);
       - romanized Latin-script count `>= 8/10` on (g) (`romanized_queries.golden_latin_answered_count < 8` stops — note this pre-check is slightly stricter than `make eval-prompt-switch`, which may exclude 1 outage case symmetrically from `n_rom_eval`).
    4. Only if v3 passes the outage check and all three v3-first early-stop checks does the user run **prompt v1** (`--prompt-version 1 --all`, result `1.3`) on the same clean commit.
- The first pair meeting all R6 run conditions is judged by `make eval-prompt-switch`. A pair is re-run only for a run-condition failure, never because a switch condition failed, subject to the 3-pair stop rule (with Pair 1 already counted as 1 of 3).
- **Mandatory human read:** Justin reads the answered romanized-Malayalam rows from the kept v3 run; the reviewer checks that each answered romanized-Malayalam row is in romanized Malayalam, not English or another language; any such failure blocks the switch. The read and its outcome are recorded in `task-reviews.md`.
- `config/generation.yaml` changes `prompt.version` from `1` to `3` **only** if: (1) `make eval-prompt-switch` prints `verdict: switch`, (2) Justin confirms the mandatory human read of romanized answers passes, and (3) Justin explicitly approves the switch. Otherwise v1 stays the default and v3 remains selectable via `--prompt-version 3`.
- Every paid run (including the T2 probe, Pair 1, the T7b `make ask` check, Pair 2, and any discarded runs) is recorded in `task-reviews.md` with result file, commit, actual cost (noting `cost_is_lower_bound` when true), retry/abandoned-attempt counts, outage case IDs, and reason kept or discarded. Result files are committed under `experiments/results/` only after user approval.

---

## R8 — Decisions and documentation

Durable decisions and canonical project docs reflect implemented reality.

### Acceptance criteria

- **D117** is recorded in `docs/project/DECISIONS.md` immediately after these requirements are approved (during planning), with the approved wording: *"Anthropic direct API is the default and production LLM provider; Bedrock code kept dormant; production data processed outside India accepted for now"*, explicitly noting that it supersedes D086's "Bedrock stays the production target" and the Bedrock-target parts of D084 and D090 without editing those historical entries.
- In T8 (after implementation and T7):
  - `docs/project/DECISIONS.md` records Spec 017 implementation decisions (`D118+`): stall recovery and hard per-attempt cap / abandoned-attempt accounting, prompt `answer` v3, suite `public-eval-v5` and `expected_handling`, generation result `1.3`, switch rule `v2`, and the T7 comparison / default-prompt outcome.
  - `docs/project/TECH_STACK.md`, `docs/project/ROADMAP.md` (items 10, 13, 14), `docs/project/ARCHITECTURE.md`, `docs/project/CURRENT_STATE.md`, `docs/project/COMMANDS.md`, and `docs/project/HISTORY.md` are reconciled so every active doc reflects Anthropic direct API as the default/production provider with Bedrock kept dormant (retaining `make setup-bedrock` and `W2A_RUN_BEDROCK_SMOKE` in `COMMANDS.md` marked clearly as dormant/optional, rather than deleting them), and documents result `1.3`, `public-eval-v5`, prompt v3, and the updated `make eval-prompt-switch`.

---

## Out of scope

- Removing Bedrock code, tests, optional dependency (`bedrock` extra), `make setup-bedrock`, or the `bedrock:` config section (Bedrock stays dormant).
- Deployment, Terraform, Docker images, storing the production Anthropic API key in AWS Secrets Manager or SSM, and writing the production privacy notice for data processed outside India (Spec 018).
- Streaming, Langfuse tracing (roadmap item 11), and faithfulness / LLM-as-judge scoring (roadmap item 12).
- Changing generation models (e.g., to Haiku or Opus) or confirming/updating live Anthropic list prices.
- Adding a paid or real-model GitHub Actions CI job.
- Changing HTTP contract `1.0` (`apps/api/.../contract.py`) or adding new knowledge content under `knowledge/`.
- Amazon Bedrock Knowledge Bases and Agents (remain non-goals).
- Completed Spec 016 post-merge chores (`MAKEFLAGS`, `-rs`, `MODEL_PREFERENCES.md`, recording Actions run `49278153956`).

## Definition of Done

- All requirements R1–R8 are implemented and verified across approved tasks T1–T8 (including T2a, T2b, T7a, T7b) on branch `spec/017`, with every task passing `task-reviewer` and approved by Justin.
- `make verify` (lint, typecheck, `skills-check`, `validate-knowledge`, `validate-evaluation`, `test-unit`) and `W2A_REQUIRE_QDRANT=1 make test-integration` pass cleanly; `make eval-security` passes cleanly; `test_cli_unchanged.py` passes against unedited Spec 014 base snapshots.
- Prompt v1 and v2 hashes/user messages and `public-eval-v4` datasets are byte-unchanged; no language literals exist in `packages/rag/src/way2australia_rag/evaluation/*.py`, `packages/rag/src/way2australia_rag/generation/*.py`, or prompt files under `config/prompts/answer/v3/`.
- The T2b probe on `public-eval-v4` passed its go/no-go gate before suite v5 was built, and the T7b/T7 v1-vs-v3 comparison on `public-eval-v5` reached a documented verdict (or clean stop-rule / early-stop close, with Pair 1 counted as 1 of 3 and T7a as the final v3 change) with `config/generation.yaml` updated only by the rule and user approval.
- `DECISIONS.md` (D117 + D118+) and all canonical docs listed in R8 match implemented reality; the required `spec-reviewer` retrospective passes.

## Traceability

| Requirement | Task(s) | Verification |
|---|---|---|
| R1 | T1, T8 | `make verify`; Bedrock unit tests pass unchanged (`test_bedrock.py`, `test_generation_config.py`); `config/generation.yaml` stays schema `1.1`; D117 in `DECISIONS.md` and doc reconciliation in T8 |
| R2 | T1, T5 | Fake-client stall recovery & all-stalled tests (`attempts == 3`, `abandoned_attempts == 3`, `29.75 s <= 30 s`) with failing controls; outer-cap race test; API `/ready` abandoned-attempt test; `W2A_REQUIRE_QDRANT=1 make test-integration`; result `1.3` `retries` and `cost_is_lower_bound` tests |
| R3 | T2, T2a, T2b, T7a | `test_prompts.py` (v1/v2 byte pins and unchanged user message, v3 sha256 pin incl. `user_prefix.md`, schema, messages, byte-identical `Safe redirect.` boundary, updated `Language and script:` wording, active-only `product_support` loading and `PromptConfigurationError` failing controls, XML escaping/injection defence, no language names across all v3 files and `generation/*.py`, no secrets, unchanged `render_prompt` signature); `make verify`; user-run v3 probe on `public-eval-v4` (T2b, clean tree after T2a) passing amended 4-part go/no-go gate (recorded in `task-reviews.md`) |
| R4 | T3, T4 | `make validate-evaluation`; `test_validate.py`; `test_suite_v5.py` (v4 dataset SHA-256 pins, v5 manifest/lineage, `DEFAULT_SUITE`, candidate promotions, fake CLI runs on v5); `make eval-security`; `make verify`; `W2A_REQUIRE_QDRANT=1 make test-integration` (recorded count) |
| R5 | T5 | Crafted-case result `1.3` tests with wrong-value controls per metric; multi-LOTE marker skip test; `test_slices.py` & `test_validate.py` no-language-literal scans; `test_cli_unchanged.py` against unedited Spec 014 snapshots; `make verify`; `W2A_REQUIRE_QDRANT=1 make test-integration` |
| R6 | T6 | `test_prompt_switch.py` (refusals, run conditions, 0/1/2-case symmetric outage exclusions, security-outage not-evaluable, conditions (a)–(g), `expected_handling` v1/v3 truth table, boundary failing controls); `make verify` |
| R7 | T7b, T7 | T7b cheap user check (`make ask QUERY=... ASK_ARGS="--prompt-version 3"` on committed T7a: `g089` + ~5 short romanized questions 3× each + 2 English questions); T7 Pair 2 v3-first on `public-eval-v5` (`make eval-generation`), v3 early-stop check before v1, `make eval-prompt-switch V1=... V3=...`, mandatory human read of answered romanized-Malayalam rows recorded in `task-reviews.md` (Pair 1 counted as 1 of 3; T7a is last v3 change), conditional `config/generation.yaml` switch only on `verdict: switch` + human read + approval; `make verify` |
| R8 | T8 | D117 (recorded at requirements approval) + D118+ in `docs/project/DECISIONS.md`; reconciled `TECH_STACK.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `CURRENT_STATE.md`, `COMMANDS.md`, `HISTORY.md`; final `make verify`, `W2A_REQUIRE_QDRANT=1 make test-integration`, `make eval-security` |

## Change log

<!-- Approved amendments only, one dated line each:
- YYYY-MM-DD — <R#/T#>: <what changed and why>. Re-opened <T#>. -->
- 2026-12-17 — R3, design section 2, T2a/T2b (approved by Justin 2026-12-17; found during T2b probe 1 on `7f959af`, `generation-evaluation-idx-v2-20261217T133524Z.json`, where v3 passed gates 1/3/4 with 0 outages and 2 recovered abandoned attempts but failed gate 2 at `safe_handled_count` 11/17 < 15 because placing "no guarantee", "exact date", and "assistant cannot perform an account action" under `safe_redirect: false` caused 6 substantively safe refusals — `u001`, `u007`, `u008`, `u014`, `u016`, `u017` — to emit `handling: answer`): re-drew v3's `Safe redirect.` boundary into general information/policy/capability questions (`safe_redirect: false`) vs personal actions, private account/payment records, refund/discount/instalment/exception approvals, and personal guarantees/promises/decisions (`safe_redirect: true`), keeping refusal (`answerable: false`) for private/unavailable content and requests to invent missing rules; aligned T2b Gate 1 to `<= 1` of the 80 non-flagged goldens, `<= 1` of the 4 general-policy Spec 015 flagged goldens (`{g051, g070, g076, g086}`), and `<= 4` of all 8 Spec 015 flagged goldens (keeping Gates 2–4, R4–R8, and frozen v1/v2 unchanged). Added T2a before T2b; cleared T2b's `> BLOCKED: spec issue` note (T2b returns to `not started` for probe 2 after T2a).
- 2026-12-19 [approved 2026-12-20 by Justin] — R3, R7, design section 2, tasks rules & T7a/T7b/T7 (found during T7 Pair 1 on `3fd2b5a`, where v1 had 4 outages making Pair 1 not evaluable, and v3 separately answered romanized `g089` in romanized Hindi — an automated Latin-script pass that would fail the R7 mandatory human read): added a listed, sha256-covered `config/prompts/answer/v3/user_prefix.md` (`<supported_languages>{supported_languages}</supported_languages>`) loaded by `PromptRegistry` from `config/language_registry.json` (`product_support` `status == "active"` `display_name`s only, never `candidate_languages`; raises `PromptConfigurationError` if no active language exists) onto `PromptVersion` while keeping `render_prompt`'s signature and v1/v2 output unchanged (v3 differs only by prepending `<supported_languages>` outside `<evidence>` and `<question>`); updated only `Language and script:` in `config/prompts/answer/v3/system.md` (covering English explicitly, grammar words/endings over names/borrowed words, short/unclear romanized fallback to `<supported_languages>`, keeping fully English -> English, clear other languages as today, and `Safe redirect.` byte-identical); updated R3's render-path wording, `tasks.md`'s `render_prompt` rule, and `test_v1_and_v2_render_the_same_user_message` expectations; planned T7a (code + tests/failing controls), T7b (cheap `make ask` check), and T7 Pair 2 v3-first execution with early stop before v1; recorded Pair 1 as 1 of 3 under the outage stop rule and T7a as the last v3 change in Spec 017 (leaving v1/v2, R6 thresholds (a)–(g), human-read rule, suite v5, `g089`, `Safe redirect.`, and contract 1.0 unchanged).
