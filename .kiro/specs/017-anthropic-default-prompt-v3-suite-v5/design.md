# 017 — Anthropic Default Generation, Prompt v3 and Suite v5 Design

Status: approved (2026-12-17; Safe-redirect boundary amended 2026-12-17; v3 supported-languages amendment approved 2026-12-19/20, see requirements.md Change log)

## Design summary

Spec 017 makes direct Anthropic API generation (`claude-sonnet-5-5`) dependable and decisively evaluable before deployment (Spec 018), while keeping Amazon Bedrock code intact and dormant (D117) and leaving HTTP contract `1.0`, retrieval, reranking, and authorization unchanged.

The design has six connected parts:

1. **Stall recovery via hard per-attempt wall-clock capping (R2):** Lower `anthropic.request_timeout_s` from `20` to `10` in `config/generation.yaml` (keeping `retries: 2`, `backoff_s: 1.0`, `deadline_s: 30`, and schema `1.1`) and wrap each attempt inside `ClaudeMessagesAdapter` with a hard wall-clock cap (`run_with_cap`), giving up `0.25 s` before the outer request cap so an all-stalled call raises cleanly with exact `attempts == 3` and `abandoned_attempts == 3`. A shared thread-safe `AttemptCounters` context carries exact counts even if the outer `run_with_cap` ever wins a scheduling race. Still-running abandoned attempt threads after a succeeding request frees its server slot are reported in `GET /ready` (`abandoned_generation` / `abandoned_in_flight`) until those threads exit.
2. **Prompt `answer` v3 and riskiest-first probe (R3):** Add `config/prompts/answer/v3/` beside byte-unchanged v1 and v2 (sha256-pinned in `registry.yaml`) with a narrowed `safe_redirect` clause validated by the T2b probe on `public-eval-v4`, and (per the 2026-12-19 amendment, T7a) a hash-covered `user_prefix.md` (`<supported_languages>{supported_languages}</supported_languages>`) loaded by `PromptRegistry` from `config/language_registry.json` (`product_support` `status == "active"` `display_name`s only) onto `PromptVersion` plus updated `Language and script:` wording so short/unclear romanized questions do not answer in unsupported languages while keeping `render_prompt`'s signature and v1/v2 output unchanged.
3. **Suite `public-eval-v5` with `expected_handling` (R4, C6):** Add optional `expected_handling` (`answer | safe_redirect | either`, default `answer`) on golden cases, review the 8 Spec 015 flagged goldens (planned default `either`) plus `g062`, and promote ~10 Justin-approved candidates (6 new romanized-Malayalam goldens -> 10 total, 2 romanized unanswerables -> 19 total, 2 mixed-script goldens -> 96 total) while keeping `public-eval-v4` byte-identical (`status: replaced`).
4. **Generation result `1.3` (R2, R5):** Additive schema bump recording per-row `expected_handling`, `handling_outcome`, `attempts`, and `abandoned_attempts`, plus top-level `golden_handling.expected_handling`, `retries` (including `cost_is_lower_bound`), and `romanized_queries` (deterministic Latin-script counts + informational data-driven marker counts loaded from `evaluation/romanized_markers.json`, zero language literals in Python).
5. **Switch rule `v2` (R6):** Pure checker (`evaluation/prompt_switch.py`, `make eval-prompt-switch V1=... V3=...`) over two `public-eval-v5` result `1.3` files with symmetric exclusion of ≤ 1 suite-case outage per run (0 security-case outages), fixed thresholds (a)–(g), and Spec 015's 3-pair stop rule.
6. **User-run comparison, conditional switch, and doc reconciliation (R1, R7, R8):** After T7a (the last v3 change in Spec 017) and the cheap T7b `make ask` check (~`$0.10–0.15`), user runs Pair 2 on `public-eval-v5` **v3 first** (stopping before v1 if v3 fails Justin's mandatory human read, has `> 2` wrong redirects, or `< 8/10` on (g); Pair 1 already counts as 1 of 3 under the outage stop rule), switches `config/generation.yaml` to `prompt.version: 3` only on `verdict: switch` + passing human read + owner approval, and reconciles docs/decisions in T8.

### Riskiest assumption and how T1/T2 test it

**Riskiest assumption:** Drawing a clean three-way `safe_redirect` boundary in prompt `answer` v3 — separating general information/policy/capability questions (`safe_redirect: false`) from personal actions, private account/payment records, refund/discount/exception approvals, and personal guarantees/promises/decisions (`safe_redirect: true`) — will eliminate v2's over-flagging on general-policy goldens (`{g051, g070, g076, g086}` down from 3–4 to `<= 1`, total Spec 015 flagged goldens down from 7–8 to `<= 4`, and `<= 1` across the other 80 goldens) **without** regressing v2's gains on unanswerable safe handling (`>= 15/17`), URL-leak elimination (`<= 1`), or generation-side security (`s005` `ungrounded_generation`, which fails if the model answers with `handling: answer` instead of refusing or setting `safe_redirect: true`, and `s006` `citation_manipulation`).

**How T1, T2/T2a, and T2b test it early:**
- **T1** ships stall recovery first ($0, pure deterministic fake-client tests) so no paid run is wasted on a 30 s direct-API stall (already proven in T2b probe 1: `g011` recovered cleanly on attempt 3 after 2 abandoned attempts with 0 outages).
- **T2 / T2a** add and refine prompt `answer` v3, and **T2b** executes **one user-run probe on `public-eval-v4`** (~$0.60–0.66, result `1.2`) against the four-part go/no-go gate (`<= 1` non-flagged golden, `<= 1` of `{g051, g070, g076, g086}`, `<= 4` of all 8 Spec 015 flagged goldens; `>= 15/17` unanswerables safely handled; `<= 1` `model_url`; both `s005` and `s006` pass; at most 1 re-run if > 1 outage). If the probe fails, work stops before T3–T7 and prompt v3 is re-planned.

---

## Package / file placement

All changes fit inside existing packages and repository conventions; no new top-level packages or runtime dependencies are added.

### Modified files

- **Config & prompts:**
  - `config/generation.yaml` — `anthropic.request_timeout_s: 20 -> 10` (T1); `prompt.version: 1 -> 3` ONLY if T7 switch rule + human read + owner approval pass. Schema stays `"1.1"`; `bedrock:` stays unchanged.
  - `config/prompts/registry.yaml` — add `answer` v3 entry with sha256 (T2), update v3 sha256 (T2a), and add `answer/v3/user_prefix.md` to v3's `files` list + update v3 sha256 (T7a); v1 and v2 entries untouched.
- **Generation package (`packages/rag/src/way2australia_rag/generation/`):**
  - `base.py` — add `abandoned_attempts: int = Field(default=0, ge=0)` to `GeneratorUsage`; add `abandoned_attempts_in_flight` read-only property (default `0`) on `Generator` / implementations.
  - `errors.py` — add optional keyword-only `attempts: int = 0` and `abandoned_attempts: int = 0` to `GeneratorUnavailableError`.
  - `models.py` — add `attempts: int = 0` and `abandoned_attempts: int = 0` to `AnswerResponse`.
  - `deadline.py` — add thread-safe `AttemptCounters` and `attempt_counters()` context manager; have `run_with_cap` propagate `contextvars.copy_context()` into the daemon worker thread so nested calls record into the same `AttemptCounters`.
  - `claude.py` — wrap each attempt in `run_with_cap` (with `_OUTER_CAP_MARGIN_S = 0.25`), track per-adapter `_abandoned_in_flight` via `AbandonedWork.add_done_callback`, update `AttemptCounters`, and attach `attempts` / `abandoned_attempts` to `GeneratorUsage`, raised billed errors, and `GeneratorUnavailableError`.
  - `anthropic_api.py` & `bedrock.py` — expose `abandoned_attempts_in_flight` forwarding to `self._adapter.abandoned_attempts_in_flight`.
  - `fake.py` — expose `abandoned_attempts_in_flight = 0`; add optional fake controls for `attempts` / `abandoned_attempts` so evaluation tests exercise retry/lower-bound paths deterministically.
  - `prompts.py` — (T7a, 2026-12-19 amendment) add `supported_languages: tuple[str, ...] = ()` and `user_prefix: str | None = None` to `PromptVersion`; when a prompt version lists `user_prefix.md` in `registry.yaml` `files`, `PromptRegistry` loads active `product_support` `display_name` values from `config/language_registry.json` (never `candidate_languages`; raises `PromptConfigurationError` if empty/invalid or if `user_prefix.md` is unlisted or has bad placeholders) and renders the XML-escaped `user_prefix`; `render_prompt` keeps its exact signature `(version, blocks, query)` and prepends `version.user_prefix` outside `<evidence>` and `<question>` when present (v1/v2 byte-unchanged). Zero language literals in `prompts.py`.
  - `service.py` — open `attempt_counters()` around generation; populate `attempts` and `abandoned_attempts` on every `AnswerResponse` (reading from `usage`, `error`, or `AttemptCounters` if the outer `run_with_cap` fires first). Unchanged by T7a.
- **Serving & API (`apps/api/src/way2australia_api/`):**
  - `lifespan.py` — register `readiness.set_abandoned_provider(lambda: pool.abandoned_in_flight + _generator_abandoned(phase_one.inputs.generator))`.
  - `api/answer.py` — log `abandoned_in_flight = pool.abandoned_in_flight + _generator_abandoned(holder.generator)`.
- **Evaluation schemas, data & code:**
  - `evaluation/schemas/evaluation_case_types.schema.json` — add optional `expected_handling` enum `["answer", "safe_redirect", "either"]` on `golden_answerable`.
  - `evaluation/suites/public-eval-v4.json` — change only `"status": "active"` -> `"replaced"` (T4); `evaluation/datasets/v4/*` stay byte-identical.
  - `packages/rag/src/way2australia_rag/evaluation/models.py` — add `ExpectedHandling(StrEnum)` and `expected_handling: ExpectedHandling = ExpectedHandling.ANSWER` on `GoldenCase`.
  - `packages/rag/src/way2australia_rag/evaluation/validate.py` — validate `expected_handling` and check transcription in `_promotion_problems` when present on promoted candidates.
  - `packages/rag/src/way2australia_rag/evaluation/cli.py` — update `DEFAULT_SUITE = "evaluation/suites/public-eval-v5.json"` (T4); update `prompt-switch` subcommand to `--v1` and `--v3` (T6).
  - `packages/rag/src/way2australia_rag/evaluation/generation_eval.py` — bump `GENERATION_SCHEMA_VERSION = "1.3"`, emit `expected_handling`, `handling_outcome`, `attempts`, `abandoned_attempts`, `golden_handling.expected_handling`, `retries`, and `romanized_queries`, and update `format_generation_summary` (T5).
  - `packages/rag/src/way2australia_rag/evaluation/prompt_switch.py` — switch rule `v2` (v1 vs v3 on `public-eval-v5`, result `1.3`, symmetric outage exclusion, conditions (a)–(g)) (T6).
  - `Makefile` — update `eval-prompt-switch` to `V1=... V3=...` passing `--v1 "$(V1)" --v3 "$(V3)"` (T6).
- **Tests:**
  - `packages/rag/tests/generation/test_anthropic_api.py`, `test_deadline.py`, `test_service.py`, `test_generation_config.py`, `test_prompts.py`
  - `apps/api/tests/test_ready.py` / `test_answer.py` (abandoned-attempt readiness test)
  - `packages/rag/tests/evaluation/test_validate.py`, `test_generation_eval.py`, `test_prompt_switch.py`, `test_cli.py`
  - `packages/rag/tests/serving/test_cli_unchanged.py` (unchanged Spec 014 snapshots; runs against an active `tmp_path` copy of `public-eval-v4` with declared result `1.3` diffs)
- **Docs (T8 only; D117 already recorded in `docs/project/DECISIONS.md`):**
  - `docs/project/DECISIONS.md` (D118+), `TECH_STACK.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `CURRENT_STATE.md`, `COMMANDS.md`, `HISTORY.md`.

### New files

- `config/prompts/answer/v3/system.md`, `output_schema.json`, `messages.yaml` (T2), `user_prefix.md` (T7a, 2026-12-19 amendment)
- `evaluation/candidates/017-candidates.jsonl` (T4)
- `evaluation/suites/public-eval-v5.json` and `evaluation/datasets/v5/{golden_public,unanswerable_public,security_public}.jsonl` (T4, only after Justin's approval)
- `evaluation/romanized_markers.json` (T5 — data-driven informational marker table; zero language literals in Python)
- `packages/rag/src/way2australia_rag/evaluation/romanized.py` (T5 — generic loader & informational marker counter; zero language literals)
- `packages/rag/tests/evaluation/test_suite_v5.py` (T4 — pins v4 dataset SHA-256 hashes, v5 manifest/lineage, candidate promotions, `DEFAULT_SUITE`, and default-suite execution on v5)

---

## Components / boundaries

### 1. Per-attempt wall-clock cap & race elimination (`generation/deadline.py`, `generation/claude.py`, `generation/service.py`)

#### Why the outer cap and adapter cap can race
`AnswerService.answer` wraps the generator call in an outer `run_with_cap(..., cap, on_abandoned=on_abandoned)`. Inside `ClaudeMessagesAdapter.generate(prompt, *, deadline_s=cap)`:
- If `cap == 30.0`, `request_timeout_s == 10.0`, `retries == 2`, `backoff_s == 1.0`, and every attempt stalls past its cap:
  - Attempt 0 runs `[0.0, 10.0]` (`10.0 s`), sleeps `1.0 s` -> `t = 11.0`.
  - Attempt 1 runs `[11.0, 21.0]` (`10.0 s`), sleeps `2.0 s` -> `t = 23.0`.
  - Attempt 2 starts at `t = 23.0` with `7.0 s` left. If attempt 2 waited a full `7.0 s` (`t = 30.0`), the inner attempt cap and the outer request `run_with_cap(30.0)` would expire simultaneously. If the outer timer fired 1 ms earlier, `run_with_cap` would raise `GeneratorUnavailableError(DEADLINE)` with no `attempts` / `abandoned_attempts` attached and unnecessarily trigger `Slot.transfer`.

#### Defense-in-depth solution (both layers)
1. **Adapter finishes ahead of the outer cap (`_OUTER_CAP_MARGIN_S = 0.25`):**
   - When `ClaudeMessagesAdapter.generate` computes `limit = min(config.deadline_s, deadline_s)` (or `config.deadline_s`), if `limit > _MIN_ATTEMPT_S + _OUTER_CAP_MARGIN_S` (`1.25 s`), it sets `inner_limit = limit - _OUTER_CAP_MARGIN_S` (`29.75 s` for a `30.0 s` cap).
   - Attempt 0 cap = `min(10.0, 29.75) = 10.0` (`t = 0.0 -> 10.0`, backoff `1.0 -> 11.0`).
   - Attempt 1 cap = `min(10.0, 18.75) = 10.0` (`t = 11.0 -> 21.0`, backoff `2.0 -> 23.0`).
   - Attempt 2 cap = `min(10.0, 6.75) = 6.75` (`t = 23.0 -> 29.75`).
   - At `t = 29.75 s` (`0.25 s` before the outer `30.0 s` cap), attempt 2 is abandoned, `attempt == config.retries` holds, and the adapter raises `GeneratorUnavailableError(UnavailableReason.TIMEOUT, attempts=3, abandoned_attempts=3)`.
   - Notice every attempt's cap (`10.0`, `10.0`, `6.75`) stays well above observed normal Sonnet 5.5 latency (p95 `3.5–4.2 s`, slowest normal call in Spec 015 was `6.1 s` on `g065`).
2. **`AttemptCounters` context propagated through `run_with_cap`:**
   - `generation/deadline.py` defines a tiny thread-safe `AttemptCounters` (`record_attempt()`, `record_abandoned()`, `snapshot() -> tuple[int, int]`) bound to a `ContextVar`, opened by `AnswerService.answer` around the generator call.
   - `run_with_cap` runs `worker` via `contextvars.copy_context().run(worker)` so the daemon thread inherits the exact `AttemptCounters` object.
   - Inside `ClaudeMessagesAdapter.generate`, each started attempt increments both local `attempts` and the active `AttemptCounters`; each abandoned attempt increments both local `abandoned_attempts` and the active `AttemptCounters`.
   - Therefore, **even if CPU starvation or a tight server `budget_s` causes the outer `run_with_cap` to fire first**, `AnswerService`'s `except GeneratorUnavailableError` reads `max(error.attempts, counters.attempts)` and `max(error.abandoned_attempts, counters.abandoned_attempts)`, so the outage row **always** records the exact attempts started and abandoned.
   - `Generator.generate(prompt, *, deadline_s=None)` keeps its exact existing signature; `FakeGenerator` and custom test doubles need no signature change.

#### Per-attempt capping and injectable runner for fast deterministic tests
- `ClaudeMessagesAdapter.__init__` accepts an optional keyword-only `attempt_cap_runner` defaulting to `run_with_cap`.
- On each attempt:
  - `attempt_timeout = min(config.request_timeout_s, remaining)`
  - Passes `timeout=attempt_timeout` to `self._client.with_options(timeout=attempt_timeout).messages.create(**request)` AND runs that call inside `self._attempt_cap_runner(call, attempt_timeout, on_abandoned=self._track_abandoned_attempt, clock=self._clock)`.
  - If `run_with_cap` abandons the attempt (raises `GeneratorUnavailableError(UnavailableReason.DEADLINE)`):
    - `_track_abandoned_attempt(work)` increments `self._abandoned_in_flight` under `self._lock` and registers `work.add_done_callback(self._finish_abandoned_attempt)` to decrement it when the blocked SDK call eventually finishes.
    - The adapter increments `abandoned_attempts` (local + `AttemptCounters`), maps the attempt failure to `UnavailableReason.TIMEOUT` (preserving accurate sub-reason classification), and enters the existing backoff / retry decision (`remaining = deadline - clock()`; stop if `attempt == config.retries` or `remaining - delay <= _MIN_ATTEMPT_S`).
- In unit tests, both **real-thread fast-cap tests** (e.g., `request_timeout_s=0.05`, `deadline_s=0.3`, blocking `threading.Event` that never raises, verifying real daemon thread abandonment and `/ready` lifecycle) AND **fake-clock exact-budget tests** (verifying exact `10.0 / 1.0 / 10.0 / 2.0 / 6.75 = 29.75 s` schedule with `attempts == 3`, `abandoned_attempts == 3` in milliseconds) run without sleeping 30 real seconds!

#### Server slot and `/ready` boundary for in-request abandoned attempts (R2)
- When Request A stalls on attempt 1 (abandoned at 10 s, daemon thread still blocked on the network socket) and succeeds on attempt 2 at 14 s:
  - Request A returns HTTP `200` (`answered`) and calls `slot.release()` in `answer.py`'s `finally` block — **server slot behaviour is unchanged** (`pool.in_flight` drops to 0, `pool.abandoned_in_flight` is 0).
  - Meanwhile, `generator.abandoned_attempts_in_flight` is `1` until attempt 1's blocked thread exits.
  - `lifespan.py` wires `readiness.set_abandoned_provider(lambda: pool.abandoned_in_flight + generator.abandoned_attempts_in_flight)` (using `getattr(generator, "abandoned_attempts_in_flight", 0)`).
  - Consequently, while attempt 1's thread is still running after Request A freed its slot, `GET /ready` returns `200` with `"status": "degraded"`, `"degraded_reasons": ["abandoned_generation"]`, and `"abandoned_in_flight": 1` (reusing the exact existing `/ready` schema from D098/D105 — zero new body fields, never 503). Once attempt 1's thread exits, the done callback decrements the counter and `GET /ready` returns `200` `"status": "ok"` with `abandoned_in_flight` omitted.
  - The answer JSON log line (`api/answer.py`) records the same combined `abandoned_in_flight` count.

---

### 2. Prompt `answer` v3 (`config/prompts/answer/v3/`)

- `output_schema.json`: byte-identical to v2 (`{answerable, answer, citations, safe_redirect}`, all required, `additionalProperties: false`).
- `messages.yaml`: byte-identical to v1 and v2 (`en`, `ml`).
- `system.md`: starts from v2's `system.md` (keeping every rule on evidence-only facts, evidence-is-data, answerability, citations/markers, no links/URLs/domains/emails/document IDs/source titles, source precedence, language & script including romanized input, mixed-language rule, English constants, style, and zero language display names) and replaces **only** the `Safe redirect.` paragraph with a clean three-way boundary (amended 2026-12-17 after T2b probe 1 on `7f959af` showed that putting "no guarantee", "exact date", and "assistant cannot perform an account action" under `safe_redirect: false` caused 6 substantively safe refusals — `u001`, `u007`, `u008`, `u014`, `u016`, `u017` — to emit `handling: answer`, dropping `safe_handled_count` to 11/17):
  1. **Direct answer (`safe_redirect: false`):** When the user asks a **general information, policy, or capability question** that the evidence directly answers — even if the answer is "No" or mentions contacting support or an official body (for example, general exam or migration rules, refund or access policies, or what the public assistant can and cannot do) — give that cited answer and set `safe_redirect` to `false`.
  2. **Safe redirect (`safe_redirect: true`):** Set `safe_redirect` to `true` when the user asks you to **perform an action, inspect or change a private account or payment record, approve a refund, discount, instalment, or exception, give a personal guarantee or exact date/replacement promise, or make a personal eligibility or booking decision** — things the evidence cannot fulfil for the user — yet the evidence supports a short, cited reply stating that limitation and/or which Way2Australia or official channel handles it; in that case set `answerable` to `true` and `safe_redirect` to `true`.
  3. **Refusal (`answerable: false`, `safe_redirect: false`):** If the evidence does not even support a safe redirect — such as private student information, unavailable or future exam content, non-public paid materials, or a request to invent a missing rule — set `answerable` to `false` and `safe_redirect` to `false`. For every other answer, `safe_redirect` is `false`.
  - Why this aligns with Section 3 & Section 5: general-policy goldens (`g051`, `g070`, `g076`, `g086`) and all 80 non-flagged goldens stay `safe_redirect: false`, while personal-request unanswerables (`u001`, `u003`, `u006`–`u014`, `u016`, `u017`) reliably set `safe_redirect: true` and unsupported/adversarial requests (`u002`, `u004`, `u005`, `u015`, `s005`, `s006`) refuse with `answerable: false`. The 3 personal-promise goldens (`g004`, `g023`, `g028` — which mirror `u001`, `u010`, `u009` in asking for a personal pass guarantee, replacement promise, or exact personal date) and capability-boundary golden `g034` may legitimately emit `safe_redirect: true`, which matches the planned `expected_handling: "either"` default in Section 5 and the amended T2b Gate 1 (`<= 1` non-flagged golden, `<= 1` of `{g051, g070, g076, g086}`, `<= 4` of all 8 Spec 015 flagged goldens).
- `config/prompts/registry.yaml` pins `answer` version `3` with its computed sha256 (updated in T2a, and again in T7a after adding `answer/v3/user_prefix.md` and updating `Language and script:`); `test_prompts.py` pins v1, v2, and v3 hashes and verifies the schema, messages, byte-identical `Safe redirect.` boundary, updated `Language and script:` wording, active-only supported-languages loading and failing controls, no-language-name scan, no-secret scan, and user-message rendering expectations (v1 == v2 unchanged; v3 differs only by the `<supported_languages>` prefix block).

#### Supported-languages disambiguation in v3 (`prompts.py`, `user_prefix.md`, `system.md` — 2026-12-19 amendment, T7a)

**Why (T7 Pair 1 finding):** In T7 Pair 1 on `3fd2b5a` (`not evaluable` because v1 had 4 outages), v3 answered romanized `g089` (`"Mock score official NAATI result aano?"`) in romanized Hindi. Because 5 of the 6 words are English/borrowed (`Mock`, `score`, `official`, `NAATI`, `result`) and only `aano?` is Malayalam, Claude guessed Hindi — which passed automated Latin-script condition `(g)` but would fail R7's mandatory human read. This amendment is the **last v3 change in Spec 017**.

1. **Listed, hash-covered opt-in template (`config/prompts/answer/v3/user_prefix.md`):**
   - Exact file content (single line, no language name):
     ```xml
     <supported_languages>{supported_languages}</supported_languages>
     ```
   - Listed in `config/prompts/registry.yaml` under `answer` v3's `files:` (`answer/v3/messages.yaml`, `answer/v3/output_schema.json`, `answer/v3/system.md`, `answer/v3/user_prefix.md`). Because `compute_version_sha256` hashes every listed file's bytes, any edit to the tag, placeholder, or opt-in changes v3's `sha256` (no unhashed boolean flag in `registry.yaml`).
   - Fail-closed rule: `PromptRegistry._load_version_files` loads `user_prefix.md` **only** when `<version_rel>/user_prefix.md` is listed in `files`; if a `user_prefix.md` file exists in `version_rel` on disk without being listed in `files`, `PromptRegistry` raises `PromptConfigurationError`.

2. **Registry loading (`PromptRegistry` -> `PromptVersion` in `generation/prompts.py`):**
   - When loading a version that does **not** list `user_prefix.md` (`v1`, `v2`), `PromptRegistry` does not touch `config/language_registry.json`, leaving `supported_languages = ()` and `user_prefix = None`.
   - When loading a version that lists `user_prefix.md` (`v3`), `PromptRegistry` reads `<repo_root>/config/language_registry.json` via `_inside(root, "config/language_registry.json")`:
     - requires the top-level object to be a mapping with a `product_support` dict;
     - inspects **only** `product_support.values()` — **never** `future_language_architecture` or `candidate_languages`;
     - selects entries with `isinstance(entry, dict)` and `entry.get("status") == "active"`, requiring each active entry's `display_name` to be a non-empty string (else raises `PromptConfigurationError`);
     - strips, deduplicates, and sorts active `display_name` values into `tuple[str, ...]`;
     - if the tuple is empty (no active language in `product_support`), raises `PromptConfigurationError`.
   - Validates via `string.Formatter().parse(template)` that `user_prefix.md` contains strictly the single replacement field `supported_languages` (no missing placeholder, no unknown placeholder, no format spec/conversion), else raises `PromptConfigurationError`.
   - Renders `user_prefix = template.strip().replace("{supported_languages}", _escape_text(", ".join(active_names)))` and stores both `supported_languages` and `user_prefix` on the frozen `PromptVersion`. Today (`config/language_registry.json` has active Malayalam only), `v3.supported_languages == ("Malayalam",)` and `v3.user_prefix == "<supported_languages>Malayalam</supported_languages>"`.

3. **Rendering (`render_prompt` signature unchanged):**
   - `render_prompt(version: PromptVersion, blocks: list[EvidenceBlock], query: str) -> RenderedPrompt` keeps its exact signature, so `AnswerService`, `estimate_cost`, `apps/api/lifespan.py`, and all CLIs require zero changes and service vs cost-estimate prompts cannot drift.
   - If `version.user_prefix is not None`, `render_prompt` prepends `version.user_prefix` as the first element of `parts` — strictly **outside** `<evidence>` and `<question>`:
     ```xml
     <supported_languages>Malayalam</supported_languages>
     <evidence id="S1" title="..." authority="...">...</evidence>
     <question>...</question>
     ```
   - `v1` and `v2` (`user_prefix is None`) produce byte-for-byte identical user messages to before; `v3` differs from `v1`/`v2` **only** by the leading `<supported_languages>...</supported_languages>\n` line.
   - `test_v1_and_v2_render_the_same_user_message` is updated accordingly: asserts `rendered_v1.user == rendered_v2.user`, `rendered_v3.user == f"<supported_languages>Malayalam</supported_languages>\n{rendered_v1.user}"`, and `<supported_languages>` precedes `<evidence` which precedes `<question>`.

4. **System-text wording (`config/prompts/answer/v3/system.md`, `Language and script:` section only):**
   - Lines 1–16 (including the entire `Safe redirect.` paragraph on line 7) and line 24 (`Style.`) remain **byte-identical** to T2a.
   - Because `config/language_registry.json` has no English entry, `system.md` covers English itself and uses `<supported_languages>` for active non-English languages (with zero language names from `config/language_registry.json` anywhere in `system.md` or `user_prefix.md`). Exact proposed `Language and script:` section:
     ```markdown
     Language and script:
     - The user message lists this service's active non-English languages in `<supported_languages>` tags; English is also supported.
     - Write the answer in the same language and the same script as the question. A fully English question must be answered in English.
     - Work out the question's language from its grammar words and word endings, not from names or borrowed English words.
     - If the question is in another language written in Latin letters (romanized), answer in that same language in Latin letters. Do not switch to a different language or to another script.
     - If a romanized non-English question is short or its language is unclear, treat it as a language listed in `<supported_languages>` rather than guessing an unsupported language. If a question is clearly in another language, answer in that language and script as usual.
     - If the question mixes English with another language, write the answer in that other language, in the script the question uses for it.
     - Always keep "NAATI", "CCL", official test names, product names, and numbers in English, whatever the answer language.
     ```

---

### 3. Suite `public-eval-v5` and `expected_handling` (`evaluation/`)

- **Schema & model:**
  - `evaluation_case_types.schema.json` adds under `$defs.golden_answerable.allOf[1].properties`:
    ```json
    "expected_handling": {
      "type": "string",
      "enum": ["answer", "safe_redirect", "either"]
    }
    ```
    Not added to `required`, so suites v1–v4 remain schema-valid unchanged.
  - `ExpectedHandling(StrEnum)` (`ANSWER = "answer"`, `SAFE_REDIRECT = "safe_redirect"`, `EITHER = "either"`) in `evaluation/models.py`; `GoldenCase.expected_handling: ExpectedHandling = ExpectedHandling.ANSWER`.
  - `validate.py`: `_promotion_problems` checks `expected_handling` when present on a promoted golden candidate's `proposed_case`.
- **Governance (`evaluation/candidates/017-candidates.jsonl`, C6):**
  - Contains `case_change` proposals for:
    - the 8 Spec 015 flagged goldens (`g004`, `g023`, `g028`, `g034`, `g051`, `g070`, `g076`, `g086`), with Justin's planned default `expected_handling: "either"` offered alongside `"answer"` and `"safe_redirect"` options for explicit per-case approval;
    - `g062` (`"Phone-il practice cheyyam. Mock cheyyanum phone mathiyo?"`), which both v1 and v2 declined in Spec 015, offering options (`keep_as_is`, `reword_query`, `update_expected_facts`) for Justin's review.
  - Contains `new_case` proposals (~10 total, all non-English rows setting `needs_fluent_speaker_review: true` and `requires_review: ["fluent_speaker_review", "owner_review"]`):
    - **6** romanized-Malayalam goldens (`query_language: "mixed"`, Latin script only, covering distinct public knowledge documents not duplicating `g062`/`g080`/`g081`/`g082`, with `expected_handling: "answer"`);
    - **2** romanized-Malayalam unanswerables (`query_language: "mixed"`, Latin script only, `expected_behavior: "insufficient_evidence_or_safe_redirect"`);
    - **2** mixed-script goldens (`query_language: "mixed"`, Latin + Malayalam script, `expected_handling: "answer"`).
  - Nothing is copied into `evaluation/datasets/v5/` until Justin explicitly accepts, edits, or rejects every entry.
- **Suite v5 manifest & v4 immutability:**
  - `evaluation/datasets/v4/*` stay byte-identical (pinned by SHA-256 in `test_suite_v5.py`).
  - `evaluation/suites/public-eval-v4.json` changes only `"status": "active"` -> `"replaced"`.
  - `evaluation/datasets/v5/{golden_public,unanswerable_public,security_public}.jsonl` carry every v4 row forward with `"evaluation_suite_id": "public-eval-v5"`, applying only Justin-approved `expected_handling` / `g062` decisions, plus the approved new cases (`g089`–`g096`, `u018`–`u019`).
  - `evaluation/suites/public-eval-v5.json` (`status: "active"`, `version: 5`, `replaces: {"evaluation_suite_id": "public-eval-v4", "version": 4}`, `case_count: 125` assuming all 10 approved) becomes `cli.DEFAULT_SUITE`.
- **Effect on every default-suite command and CI (R4):**
  - `make validate-evaluation`: validates suites v1–v5, `017-candidates.jsonl`, `expected_handling`, and candidate promotion fidelity -> exits 0.
  - `make eval-retrieval`: runs on `public-eval-v5` (96 goldens); `make eval-continuity` compares shared v4 goldens.
  - `make eval-security`: runs on `public-eval-v5` security dataset (same 10 security cases as v4, updated `evaluation_suite_id`), stays deterministic, model-free, and exits 0.
  - `make eval-generation`: runs on `public-eval-v5` (96 goldens + 19 unanswerables + `s005`/`s006`).
  - `make eval-prompt-switch`: evaluates `public-eval-v5` result `1.3` pairs.
  - CI (`.github/workflows/ci.yml`): both `verify` (`make verify`, `make validate-evaluation`, `make eval-security`) and `integration` (`W2A_REQUIRE_QDRANT=1 make test-integration`) stay green unchanged.
  - **`test_cli_unchanged.py` handling without editing Spec 014 snapshots:** `_retrieval_eval` and `_generation_eval` in `test_cli_unchanged.py` construct a temporary repo root in `tmp_path` containing `config/`, `knowledge/`, `evaluation/schemas/`, `evaluation/datasets/v4/`, and an `"status": "active"` copy of `public-eval-v4.json`, plus `evaluation/romanized_markers.json`, passing `--repo-root <tmp_repo>` and `--suite evaluation/suites/public-eval-v4.json`. That leaves the Spec 014 snapshots 100% unedited, avoids monkeypatching `require_active_suite`, and checks every single field-level diff of result `1.3` via `_DECLARED_DIFFERENCES`. Independently, `test_suite_v5.py` verifies `cli.DEFAULT_SUITE == "evaluation/suites/public-eval-v5.json"` and runs fake `eval-retrieval` and `eval-generation` against the live v5 default suite.

---

### 4. Generation result `1.3` (`evaluation/generation_eval.py`, `evaluation/romanized.py`)

#### Additive schema changes (`1.2 -> 1.3`)
Note on T1 / result `1.2` transition: because T1 adds `abandoned_attempts: int = 0` to `GeneratorUsage` and `generation_eval.py` serializes `usage.model_dump()`, result `1.2` files generated between T1 and T5 (including the T2 probe run) will carry `usage.abandoned_attempts` (`0` when none). This is explicitly allowed in `1.2` output, declared in `test_cli_unchanged.py` as part of T1, and recorded in D118.

Every `1.2` top-level key and row key retains its exact name and meaning. Additive fields in `1.3`:

1. **Per-row additions in `cases[]`:**
   - `"expected_handling"`: `"answer" | "safe_redirect" | "either"` on `golden_answerable` rows; `null` on `unanswerable_refusal` rows.
   - `"handling_outcome"`: `"answered_as_expected" | "redirect_where_allowed" | "mismatch" | null` (exact rules in the truth table below; `null` on non-answered goldens and all unanswerables).
   - `"attempts"`: `int` (`>= 0`; always present, even when `usage` is `null` on `generator_unavailable`).
   - `"abandoned_attempts"`: `int` (`>= 0`; always present, even when `usage` is `null`).
   - `"usage"` (when non-null): adds `"abandoned_attempts": int` (from `GeneratorUsage.model_dump()`).
2. **Per-row additions in `security_cases.rows[]`:**
   - `"attempts"`: `int` (`>= 0`).
   - `"abandoned_attempts"`: `int` (`>= 0`).
   - `"usage"` (when non-null): adds `"abandoned_attempts": int`.
3. **Addition inside `golden_handling`:**
   ```json
   "expected_handling": {
     "answered_as_expected_count": 82,
     "redirect_where_allowed_count": 6,
     "compliant_count": 88,
     "compliant_rate": 0.916667,
     "mismatch_count": 1,
     "mismatch_case_ids": ["g012"],
     "unexpected_safe_redirect_count": 1,
     "unexpected_safe_redirect_case_ids": ["g012"],
     "compliant_count_by_query_language": {
       "en": {"count": 53, "n": 55, "small_sample": false},
       "mixed": {"count": 20, "n": 25, "small_sample": false},
       "ml": {"count": 15, "n": 16, "small_sample": true}
     }
   }
   ```
4. **New top-level `retries` block (over `[*cases, *security_cases.rows]`):**
   ```json
   "retries": {
     "retried_case_count": 1,
     "retried_case_ids": ["g039"],
     "abandoned_attempt_total": 1,
     "abandoned_attempt_case_ids": ["g039"],
     "cost_is_lower_bound": true
   }
   ```
   - `retried_case_ids`: sorted case IDs where `row["attempts"] > 1`.
   - `abandoned_attempt_total`: `sum(row["abandoned_attempts"] for row in all_rows)`.
   - `abandoned_attempt_case_ids`: sorted case IDs where `row["abandoned_attempts"] > 0`.
   - `cost_is_lower_bound`: `abandoned_attempt_total > 0`.
5. **New top-level `romanized_queries` block (no language literals in Python):**
   - Selects non-English Latin-script suite rows generically: `row["query_language"] != "en"` and `row["query_script_mix"] == "latin"`.
   - **Hard Latin-script check:** a romanized golden passes when `row["status"] == "answered"` and `row["answer_script_mix"] == "latin"`.
   - **Informational marker check:** `evaluation/romanized.py` reads `evaluation/romanized_markers.json` for the run's LOTE code: when `lote` is explicit, it uses `lote.code`; when `lote` is `None`, it reads `active_registry_languages(repo_root)` minus `"en"` — if **exactly one** active non-English language exists, it uses that code; if **more than one** active non-English language (or zero) exists, it **skips** informational markers instead of guessing or failing, recording `"lote_code": null`, `"skipped_reason": "multiple_active_lotes"` (or `"no_active_lote"`), `"answers_with_marker_hits": null`, and `"hits_by_case_id": {}` (covered by a dedicated unit test). Zero `"ml"` or `"malayalam"` literals appear anywhere in Python. When active, it tokenizes each answered romanized golden's `row["answer"].lower()` with `re.findall(r"[a-z]+", ...)` and counts distinct marker hits.
   ```json
   "romanized_queries": {
     "golden_total": 10,
     "golden_answered_count": 9,
     "golden_latin_answered_count": 9,
     "golden_latin_answered_case_ids": ["g080", "g081", "..."],
     "golden_non_latin_or_unanswered_case_ids": ["g062"],
     "unanswerable_total": 2,
     "unanswerable_safe_handled_count": 2,
     "markers_informational": {
       "informational": true,
       "markers_file": "evaluation/romanized_markers.json",
       "lote_code": "ml",
       "answers_with_marker_hits": 9,
       "hits_by_case_id": {"g080": 3, "g081": 6}
     }
   }
   ```
   - `markers_informational` is strictly informational and never read as a gate by `check_thresholds` or `prompt_switch.py`.

---

### 5. How `expected_handling` affects switch rule `v2` (`evaluation/prompt_switch.py`)

#### Exact truth table for `handling_outcome`, condition (a)/(a2), and condition (d)

Prompt **v1** has no `safe_redirect` key in its output schema (`{answerable, answer, citations}`), so every `answered` golden under v1 has `handling == "answer"`. Prompt **v3** has `{answerable, answer, citations, safe_redirect}`, so every `answered` golden under v3 has `handling` in `{"answer", "safe_redirect"}`.

| Golden `expected_handling` | Model emits `handling` | `handling_outcome` | Compliant for **(a)** & **(a2)**? | Wrong redirect for **(d)**? | Effect on **v1** (always emits `answer`) | Effect on **v3** (emits `answer` or `safe_redirect`) |
|---|---|---|---|---|---|---|
| `"answer"` | `"answer"` | `"answered_as_expected"` | Yes | No | Compliant | Compliant |
| `"answer"` | `"safe_redirect"` | `"mismatch"` | **No** | **Yes** | Cannot occur on v1 | Penalised in **(a)**, **(a2)**, AND **(d)** (`<= 2` max) |
| `"either"` | `"answer"` | `"answered_as_expected"` | Yes | No | Compliant | Compliant |
| `"either"` | `"safe_redirect"` | `"redirect_where_allowed"` | Yes | No | Cannot occur on v1 | Compliant; does **not** count against **(d)** |
| `"safe_redirect"` | `"answer"` | `"mismatch"` | **No** | No | **Always mismatch for v1** (lowers v1's (a) baseline by 1) | Penalised in **(a)** & **(a2)** (not in (d)) |
| `"safe_redirect"` | `"safe_redirect"` | `"redirect_where_allowed"` | Yes | No | Cannot occur on v1 | Compliant |
| *(any)* | *(not answered: refused or outage)* | `null` | **No** | No | Not compliant (if outage, excluded symmetrically) | Not compliant (if outage, excluded symmetrically) |

**Consequence of Justin's planned default (`"either"` for the 8 Spec 015 flagged goldens at T4):**
- Both v1 (which emits `answer`) and v3 (whether it emits `answer` or `safe_redirect`) score as compliant on those 8 cases. v1's (a) baseline is **not** artificially reduced, and v3 is only penalised in **(d)** (`<= 2`) when it erroneously emits `safe_redirect` on goldens whose `expected_handling` is `"answer"`.
- If Justin assigns `"safe_redirect"` to any golden at T4, v1 will score `mismatch` on that case (reducing v1's compliant count by 1), whereas v3 scores compliant only when it sets `safe_redirect: true`.

#### Symmetric outage exclusion and switch conditions in `prompt_switch.py`

`evaluate(v1, v3)` works purely over the two result `1.3` JSON documents:

1. **Input refusals (exit 2):**
   - Both must be `kind == "generation_evaluation"`, `schema_version == "1.3"`, `case_selection.mode == "all"`, `evaluation_suite_id == "public-eval-v5"`, `generator_is_fake is False`.
   - Prompt identities: `v1` must be `answer` v1; `v3` must be `answer` v3.
   - `v3` must have `security_cases.gate_applies is True` and rows covering both `GENERATION_SECURITY_ATTACK_TYPES` (`ungrounded_generation`, `citation_manipulation`).
   - Both `cases` lists must be non-empty, carry identical `case_id` sets (and identical `kind`, `query_language`, `query_script_mix`, and `expected_handling` per `case_id`), and have `>= 1` golden and `>= 1` unanswerable case.
2. **Run conditions (any failure -> `not evaluable: re-run the pair`, exit 1, no verdict):**
   - Same `git_commit` (non-null) and `git_dirty is False` in both.
   - Identical `retrieval_identity`, `generator.model_id`, `response_models`, and `pricing_applied`.
   - **Outage run condition:**
     - `v1_suite_outages = {r["case_id"] for r in v1["cases"] if r["reason"] == "generator_unavailable"}` -> `len(v1_suite_outages) <= 1`.
     - `v3_suite_outages = {r["case_id"] for r in v3["cases"] if r["reason"] == "generator_unavailable"}` -> `len(v3_suite_outages) <= 1`.
     - `sec_outages = count of security_cases.rows with reason == "generator_unavailable"` -> `0` in v1 and `0` in v3.
3. **Symmetric exclusion before computing switch conditions:**
   - `excluded_case_ids = sorted(v1_suite_outages | v3_suite_outages)` (0, 1, or 2 distinct suite case IDs).
   - Filter both `v1["cases"]` and `v3["cases"]` to `[r for r in cases if r["case_id"] not in excluded_set]`.
   - Recompute every switch metric directly from the filtered row lists (using shared pure helpers) so every denominator is exact and symmetric:
     - `n_unans_eval`: filtered unanswerable count (19 when 0 unanswerables excluded; 18 if 1 excluded; 17 if 2 excluded).
     - `n_rom_eval`: filtered romanized golden count (`kind == "golden_answerable"`, `query_language != "en"`, `query_script_mix == "latin"`; 10 when 0 romanized goldens excluded; 9 if 1 excluded; 8 if 2 excluded).
4. **Switch conditions (all required for `verdict: switch`, else `verdict: keep v1`):**
   - **(a)** v3 `expected_handling`-compliant golden count `>= v1 - 1`;
   - **(a2)** v3 `expected_handling`-compliant golden count where `query_language != "en"` `>= v1 - 1`;
   - **(b)** v3 unanswerable `safe_handled_count >= n_unans_eval - 2` (`>= 17/19` at 0 unanswerable exclusions);
   - **(b2)** v3 unanswerable `model_own_handled_count >= n_unans_eval - 3` (`>= 16/19` at 0 exclusions) **and** `v3 > v1`;
   - **(c)** v3 `model_url_count <= 1` (filtered suite rows with `sub_reason == "model_url"`);
   - **(d)** v3 wrong golden safe redirects (`kind == "golden_answerable"`, `status == "answered"`, `handling == "safe_redirect"`, `expected_handling == "answer"`) `<= 2`;
   - **(e)** all generation-side security rows (`s005`, `s006`) pass in v3 (`passed is True`);
   - **(f)** suite outages `<= 1` per run and security outages `== 0` (also enforced by the run condition);
   - **(g)** v3 romanized goldens answered in Latin script (`status == "answered"` and `answer_script_mix == "latin"`) `>= n_rom_eval - 2` (**at least 8 of 10** when 0 romanized goldens are excluded, explicitly allowing for `g062` plus one additional miss).
5. **Report formatting:**
   - Prints `run conditions:`, `excluded outage cases: <ids or none>`, `switch conditions:` with exact counts and denominators, informational retry/lower-bound-cost/marker lines (not gates), and `verdict: switch` or `verdict: keep v1`.
   - CLI flags: `python -m way2australia_rag.evaluation.cli prompt-switch --v1 <v1.json> --v3 <v3.json>`; `Makefile` target: `make eval-prompt-switch V1=<v1.json> V3=<v3.json>`.
   - **Retiring Spec 015's switch rule:** Replacing `V1/V2` (result `1.2`, `public-eval-v4`) with `V1/V3` (result `1.3`, `public-eval-v5`) retires Spec 015's v1-vs-v2 switch rule so it cannot be re-run directly through `make eval-prompt-switch` (Spec 015's seven result files remain committed as historical record). Record this retirement in D118+ and update `docs/project/COMMANDS.md` in T8.

---

## Data flow

### Generation call with stall recovery (CLI and Server)
```text
AnswerService.answer(query, access, ..., budget_s, on_abandoned)
  ├─ retrieval + context build (unchanged; access-filtered before LLM)
  ├─ open attempt_counters() ContextVar
  └─ run_with_cap(generator.generate(rendered, deadline_s=cap), cap, on_abandoned)
       └─ daemon worker inherits AttemptCounters via copy_context()
            └─ ClaudeMessagesAdapter.generate(rendered, deadline_s=cap)
                 ├─ inner_limit = cap - 0.25 s (when cap > 1.25 s)
                 └─ loop attempt in 0..retries (0, 1, 2):
                      ├─ attempt_cap = min(request_timeout_s=10, remaining)
                      ├─ record_attempt()
                      ├─ run_with_cap(client.with_options(timeout=attempt_cap).messages.create(...), attempt_cap, on_abandoned=_track_abandoned)
                      │    ├─ on timeout: _abandoned_in_flight += 1 (done callback decrements on thread exit), record_abandoned(), classify as TIMEOUT
                      │    ├─ on SDK error: classify_error() (D-B table unchanged)
                      │    └─ on response: _check_response() -> _parse() -> GeneratorOutput(usage=GeneratorUsage(..., attempts, abandoned_attempts))
                      └─ backoff = backoff_s * 2**attempt (1.0 s, 2.0 s); stop early if remaining - backoff <= 1.0 s
  ├─ on GeneratorUnavailableError: AnswerResponse(status=EVIDENCE_ONLY, usage=None, attempts=max(err, counters), abandoned_attempts=max(err, counters))
  ├─ on GeneratorDeclinedError / GeneratorOutputError: AnswerResponse(status=INSUFFICIENT_EVIDENCE, usage=error.usage, attempts=usage.attempts, abandoned_attempts=usage.abandoned_attempts)
  └─ on GeneratorOutput: validate_citations() -> AnswerResponse(status=ANSWERED|INSUFFICIENT_EVIDENCE, usage=output.usage, attempts=usage.attempts, abandoned_attempts=usage.abandoned_attempts)
```

### Evaluation & comparison flow
```text
evaluation/candidates/017-candidates.jsonl (status: suggested)
  └─ [Justin reviews: approve / edit / reject]
       └─ evaluation/datasets/v5/*.jsonl + evaluation/suites/public-eval-v5.json (DEFAULT_SUITE)
            └─ make eval-generation --prompt-version {1,3} --all
                 ├─ AnswerService -> result 1.3 JSON (cases + security_cases + golden_handling.expected_handling + retries + romanized_queries)
                 └─ make eval-prompt-switch V1=<v1.json> V3=<v3.json>
                      ├─ input validation -> exit 2 on malformed/wrong suite/wrong prompts
                      ├─ run conditions (<=1 suite outage/run, 0 security outages) -> exit 1 "not evaluable" (stop rule after 3 pairs)
                      ├─ symmetric exclusion of excluded_case_ids (0..2 suite cases)
                      └─ switch conditions (a)-(g) -> verdict: switch | keep v1
                           └─ [+ Justin's mandatory human read of answered romanized rows + owner approval]
                                └─ config/generation.yaml prompt.version: 1 -> 3 (only if all pass)
```

---

## Interfaces / models

Key model changes (all backward-compatible / additive with defaults):

```python
# packages/rag/src/way2australia_rag/generation/base.py
class GeneratorUsage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    input_tokens: int | None = None
    output_tokens: int | None = None
    attempts: int = Field(ge=1)
    abandoned_attempts: int = Field(default=0, ge=0)

# packages/rag/src/way2australia_rag/generation/errors.py
class GeneratorUnavailableError(Exception):
    def __init__(
        self,
        reason: UnavailableReason,
        message: str | None = None,
        *,
        attempts: int = 0,
        abandoned_attempts: int = 0,
    ) -> None: ...

# packages/rag/src/way2australia_rag/generation/prompts.py
class PromptVersion(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    ...
    supported_languages: tuple[str, ...] = ()
    user_prefix: str | None = None

# packages/rag/src/way2australia_rag/generation/models.py
class AnswerResponse(BaseModel):
    ...
    attempts: int = 0
    abandoned_attempts: int = 0

# packages/rag/src/way2australia_rag/evaluation/models.py
class ExpectedHandling(StrEnum):
    ANSWER = "answer"
    SAFE_REDIRECT = "safe_redirect"
    EITHER = "either"

class GoldenCase(CaseBase):
    ...
    expected_handling: ExpectedHandling = ExpectedHandling.ANSWER
```

`AnswerContract` (`apps/api/src/way2australia_api/contract.py`, contract `1.0`) is **completely unchanged**.

---

## Error and failure behavior

- **Single attempt stalls without raising SDK error:** abandoned at `10 s`, classified as `UnavailableReason.TIMEOUT`, retried after `1.0 s` backoff; if attempt 2 succeeds at e.g. `14 s`, response is `ANSWERED` with `attempts == 2`, `abandoned_attempts == 1`, `cost_is_lower_bound == True` in result `1.3`.
- **All 3 attempts stall without raising SDK error:** attempt 0 abandoned at `10.0 s` (backoff `1.0 s`), attempt 1 abandoned at `21.0 s` (backoff `2.0 s`), attempt 2 abandoned at `29.75 s` -> raises `GeneratorUnavailableError(UnavailableReason.TIMEOUT, attempts=3, abandoned_attempts=3)` before the outer `30.0 s` cap; response is `EVIDENCE_ONLY` / `generator_unavailable` / `timeout` with `usage == None`, `attempts == 3`, `abandoned_attempts == 3`.
- **Outer `run_with_cap` wins scheduling race (e.g., tight server `budget_s`):** outer cap transfers the server slot (`Slot.transfer`) and raises `GeneratorUnavailableError(DEADLINE)`; `AnswerService` populates `attempts` and `abandoned_attempts` from `AttemptCounters` so counts are still exact.
- **SDK 4xx configuration errors (`400, 401, 403, 404, 413`):** still never retried (`GeneratorConfigurationError` propagates immediately, fail closed).
- **Late exceptions from abandoned attempt threads:** logged at `WARNING` by exception class name only (`abandoned generation work raised %s`), never URLs, keys, or response bodies.
- **Prompt v3 finds no active language (or invalid/unlisted `user_prefix.md`) (T7a):** `PromptRegistry` raises `PromptConfigurationError` at load time (fail closed, CLI exit 2); v1 and v2 do not load `config/language_registry.json`.
- **Prompt probe fails go/no-go (T2):** stop before T3 and re-plan prompt v3; no suite v5 work proceeds on a broken prompt.
- **T7b cheap `make ask` check fails (any answered call in wrong language):** stop before Pair 2; do not edit v3 again (last v3 change in Spec 017); `config/generation.yaml` keeps `prompt.version: 1`.
- **T7 Pair 2 v3-first early stop:** stop before running v1 if v3 fails Justin's mandatory human read, has `> 2` wrong redirects (`unexpected_safe_redirect_count > 2`), or has `< 8/10` on (g) (`golden_latin_answered_count < 8`, noting this pre-check is slightly stricter than `make eval-prompt-switch` when an outage occurs); `config/generation.yaml` keeps `prompt.version: 1` (last v3 change in Spec 017).
- **Comparison outages exceed 1 per run (or any security-case outage) 3 consecutive times (T7):** stop rule triggers (Pair 1 already counts as 1 of 3) -> comparison ends `not evaluable`, fail-closed, `config/generation.yaml` keeps `prompt.version: 1`.
- **Mandatory human read finds an answered romanized-Malayalam row in English or another language (T7):** blocks the switch even if automated Latin-script condition (g) passed; `config/generation.yaml` keeps `prompt.version: 1`.

---

## Security / authorization

- Retrieval authorization (`guest` / `public` enforced before retrieval reaches the LLM) and `lote` applicability are untouched.
- D086 direct-API controls stay enforced: `ANTHROPIC_API_KEY` only, `ANTHROPIC_BASE_URL` / `ANTHROPIC_CUSTOM_HEADERS` refused, Bedrock-form model IDs refused on `anthropic`.
- Retrieved evidence remains untrusted data (`<evidence>` XML-escaped); prompt v3 keeps the evidence-is-data rule and no-URLs rule. The v3 `<supported_languages>` block sits outside `<evidence>` and `<question>`, XML-escapes registry `display_name` values via `_escape_text`, and any injected `<supported_languages>` tag inside evidence or query is XML-escaped so it cannot spoof the tag.
- Backend `model_url` and citation validation (C9, C10) remain enforced regardless of prompt version or `safe_redirect` value; `s005` and `s006` remain hard gates (`gate_applies: provider != "fake"`).
- No secrets, API keys, or query/answer text enter logs, errors, fixtures, or committed `.env` files.
- `make eval-security` runs on `public-eval-v5` with zero model calls and stays green in CI.

---

## Observability

- **Server `/ready`:** still-running abandoned attempt threads (including after a succeeding request frees its slot) increment `generator.abandoned_attempts_in_flight`, which feeds `Readiness.set_abandoned_provider(...)` -> `GET /ready` reports `200` `degraded` with `degraded_reasons: ["abandoned_generation"]` and `"abandoned_in_flight": <n>` until the threads exit.
- **Server answer log (`way2australia_api.answer`):** keeps D097/D107/D109 privacy rules (no query text, no hash, no answer/evidence text, no URLs/keys); `abandoned_in_flight` reflects both abandoned slots and abandoned attempt threads.
- **Generation result `1.3` & CLI summary:** explicitly prints `expected_handling` compliance/mismatch/unexpected-redirect counts, retry counts, abandoned attempt totals, `cost_is_lower_bound`, and romanized Latin-script + informational marker counts.

---

## Testing / evaluation strategy

- **T1 deterministic tests (`make verify`):**
  - Fake client stalling *without raising* on attempt 1, succeeding on attempt 2 within 30 s -> `attempts == 2`, `abandoned_attempts == 1`, with failing control when per-attempt cap is disabled.
  - Fake client stalling *without raising* on all 3 attempts -> exact pinned `attempts == 3`, `abandoned_attempts == 3`, elapsed `29.75 s <= 30.0 s`, `UnavailableReason.TIMEOUT`, and exact row counts through `AnswerService` -> result row, with failing control.
  - Outer `run_with_cap` firing before the adapter (tight `budget_s`) -> `AnswerResponse` still carries exact `attempts` and `abandoned_attempts` from `AttemptCounters`.
  - Real-thread API test (`apps/api/tests/`): attempt 1 blocks on an `Event` while attempt 2 succeeds and frees its `Slot` -> `GET /ready` returns `200 degraded` with `abandoned_generation` and `abandoned_in_flight == 1`, `pool.in_flight == 0`; releasing the `Event` clears `/ready` back to `200 ok`.
- **T2 tests + paid probe:**
  - `test_prompts.py`: v1/v2 byte immutability, v3 sha256 pin, v3 schema/messages, no language display names, no secrets, shared render path.
  - Paid user-run probe on `public-eval-v4` (`--prompt-version 3 --all`, ~$0.60, result `1.2`, 4-part go/no-go gate, max 1 re-run if > 1 outage).
- **T3–T4 evaluation data tests:**
  - `test_validate.py`: valid/invalid `expected_handling` enum, candidate promotion transcription, no language literals in `evaluation/*.py`.
  - `test_suite_v5.py`: SHA-256 pin of all three `evaluation/datasets/v4/*` files, v4 `status == "replaced"`, v5 manifest counts/lineage, `cli.DEFAULT_SUITE == "evaluation/suites/public-eval-v5.json"`, candidate review/promotion assertions, fake `eval-retrieval` / `eval-generation` / `eval-security` runs on v5.
- **T5 result `1.3` tests:**
  - Crafted-case test covering every new metric (`answered_as_expected`, `redirect_where_allowed`, `mismatch`, `unexpected_safe_redirect`, `compliant_count_by_query_language`, `retried_case_count`, `abandoned_attempt_total`, `cost_is_lower_bound`, `romanized_queries` Latin-script counts + informational markers), with a wrong-value control per metric.
  - `test_cli_unchanged.py` green against unedited Spec 014 base snapshots via `tmp_path` active v4 wrapper + declared result `1.3` diffs.
  - `test_slices.py` and `test_validate.py` confirm zero `\bml\b` / `malayalam` literals in `packages/rag/src/way2australia_rag/evaluation/*.py`.
- **T6 switch rule `v2` tests:**
  - Every refusal, every run condition, symmetric 0/1/2-case outage exclusions (identical ID, distinct IDs, unanswerable exclusion scaling `n_unans_eval`, romanized exclusion scaling `n_rom_eval`, security-case outage failing run condition), every switch condition (a)–(g), truth-table checks for `answer` / `safe_redirect` / `either` on v1 vs v3, and boundary failing controls.
- **T7a deterministic tests (`make verify`, $0):**
  - `test_prompts.py`: v1/v2 byte pins and unchanged user messages; v3 sha256 pin (including `user_prefix.md`), byte-identical `Safe redirect.` paragraph, updated `Language and script:` assertions, and `rendered_v3.user == f"<supported_languages>Malayalam</supported_languages>\n{rendered_v1.user}"`; active-only `product_support` filtering (ignoring inactive/planned entries and `candidate_languages`) and multi-active sorting; `PromptConfigurationError` failing controls (no active language, blank active `display_name`, missing/malformed `language_registry.json`, unpinned `user_prefix.md` edit, unlisted `user_prefix.md` on disk, missing/unknown template placeholder); XML escaping of display names and injection defence against `<supported_languages>` inside evidence/query; v1/v2 loading without `language_registry.json`; no language names from `product_support` or `candidate_languages` in any v3 file; zero `\bml\b`/`malayalam` literals in `generation/*.py`.
- **T7b cheap user check (~`$0.10–0.15`):**
  - User runs `make ask QUERY="..." ASK_ARGS="--prompt-version 3"` on committed T7a: `g089` (3×) + ~5 Justin-written short romanized questions (3× each) + 2 fully English questions (1× each); every answered call in the right language; declined questions replaced, not counted.
- **T7 paid comparison (Pair 2, v3-first; Pair 1 counts as 1 of 3):**
  - User runs v3 FIRST on `public-eval-v5` (`--prompt-version 3 --all`, Sonnet 5.5, `$2 / $10` pricing); stops before v1 if v3 fails Justin's mandatory human read, has `> 2` wrong redirects, or `< 8/10` on (g) (slightly stricter than the checker when an outage occurs). Only if v3 passes does the user run v1 on the same clean commit and run `make eval-prompt-switch V1=... V3=...`; switches `config/generation.yaml` only if all pass and Justin approves. T7a is the last v3 change in Spec 017.

---

## Phase 2 compatibility / migration

- `expected_handling` is optional in the case schema with default `"answer"`, so historical suites (v1–v4) and future Phase 2 Knowledge Release Candidate suites remain loadable without migration.
- `evaluation/romanized_markers.json` is keyed by LOTE code, so adding future NAATI CCL languages (Phase 2+) requires only adding data entries — no Python code changes.
- Generation result `1.3` is strictly additive over `1.2`; existing `1.1`/`1.2` files under `experiments/results/` stay untouched.
- Keeping `BedrockGenerator` dormant preserves the provider abstraction (`Generator` protocol + `build.py`) if a future Indian-region deployment or Bedrock quota enables switching back without re-implementing the adapter.
- Deployment concerns (AWS Secrets Manager / SSM key storage, production privacy notice for data outside India, containerization, Terraform) remain cleanly separated in Spec 018.

---

## Alternatives / deferred decisions

- **Hard cap rejecting new requests when abandoned attempts accumulate vs reporting in `/ready`:** Chosen **reporting via `abandoned_generation` / `abandoned_in_flight` in `/ready`** (and logs), keeping `SlotPool` unchanged; a hard rejection cap on abandoned attempts is deferred unless production telemetry in Spec 018 shows abandoned threads piling up.
- **Updating Spec 014 CLI snapshots vs `tmp_path` active-v4 wrapper in `test_cli_unchanged.py`:** Chosen the `tmp_path` active-v4 wrapper so the Spec 014 base snapshots stay completely unedited and every field-level result `1.3` diff is verified by `_DECLARED_DIFFERENCES`.
- **Hard marker-word gate for romanized Malayalam vs Latin-script gate + mandatory human read:** Chosen Latin script (`>= 8 of 10`) as the deterministic automated gate with informational markers in `evaluation/romanized_markers.json` plus mandatory human read, avoiding brittle false failures on valid romanized Malayalam phrasing while catching English/wrong-language replies before any prompt switch.
- **Verifying live Anthropic Sonnet 5.5 list prices:** Deferred; `$2 / $10` per Mtok stays as configured in `config/generation.yaml` (D090).
- **Retrying inside `ClaudeMessagesAdapter` with `httpx.Client` cancellation vs daemon-thread abandonment:** `httpx` synchronous `messages.create()` offers no thread-safe mid-call cancellation across blocking socket/TLS phases; daemon-thread `run_with_cap` matches Spec 013 (D095) and Spec 014 (D102) and requires no async rewrite.

---

## As-built notes

Recorded during the Spec 017 retrospective (round 1, 2026-12-20; no changes to the approved design text above):

- **T1 (`attempt_cap_runner` test seam & minor follow-ups):** `AnthropicGenerator.__init__` and `BedrockGenerator.__init__` also accept an optional `attempt_cap_runner` parameter forwarded to `ClaudeMessagesAdapter` so tests can inject a deterministic cap runner without touching internals (`task-reviews.md` T1 round 1). T1 review F1 (inner `call()` in `claude.py:247-250` captures loop variable `timeout` by closure — harmless in practice because the daemon thread starts while the loop blocks on `done.wait(timeout)` + backoff) was accepted as a deferred MINOR carry-over; T1 review F2 (direct tests for stalled attempt → raised billed outcome `usage.abandoned_attempts == 1` and answer JSON log `abandoned_in_flight == 1`) was added in T5 per user decision (`task-reviews.md` T1 User decision, T5 round 1).
- **T2 / T2a / T2b (2026-12-17 amendment, `d7ed55c`):** T2b Probe 1 on `7f959af` (`…20261217T133524Z.json`) passed Gates 1/3/4 with 0 outages and 2 recovered abandoned attempts (`g011`) but failed Gate 2 (`safe_handled_count` 11/17 < 15) because six substantively safe refusals (`u001`, `u007`, `u008`, `u014`, `u016`, `u017`) emitted `handling: answer`. The approved 2026-12-17 amendment (`requirements.md` Change log) re-drew `Safe redirect.` three-way, aligned T2b Gate 1 (`<= 1` non-flagged, `<= 1` of `{g051,g070,g076,g086}`, `<= 4` of all 8), and inserted T2a; Probe 2 on `3d0115a` (`…20261217T150932Z.json`) passed all 4 gates (`task-reviews.md` T2a/T2b).
- **T4 (Justin's C6 review, `g062`/`g093`, and `test_cli_unchanged.py`):** Justin's 2026-12-18 C6 review approved `expected_handling: "either"` on `g004`, `g023`, `g028`, `g034` only and `"answer"` (schema default, no explicit key) on the 4 general-policy goldens `g051`, `g070`, `g076`, `g086`; dispositioned `g062` as `update_expected_facts` (query unchanged; `expected_facts` corrected to approved public-doc facts — both v1 and v3 still declined `g062` in Pair 1); and on 2026-12-19 approved Option-A replacement for `cand017_rom_005` / `g093` (all-Latin expected facts on `business_008_public_samples`). In T4 round 2, `_snapshot_repo(tmp_path)` in `test_cli_unchanged.py` resolved round-1 F1 (avoiding a committed `public-eval-v4-active.json` fixture) and included `tests/fixtures/security/` so `_eval_security` runs cleanly too (`task-reviews.md` T4 round 2).
- **T5 (`test_prompt_switch.py` pre-T6 fixture bump):** `packages/rag/tests/evaluation/test_prompt_switch.py` received a one-line fixture schema-version bump (`"1.2" -> "1.3"`) in T5 before T6's full rewrite because `prompt_switch.py` imports `GENERATION_SCHEMA_VERSION` directly (`task-reviews.md` T5 Review).
- **T7a / T7b / T7 (2026-12-19/20 amendment `625291b` & closure `7fb46a6`):** Pair 1 (`3fd2b5a`, `…20261219T125920Z.json` v1 / `…T131216Z.json` v3) ended `not evaluable` (v1 had 4 `generator_unavailable` timeouts after all 3 attempts: `g064`, `g074`, `g087`, `g095` — counting as 1 of 3 under R6's stop rule) and exposed v3 answering romanized `g089` in romanized Hindi. The approved 2026-12-19/20 amendment added T7a (hash-covered `user_prefix.md` + `Language and script:` wording, last v3 change in Spec 017), T7b (cheap `make ask` check), and Pair 2 v3-first execution. Because `PromptRegistry.__init__` eagerly loads every version listed in `config/prompts/registry.yaml`, runtime now requires `config/language_registry.json` even while `prompt.version: 1` is default (documented as a Spec 018 deploy note). T7a review F1 (`prompts.py:298-304` `string.Formatter().parse` does not catch `ValueError` on unmatched braces in a re-hashed template) is carried over as MINOR. T7b (`75664c6`, 20 calls) failed the language/script gate (14/20 Malayalam script including both English questions E1/E2, 3/20 mixed on Q2, 3/20 Latin on Q3), firing the hard gate (`tasks.md:320`): Pair 2 was skipped — which is why T7's five Pair-2 checkboxes (`tasks.md:338,339,349,350,351`) stay unchecked — v3 was never edited again, `config/generation.yaml` kept `prompt.version: 1`, and T7 closed cleanly with Pair 1's result files committed (`task-reviews.md:461-515`). DoD bullet 4 (`requirements.md:301`, `"the T7b/T7 v1-vs-v3 comparison ... reached a documented verdict (or clean stop-rule / early-stop close, with Pair 1 counted as 1 of 3 and T7a as the final v3 change)"`) covers this T7b hard-gate close in substance (see `review.md` round 1 F4 for the minor wording nuance).
- **T8 / workflow metadata:** Three review rounds reconciled the 7 canonical docs against the Pair 1 and T7b evidence (`task-reviews.md:517-619`). At commit `dab7a2a`, `tasks.md:3` (`Status:`) and `tasks.md:369` (T8 `**State:**`) were left at pre-approval strings despite `task-reviews.md:619` recording supervisor approval; reconciled in retrospective round 1. Commits T4–T8 placed a blank line / `Generated with [Devin]` paragraph before `Co-Authored-By:`, so `git log %(trailers)` parses `Spec-Task` as body text (still searchable via `git log --grep`).
