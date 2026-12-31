# API image (Spec 018 R2, design §2). Build from the repository root for
# linux/amd64: `make image-build`.
#
# Mounts the host provides (infra/host, Spec 018 T7/T9), writable by uid 10001:
#   /models                 Hugging Face cache (HF_HOME)
#   /var/lib/way2australia  limits store (W2A_LIMITS_STORE_PATH)
#   <W2A_LEXICAL_INDEX_DIR> BM25 files, outside the read-only /app
# The image does not create /var/lib/way2australia, so a missing mount fails
# startup instead of keeping the daily count in the container layer.

# Digest read 2026-12-30.
ARG BASE_IMAGE=python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2

FROM ${BASE_IMAGE} AS builder

RUN pip install --no-cache-dir --disable-pip-version-check uv==0.13.0

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_HTTP_TIMEOUT=300

WORKDIR /src
COPY pyproject.toml uv.lock ./
COPY apps/api/pyproject.toml apps/api/
COPY packages/core/pyproject.toml packages/core/
COPY packages/rag/pyproject.toml packages/rag/
COPY packages/observability/pyproject.toml packages/observability/

# Third-party dependencies first, so a code change reuses this layer.
RUN uv sync --locked --no-dev --no-editable --no-install-workspace \
    --package way2australia-api --extra bge-m3 --extra reranker --extra anthropic

COPY apps/api/src apps/api/src
COPY packages/core/src packages/core/src
COPY packages/rag/src packages/rag/src
COPY packages/observability/src packages/observability/src

RUN uv sync --locked --no-dev --no-editable \
    --package way2australia-api --extra bge-m3 --extra reranker --extra anthropic

FROM ${BASE_IMAGE}

# HF_HUB_OFFLINE=1 keeps the API off the hub. The one-off fetch container runs
# `python -m way2australia_rag.serving.deploy_tools fetch-models` with
# `-e HF_HUB_OFFLINE=0`. DISABLE_SAFETENSORS_CONVERSION stops transformers
# from fetching weights of an unpinned revision.
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp \
    REPO_ROOT=/app \
    HF_HOME=/models \
    HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    DISABLE_SAFETENSORS_CONVERSION=1

RUN groupadd --gid 10001 w2a \
    && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /tmp \
       --shell /usr/sbin/nologin w2a

COPY --from=builder /opt/venv /opt/venv
COPY config /app/config
COPY knowledge/public /app/knowledge/public
COPY knowledge/manifest/document_manifest.jsonl /app/knowledge/manifest/
COPY knowledge/schemas/document_metadata.schema.json /app/knowledge/schemas/
# COPY keeps the build host's modes; make /app readable and root-only writable.
RUN chown -R 0:0 /app && chmod -R u=rwX,go=rX /app

WORKDIR /app
USER 10001:10001
EXPOSE 8000

CMD ["uvicorn", "way2australia_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-proxy-headers", "--no-access-log", "--timeout-graceful-shutdown", "20"]
