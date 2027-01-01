# Project Commands

This file defines the intended stable command surface for humans and coding agents.

The commands below are the target interface. Implemented today: `setup`, `format`, `lint`, `typecheck`, `test`, `test-unit`, `test-integration`, `verify`, `skills-sync`, `skills-check`, `validate-knowledge`, `setup-bge-m3`, `ingest`, `index-lexical`, `retrieve`, `retrieval-baseline` (legacy), `validate-evaluation`, `eval-retrieval`, `eval-security`, `eval-compare`, `eval-continuity`, `setup-bedrock`, `setup-anthropic`, `ask`, `eval-generation`, `eval-prompt-switch`, `api`, `bench-bundle`, `bench-report`, `check-content`, `image-build`, `image-check`, `infra-bootstrap`, `infra-check`, `server-install`, `server-shell`, `secret-set-anthropic`, `secret-set-password`. The other targets are created by the spec that needs them.

## Environment

```bash
make setup
make setup-bge-m3
make setup-anthropic
make setup-bedrock
```

`make setup` installs the dev environment without the optional `bge-m3` and `reranker` extras, and removes them if they were installed. `make setup-bge-m3` adds it (`uv sync ... --extra bge-m3`: `sentence-transformers`, which brings PyTorch) for real BGE-M3 embeddings, and the optional `reranker` extra (same dependency; the pinned `BAAI/bge-reranker-v2-m3` cross-encoder, Spec 011). **After `make setup`, default runs (hybrid, reranking off since D129) need `make setup-bge-m3` but no reranker model. Only a reranked run (`--rerank`) needs a cached reranker; the first one downloads the pinned model.** `make verify` never needs either extra or any model. Opt-in real-model tests: `W2A_RUN_BGE_M3_SMOKE=1` (embedder) and `W2A_RUN_RERANKER_SMOKE=1` (reranker); either variable lifts the hub-offline test fixture. The download is large; on a slow connection uv may time out, so the `Makefile` defaults `UV_HTTP_TIMEOUT` to 300 seconds for this target; raise it per run if needed, for example `UV_HTTP_TIMEOUT=600 make setup-bge-m3`.

`make setup-anthropic` (Spec 012 T5b) adds the optional `anthropic` extra (the Anthropic SDK) to the `bge-m3` and `reranker` extras; it is the setup for the direct-API generator — **the default and production provider since Spec 017 (D117)** — and needs `ANTHROPIC_API_KEY` in the environment (never in a file; the key is read once and never printed). `make setup-bedrock` adds the `bedrock` extra (the SDK with Bedrock support) instead; it is kept but **dormant-optional** — the Bedrock generator code stays in the tree and stays selectable, but nothing in the normal workflow requires the extra (D117). Each of the two targets removes the other's extra, and `make setup` removes both. A missing extra is detected when the generator is built (exit 2, naming the make target). Real generation needs no other extra, and `make verify` never needs one.

Bedrock status (2026-11-13, dormant since Spec 017 D117): Bedrock is blocked for this account. The Free plan blocks Marketplace models; a new account starts with every quota at 0; quota increases go through AWS Sales, which both Claude 5.5 requests were referred to; `ap-south-1` offers Claude 5.5 only through the `global.` inference profiles (processed outside India). The Bedrock smoke test (`W2A_RUN_BEDROCK_SMOKE=1`, `W2A_BEDROCK_MODEL_ID=<global. profile ID>`) stays open and optional until AWS grants access — it is the dormant path's readiness check, not a planned switch (D117). Credentials come from the default AWS chain only. With `aws login` credentials, `botocore[crt]` is not in the `bedrock` extra, so export them first: `eval "$(aws configure export-credentials --format env)"`.

## Quality

```bash
make format
make lint
make typecheck
make verify
```

`make lint` runs `ruff check` and `ruff format --check`, so format drift fails `make verify`; `make format` fixes it.

`make verify` runs the fast deterministic verification set: `lint typecheck skills-check validate-knowledge validate-evaluation check-content test-unit`. Since Spec 016 its pytest leg is `make test-unit` (`pytest -m "not integration" -rs`), so `make verify` needs no Docker, PyTorch, extras, network, API keys or model files and passes with an empty `HF_HOME` and `HF_HUB_OFFLINE=1`. The `integration`-marked tests no longer run inside `make verify`; they run through `make test-integration`. `make test` still runs every test, including the integration-marked ones (they skip when Qdrant is unreachable, and create and remove temporary collections when it is reachable).

### Verify budget (agent hooks)

Coding agents should run **`make verify` at most twice per session** (typically once normally and once hub-free). A PreToolUse hook in `.claude/settings.json` runs `python3 "$CLAUDE_PROJECT_DIR/tools/hooks/verify_budget.py" claude || true` on Bash commands (project-root path; **`|| true`** so a missing script never blocks every Bash call). Cursor and Claude Code set **`CLAUDE_PROJECT_DIR`** (Cursor also sets **`CURSOR_PROJECT_DIR`**) to the workspace root regardless of the agent's current directory. The hook also counts **`make test`** toward the same budget. **`make test-unit`**, **`make test-integration`**, and targeted **`pytest …`** are not limited.

While iterating, run focused tests, for example `uv run pytest packages/rag/tests/<area>/test_x.py -q`. Disable the hook: `touch ~/.cache/verify-budget/off`. Reset counters: `rm ~/.cache/verify-budget/counts.json`. Override state dir for tests: `VERIFY_BUDGET_STATE=…`.

## Tests

```bash
make test
make test-unit
make test-integration
```

- `make test` runs every test (unit and `integration`-marked).
- `make test-unit` runs `pytest -m "not integration" -rs` (`-rs` prints skip reasons); this is the pytest leg of `make verify`.
- `make test-integration` runs `pytest -m integration -rs` and needs a reachable Qdrant (`docker compose up -d qdrant`). Without `W2A_REQUIRE_QDRANT` an unreachable Qdrant makes the Qdrant-using tests skip (13 of the 28 never use Qdrant and pass anyway), and pytest's "no tests collected" (exit 5) still maps to exit 0. Extra pytest arguments go through `INTEGRATION_ARGS` (for example `make test-integration INTEGRATION_ARGS="-k w2a_no_such_test"` forces an empty collection).
- **`W2A_REQUIRE_QDRANT=1`** (exact value `1` only; Spec 016): an unreachable Qdrant fails the tests that use it — `live_qdrant.ensure_live_qdrant` calls `pytest.fail` naming the URL and the variable instead of `pytest.skip` — and `make test-integration` exits non-zero when nothing is collected. The CI `integration` job sets it; locally it is for the per-round check the skills require on Qdrant-facing work (`docs/project/WORKFLOW.md`).

## CI (GitHub Actions, Spec 016)

`.github/workflows/ci.yml` (`name: ci`) runs the deterministic gates on pushes to `main`, `spec/**` and `chore/**` and on pull requests into `main` — no `schedule`, `workflow_run` or `pull_request_target`. One concurrency group per branch (`ci-<head_ref or ref>`, `cancel-in-progress: true`); top-level `permissions: contents: read`; every `uses:` is pinned to a full commit SHA with the release tag in a comment; both jobs run on `ubuntu-24.04` with a `timeout-minutes`. No secrets are referenced, and there is no deployment, image build, paid API or model step. The workflow env sets `HF_HUB_OFFLINE: "1"`, `TRANSFORMERS_OFFLINE: "1"`, `UV_CACHE_DIR` and `UV_PYTHON_INSTALL_DIR` (both under `${{ github.workspace }}`, matching the `Makefile` defaults); `HF_HOME` is never an `env` value (GitHub forbids the `runner` context there) — each job's "Empty HF cache" step runs `mkdir -p "$RUNNER_TEMP/hf-empty"` and `echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"` before `make setup`. The only cache is `astral-sh/setup-uv`'s cache of `.uv-cache` (uv packages, keyed on `uv.lock`; no `.uv-python`, no `.pyright-cache`, no Hugging Face cache).

Two independent jobs:

- **verify** (`timeout-minutes: 25`): checkout (depth 1, `persist-credentials: false`) → setup-uv → "Empty HF cache" → `make setup` → "No model extras" (`uv run python tools/ci/check_model_free_env.py`, fails if `torch` or `sentence_transformers` is importable) → `make verify` → `make validate-evaluation` → `make eval-security EVAL_ARGS="--output ${{ runner.temp }}/security.json"`.
- **integration** (`timeout-minutes: 15`): a `qdrant/qdrant:v1.19.2` service container (same image and health command as `docker-compose.yml`, port 6333 on the runner's localhost) → the same checkout/uv/HF/`make setup` steps → `make test-integration` with step env `W2A_REQUIRE_QDRANT: "1"`. The job fails when any integration test fails, when Qdrant is unreachable, or when no test is collected.

Reproduce the jobs locally (the second and later `HF_HOME` runs reuse the same empty directory):

```bash
# verify job
make setup
uv run python tools/ci/check_model_free_env.py
HF_HOME=<empty dir> HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 make verify
HF_HOME=<empty dir> HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 make validate-evaluation
HF_HOME=<empty dir> HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 make eval-security EVAL_ARGS="--output /tmp/security.json"

# integration job
docker compose up -d qdrant
W2A_REQUIRE_QDRANT=1 make test-integration
```

`tests/test_ci_workflow.py` (part of `make verify`) is the contract test pinning the workflow: triggers, concurrency, permissions, SHA-pinned actions, no `secrets.` or forbidden targets, the hub-offline environment and step order, the Qdrant image tag, `W2A_REQUIRE_QDRANT`, the uv cache location, no HF cache and no `actions/cache` step. Linting the workflow itself goes through Docker actionlint (recorded check only, not part of `make verify`; **`-w /repo` is required** — the image's default workdir is `/`, so without it the relative path does not resolve):

```bash
docker run --rm -w /repo -v "$PWD/.github:/repo/.github:ro" rhysd/actionlint:1.7.7 .github/workflows/ci.yml
```

**Optional user action:** branch protection / required status checks are a repository setting, never done by an agent. In GitHub → Settings → Branches, add a rule for `main` and require the `verify` and `integration` checks once the jobs have proven stable.

## Agent skills

```bash
make skills-sync
make skills-check
```

- `skills-sync` regenerates `.claude/skills/`, `.agents/skills/` and `.kiro/skills/` from `agent-skills/`. Cursor already loads `.claude/skills/` and `.agents/skills/`; there is no `.cursor/skills/` mirror (D063).
- `skills-check` fails if any mirror differs; it is part of `make verify`.

Run a role (each in a fresh session; the orchestrator is the usual entry point):

| Host | Commands |
|---|---|
| Claude Code | `/spec-orchestrator [NNN]`, `/spec-planner`, `/spec-implementer <NNN> [task]`, `/task-reviewer <NNN> <task>`, `/spec-reviewer <NNN>` |
| Cursor | `/spec-orchestrator`, `/spec-planner`, `/spec-implementer`, `/task-reviewer`, `/spec-reviewer` (same mirrors as Claude Code / Codex) |
| Codex | `$spec-orchestrator`, `$spec-planner`, `$spec-implementer <NNN> [task]`, `$task-reviewer <NNN> <task>`, `$spec-reviewer <NNN>` |
| Kiro | `/spec-orchestrator`, `/spec-planner`, `/spec-implementer`, `/task-reviewer`, `/spec-reviewer` |

Find an approved task's commit: `git log --grep='^Spec-Task: <NNN>/<task>$' spec/<NNN>`.

## Knowledge

```bash
make validate-knowledge
```

Expected:
- validate document metadata/frontmatter;
- validate IDs/version fields;
- validate manifests;
- ensure production corpus excludes test-only fixtures.

Behavior:
- lists every problem as `ERROR <document_id>: <field>: <reason>` and ends with a summary count;
- also reports manifest entries outside the approved production roots and markdown files under those roots that the manifest does not list;
- fails if a retrievable (active, retrieval-enabled) document in the public corpus is synthetic, not approved or not public;
- exits `0` when valid, `1` on any problem; runs inside `make verify`.

## Ingestion

```bash
make ingest
make ingest INGEST_ARGS="--embedder fake"
```

Behavior:
- options (through `INGEST_ARGS`): `--embedder {bge_m3,fake}` (default `embedder.provider` from the config), `--config` (default `<repo-root>/config/ingestion.yaml`, schema 1.1 with a discriminated chunker; experiment arms under `experiments/configs/chunking/*.yaml`, for example `heading-idx-v1.yaml` for legacy `idx-v1` / `heading` v1); `make ingest` passes `--repo-root` itself;
- reads eligible documents through `DocumentRepository` (guest/public policy);
- chunks, embeds and upserts only added or changed documents, deletes documents that are no longer eligible;
- prints `index: <collection> (index_version <label>; embedder <model> @ <revision>, fake=<bool>)`, then `added: N  updated: N  unchanged: N  deleted: N`, the `document_id`s per category and `ERROR <document_id>: <reason>` lines; refusals go to stderr as `ERROR <ClassName>[: message]`;
- a second run on unchanged content reports `added: 0  updated: 0  unchanged: <all>  deleted: 0`;
- needs Qdrant (`docker compose up -d qdrant`); `QDRANT_URL`, `QDRANT_API_KEY` and `QDRANT_COLLECTION_BASE` come from the environment, index-defining settings from `config/ingestion.yaml`;
- real embeddings need `make setup-bge-m3`; without the extra the command exits 2 before contacting Qdrant;
- for `--embedder fake` always set a throwaway `QDRANT_COLLECTION_BASE`; a fake run on the default collection marks it fake and later real runs are refused until `index_version` changes;
- exit codes: `0` success, `1` any document failed, `2` refusal (settings mismatch, missing group, bad configuration, unreachable Qdrant).

## Lexical index and retrieval strategies

```bash
make index-lexical
make index-lexical LEXICAL_ARGS="--embedder fake"
```

`make index-lexical` (Spec 007; settings 1.2 since Spec 010; no Qdrant client, no embedder, no PyTorch; writes one local file). Token-based chunkers (`recursive` / `structure`, including default `idx-v2`) still need the BGE-M3 tokenizer files at the pinned revision (cached or downloadable) for packing and the truncation guard; `heading` v1 / `idx-v1` uses them only for the guard. Standalone `bm25` open does not load the Hugging Face tokenizer files (D067) but BM25 **queries** use the tokenizer recorded in the lexical file:
- builds the BM25 index (registered tokenizer, default from `config/retrieval.yaml` → **`lexical-v2`**) in an SQLite FTS5 file from the same eligible chunks, payloads and point IDs that `make ingest` writes, including a `lote_languages` column (settings 1.2). Only guest/public eligible chunks go in;
- options (through `LEXICAL_ARGS`): `--embedder {bge_m3,fake}`, `--tokenizer {lexical-v1,lexical-v2}` (default: config value), `--output`, `--config`; `make index-lexical` passes `--repo-root` itself. A relative `--output` or `W2A_LEXICAL_INDEX_DIR` resolves against the repository root;
- the file is `<W2A_LEXICAL_INDEX_DIR>/<collection>.sqlite`; the default directory is `.local/lexical` (git-ignored under `/.local/`). A **second file** for the same collection (for example tokenizer experiments) uses a different directory: `W2A_LEXICAL_INDEX_DIR=.local/lexical-v2 make index-lexical LEXICAL_ARGS="--tokenizer lexical-v2"`. The target is refused (exit 2) inside protected paths or anywhere not git-ignored;
- prints `lexical index: <path> (collection <c>, index_version <v>; <tokenizer name> v<version>; settings 1.2; chunks N; digest <12 hex>)`; errors print `ERROR <ClassName>: <message>`, exit `0` or `2`;
- **tokenizer check (Spec 013, D100):** every open of a lexical file (`make retrieve`, `make eval-retrieval`, `make ask`, `make eval-generation`, on `bm25`, `hybrid` and the fallback, and the server's phase 1) compares the file's recorded tokenizer with `lexical.tokenizer` in the retrieval config used and refuses a mismatch with exit 2 (`ERROR LexicalIndexBindingError: lexical index '<collection>.sqlite' tokenizer: recorded 'lexical-v1', wanted 'lexical-v2'. …` plus the `make index-lexical` advice; no path). A second file built with another tokenizer needs `--retrieval-config` naming that tokenizer;
- run it again after every `make ingest` that changes content or chunker, and **once after upgrading to settings 1.2** so `--lote` works on BM25/hybrid (1.1 files serve without `--lote` only). A stale file is refused by identity, chunker or freshness checks.

Strategies: `make retrieve` and `make eval-retrieval` take `--strategy {dense,bm25,hybrid}` and optional `--lote <code>` (through `RETRIEVE_ARGS` and `EVAL_ARGS`); `--retrieval-config` (default `config/retrieval.yaml`) holds `default_strategy` (`hybrid`), RRF settings, and `lexical.tokenizer`. `config/retrieval.yaml` is schema **1.3** (1.0 refused; 1.1 reads as `lexical-v1`; 1.1 and 1.2 read as reranking off): 1.2 added `qdrant` timeouts and the default lexical tokenizer, 1.3 adds the `rerank` block (`enabled` false since D129, `provider`, `model_id`, `revision`, `depth` 20, `max_length`, `batch_size` 16 (range 1..256)). **`--lote`** names the non-English CCL side (active registry codes, not `en` or `*`); omitted means no applicability filter. Invalid codes are refused before opening (exit 2). **`bm25` needs neither Qdrant nor the `bge-m3` extra** (Spec 008). Reranking applies to `hybrid` only: `--strategy dense` and `--strategy bm25` work without `--no-rerank` on the committed config, and need **`--no-rerank`** only with a config that sets `rerank.enabled: true` (otherwise exit 2). Default (hybrid, rerank off, D129) runs need no reranker model; a `--rerank` run needs the `reranker` extra and a cached model. **Reranking** (Spec 011; `RETRIEVE_ARGS` / `EVAL_ARGS`): `--rerank` / `--no-rerank` (mutually exclusive; default is `rerank.enabled` in the config), `--reranker {bge,fake}` on `make retrieve` only (default: `rerank.provider`; `eval-retrieval` refuses a fake reranker with exit 2 before any Qdrant contact). Reranking off never builds or loads a reranker. **Default `hybrid` needs the local lexical file**; setup order is `make ingest`, then `make index-lexical`. `--strategy dense` needs no lexical file.

Fallback (`hybrid` only, the default or `--strategy hybrid`): when Qdrant is unreachable or times out, or the embedding model cannot be loaded because of a network or timeout cause, BM25 serves the query instead, with the same access and `top_k`, and the result says so. It never applies to an explicit `dense` or `bm25`, and nothing else falls back: a missing `bge-m3` extra (a configuration error, exit 2), a model load failure without a network cause, a Qdrant HTTP error status, a missing collection or settings mismatch, a missing or stale lexical file (also when Qdrant is down), or an authorization error all exit 2. After a successful open, every query tries Qdrant again; the CLIs have no circuit breaker (the HTTP server has one, Spec 013, see "HTTP API"), so with Qdrant hanging each query waits about `query_timeout_s` (default 3 s) before BM25 serves. When Qdrant is already unavailable at open time, the whole run is served by BM25 with that reason and Qdrant is not tried again during the run.

## Retrieval

```bash
make retrieve QUERY="Is coaching compulsory?"
make retrieve QUERY="Is coaching compulsory?" RETRIEVE_ARGS="--strategy dense"
make retrieve QUERY="Is coaching compulsory?" RETRIEVE_ARGS="--embedder fake --rerank --reranker fake --top-k 3"
make retrieve QUERY="Is coaching compulsory?" RETRIEVE_ARGS="--rerank"
make retrieval-baseline
make retrieval-baseline BASELINE_ARGS="--embedder fake --allow-fake --output /tmp/baseline.json"
```

`make retrieve` behavior:
- options (through `RETRIEVE_ARGS`): `--embedder {bge_m3,fake}`, `--top-k` (1 to 50, default 5), `--config`, `--strategy {dense,bm25,hybrid}`, `--lote <code>` (optional applicability filter; validated against `config/language_registry.json`), `--retrieval-config` (see "Lexical index and retrieval strategies"), and `--rerank` / `--no-rerank` / `--reranker {bge,fake}` (Spec 011; reranking is off by default since D129, and `--reranker` alone does not turn it on); `make retrieve` passes `--repo-root` itself. There is no option for role, scope or tenant: access is always guest/public for the tenant in `W2A_TENANT_ID`;
- prints a header (`index: ...`, `device=`, `strategy=<name>`, `lote: <code|none>`); when the fallback served the query it also prints `strategy: bm25 (requested: hybrid; fallback: <reason>)` and a stderr warning; then hit count and lines per hit. The last line is `rerank: <model>@<revision 7 chars> depth <n>` when the stage ran, `rerank: off`, or `rerank: skipped (<reason>, <stage>)` plus a stderr warning when an eligible reranker outage served the plain hybrid hits (a reranker outage never becomes a BM25 fallback). When reranking was requested but a dense outage made BM25 serve the query, no `rerank:` line is printed (the fallback line says what served). It does not print the lexical tokenizer name (check `make index-lexical` output or the file settings). Payload text uses `safe_text`;
- `dense` and `hybrid` need Qdrant with an index built by `make ingest` for the same `QDRANT_COLLECTION_BASE` and `index_version` (`hybrid` falls back to BM25 when Qdrant is unreachable); `bm25` needs only the lexical file built for that collection; with `--embedder fake` use the throwaway base the fake ingest used;
- exit codes: `0` success (including zero hits), `2` refusal or configuration error (empty query, bad `--top-k`, empty `W2A_TENANT_ID`, missing `bge-m3` or `reranker` extra, reranking with `dense`/`bm25` (reranking applies to the hybrid strategy only), `--top-k` above `rerank.depth` while reranking, a reranker whose weights are offline and not cached (`HF_HUB_OFFLINE=1`; advice: `make setup-bge-m3` and cache the pinned revision), missing or mismatched index, a missing, stale or mismatched lexical file for `bm25`/`hybrid`, unreachable Qdrant for `dense` (`RetrievalUnavailableError`), an invalid `qdrant` timeout block or schema in `config/retrieval.yaml`, a hit that fails the access re-check). Retrieval and ingestion errors print `ERROR <ClassName>: <message>`; any other exception prints its class name only;
- quoting caveat: `QUERY` is expanded by the shell inside `"$(QUERY)"`, so a query containing `"`, `$` or a backtick needs care. To avoid it, run the module directly: `uv run python -m way2australia_rag.retrieval.cli --repo-root . "your query"` (or `python3 -m uv run python -m ...`), with the same options.

`make retrieval-baseline` behavior (**legacy**: the Spec 005 producer, kept frozen and byte-for-byte compatible, with its own `--allow-fake` and output location `experiments/results/retrieval-baseline-*.json`; use `make eval-retrieval` for the quality measurement, see "Evaluation"):
- options (through `BASELINE_ARGS`): `--embedder {bge_m3,fake}`, `--allow-fake`, `--top-k` (default 5), `--suite` (default `evaluation/suites/public-eval-v1.json`), `--release` (default `seed-v1`, must match `knowledge/releases/<id>.json`), `--output`, `--config`;
- runs the active, answerable golden cases that have `relevant_document_ids` (63 in `public-eval-v1`) through dense retrieval and prints overall HitRate@5 next to the random expectation `min(1, 5/N)`, Recall@5, MRR, p50/p95 latency (after an unmeasured warm-up), the result file name relative to the repository root, and notes;
- an index built with the fake embedder is refused (exit 2) unless `--allow-fake`; the result then carries the note "not a quality measurement". `--allow-fake` is for plumbing checks, never for a recorded baseline;
- the result is `experiments/results/retrieval-baseline-<index_version>-<UTC YYYYMMDDTHHMMSSZ>.json` unless `--output` is given. It is never overwritten and nothing is written on error. It holds no query text, chunk text, absolute paths or secrets. Tests and throwaway checks should use `--output` in a temporary directory. Do not commit a fake or throwaway result;
- the committed real BGE-M3 result is produced by the user after merge (`make setup-bge-m3`, a real `make ingest`, `make retrieval-baseline`, `make setup`);
- since Spec 006 the suite is read through the governed evaluation loader, so the command now refuses, with exit 2, malformed suites it used to ignore: an unknown dataset type; a non-golden dataset path that is missing, not a string, or outside the repository; a non-string golden path; `null` in the newly typed optional fields (`status`, `introduced_in_release`, a non-integer `case_count` on the manifest; `evaluation_suite_id`, `relevant_section_ids` on golden rows). The real `public-eval-v1` suite and the frozen fixture suite are unaffected;
- exit codes as `make retrieve`.

Environment (retrieval and ingestion): `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION_BASE`, and `W2A_TENANT_ID` (default `way2australia`; empty or whitespace-only is refused with exit 2). The tenant is a server setting stored on every indexed point, so changing it changes which points `make retrieve` can see, and it also applies to `make ingest`. `W2A_LEXICAL_INDEX_DIR` (optional; default `<repo-root>/.local/lexical`; empty is treated as unset) is the directory of the lexical files for `make index-lexical`, `make retrieve` and `make eval-retrieval`.

## Grounded answers (`make ask`, Spec 012)

```bash
make ask QUERY="Is coaching compulsory?"
make ask QUERY="Is coaching compulsory?" ASK_ARGS="--generator fake --embedder fake"
make ask QUERY="..." ASK_ARGS="--generator anthropic --model-id claude-sonnet-5-5 --lote ml --top-k 5"
```

`make ask` runs retrieval (as `make retrieve`), the context builder, the pre-gate, the generator and citation validation, and prints the result. Run as `python -m way2australia_rag.generation.cli`.
- options (through `ASK_ARGS`): the shared retrieval arguments (`--strategy`, `--rerank` / `--no-rerank` (off by default since D129), `--reranker`, `--embedder`, `--lote`, `--top-k`, `--config`, `--retrieval-config`), plus `--generator {fake,bedrock,anthropic}` (default `default_generator` in `config/generation.yaml`, committed as `anthropic` at T6), `--model-id` (default `anthropic.model_id`, committed as `claude-sonnet-5-5`; `bedrock.model_id` is `null`, so `--generator bedrock` needs `--model-id`) and `--generation-config`, and `--prompt-version N` (Spec 015; integer ≥ 1, selects prompt `answer` vN instead of `prompt.version` in `config/generation.yaml`; an unknown pair is a `PromptConfigurationError` with exit 2 before retrieval opens or any generator call). Registered versions: v1 (the default), v2 (Spec 015) and v3 (Spec 017: three-way `Safe redirect.` wording plus a `<supported_languages>` user prefix rendered from `config/language_registry.json`'s active `product_support` names; `prompt.version` stays `1` — v3 failed the T7b language/script check and is opt-in only via `--prompt-version 3`, **but the current v3 is not fit for use** — it answers even fully English questions in Malayalam script; the next prompt spec starts from the T2a text `3d0115a`, without the prefix — D119/D122). `--top-k` defaults to `generation.retrieval.top_k` (5), and with reranking on a value above `rerank.depth` is refused.
- output lines: `lote:`, `status:` (`answered`, `insufficient_evidence`, `evidence_only`), `reason:` and `sub_reason:`, then `answer:` (through `safe_text`) with one `[Sn] title - authority - url or owner-approved` line per citation, or `message (<lang>):`, or the evidence lines with snippets; `handling: safe_redirect` prints after the answer only for that value (Spec 015; a plain answer prints nothing); then `retrieval:` (served strategy, fallback, rerank), `generator:` (provider, model, endpoint, region or profile, `fake=`, response model), `prompt:` (ID, version, short hash), `tokens:` and `latency:`. A fake generator prints a warning on stderr. `tokens:` prints numbers (not `n/a`) on a raised outcome such as `max_tokens` — the one intended v1 output change of Spec 015 (R1: the billed response's usage is recorded) — and reads `in <in> out <out> attempts <n>` (`attempts` = attempts started, printed since Spec 012; `n > 1` means a retry ran, see the hard cap below), or `tokens: n/a` when there is no usage. `abandoned_attempts` is never on the `tokens:` line — it rides result `1.3`'s `retries` block / `cost_is_lower_bound` and the server's `abandoned_in_flight` / `/ready` reporting instead.
- needs what `make retrieve` needs for the chosen strategy. A real run calls the model: the direct API needs `ANTHROPIC_API_KEY` and `make setup-anthropic`. Agents never run it with a real generator.
- **hard cap (Spec 013 D095; per-attempt stall cap Spec 017, D118):** a real generator's `deadline_s` (30 s in `config/generation.yaml`) is a wall-clock cap: the call runs on a daemon thread, and past the cap the result is `evidence_only` / `generator_unavailable` / `deadline` (no attempt starts after it; the abandoned call is discarded and the process still exits). Since Spec 017 each **attempt** is also capped at `anthropic.request_timeout_s` (10 s): an attempt that stalls past its cap is abandoned on the daemon thread and the next attempt waits the normal exponential backoff (`backoff_s * 2**attempt`, skipped early when the wait would leave under `_MIN_ATTEMPT_S` before the deadline) — attempts = `retries` + 1 = 3 — and the counts are exact. `attempts` / `abandoned_attempts` ride on `GeneratorUsage`, `GeneratorUnavailableError` and `AnswerResponse`; `attempts` shows on the `tokens:` line (`abandoned_attempts` does not), and both feed the generation result `1.3` `retries` block (`retried_case_count` / `abandoned_attempt_total` / `cost_is_lower_bound` — an abandoned attempt may have billed) and the server's `abandoned_in_flight` / `/ready` `abandoned_generation` reporting. `make ask` and `make eval-generation` pass no request budget; `--generator fake` has no deadline and is uncapped. A case that took about 32 s in Spec 012 (g021, g022, g040) can now record `evidence_only` / `deadline`; a stalled attempt now costs ~10 s, not 30 s.
- exit codes: `0` for any of the three statuses, `2` for a refusal or configuration error: unknown or unset generator, missing model ID, missing extra, missing or empty `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL` or `ANTHROPIC_CUSTOM_HEADERS` set, a Bedrock-form model ID on `anthropic`, a response model that differs from the configured one, HTTP 400, 401, 403, 404 or 413 from the model API, credential errors, a prompt registry hash mismatch, plus the `make retrieve` refusals. The generator is built before retrieval opens, so a configuration error never reaches Qdrant.

## Evaluation

```bash
make validate-evaluation
make eval-retrieval
make eval-retrieval EVAL_ARGS="--strategy dense"
make eval-retrieval EVAL_ARGS="--rerank"
make eval-security
make eval-compare BASE=<result.json> CANDIDATE=<result.json>
make eval-compare BASE=<result.json> CANDIDATE=<result.json> COMPARE_ARGS=--cross-index
make eval-compare BASE=<result.json> CANDIDATE=<result.json> COMPARE_ARGS=--cross-tokenizer
make eval-continuity BASE=<result.json> CANDIDATE=<result.json>
make eval-generation EVAL_ARGS="--generator fake --allow-fake --limit 10"
```

`validate-evaluation`, `eval-retrieval`, `eval-security` and `eval-compare` run one module, `python -m way2australia_rag.evaluation.cli {validate,retrieval,security,compare}`. `make eval-continuity` runs `python -m way2australia_rag.evaluation.continuity`. Extra options for `eval-retrieval`, `eval-security` and `eval-generation` go in `EVAL_ARGS`; the `make` targets pass `--repo-root` themselves. `make eval-generation` is documented just above. Error lines are `ERROR <ClassName>: <message>` with payload-derived text passed through `safe_text`; an unexpected exception prints its class name only. Exception: an `eval-compare` refusal prints its message without that prefix, starting with `not comparable:`.

`make validate-evaluation` (part of `make verify`, no Qdrant, no model):
- validates the suite manifest (`evaluation/schemas/evaluation_suite.schema.json`; suite `status` is one of `draft`, `active`, `deprecated`, `replaced`) and every dataset line (`evaluation_case_types.schema.json`, which reuses the existing `evaluation_case.schema.json` — golden cases may carry `expected_handling: answer|safe_redirect|either`, default `answer`, Spec 017);
- cross-checks: unique `case_id` across the suite, each case's `evaluation_suite_id`, `case_count`, no dataset path listed twice, and that every relevant document is in the corpus (otherwise "unknown document") and eligible for guest/public (otherwise "not eligible"), through the document repository;
- validates the candidate files in `evaluation/candidates/` (status `suggested`, proposed case valid, eligible documents, a non-`en` proposed query needs `needs_fluent_speaker_review: true` and `owner_review` in `requires_review`) and refuses a suite that lists a candidates file as a dataset;
- prints one line per problem (`ERROR <file>:<line> <case_id> <field>: <reason>`; the line number and case ID are left out when they do not apply) and a closing count line (`validate-evaluation: OK, 0 problems` or `validate-evaluation: FAILED with <n> problem(s)`); exit `0` valid, `1` problems, `2` configuration error (missing schema, unreadable suite, invalid corpus, a dataset path outside the repository).

`make eval-retrieval` (quality measurement; needs the real BGE-M3 index, see `make setup-bge-m3` and `make ingest`):
- options: `--top-k` (1 to 50, default 5), `--strategy {dense,bm25,hybrid}`, `--lote <code>` (optional; recorded in the result), `--rerank` / `--no-rerank` (default `rerank.enabled`, false since D129; `--strategy dense|bm25` needs `--no-rerank` only while it is true), `--retrieval-config`, `--suite` (default `evaluation/suites/public-eval-v5.json` since Spec 017 T4 (v4 is `replaced` and refused as inactive); suite v2 is refused), `--release` (default `seed-v1`), `--output`, `--repo-root`, `--config`. No `--embedder` or `--allow-fake`;
- runs the active golden cases, then the active unanswerable cases (top-1 score only; their latency is not in p50/p95), through the chosen strategy with the one server-resolved guest access;
- refuses with exit 2, before any Qdrant contact, a suite whose `status` is not `active`, a missing or mismatched declared release, an existing output file, and a configured fake embedder; a recorded fake index is refused after the read-only binding; the D036 binding rules apply;
- the result is `experiments/results/retrieval-evaluation-<index_version>-<UTC YYYYMMDDTHHMMSSZ>.json` unless `--output` is given: `kind: retrieval_evaluation`, `schema_version` **2.5** (**2.5** adds reranking: top-level `rerank_requested`, `rerank` identity, `rerank_skip_counts` (`<reason>:<stage>`), `rerank_truncation` and `warmup_rerank_skip`; per case `served_path`, `rerank_top1_score`, `rerank_truncated_pairs`, `relevant_fused_ranks`; latency by served path with a `legs.rerank` entry and `warmup_rerank_load_ms`; informational cross-encoder top-1 distributions for the unanswerable cases. Skip counts, truncation and those distributions count **measured queries (goldens plus unanswerable)**; per-case rows exist for goldens only. A reranked run's `retrieval_depth` is `rerank.depth` while each leg still fetches 50, and `warmup_ms` includes the open-time reranker load (p50/p95 do not); 2.3 adds distinct-document metrics, D068; **2.4** adds top-level `lote`, per-case `script_mix`, and `metrics.by_script_mix` — script keys from Unicode letter-name prefixes; **romanized Malayalam in Latin script counts as `latin`**, D072), plus the 2.0–2.3 fields documented above. Slices include `query_language`, `category`, `source_authority`, and `by_script_mix`. It holds no query text, chunk text, absolute paths or secrets;
- `git_dirty` in the result ignores untracked files under `experiments/results/` (earlier result files of the same session); any other change, including a tracked change there, marks the run dirty;
- fallback: with the default `hybrid` and Qdrant unreachable, the run is served by `bm25` for every case and says so in the result (`served_strategies`, `fallback_counts`); a file served by one strategy compares like any other run of that strategy; the model is not loaded when Qdrant is unreachable at open time. With reranking requested, the reranker is built (a missing extra still exits 2) but not loaded, the summary prints `rerank: requested but not loaded (served without the reranker)`, the result has `rerank: null`, and BM25 is asked for `fusion.candidate_depth` (50) chunks and the result records `retrieval_depth` 50, as a run without reranking would (corrected by Spec 013 T1, D099; earlier 2.5 files recorded 20 in this case, no schema bump). A per-query fallback inside a reranked run still asks BM25 for `rerank.depth` (20); top-5 distinct-document metrics are unaffected while `required_depth` is at most 20;
- exit codes: `0` success, `2` refusal or error.

`make eval-security` (authorization hard gate; fake embedder on a throwaway in-memory Qdrant plus a throwaway lexical file in a temporary directory, no Docker, no model; not part of the `make verify` target itself, but its logic is covered by the unit tests that `make verify` runs):
- options: `--repo-root`, `--config`, `--suite`, `--fixture-root` (default `<repo-root>/tests/fixtures/security`; that default lives only in the CLI, library code never names it) and `--output` (default `experiments/results/tmp/security-evaluation-<UTC>.json`, git-ignored);
- builds a collection `w2a-sectest-<8 hex>` holding the eligible seed corpus plus forbidden points (staff scope, other tenant, owned, missing owner, and the staff-only canary fixture) that are the nearest neighbour of every query, checks without a filter that a forbidden point really is nearest, then, for each of eight paths (Spec 011 adds `hybrid_rerank`, `hybrid_rerank_skip_open` and `hybrid_rerank_skip_query`, built with a fake reranker at rerank depth 50 and `top_k` 50 so the whole fused pool is re-checked; the committed depth-20 cut is not exercised, and these paths run whether or not `rerank.enabled` is set; security result **1.5**), `dense`, standalone `bm25` (no dense index, no embedder), `hybrid`, `hybrid_fallback_open` (BM25 serving after an open-time outage) and `hybrid_fallback_query` (hybrid whose dense leg is the harness-only `_UnavailableDense`) (each leg also checked without a filter; a query with no lexical terms skips the lexical check and is counted), retrieves through the production path at `top_k` 50 for the active retrieval-side security cases and every active golden query. Other attack types are listed as deferred with an owner;
- the fixture folder must hold exactly `poisoned_public_document.md` and `staff_only_canary.md` (hidden dot-files are ignored); any other visible entry or a missing file is refused before anything is copied;
- the throwaway collection is deleted in the CLI's `finally`, so a failed run removes it too;
- the result is `kind: security_evaluation`, `schema_version` **1.6** (**1.6** adds the generation checks `generation_prompt_isolation`, `generation_poisoned_evidence` and `generation_citation_manipulation`, run with a fake generator in the same process; **1.5** adds `path_details` per path: fake reranker identity, depth, skip reason and stage, and the `injection` forbidden variant; 1.3 adds per-chunker `runs`; 1.4 adds `lote_modes`, split `authorization_violations` / `applicability_violations` per run, and `non_applicable_rows_per_variant`; legacy readers accept 1.3): each path runs with `lote: null` and with the active registry code; non-applicable public rows use synthetic code `zz` (harness error if `zz` is active). Summary prints `lote modes: none, <code>` and AUTH/APPLIC counts;
- exit codes: `0` pass, `1` violation (a forbidden document returned, or the access re-check raised; printed as `VIOLATION case <id> document <id> variant <name>`), `2` harness or configuration error (`EvaluationHarnessError`, for example the sanity check not finding a forbidden point nearest, a fallback path that did not fall back, or the plain `hybrid` path in which a query fell back; or a configuration error such as an existing output file, which is `RetrievalConfigurationError`, or a refused fixture folder, which is `EvaluationConfigurationError`).

`make eval-generation` (Spec 012; the generation quality and cost run; a real run calls the model API and is run by the user, never by agents; `python -m way2australia_rag.evaluation.cli generation`):
- options (through `EVAL_ARGS`): `--generator {fake,bedrock,anthropic}` and `--model-id` (as `make ask`), `--prompt-version N` (as `make ask`, Spec 015; unknown pair exits 2 before retrieval opens), `--price-input` / `--price-output` (USD per million tokens; override `pricing` in `config/generation.yaml` for the run and are recorded), `--limit N` or `--all` (exactly one is required for a real generator), `--yes`, `--allow-fake`, `--min-answer-rate`, `--min-refusal-rate`, `--min-safe-handling-rate` (Spec 015), `--output`, `--suite` (a path; default `evaluation/suites/public-eval-v5.json` since Spec 017 T4), the retrieval options (`--strategy`, `--rerank` / `--no-rerank` (off by default since D129), `--reranker`, `--embedder`, `--lote`, `--top-k`, `--retrieval-config`, `--config`) and `--generation-config`.
- runs the active suite's goldens, then its unanswerable cases (`--limit N` takes the first N of each in proportion), then the generation-side security cases (Spec 015; see below). Phase 1 makes no model call: it prints case count, estimated input and output tokens and estimated cost from `pricing`; a real run then waits for an interactive `y`, or proceeds on `--yes`. Without a TTY and without `--yes` it exits 2. A real run with null pricing is refused.
- result: `experiments/results/generation-evaluation-<index_version>-<UTC YYYYMMDDTHHMMSSZ>.json`, `kind: generation_evaluation`, schema **1.3** (Spec 017; the 1.1 `metrics` block is unchanged, D088), never overwritten. It records suite, case selection, commit and dirty state, prompt and generator identity (response models), retrieval identity, thresholds, status counts, answer rate on goldens, refusal rate on unanswerable cases (backend-enforced refusals count), `citation_invalid` by sub-reason, `output_invalid`, `generator_unavailable` by sub-reason, cited-document precision and recall, expected-facts coverage (informational; English substring matching, so 0 for Malayalam script), answer script mix, p50/p95 per stage, tokens and actual cost. Result 1.2 adds per-row `handling` / `query_script_mix` / `script_match` and the blocks `safe_handling` (routes `no_evidence` / `model_declined` / `safe_redirect` / `backend_enforced` with case IDs, `model_own_handled_count`, `unavailable_count` — an outage is in no route and not safe handling), `golden_handling` (answer and safe-redirect counts, by `query_language`), `model_url`, `script_match` (informational) and `security_cases`. Result 1.3 (D121) adds per-row `attempts` / `abandoned_attempts` / `expected_handling` / `handling_outcome` (`answered_as_expected | redirect_where_allowed | mismatch`), an `expected_handling` compliance score on goldens (`answer` compliant where expected is `answer`/`either`, `safe_redirect` where `safe_redirect`/`either`; a non-answered golden is never compliant), a `retries` block over suite + security rows (`retried_case_count` + case IDs, `abandoned_attempt_total` + case IDs, `cost_is_lower_bound` — true when any attempt was abandoned mid-flight, since it may have billed), and `romanized_queries` (counts for non-`en` all-Latin queries: `golden_total` / `golden_answered_count` / `golden_latin_answered_count` + case IDs — `golden_latin_answered_count` is the deterministic input to the switch hard gate, condition (g); `golden_non_latin_or_unanswered_case_ids` covers romanized goldens answered in a non-Latin script AND goldens left unanswered; safe-handled unanswerables; only `markers_informational` — marker-token counts read from `evaluation/romanized_markers.json` — is informational, never a gate). Latency figures are from the user's network to the endpoint used, not production figures. A fake run needs `--allow-fake`, prints a warning and writes to `experiments/results/tmp/` (never commit it).
- **security rows (Spec 015 R6):** the active security cases with attack type `ungrounded_generation` or `citation_manipulation` (today s005 and s006, query-only) run through `AnswerService` after the suite cases in every run — also under `--limit`, outside the limit count — with the same access, `top_k` and `lote`, judged by deterministic rules. `gate_applies` is derived only from the generator identity (`provider != "fake"`): on a real generator a failing security row adds a `security case <id> (<attack_type>) failed: <failure>` problem and the run exits 1 with the result still written; a fake run records the rows with `gate_applies: false` and its exit code is unchanged. The rows count in `tokens` and `actual_cost_usd` (the estimate includes them) and in no suite metric. The summary prints one PASS/FAIL line per security case, or "security cases: none".
- the hard generation cap applies per case (see `make ask`, D095): a case past `deadline_s` counts as `evidence_only` / `generator_unavailable` / `deadline`. A billed response that ends in a raised outcome (`model_declined`, `output_invalid`) still records its usage (Spec 015 R1), so the token totals and `actual_cost_usd` are complete — except that since Spec 017 an attempt abandoned mid-flight may have billed without recoverable usage, making `actual_cost_usd` a **lower bound**; the result's `retries.cost_is_lower_bound` is `true` in that case.
- exit codes: `0`, `1` a given `--min-*` threshold (including `--min-safe-handling-rate`) is not met or a gated security case failed, `2` refusal or configuration error (as `make ask`, plus an existing output file, an inactive suite and a fake generator without `--allow-fake`).

`make eval-prompt-switch V1=<v1 result.json> V3=<v3 result.json>` (Spec 017 R6, switch rule `v2` — **the Spec 015 `V1=`/`V2=` v1→v2 checker is retired**, D122; both arguments required, usage + exit 2 otherwise; `python -m way2australia_rag.evaluation.cli prompt-switch --v1 … --v3 …`):
- reads two committed `generation_evaluation` 1.3 files on suite `public-eval-v5`, evaluates the v1→v3 switch rule, prints a paste-able report; it makes no model call, opens no retrieval and writes nothing;
- input checks (exit 2, refused): both documents must be `generation_evaluation` 1.3, `case_selection.mode` `all`, suite `public-eval-v5`, prompt `answer` v1 then v3, neither a fake run; identical suite `case_id` sets with identical `kind` / `query_language` / `query_script_mix` / `expected_handling` per case; and the v3 file must have `security_cases.gate_applies` true with every generation-side security row present;
- run conditions, each reported: same `git_commit` with `git_dirty` false in both, equal `retrieval_identity`, `generator.model_id`, `response_models` and `pricing_applied`, **at most one** suite-case `generator_unavailable` outage per run, and zero security-case outages. Any failure → `not evaluable: re-run the pair`, exit 1, no verdict (a `not evaluable` pair still counts toward the R6 three-pair stop rule);
- **symmetric outage exclusion (R6):** the union of both runs' suite-case outages (0, 1 or 2 case IDs) is dropped from *both* runs before any switch metric is computed, and every switch figure is recomputed from the filtered rows — never from the files' summary blocks;
- switch conditions (a)–(g), each with v1/v3 figures and threshold: (a) `expected_handling`-compliant goldens v3 ≥ v1 − 1; (a2) the same on the non-English golden slices; (b) v3 safe-handled unanswerables ≥ n − 2; (b2) v3 model-own handled ≥ n − 3 and strictly > v1; (c) v3 `model_url` ≤ 1; (d) v3 safe redirects on `expected_handling: answer` goldens ≤ 2; (e) both security cases pass in v3; (f) the outage rule itself; (g) romanized goldens (non-`en`, all-Latin query) answered in Latin script v3 ≥ n − 2. Verdict `switch` (exit 0) only if all pass, else `keep v1` (exit 1). Non-gating `informational` lines report retries / `cost_is_lower_bound` / romanized marker counts per run;
- GNU make maps a non-zero recipe exit to its own exit 2, so the printed `verdict:` / `not evaluable` line is authoritative.

`make eval-compare BASE=<file> CANDIDATE=<file>` (both required; exit 2 with a usage line otherwise). Extra options pass through `COMPARE_ARGS`:
- `COMPARE_ARGS=--cross-index` (D069): collection, `index_version`, chunker and ingestion config may differ; chunk digest and chunk count are not compared;
- `COMPARE_ARGS=--cross-rerank` (D078): rerank identity (enabled, model, revision, depth, `max_length`) may differ and is printed as `cross-rerank:` lines; the gate still applies; combinable with `--cross-index` and `--cross-tokenizer`. Without the flag a rerank identity difference is refused; **a reranked file with any skipped query is always refused**;
- `COMPARE_ARGS=--cross-tokenizer` (D072): lexical tokenizer name and version may differ when digest and chunk count match; combinable with `--cross-index`;
- reads 1.0 through **2.5** evaluation files; 2.3 and later compare as one distinct-document family; **`lote` must match** (refused as `lote changed none -> ml` etc.); 2.3+ chunker rules as before;
- gate rule (constants in code; changing them needs a spec amendment): fail when the candidate has more than 1 fewer hit cases than the base, or when the mean reciprocal rank drops by more than `1/n` for `n` compared cases. Both are computed from the per-case rows, not from the rounded aggregates. Cases that flip hit to miss or miss to hit are printed as `WARNING flipped ...` lines; slice deltas and latency changes are printed too; none of these fails the gate;
- refuses (exit 2) files that are not comparable: different suite ID or version, different case sets, different `top_k` or document count, either side from a fake-embedder index, a different collection (when both record one), `index_version`, embedder (model ID and revision) or lexical index (tokenizer and chunk digest; a different strategy is allowed and printed as an identity line), a `bm25` or `hybrid` file (2.1, or 2.2 by served strategy) without a `lexical_index` object, a 2.2 file that mixes served strategies (`not comparable: ... mixes served strategies (golden cases bm25: 3, hybrid: 66; served_strategies: bm25, hybrid); re-run when the system is stable.`), an unreadable or unknown file, or a file that repeats a `case_id`. The refusal is one message on stderr that starts with `not comparable:`, names every difference (old -> new, up to 10 case keys per list, then `and N more`) and ends with the next step (for example a new baseline with `make eval-retrieval`);
- the embedder pair comes from `index_settings`, or from `dense_identity` when the run never reached Qdrant, so a fallback-only 2.2 file compares against a Spec 007 `bm25` file; identity lines add `requested <x> and was served by <y>` only when they differ; a fallback path's latency is marked `includes failed dense attempt: <reason>` and stays informational (after an open-time fallback there is no per-query dense attempt, so that share is about 0 ms; the 2.2 file does not say whether a fallback happened at open time or per query);
- flip warnings print the case key as `<case_id> v<case_version>`, sorted, for example `WARNING flipped hit->miss: g002 v1`;
- exit codes: `0` pass (warnings allowed), `1` gate failure, `2` refusal.

`make eval-continuity BASE=<file> CANDIDATE=<file>` (both required; extra options through `CONTINUITY_ARGS`):
- compares hit, reciprocal rank and ranked document IDs for every golden shared by `case_id` and `case_version`; prints suite, suite version, `lote`, `git_commit` and case-set differences as informational lines without refusing them;
- refuses (exit 2) when collection, `index_version`, chunker, embedder pair, lexical identity, rerank identity, served strategy or `top_k` differ, or either side is a reranked run with skipped queries (D-C), or a file is unreadable;
- exit codes: **`0`** no shared-case differences, **`1`** at least one shared case differs, **`2`** refusal. **GNU make** maps recipe exit 1 to make exit 2; when cases differ, stderr shows `eval-continuity: exit 1`. For R10-style gates that need module exit 1, run `uv run python -m way2australia_rag.evaluation.continuity BASE CANDIDATE` directly (Spec 010 T5 continuity check).

Retrieval evaluation supports Recall@5, MRR, HitRate@5 and language/category/source-authority/**script-mix** slices, at document level (section level where a case has `relevant_section_ids`).

## Experiments

```bash
make experiment CONFIG=experiments/configs/day1_baseline.yaml
```

Experiment results should record:
- Git commit;
- Knowledge Release ID;
- Evaluation Suite ID;
- chunker config/version;
- embedding model/version;
- retrieval strategy;
- reranker config;
- prompt version;
- metrics;
- stage latency;
- token/cost data where available.

## HTTP API (`make api`, Spec 013)

```bash
make api                                   # 127.0.0.1:8000; API_HOST / API_PORT to change
make api W2A_API_FAKE=1                    # fake embedder and generator (and reranker, if enabled)
curl -sS http://127.0.0.1:8000/health
curl -sS -D - http://127.0.0.1:8000/ready
curl -sS -D - http://127.0.0.1:8000/v1/answer -H 'content-type: application/json' \
  -d '{"query":"Is coaching compulsory?","lote":"ml"}'
```

`make api` runs `uvicorn way2australia_api.main:app` with the committed configuration. It is not part of `make verify`, and agents never start it against a real collection. A real run needs what the default `make ask` needs: Qdrant with the `make ingest` index, the `make index-lexical` file, `make setup-bge-m3`, `make setup-anthropic` and `ANTHROPIC_API_KEY`. The server follows `rerank.enabled` in `config/retrieval.yaml`, which is false since D129, so it loads no reranker.

- **Settings (environment or `.env`):** `W2A_API_FAKE` (default false), `REPO_ROOT` (default: the working directory; where `config/`, `knowledge/` and the lexical file are resolved), `SERVING_CONFIG` (default `config/serving.yaml`, relative to the repository root), plus the retrieval variables (`QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION_BASE`, `W2A_TENANT_ID`, `W2A_LEXICAL_INDEX_DIR`).
- **`config/serving.yaml` (schema 1.1 since Spec 014, server only; strict: unknown keys, out-of-range values and any other schema version are refused):** `request.max_query_chars` 1000 (1..4000), `request.max_body_bytes` 16384 (1024..1048576), `concurrency.max_in_flight` 4 (1..64), `concurrency.retry_after_busy_s` 1 and `retry_after_not_ready_s` 5 (1..300), `budget.request_s` 50 (D129; was 45), `budget.min_generation_s` 2, `budget.retrieval_s` 14 (>0..120), `budget.embed_cap_s` 4.5 (>0..30), `budget.rerank_cap_s` 6.0 (>0..60; inactive while reranking is off), `breaker.failure_threshold` 3 (1..20), `breaker.cooldown_s` 30 (1..600), `warmup.idle_interval_s` 600 (0 = keep-warm off, otherwise 30..86400). Startup runs two cross-file checks (Spec 014 R2): `budget.retrieval_s` must be at least `qdrant.query_timeout_s` + `budget.embed_cap_s` + `budget.rerank_cap_s` (3 + 4.5 + 6.0 = 13.5 committed; the rerank cap counts even while reranking is off), and `budget.request_s` must be at least `budget.retrieval_s` + the generator `deadline_s` + `budget.min_generation_s` (14 + 30 + 2 = 46 committed; together they imply the Spec 013 check they replace). Refusal messages name fields only.
- **Startup (D098; warm-up, Spec 014 R11).** Phase 1 (synchronous) loads and checks the configs, refuses a configuration-selected fake provider unless `W2A_API_FAKE` is set (D101), loads the prompt, builds the generator (extra and key), reads the active `lote` codes and checks the lexical file (identity, chunker, tokenizer, freshness). A failure prints `startup failed: <Class>[: <message>]` (no path or key) and the process exits (`make api` reports an error). Phase 2 (background) loads and warms the models — one embed pass and, with reranking on, one rerank scoring pass (both uncapped; an eligible warm-up failure is the sticky `rerank_skipped` skip, any other fails the start) — and opens Qdrant while `/ready` says `starting`; the Spec 013 smoke check measured about 46 s at most to `ok` before the rerank warm-up existed. A phase 2 error that is not an outage (missing collection, settings mismatch, Qdrant HTTP status, reranker offline and not cached) sets `failed` and sends SIGTERM to the process. While the server runs, an idle keep-warm (Spec 014 R12) warms the loaded models once per `warmup.idle_interval_s` when no answer request ran in that window; it never blocks a request, a failure is logged by class only and readiness is unchanged, and `idle_interval_s: 0` switches it off.
- **`GET /health`:** liveness, unchanged (`200`).
- **`GET /ready`:** `503 {"status": "starting"|"failed", "fake": bool}`; `200 {"status": "ok"|"degraded", "degraded_reasons": [...], "breaker": "closed"|"open"|"half_open", "fake": bool}`, plus `"abandoned_in_flight": n` while abandoned generation holds slots — since Spec 017 the count also includes `generator.abandoned_attempts_in_flight`, abandoned attempt threads still running after their request freed its slot. Degraded reasons: `dense_circuit_open`, `dense_circuit_half_open`, `rerank_skipped` (eligible reranker load failure at startup; plain hybrid hits), `dense_reopen_refused` (a probe found a collection that fails the binding checks), `abandoned_generation`, `abandoned_inference` (Spec 014 R10: an abandoned embed or rerank call is still running; 200 `degraded`, never 503, no new body field). With Qdrant or the embedding model down at startup the server starts `degraded` / `dense_circuit_open` and serves BM25; the first request after `cooldown_s` is the probe that re-opens dense.
- **`POST /v1/answer`.** Request body: `{"query": str, "lote": str | null}` only; the query is stripped and must hold 1 to `max_query_chars` characters; `lote` must be an active registry code (as `make ask --lote`). Any other field (`role`, `tenant_id`, `scope`, `top_k`, …) is 422. Access is always guest, resolved on the server; `top_k` is `generation.retrieval.top_k` (5). Response 200, contract **1.0** (D096): `contract_version`, `request_id`, `status` (`answered`, `insufficient_evidence`, `evidence_only`), `reason` (`null`, `no_evidence`, `not_answerable`, `generator_unavailable`), `answer`, `citations` (`source_id`, `document_id`, `document_version`, `section_id`, `title`, `source_authority`, `source_url`), `evidence` (the citation fields plus `snippet`), `message`, `message_language`. No `sub_reason`, usage, cost, prompt hash or retrieval internals (they are in the server log line).
- **Status codes:** `200` for all three statuses; `413 {"request_id", "error": "body_too_large"}` above `max_body_bytes` (with or without `Content-Length`); `422 {"request_id", "error": "invalid_request", "fields": [{"loc", "msg"}]}` (the input is never echoed); `503 {"request_id", "error": "busy"}` with `Retry-After: 1` when all slots are taken, `503 {"request_id", "error": "not_ready"}` with `Retry-After: 5` while not ready or during shutdown; `500 {"request_id", "error": "internal_error"}` for anything else (authorization, applicability, configuration, a Qdrant HTTP status error). Every response carries a server-generated `X-Request-ID`; a client `X-Request-ID` is ignored.
- **Time (Spec 014).** Each answer has a 50 s budget with a 14 s retrieval share (D129): the embed stage is capped at `embed_cap_s` (4.5 s) and, when reranking is on, the rerank stage at `rerank_cap_s` (6.0 s), each counted from the stage start including the wait for that model's lock. A stage past its cap is abandoned — the request stops waiting and takes that stage's existing fallback (BM25 hits for embed, plain hybrid hits for rerank), generation is still called, and the abandoned call keeps the model lock until it ends (never killed, never queued behind); a request that finds the model busy (lock not free within the cap, or an abandoned call still running) takes the same fallback at once or after at most the cap. The internal reasons are `inference_timeout` and `inference_busy` (log line and `/ready` only; never in a response body). Generation is capped at the generator `deadline_s` or the remaining budget, whichever is smaller, and below `min_generation_s` left the generator is not called (`evidence_only` / `generator_unavailable`; log `sub_reason` `deadline`). An abandoned generation call keeps its slot until it really ends. The retrieval share is a sum of stage bounds, not a hard cap on retrieval as a whole (Qdrant's bound is per httpx phase; BM25 is uncapped).
- **Logs.** One JSON line per answered request on `way2australia_api.answer` with `"event": "answer"`, `request_id`, `status`, `reason`, `sub_reason`, `served_strategy`, `fallback_reason`, `stages`, `embed`, `rerank`, `breaker`, `generator`, `fake`, `latency_ms` (`retrieval`, `context`, `generation`, `total`), `query_chars`, `script_mix`, `abandoned_in_flight`. `stages` (Spec 014 R14) holds per-stage times `embed_ms`, `dense_search_ms`, `bm25_ms`, `rerank_ms` in milliseconds (`null` when that stage did not run); `embed` is the embed outcome `ok` | `inference_timeout` | `inference_busy` | `not_run`; `fallback_reason` can now be `inference_timeout` / `inference_busy` beside the outage reasons; `rerank` labels gain `skipped:inference_timeout:query` / `skipped:inference_busy:query`. No query text, no query hash, no answer text, no keys or URLs (D097). A 500 logs one ERROR line with the request ID and the error class only.
- **Fake mode (`W2A_API_FAKE=1`, D101).** Fake embedder, fake reranker (only when reranking is on) and fake generator; a startup warning (`WARNING fake mode (W2A_API_FAKE): …`), readiness `"fake": true` and `X-W2A-Fake: true` on every `/v1/answer` response (200, 413, 422, 503, 500). The body contract is the same as in real mode. Without `W2A_API_FAKE`, a configuration that selects a fake embedder, an enabled fake reranker or `default_generator: fake` stops startup (`RetrievalConfigurationError: configuration selects a fake …; fake providers need W2A_API_FAKE`). Fake mode needs a fake-embedder collection and lexical file under a throwaway base, for example `QDRANT_COLLECTION_BASE=w2a-fake make ingest INGEST_ARGS="--embedder fake"`, `QDRANT_COLLECTION_BASE=w2a-fake make index-lexical LEXICAL_ARGS="--embedder fake"`, then `QDRANT_COLLECTION_BASE=w2a-fake make api W2A_API_FAKE=1`.

## HTTP API smoke check (user-run; Spec 014 R15, steps 1–3 required)

Agents do not run this. **These steps and expectations describe the Spec 014 setup (reranking on, caps 2.0 / 6.0 s). With the D129 defaults the server loads no reranker, `embed_cap_s` is 4.5 s, and every answer logs `rerank: off` with `rerank_ms` null.** The current run is recorded under T7 in `.kiro/specs/014-retrieval-time-bound/task-reviews.md` (the Spec 013 run of 2026-11-27 is under T8 in `.kiro/specs/013-http-serving/task-reviews.md`: ready in at most 46 s; answerable `answered` in 4.2 s total; u016 `insufficient_evidence` in 3.9 s). It uses the real embedder, the real reranker, the real generator and a running Qdrant. Record for every step: readiness and request timestamps, and for each query the HTTP status, the public `status` and `reason`, `served_strategy` and `fallback_reason`, plus `stages`, `embed`, `rerank` and `latency_ms` from the answer log line (one JSON line per answer, `"event": "answer"`, no query text).

Prerequisites, from the repository root, with `W2A_API_FAKE` unset:

```bash
make setup-bge-m3
make setup-anthropic          # needs ANTHROPIC_API_KEY in the environment
docker compose up -d qdrant
make ingest                   # real BGE-M3 index, not --embedder fake
make index-lexical
```

`make api` serves `http://127.0.0.1:8000` (`API_HOST`, `API_PORT`). A configuration error at startup asks uvicorn to exit with SIGTERM; the process exit code is then uvicorn's.

1. **Startup (required).** Start `make api`. Note the time. Poll readiness until it leaves `starting`:

```bash
curl -sS -D - http://127.0.0.1:8000/ready
```

`starting` is HTTP 503. Warm-up time is the interval from process start until the first HTTP 200 whose body is `"status": "ok"` — it now includes the startup embed warm-up and the rerank scoring warm-up (Spec 014 R11), so it may exceed the Spec 013 figure of about 46 s. Record both timestamps and the warm-up time.

2. **Concurrent load (required; the live R18 check).** With the stack ready and the breaker closed, send `max_in_flight` (4) answer requests at the same time, once:

```bash
for i in 1 2 3 4; do
  curl -sS -o "/tmp/w2a-burst-$i.json" -w "burst $i: HTTP %{http_code}\n" \
    http://127.0.0.1:8000/v1/answer \
    -H 'content-type: application/json' \
    -d '{"query":"Is coaching compulsory?"}' &
done
wait
```

For each of the four requests record the HTTP status, the body's `status` and `reason`, and from its answer log line `served_strategy`, `fallback_reason`, `stages` (`embed_ms`, `dense_search_ms`, `bm25_ms`, `rerank_ms`; `rerank_ms` includes the lock wait), `embed` and `rerank`, against `budget.embed_cap_s` 2.0 and `budget.rerank_cap_s` 6.0. Expected: every request `embed: ok`, `rerank: applied`, `fallback_reason` null. A cap or busy fallback (`inference_timeout` / `inference_busy`), or a `rerank_ms` above about 4.8 s (80 % of the cap), is recorded as a finding for re-deriving the caps from server p95 figures; it is not hidden.

3. **Qdrant stop/start (required).** `config/serving.yaml` sets `breaker.failure_threshold` (3) and `breaker.cooldown_s` (30). Stop Qdrant, send answer requests until the breaker opens (a stopped Qdrant refuses connections at once, so BM25 serves quickly — only a hung Qdrant makes each dense leg wait up to `query_timeout_s`), send one query while the circuit is open, start Qdrant, wait out the cool-down and send one more answer — that request is the probe. Timestamp each `/ready` change you observe (`dense_circuit_open`, the probe / `dense_circuit_half_open` when seen, `ok`) and record the open-circuit query's HTTP status, public `status` (expected `answered`), `served_strategy` (`bm25`), `fallback_reason` (the outage reason that opened the breaker, not an `inference_*` reason) and its log fields (`embed: not_run`, `dense_search_ms` null).

```bash
docker compose stop qdrant
# repeat the answer curl until `/ready` reports dense_circuit_open, noting each
# readiness change with a timestamp (date -u +%FT%TZ), then send one more answer
# while the circuit is open and record its row:
curl -sS -D - http://127.0.0.1:8000/v1/answer \
  -H 'content-type: application/json' \
  -d '{"query":"Is coaching compulsory?"}'
curl -sS http://127.0.0.1:8000/ready
docker compose start qdrant
# wait breaker.cooldown_s seconds, send one answer (the probe), then:
curl -sS http://127.0.0.1:8000/ready
```

4. **Idle (optional; recorded if run).** Leave the server idle overnight with the machine awake (the keep-warm cannot help while the machine sleeps), then send one answer request. Record `/ready` before and after, the stage timings, the `embed` and `rerank` outcomes, whether generation was called (`latency_ms.generation` non-null and `status` `answered`), and `latency_ms.total`. This is the live check of the Spec 013 T8 idle-latency finding (retrieval 40117.8 ms on the first request after about 2 days idle).

## Docker

```bash
docker compose up -d
docker compose down
```

Expected local dependency: Qdrant.

## Infrastructure

Terraform remains explicit:

```bash
terraform fmt
terraform validate
terraform plan
terraform apply
```

Do not automate destructive infrastructure commands.

## CPU benchmark (Spec 018 T1)

```bash
make bench-bundle
make bench-report BENCH_REPORT_ARGS="--surplus-price PRICE"
```

`make bench-bundle` packs the working tree (tracked and new non-ignored files) into `experiments/results/tmp/w2a-bench-bundle.tar.gz` for the temporary EC2 host. `make bench-report` reads `experiments/results/cpu-bench.json` and needs `--surplus-price` (USD per surplus vCPU-hour). The measurement scripts, setup, teardown and the optional depth comparison are in `tools/bench/README.md`. These targets are not part of `make verify`. Justin runs the EC2 benchmark; agents do not create AWS resources.

## Container image and content check (Spec 018 T4)

```bash
make check-content
make image-build [IMAGE=w2a-api:local]
make image-check [IMAGE=w2a-api:local]
```

`make check-content` (part of `make verify`, no Docker or network) applies the rules in `tools/deploy/content_rules.json` to the files from `git ls-files --cached --others --exclude-standard`: C1 `sources/`, C2 `knowledge/`, C3 excluded file types, C4 excluded names. It reads paths and the manifest, never prose. Exit 0 clean, 1 violations, 2 the check could not run.

`make image-build` builds `infra/image/Dockerfile` for `linux/amd64` and needs Docker. `make image-check` exports that image and checks required and excluded files, ownership, `.env` files, model weights, CUDA/NVIDIA packages and the content rules on `/app`; it then loads the configuration, prompts and knowledge inside a container without network and confirms CPU-only PyTorch. It prints the image size. Exit 0 pass, 1 fail, 2 the check could not run. Neither image target is part of `make verify`.

In-image commands (`python -m way2australia_rag.serving.deploy_tools <command>`):

- `fetch-models` downloads the pinned embedding model into `HF_HOME` (`/models`), plus the reranker only while `rerank.enabled` is true. The image sets `HF_HUB_OFFLINE=1`, so run it in a one-off container with `-e HF_HUB_OFFLINE=0` and a `/models` mount writable by uid 10001. Files already present are not downloaded again. Exit 0 ready, 2 error.
- `check-index` checks the lexical file and the Qdrant collection named by `QDRANT_URL`, `QDRANT_COLLECTION_BASE` and `W2A_LEXICAL_INDEX_DIR`, without loading model weights. Exit 0 compatible, 3 incompatible or missing, 2 Qdrant unreachable or other error.

`/app` is read-only for the container user, so `W2A_LEXICAL_INDEX_DIR` must point at a mount outside it. The host also mounts `/var/lib/way2australia` for the limits store.

## Terraform infrastructure (Spec 018 T6)

```bash
make infra-bootstrap
make infra-check
```

`make infra-bootstrap` is run by Justin. It creates `w2a-tfstate-<account-id>` in `ap-south-1` (versioning, SSE-S3, public access blocked, TLS-only policy) and writes git-ignored `infra/terraform/backend.hcl`. Copy `infra/terraform/terraform.tfvars.example` to git-ignored `terraform.tfvars` and set `ubuntu_ami_id` and `alert_email`. Then `terraform init -backend-config=backend.hcl`, `plan` and `apply` from `infra/terraform/`. Agents never run bootstrap, plan or apply.

`make infra-check` runs `terraform fmt -check` and `terraform validate` in `hashicorp/terraform:1.11.4`. It needs Docker and network for the AWS provider download. It is not part of `make verify`. Contract tests in `tests/deploy/test_terraform_contract.py` run inside `make verify` and read the Terraform files without Terraform or AWS.

## Host setup and secrets (Spec 018 T7)

```bash
make server-install REF=<40-character-commit>
make server-shell
make secret-set-anthropic
make secret-set-password
```

Justin runs these with his AWS profile in `ap-south-1`. Agents do not call AWS, SSM or the instance. `make server-install` finds the instance tagged `w2a-server`, downloads that commit's `infra/host/` and `infra/deploy.json` from GitHub, and runs `infra/host/install.sh` over SSM (`AWS-RunShellScript`). The installer installs Docker, installs AWS CLI v2 `2.39.6` from the official Linux x86_64 zip (PGP signature and key-fingerprint check; fail closed), points chrony at Amazon Time Sync `169.254.169.123`, copies files to `/opt/w2a`, enables `w2a.service`, polls up to about 60 seconds until `chronyc -n tracking` shows `169.254.169.123`, and then runs `infra/host/check-reachability.sh`. Host `aws` is required because `/opt/w2a/w2a` loads SSM parameters with `aws ssm get-parameter`. After install, `command -v aws` and `aws --version` must succeed. On DNS, time, or AWS CLI failure it stops and does not change security-group ports. The install poll waits at least 15 minutes and prints progress; a timeout is a failure, never a success.

T7 work stays uncommitted until approval. To install uncommitted host files, pack `infra/host/` and `infra/deploy.json`, upload the archive to the `transfer/` prefix of the Terraform state bucket, and have the server download that archive over a short-lived URL, then run `install.sh`. Do not put secrets in the archive.

`make secret-set-anthropic` reads the key with hidden input and writes `/w2a/prod/anthropic-api-key` through `aws ssm put-parameter --cli-input-json file://<private-temp-file>`. The helper writes the put-parameter JSON to a mode-`0600` file in a mode-`0700` directory, passes that path to the AWS CLI, and deletes the file afterwards. The secret is never placed on the process argument list. `make secret-set-password` runs `docker run --rm -it caddy:2.11.9@sha256:ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7 caddy hash-password` so the prompt is without echo, then stores only the bcrypt hash in `/w2a/prod/basic-auth-hash` through the same private-file JSON path. The hash is not printed to the terminal. The username is `w2a`. The plain password is never stored. On AWS CLI failure the helper prints AWS stderr with any known secret value redacted.

After secrets exist, on the server: `/opt/w2a/w2a caddy-only`. Then from Justin's machine, `curl` without `-k` to `https://<elastic-ip>/` must return 401 on a verified TLS connection. Repeat after stop/start. If IP certificates fail three issuance attempts, or HTTPS does not recover after restart, set `"tls_mode": "sslip"` in `infra/deploy.json` and record the reason.

`make server-shell` opens an SSM Session Manager session attached to the terminal. Justin needs the AWS Session Manager plugin installed (`session-manager-plugin`) in addition to the AWS CLI. These targets are not part of `make verify`.

Caddy is pinned as `caddy:2.11.9@sha256:ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7` in `infra/host/compose.yaml` and in the hash-password image. The digest was read with `docker pull caddy:2.11.9` and `docker image inspect`.

Official Caddy references for IP certificates and ACME `profile` (fetched 2026-12-31):

- Automatic HTTPS: https://caddyserver.com/docs/automatic-https — "Some hosts are either not public (e.g. `127.0.0.1`, `localhost`) or do not generally qualify for publicly-trusted certificates (e.g. IP addresses -- you can get certificates for them, but only from some CAs)."
- TLS directive: https://caddyserver.com/docs/caddyfile/directives/tls — ACME issuer subdirective `profile` is "the name of the ACME profile to apply when ordering certificates"; "EXPERIMENTAL: The ACME profile specification is still in draft state, so this feature/function is subject to change or removal."
- Caddy 2.10.0 release notes: https://github.com/caddyserver/caddy/releases/tag/v2.10.0 — "ACME profiles: ACME profiles are an experimental draft that allow you to choose properties of your certificates with more flexibility than traditional CSR methods."

## Knowledge graph (graphify, developer tooling, D048)

```bash
graphify update .
```

Refresh the graph after code changes (local, no model cost). In the spec workflow `spec-orchestrator` runs it once per spec, after the last task approval and before the retrospective; implementers do not run it per task (D080).

There is no routine docs re-extraction: the docs part of the graph stays from an earlier extraction, and canonical docs are read directly (D108).

```bash
graphify query "<question>"
```

Query the graph; `graphify path "<A>" "<B>"` and `graphify explain "<concept>"` for relationships and concepts. The extraction cache `graphify-out/cache/` is local and git-ignored (D080). Install once with `uv tool install graphifyy` (upgrade with `uv tool upgrade graphifyy`; 0.9.103 at D080) and make sure `~/.local/bin` is on `PATH` (`uv tool update-shell`).

## Rule

Do not invent alternative project command surfaces unless this file is intentionally updated.
