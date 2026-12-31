"""Helpers shared by the `check-index` unit and integration tests."""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from conftest import PRODUCTION_INDEX_VERSION, REPO_ROOT
from way2australia_rag.ingestion import cli as ingestion_cli
from way2australia_rag.ingestion.settings import collection_name
from way2australia_rag.lexical import cli as lexical_cli
from way2australia_rag.lexical.build import lexical_index_path
from way2australia_rag.serving import deploy_tools

MANIFEST = "knowledge/manifest/document_manifest.jsonl"


def copy_repo(target: Path, *, drop_first_document: bool = False) -> Path:
    """A throwaway repository root holding what `check-index` reads."""
    for name in ("config", "knowledge"):
        shutil.copytree(REPO_ROOT / name, target / name)
    if drop_first_document:
        manifest = target / MANIFEST
        first, *rest = manifest.read_text(encoding="utf-8").splitlines(keepends=True)
        (target / json.loads(first)["path"]).unlink()
        manifest.write_text("".join(rest), encoding="utf-8")
    return target


def index_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, base: str, url: str
) -> Path:
    """Point the CLIs at one generation; returns its lexical file path."""
    for name in ("QDRANT_API_KEY", "W2A_TENANT_ID", "REPO_ROOT"):
        monkeypatch.delenv(name, raising=False)
    directory = tmp_path / "lexical"
    monkeypatch.setenv("QDRANT_URL", url)
    monkeypatch.setenv("QDRANT_COLLECTION_BASE", base)
    monkeypatch.setenv("W2A_LEXICAL_INDEX_DIR", str(directory))
    monkeypatch.chdir(tmp_path)
    return lexical_index_path(
        directory, collection_name(base, PRODUCTION_INDEX_VERSION)
    )


def _args(root: Path) -> list[str]:
    return ["--repo-root", str(root), "--embedder", "fake"]


def build_dense(root: Path, client: Any = None) -> None:
    if client is None:
        assert ingestion_cli.main(_args(root)) == 0
    else:
        assert ingestion_cli.main(_args(root), client_factory=lambda _s: client) == 0


def build_lexical(root: Path) -> None:
    assert lexical_cli.main(_args(root)) == 0


def run_check(root: Path, client: Any = None) -> int:
    factory = None if client is None else (lambda _s: client)
    return deploy_tools.main(
        ["check-index", "--repo-root", str(root)],
        client_factory=factory,
        provider="fake",
    )
