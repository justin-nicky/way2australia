"""`check-index` against Docker Qdrant with the fake embedder (Spec 018 R9).

Each test uses its own throwaway generation and removes only its collections.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from conftest import PRODUCTION_INDEX_VERSION, REPO_ROOT
from live_qdrant import ensure_live_qdrant
from qdrant_client import QdrantClient
from way2australia_rag.ingestion.config import RuntimeSettings
from way2australia_rag.ingestion.store import QdrantIndexStore
from way2australia_rag.retrieval.qdrant_client import retrieval_client_factory
from way2australia_rag.retrieval.strategy import QdrantTimeouts

from serving.deploy_support import (
    build_dense,
    build_lexical,
    copy_repo,
    index_env,
    run_check,
)

QDRANT_URL = "http://localhost:6333"

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def live_client() -> Iterator[QdrantClient]:
    client = retrieval_client_factory(
        RuntimeSettings.model_validate({"QDRANT_URL": QDRANT_URL}),
        QdrantTimeouts(connect_timeout_s=5, query_timeout_s=5),
    )
    client = ensure_live_qdrant(client, QDRANT_URL)
    yield client
    client.close()


@pytest.fixture
def generation(
    live_client: QdrantClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Path]:
    base = f"g{uuid.uuid4().hex[:12]}"
    store = QdrantIndexStore(live_client, base, PRODUCTION_INDEX_VERSION)
    try:
        yield index_env(monkeypatch, tmp_path, base, QDRANT_URL)
    finally:
        for name in (store.collection, store.settings_collection):
            if live_client.collection_exists(name):
                live_client.delete_collection(name)


def test_compatible_index(generation: Path) -> None:
    build_dense(REPO_ROOT)
    build_lexical(REPO_ROOT)
    assert run_check(REPO_ROOT) == 0


def test_stale_index(generation: Path, tmp_path: Path) -> None:
    old = copy_repo(tmp_path / "old", drop_first_document=True)
    build_dense(old)
    build_lexical(old)
    assert run_check(old) == 0
    assert run_check(REPO_ROOT) == 3
    # A rebuilt lexical file alone does not hide the stale collection.
    build_lexical(REPO_ROOT)
    assert run_check(REPO_ROOT) == 3


def test_missing_index(generation: Path) -> None:
    assert run_check(REPO_ROOT) == 3
    build_lexical(REPO_ROOT)
    assert run_check(REPO_ROOT) == 3
