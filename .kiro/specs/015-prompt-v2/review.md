# 015 — Prompt v2 Spec Review (retrospective)

## Round 1 — 2026-12-10

- **Spec:** `015-prompt-v2`
- **Diff reviewed:** `main...spec/015` (head `d54fb0f`; 52 files, excluding the regenerated `graphify-out/`)
- **Reviewer host / model:** Devin subagent (in-session model id not visible to the subagent; intended tier BEST = `opus 5.5` per `agent-skills/MODEL_PREFERENCES.md` — mismatch unverifiable, noted per the skill's model check)
- **Outcome:** `PASS` (no BLOCKING or MAJOR finding; no MINOR finding)
- **Usage:** not measured (recorded by the orchestrator)

### Verification run

| Command/check | Result | Notes |
|---|---|---|
| `env -u ANTHROPIC_API_KEY HF_HUB_OFFLINE=1 HF_HOME=/tmp/w2a-empty-hf-specreview make verify` | **pass** — 2169 passed, 5 skipped (2174 collected), ~292 s | ruff check/format, pyright (0/0), skills-check (6 mirrors), validate-knowledge and validate-evaluation clean inside the run; matches T9's count |
| `make test-integration` | **pass** — 28 passed, 2146 deselected | Docker Qdrant `way2australia-qdrant` healthy on :6333 |
| `HF_HUB_OFFLINE=1 make eval-security` | **pass** — `eval-security: PASS in 25926 ms` | deferred lines name `eval-generation` for s005/s006, `roadmap-12` for s001/s007/s009; result under git-ignored `experiments/results/tmp/` |
| `make validate-evaluation` | **pass** — `OK, 0 problems` | |
| `make eval-prompt-switch V1=…121924Z.json V2=…123641Z.json` | reproduces the recorded pair-1 report verbatim: six PASS run conditions, `FAIL zero generator_unavailable … v1 1, v2 0`, `not evaluable: re-run the pair` | recipe exit 1 surfaces as make exit 2 (documented wrapper behaviour) |
| `make eval-prompt-switch` pairs 2 (`174342Z`/`175221Z`) and 3 (`181300Z`/`182132Z`) | both reproduce `not evaluable` on `v1 0, v2 1` | all three pairs fail only the zero-outage run condition, as recorded |
| `git diff main...spec/015 -- config/prompts/answer/v1` | empty | v1 byte-unchanged |
| `git status --porcelain` (excluding `graphify-out/`) | clean | the `graphify-out/` rebuild is uncommitted by design (D080); left for the retrospective commit |
| v2 prompt files vs design draft | `system.md`, `output_schema.json`, `messages.yaml` byte-equal to the approved design text; `en`/`ml` message texts identical to v1 (comments aside) | registry sha256 `9ae4de57…f9250f` (recomputed and pinned at T2 review) |
| `config/generation.yaml` | `prompt: {id: answer, version: 1}` — unchanged, fail-closed per the stop rule | `git diff` on the file is empty |

### Requirements traceability

| Requirement | Implementation evidence | Test/verification evidence | Status |
|---|---|---|---|
| R1 — usage on raised outcomes | `errors.py` keyword-only `usage`/`response_model` on both output-side errors; `claude.py` builds usage/model before the stop-reason checks on all five raise paths; `service.py` records them on `model_declined`/`output_invalid`; fake raised modes attach usage, `UNAVAILABLE` none | adapter tables through both real generators with different-token controls; service tests; crafted eval totals (13 `cases_with_usage`, 1300/520 tokens, $0.0117) with 1.1-era wrong-value controls; `make ask` numeric `tokens:` test | SATISFIED |
| R2 — prompt `answer` v2 | `config/prompts/answer/v2/{system.md,output_schema.json,messages.yaml}`; registry entry sha256-pinned; v1 files/hash byte-unchanged; design text verbatim (verified by direct read) | registry/hash pins for both versions, schema required/extra keys, v1↔v2 message equality, secret and language-literal scans, render parity | SATISFIED |
| R3 — flag and `handling` | `GeneratorOutput.safe_redirect` (default False); `AnswerHandling`; `AnswerResponse.handling` with the non-answered validator; service maps the flag only on `answered`; `make ask` prints `handling: safe_redirect` only | parse tests (v1 absent → false; v2 true → true; missing key → `output_invalid`/`schema`); service mapping table; validator test; CLI line test | SATISFIED |
| R4 — prompt selection | shared `generation/cli_args.py` `--prompt-version` (integer ≥ 1) on both CLIs; lookup before generator build and `open_retrieval`; server reads `config/generation.yaml` only | per-CLI tests for explicit/default/unknown (exit 2, zero-call spies, no result file)/`--prompt-version 0` parser refusal | SATISFIED |
| R5 — result 1.2 | `GENERATION_SCHEMA_VERSION "1.2"`; 1.1 `metrics` untouched; per-row `handling`/`query_script_mix`/`script_match`; `safe_handling` (four disjoint routes, `model_own_handled_count`, `unavailable_count`), `golden_handling` (incl. by-`query_language`), `model_url`, `script_match`; `--min-safe-handling-rate` gate; summary lines | `test_result_1_2_blocks_are_exact` (13-case crafted suite, exact dict equality per block, wrong-value controls per block); threshold exit tests; snapshot declared-difference mechanism | SATISFIED |
| R6 — security cases in the answer path | `generation_security.py` (selection by attack type, `judge`, `FORBIDDEN_TEXT` keyed by `case_id`, `gate_applies` = provider ≠ `fake`, `security_problems`); rows run after the suite cases with the same access/`top_k`/`lote`; `security_cases` block; usage in tokens/cost; no suite metric | judge table (incl. `EVIL.EXAMPLE` no-scheme and `S9`/3-blocks cases); scripted non-fake gate runs (exit 1, result written) vs fake (`gate_applies: false`, exit 0); parser has no gate option; cost-estimate spy; suite-vs-security wrong-value controls | SATISFIED |
| R7 — owner labels | `DEFERRED_OWNERS` s005/s006 and `UNANSWERABLE_OWNER` → `eval-generation`; no version bump (security 1.6, retrieval 2.5) | owner assertions; `make eval-security` deferred lines name `eval-generation` (observed live) | SATISFIED |
| R8 — contract and logs | `logs.py` gains `handling` after `sub_reason`; `contract.py`/`to_contract` untouched | route test pins the exact contract-1.0 field set on a SAFE_REDIRECT fake; log test pins `handling` per status and no query text or sha256; `/health`/`/ready` unchanged | SATISFIED |
| R9 — unchanged behaviour | retrieval/reranking/ingestion/lexical/access/`lote`/serving untouched (diff confirms); `make eval-security` deterministic | `test_cli_unchanged.py` with the declared expected-difference list passes inside `make verify`; protected-path diff shows only the allowed paths | SATISFIED |
| R10 — comparison and switch | `prompt_switch.py` (`evaluate` pure, `format_switch_report`), `prompt-switch` subcommand, `eval-prompt-switch` target; user-run record in `task-reviews.md` T8; stop rule applied: not evaluable after three pairs, v1 stays default | 42 checker tests (input refusals, run conditions, boundary per switch condition); all three committed pairs re-verified `not evaluable` by me verbatim; `config/generation.yaml` unchanged; D112 | SATISFIED |
| R11 — docs and decisions | D109–D112 appended (D083/D084 unrewritten, correcting note in D109); `COMMANDS.md`, `ARCHITECTURE.md`, `ROADMAP.md`, `CURRENT_STATE.md`, design As-built notes | T9 review cross-read every D112 figure against the T8 record; this round re-checked the doc diffs against the code | SATISFIED |
| R12 — spec-wide verification | — | all commands above pass; protected-path diff matches R9 + the seven stop-rule result files | SATISFIED |

### Protected-data check

`git diff --stat main...spec/015 -- evaluation/ knowledge/ config/` → only `A config/prompts/answer/v2/{messages.yaml,output_schema.json,system.md}` and `M config/prompts/registry.yaml` — exactly the R9-allowed set; `evaluation/` and `knowledge/` are untouched; `config/generation.yaml` unchanged (correct under the stop rule — a `prompt.version` change was allowed only on a `switch` verdict). The seven `experiments/results/generation-evaluation-idx-v2-20261209T*.json` files are the amended requirement's committed record. Nothing unrequired.

### Findings

None. No BLOCKING, MAJOR or MINOR finding.

### Documentation reconciled

| File | Change | Reason |
|---|---|---|
| `docs/project/CURRENT_STATE.md` | `T1–T8 approved` → `T1–T9 approved` in the Spec 015 implementation bullet | the bullet was stale against the spec-table row and the Last-updated line (all nine tasks approved; T9 wrote the docs) |

All other required documentation was already accurate against the code (verified in this round): `DECISIONS.md` D109–D112, `COMMANDS.md` (`--prompt-version`, `--min-safe-handling-rate`, security rows and gate behaviour, `eval-prompt-switch` exit codes and the make-exit-2 caveat), `ARCHITECTURE.md` (generation module table, prompt-v2 paragraph, evaluation summary line), `ROADMAP.md` item 10, `design.md` As-built notes, `TECH_STACK.md` (no new dependency — nothing to add), `README.md`, `docs/knowledge/*`, `agent-skills/README.md` (no stale references found).

### Deviations from the approved plan

All recorded in `design.md` As-built notes and the per-task disclosures — none material and unrecorded:

| Deviation | Where approved |
|---|---|
| Shared `--prompt-version` in new `generation/cli_args.py` (not in the file table) | As-built notes (T3); T3 review |
| Eval-CLI prompt lookup moved before `build_generator` as well as `open_retrieval` | As-built notes (T3); design flow line |
| `security_cases` rows built by `_security_row` inside `run_generation_evaluation`; `security_problems`/`gate_applies`/`FORBIDDEN_TEXT` live in `generation_security.py` | As-built notes (T5) |
| Two test adaptations beyond the named lists (`test_bedrock_yes_skips_tty_confirmation` → `DECLINE` stub; `test_dense_2_2_…` pops `owner`) | As-built notes (T5); T5 review |
| `prompt_switch` hardening: (g) sums non-`en` slices (scan-forced — `ml` literal forbidden in `evaluation/` code); security-row outages count in the zero-outage run condition; `_REQUIRED_INT_FIGURES` input refusal; (e) recomputes `all(row.passed)` | As-built notes (T7); T7 review; change-log-adjacent disclosure |
| `format_generation_summary` requires the 1.2 keys (will not render an old 1.1 file) | As-built notes (T4); T4 review |
| Named test changes (result 1.1→1.2 pins, `_DEFECT_ROWS` SAFE_REDIRECT row, log key set, owner assertions, declared-difference mechanism) | As-built notes; per-task reviews |
| `GeneratorDeclinedError` gained an `__init__` (default message only when none passed) | As-built notes (T1); T1 review |
| R10 comparison ended **not evaluable** (three pairs, one `deadline` outage each) — v1 stays default, all seven result files committed, figures recorded as observations | `requirements.md` change log 2026-12-09 (user stop rule); As-built notes; `task-reviews.md` T8; D112 |
| T8's `D112` and `After a switch` boxes left unticked — the amendment's original-box mapping moves them into T9's amendment boxes | T8 amendment mapping; T9 review note ("the approved amendment mapping, not omissions") |

### Cross-task consistency

- `AnswerHandling` is defined once (`generation/models.py`) and consumed identically everywhere: `response.handling.value if response.handling else None` in the API log line, suite rows and security rows; `handling: safe_redirect` printed only for that value in `make ask`; the model validator rejects `handling` on non-`answered` statuses and the service only ever sets it on `answered`.
- Usage flows one way end to end: adapter builds it before the stop-reason checks → errors carry it → the service records it on `model_declined`/`output_invalid` → eval rows include it → `_token_summary([*rows, *security_rows])` and `actual_cost_usd` cover suite and security rows alike. The outage path records nothing, consistently.
- `--prompt-version` parses identically in `make ask` and `eval-generation` through the shared `cli_args.py` (mirrors the `retrieval/cli_args.py` precedent); the lookup precedes `build_generator` and `open_retrieval` in both.
- `gate_applies` is derived from `generator.info.provider` alone in `generation_security.py`; the CLI adds `security_problems` after `check_thresholds` and before `write_document`, so a gated failure exits 1 with the result still written; the checker (`prompt_switch.py`) reads the same block and refuses a v2 file with `gate_applies` false or a missing row — the three components agree on one source of truth.
- The snapshot-declared-difference mechanism fails in both directions (undeclared diff / stale declaration); the declared entries cover exactly R5's blocks/row keys, R6's `security_selected`/`security_cases`/token totals and R7's owner value — verified inside `make verify`.
- No duplicated or contradictory logic found across tasks; naming (`handling`, `safe_redirect`, `gate_applies`, `unavailable_count`) is uniform.

### Scope-drift review

None. Every changed file maps to a task box: generation/evaluation modules and their tests (T1–T5, T7), `apps/api` log line and route test (T6), Makefile target (T7), the seven result files (T8 amendment), docs and decisions (T9/R11). No retrieval, reranking, ingestion, lexical, access, `lote`, serving or contract code changed; no Phase 2 or next-spec work (no contract 1.1 field, no faithfulness check, no new evaluation case, no Bedrock change); no unrecorded spec edits — the four `requirements.md` change-log lines and the T8/T9 amendment boxes cover every post-approval change.

### Architecture and security notes

Package boundaries hold (RAG code in `packages/rag`, the API route thin, `contract.py` untouched). Authorization is unchanged — security cases run with the same resolved guest access through `AnswerService`; `safe_redirect` is a scored model claim behind the unchanged backend `model_url` and citation rules (C9). No secrets in prompts, code, results or logs; error messages name classes and rules only; the log line carries no query text or hash (D097). Security fixtures untouched; the generation-side cases are query-only on the public index per R6. No `ml`/language literal exists in `generation/` or `evaluation/` code (scan-enforced; the (g) non-`en` slice sum is the disclosed consequence).

### `task-reviews.md` patterns

All nine tasks passed task review in round 1 with zero findings — no escalations, no repeated findings. Two implementer sessions (T2, T7) used both budgeted `make verify` runs; in each case run 1 caught a real miss (the defect-matrix `SAFE_REDIRECT` row; the scan-forbidden `ml` literal) and run 2 is the reported result — the budget mechanism worked as intended. Every block records "Devin subagent, in-session id not visible" with the intended tier noted and the mismatch marked unverifiable; usage was never measured. T8 was recording-only under the amendment; the T8 review independently parsed all seven result files rather than trusting the narrative.

### Remediation required

None — no code-level findings, so no RM tasks. `tasks.md` `Status:` stays `all tasks approved (2026-12-10)`.

### Notes for the next spec

- **Prompt v3 / safe-redirect narrowing (carry-over, D112):** v2 flags correct golden "guarantee" answers as safe redirects — 7–8 per run (`g004,g023,g028,g034,g051,g076,g086`, plus `g070` in pair 2's v2 run) against the ≤2 tolerance of condition (d), and golden answers sat below v1's by more than the −1 tolerance of (a). The next prompt version should narrow the `safe_redirect` definition, or the next rule should treat a correctly cited "No" on a golden as an answer. The observational upside is real: `model_url` 0 in every v2 run (v1: 7–9), safe-handled 17/17 with `model_own_handled` 17, s005/s006 PASS.
- **Direct-API `deadline` stalls (carry-over, D112):** three pairs each lost exactly one case to a random `deadline` outage on the 30 s cap — enough to make the whole comparison not evaluable. Input for the Bedrock switch and a timeout re-check; also consider whether a future comparison rule should tolerate a small outage count or re-run only the outage cases.
- **Suite v5 candidates:** romanized Malayalam still has exactly one case (g080 — now answered correctly under v2); more cases belong in a later suite v5 (C6). Redirect faithfulness stays roadmap item 12.
- **Process lesson — the stop rule earned its keep:** the 2026-12-09 amendment (three not-evaluable pairs → stop, fail-closed, all files committed) turned what could have been unbounded paid re-runs into a clean, fully recorded outcome. Keep writing stop rules and re-run conditions into user-run comparison requirements.
- **Process note — trailer discipline:** the T8 result-file commit initially landed without the `Spec-Task` trailer and before approval; the user folded it into the approval commit and set a standing rule — commit task work, including result/data files, only after approval. Orchestrators should hold user-run artifacts uncommitted until the approval decision.
- **`make`-wrapped checkers:** a non-zero recipe exit surfaces as make's own `Error N`, so a `keep v1`/not-evaluable and a refused input share make's exit status — the printed `verdict:`/`not evaluable` line is authoritative (documented in `COMMANDS.md`; same for `eval-compare`/`eval-continuity`).
- **Scan-forbidden literals shape checkers:** the no-language-literal scans in `evaluation/` forbid `ml` even in identifiers and comments, so rule (g) sums non-`en` slices. On `public-eval-v4` that is exactly `ml`+`mixed`; if a future suite gains another language, (g)'s constant needs revisiting (it is pinned to v4 anyway).
- **Design detail worth repeating:** the checker refuses a v2 file whose `gate_applies` is false or missing a security row — a fake or `--limit` run can never masquerade as an evaluable pair. Keep input refusals this explicit in future rule checkers.
- **Deferred items for `spec-planner`:** contract 1.1 if `handling` is ever exposed; `format_generation_summary` reads only 1.2 documents (fine today — fresh runs only); neighbour merge still needs overlap boundaries in the payload (Spec 012 carry-over).

### Final handoff

- Round 1 outcome: **PASS** — Definition of Done met; every requirement SATISFIED with evidence; protected paths clean; all spec-wide checks green; the R10 stop-rule outcome fully recorded (D112, `task-reviews.md` T8, seven committed result files).
- Nothing committed: `review.md`, the `CURRENT_STATE.md` reconciliation edit and the uncommitted `graphify-out/` rebuild are left in the working tree for the orchestrator to commit after the user's approval.
- Next: the user approves this round → the orchestrator commits the review/doc/graph changes and merges `spec/015` into `main` → the spec is verified (`tasks.md` Status → `verified (…, merged <sha>)`, `CURRENT_STATE.md` spec table).
