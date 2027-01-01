# Prefer a standalone uv binary; fall back to the pip-installed module.
UV ?= $(shell command -v uv >/dev/null 2>&1 && echo uv || echo python3 -m uv)
UV_CACHE_DIR ?= $(CURDIR)/.uv-cache
UV_PYTHON_INSTALL_DIR ?= $(CURDIR)/.uv-python
UV_ENV = UV_CACHE_DIR=$(UV_CACHE_DIR) UV_PYTHON_INSTALL_DIR=$(UV_PYTHON_INSTALL_DIR)
PYTHON_TARGETS ?= apps packages tests scripts tools infra/host
UV_HTTP_TIMEOUT ?= 300
API_HOST ?= 127.0.0.1
API_PORT ?= 8000
# Extra pytest arguments for `make test-integration` (e.g. -k to force an empty
# collection when checking the exit rule).
INTEGRATION_ARGS ?=
# Local tag for `make image-build` and `make image-check`.
IMAGE ?= w2a-api:local

.PHONY: setup setup-bge-m3 setup-bedrock setup-anthropic format lint typecheck test test-unit test-integration verify skills-sync skills-check validate-knowledge validate-evaluation ingest index-lexical retrieve ask api retrieval-baseline eval-retrieval eval-security eval-generation eval-compare eval-prompt-switch eval-continuity bench-bundle bench-report check-content image-build image-check infra-bootstrap infra-check server-install server-shell secret-set-anthropic secret-set-password

setup:
	$(UV_ENV) $(UV) sync --all-packages --group dev

# Adds the optional bge-m3 and reranker groups (sentence-transformers, which brings PyTorch).
# `make setup` syncs without the group and therefore removes it again.
setup-bge-m3:
	UV_HTTP_TIMEOUT=$(UV_HTTP_TIMEOUT) $(UV_ENV) $(UV) sync --all-packages --group dev --extra bge-m3 --extra reranker

# Adds the optional bedrock extra (Anthropic SDK with Bedrock support) to the other extras.
# `make setup` syncs without the extra and therefore removes it again.
setup-bedrock:
	UV_HTTP_TIMEOUT=$(UV_HTTP_TIMEOUT) $(UV_ENV) $(UV) sync --all-packages --group dev --extra bge-m3 --extra reranker --extra bedrock

# Adds the optional anthropic extra (Anthropic SDK, direct API generator) to the other extras.
# `make setup` syncs without the extra and therefore removes it again.
setup-anthropic:
	UV_HTTP_TIMEOUT=$(UV_HTTP_TIMEOUT) $(UV_ENV) $(UV) sync --all-packages --group dev --extra bge-m3 --extra reranker --extra anthropic

format:
	$(UV_ENV) $(UV) run ruff format $(PYTHON_TARGETS)

lint:
	$(UV_ENV) $(UV) run ruff check $(PYTHON_TARGETS)
	$(UV_ENV) $(UV) run ruff format --check $(PYTHON_TARGETS)

typecheck:
	$(UV_ENV) $(UV) run pyright $(PYTHON_TARGETS)

test:
	$(UV_ENV) $(UV) run pytest

test-unit:
	$(UV_ENV) $(UV) run pytest -m "not integration" -rs

test-integration:
	$(UV_ENV) $(UV) run pytest -m integration -rs $(INTEGRATION_ARGS); code=$$?; \
	if [ $$code -eq 5 ] && [ "$$W2A_REQUIRE_QDRANT" != "1" ]; then exit 0; else exit $$code; fi

skills-sync:
	$(UV_ENV) $(UV) run python scripts/sync_agent_skills.py

skills-check:
	$(UV_ENV) $(UV) run python scripts/sync_agent_skills.py --check

validate-knowledge:
	$(UV_ENV) $(UV) run python -m way2australia_rag.repositories.validate --repo-root $(CURDIR)

validate-evaluation:
	$(UV_ENV) $(UV) run python -m way2australia_rag.evaluation.cli validate --repo-root $(CURDIR)

# Content boundaries over tracked and new non-ignored files (Spec 018 R3).
check-content:
	$(UV_ENV) $(UV) run python tools/deploy/check_content.py --repo-root $(CURDIR)

verify: lint typecheck skills-check validate-knowledge validate-evaluation check-content test-unit

# Index approved public knowledge into Qdrant. Extra options go in INGEST_ARGS,
# e.g. make ingest INGEST_ARGS="--embedder fake".
ingest:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.ingestion.cli --repo-root $(CURDIR) $(INGEST_ARGS)

# Build the derived lexical (BM25) index for the configured collection. Extra
# options go in LEXICAL_ARGS, e.g. make index-lexical LEXICAL_ARGS="--embedder fake".
index-lexical:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.lexical.cli --repo-root $(CURDIR) $(LEXICAL_ARGS)

# Dense retrieval over the guest/public index. Extra options go in RETRIEVE_ARGS,
# e.g. make retrieve QUERY="Is coaching compulsory?" RETRIEVE_ARGS="--embedder fake".
retrieve:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.retrieval.cli --repo-root $(CURDIR) $(RETRIEVE_ARGS) "$(QUERY)"

# Answer a question with citations (retrieval, context, generation, citation check).
# Extra options go in ASK_ARGS, e.g. make ask QUERY="Is coaching compulsory?"
# ASK_ARGS="--embedder fake --reranker fake --generator fake". The default
# generator is default_generator in config/generation.yaml; --generator overrides it.
ask:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.generation.cli --repo-root $(CURDIR) $(ASK_ARGS) "$(QUERY)"

# Serve the HTTP API (Spec 013). Not part of `make verify`. Needs `make ingest` and
# `make index-lexical`; a real run needs `make setup-bge-m3` and a generator key.
# Fake mode (no model, no network, no key): make api W2A_API_FAKE=1, after
# `make ingest` and `make index-lexical` were run with the fake embedder and
# QDRANT_COLLECTION_BASE (see COMMANDS.md). Host and port: API_HOST, API_PORT.
api:
	$(UV_ENV) $(UV) run uvicorn way2australia_api.main:app --host $(API_HOST) --port $(API_PORT)

# Run the golden cases through dense retrieval and write a JSON result. Extra
# options go in BASELINE_ARGS, e.g. make retrieval-baseline BASELINE_ARGS="--embedder fake --allow-fake".
retrieval-baseline:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.retrieval.baseline_cli --repo-root $(CURDIR) $(BASELINE_ARGS)

# Quality evaluation over the active suite (needs a real BGE-M3 index; refuses fake).
# Extra options go in EVAL_ARGS, e.g. make eval-retrieval EVAL_ARGS="--top-k 3".
eval-retrieval:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.evaluation.cli retrieval --repo-root $(CURDIR) $(EVAL_ARGS)

# Authorization hard gate on a throwaway in-memory index (fake embedder, no Docker,
# no model). Result JSON goes to experiments/results/tmp/ (git-ignored).
# Extra options go in EVAL_ARGS, e.g. make eval-security EVAL_ARGS="--output /tmp/x.json".
eval-security:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.evaluation.cli security --repo-root $(CURDIR) $(EVAL_ARGS)

# Generation evaluation over the active suite (fake needs --allow-fake and writes
# to experiments/results/tmp/). Extra options go in EVAL_ARGS.
eval-generation:
	@$(UV_ENV) $(UV) run python -m way2australia_rag.evaluation.cli generation --repo-root $(CURDIR) $(EVAL_ARGS)

# Compare two result files and apply the quality gate (exit 0 pass, 1 gate failure,
# 2 refusal). Both variables are required:
# make eval-compare BASE=<file> CANDIDATE=<file> [COMPARE_ARGS=--cross-index]
eval-compare:
	@if [ -z "$(BASE)" ] || [ -z "$(CANDIDATE)" ]; then \
		echo "usage: make eval-compare BASE=<result.json> CANDIDATE=<result.json> [COMPARE_ARGS=--cross-index]" >&2; exit 2; fi
	@$(UV_ENV) $(UV) run python -m way2australia_rag.evaluation.cli compare --base "$(BASE)" --candidate "$(CANDIDATE)" $(COMPARE_ARGS)

# Prompt-switch checker v2 on two committed generation result 1.3 files
# (Spec 017 R6, prompt answer v1 vs v3 on public-eval-v5). Pure: no model call,
# nothing written. Exit 0 verdict `switch`, 1 `keep v1` or not evaluable, 2
# refused input. Both variables are required:
# make eval-prompt-switch V1=<v1 result.json> V3=<v3 result.json>
eval-prompt-switch:
	@if [ -z "$(V1)" ] || [ -z "$(V3)" ]; then \
		echo "usage: make eval-prompt-switch V1=<v1 result.json> V3=<v3 result.json>" >&2; exit 2; fi
	@$(UV_ENV) $(UV) run python -m way2australia_rag.evaluation.cli prompt-switch --v1 "$(V1)" --v3 "$(V3)"

# Golden continuity on shared cases (exit 0 equal, 1 differs, 2 not comparable):
# make eval-continuity BASE=<file> CANDIDATE=<file>
eval-continuity:
	@if [ -z "$(BASE)" ] || [ -z "$(CANDIDATE)" ]; then \
		echo "usage: make eval-continuity BASE=<result.json> CANDIDATE=<result.json>" >&2; exit 2; fi
	@code=0; $(UV_ENV) $(UV) run python -m way2australia_rag.evaluation.continuity "$(BASE)" "$(CANDIDATE)" $(CONTINUITY_ARGS) || code=$$?; \
	if [ $$code -ne 0 ]; then echo "eval-continuity: exit $$code" >&2; fi; \
	exit $$code

# T1 working-tree archive for the temporary EC2 host (Spec 018).
bench-bundle:
	$(UV_ENV) $(UV) run python tools/bench/bundle.py

# T1 report from experiments/results/cpu-bench.json.
# make bench-report BENCH_REPORT_ARGS="--surplus-price 0.05"
bench-report:
	$(UV_ENV) $(UV) run python tools/bench/report.py $(BENCH_REPORT_ARGS)

# Build the linux/amd64 API image (Spec 018 R2). Needs Docker; not in `verify`.
# IMAGE sets the tag (default w2a-api:local).
image-build:
	docker build --platform linux/amd64 --provenance=false -f infra/image/Dockerfile -t $(IMAGE) .

# Check a built image: contents, CPU-only PyTorch, in-container config load.
image-check:
	$(UV_ENV) $(UV) run python tools/deploy/check_image.py --image $(IMAGE)

# Create the Terraform state bucket (Spec 018 R4). Justin runs this; agents do not.
infra-bootstrap:
	$(UV_ENV) $(UV) run python tools/deploy/infra_bootstrap.py

# terraform fmt -check and validate in a pinned container. Not part of verify.
infra-check:
	$(UV_ENV) $(UV) run python tools/deploy/infra_check.py

# Install host files on the production server (Spec 018 T7). Justin runs this.
# REF is a 40-character commit SHA. Agents do not call AWS.
server-install:
	@if [ -z "$(REF)" ]; then \
		echo "usage: make server-install REF=<40-character-commit>" >&2; exit 2; fi
	$(UV_ENV) $(UV) run python tools/deploy/server.py install --ref "$(REF)"

# Open an SSM Session Manager shell on the production server. Justin runs this.
server-shell:
	$(UV_ENV) $(UV) run python tools/deploy/server.py shell

# Store the Anthropic API key in SSM. Hidden input; never passed as argv.
secret-set-anthropic:
	$(UV_ENV) $(UV) run python tools/deploy/server.py secret-set-anthropic

# Hash the site password with Caddy and store only the bcrypt hash in SSM.
secret-set-password:
	$(UV_ENV) $(UV) run python tools/deploy/server.py secret-set-password
