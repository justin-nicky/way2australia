"""In-image deployment commands (Spec 018 R2, R9; design §2 and §8).

Run as ``python -m way2australia_rag.serving.deploy_tools <command>``.

``fetch-models`` puts the pinned model revisions into the Hugging Face cache.
Exit 0 when every needed model is present, 2 otherwise.

``check-index`` runs the startup index checks without loading model weights.
Exit 0 compatible, 3 incompatible or missing, 2 Qdrant unreachable or any
other error.

Output carries model ids, revisions, collection names and safe messages only.
"""

import argparse
import logging
import os
import re
import sys
from collections.abc import Callable, Sequence
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from way2australia_rag.ingestion.bge_m3 import BGE_M3_MODEL_ID, BGE_M3_VECTOR_SIZE
from way2australia_rag.ingestion.chunker_build import chunker_identity_for_run
from way2australia_rag.ingestion.cli import ClientFactory
from way2australia_rag.ingestion.config import (
    DEFAULT_CONFIG_PATH,
    IngestionConfig,
    RuntimeSettings,
    load_ingestion_config,
    load_runtime_settings,
)
from way2australia_rag.ingestion.embedding import EmbedderInfo, FakeEmbedder
from way2australia_rag.ingestion.errors import (
    IngestionConfigurationError,
    IngestionError,
)
from way2australia_rag.repositories import (
    DocumentRepositoryError,
    LocalDocumentRepository,
    LocalRepositoryConfig,
)
from way2australia_rag.rerank.bge import BGE_RERANKER_MODEL_ID
from way2australia_rag.retrieval.errors import (
    IndexBindingError,
    RetrievalConfigurationError,
    RetrievalError,
)
from way2australia_rag.retrieval.identity import IndexIdentity
from way2australia_rag.retrieval.index import DenseIndex, raise_if_unavailable
from way2australia_rag.retrieval.opening import open_standalone_lexical
from way2australia_rag.retrieval.qdrant_client import retrieval_client_factory
from way2australia_rag.retrieval.strategy import (
    DEFAULT_CONFIG_PATH as RETRIEVAL_CONFIG_PATH,
)
from way2australia_rag.retrieval.strategy import (
    RetrievalConfig,
    load_retrieval_config,
    open_bound_lexical,
)
from way2australia_rag.retrieval.text import safe_text

EXIT_OK = 0
EXIT_ERROR = 2
EXIT_INCOMPATIBLE = 3

IGNORED_MODEL_FILES = ("onnx/*",)
_COMMIT_SHA = re.compile(r"[0-9a-f]{40}")
_TOKENIZER_FILES = ("config.json", "tokenizer.json", "tokenizer_config.json")
_EMBEDDER_FILES = (
    *_TOKENIZER_FILES,
    "modules.json",
    "sentence_bert_config.json",
    "1_Pooling/config.json",
)
_WEIGHT_FILES = ("model.safetensors", "pytorch_model.bin")


class ModelFetchError(Exception):
    """A pinned model could not be made available. The message is safe."""


@dataclass(frozen=True)
class PinnedModel:
    role: str
    model_id: str
    revision: str
    required_files: tuple[str, ...]


class SnapshotDownload(Protocol):
    def __call__(
        self, model_id: str, revision: str, *, local_files_only: bool
    ) -> Path | None:
        """The snapshot directory, or None when a local-only lookup misses."""
        ...


def hub_snapshot(
    model_id: str, revision: str, *, local_files_only: bool
) -> Path | None:
    """`snapshot_download` without the unused ONNX export."""
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import LocalEntryNotFoundError

    try:
        return Path(
            snapshot_download(
                model_id,
                revision=revision,
                ignore_patterns=list(IGNORED_MODEL_FILES),
                local_files_only=local_files_only,
            )
        )
    except LocalEntryNotFoundError:
        if local_files_only:
            return None
        raise


def hub_offline() -> bool:
    from huggingface_hub import constants

    return bool(constants.HF_HUB_OFFLINE)


def _pinned(
    role: str, model_id: str, revision: str | None, files: tuple[str, ...]
) -> PinnedModel:
    cleaned = (revision or "").strip()
    if not _COMMIT_SHA.fullmatch(cleaned):
        raise ModelFetchError(f"{role} revision must be a full commit SHA.")
    return PinnedModel(role, model_id, cleaned, files)


def _check_bge_m3(config: IngestionConfig) -> None:
    embedder = config.embedder
    if embedder.model_id != BGE_M3_MODEL_ID or not embedder.normalize:
        raise IngestionConfigurationError(
            f"the bge_m3 embedder supports only {BGE_M3_MODEL_ID} with "
            "normalize: true; check embedder.model_id and embedder.normalize."
        )


def pinned_models(
    ingestion: IngestionConfig, retrieval: RetrievalConfig
) -> list[PinnedModel]:
    """The models serving loads. The reranker only while it is enabled (D129)."""
    if ingestion.embedder.provider != "bge_m3":
        raise ModelFetchError("configuration selects a fake embedder.")
    _check_bge_m3(ingestion)
    models = [
        _pinned(
            "embedder",
            ingestion.embedder.model_id,
            ingestion.embedder.revision,
            _EMBEDDER_FILES,
        )
    ]
    rerank = retrieval.rerank
    if rerank.enabled:
        if rerank.provider != "bge" or rerank.model_id != BGE_RERANKER_MODEL_ID:
            raise ModelFetchError(
                f"fetch-models supports only the {BGE_RERANKER_MODEL_ID} reranker."
            )
        models.append(
            _pinned("reranker", rerank.model_id, rerank.revision, _TOKENIZER_FILES)
        )
    return models


def _complete(model: PinnedModel, snapshot: Path | None) -> bool:
    """A cache filled file by file can hold only part of a snapshot."""
    if snapshot is None or snapshot.name != model.revision:
        return False
    return all((snapshot / name).is_file() for name in model.required_files) and any(
        (snapshot / name).is_file() for name in _WEIGHT_FILES
    )


def fetch_models(
    models: Sequence[PinnedModel],
    download: SnapshotDownload = hub_snapshot,
    offline: Callable[[], bool] = hub_offline,
) -> list[tuple[PinnedModel, str]]:
    """Make each model present; returns `(model, "cached" | "fetched")`."""
    results: list[tuple[PinnedModel, str]] = []
    for model in models:
        label = f"{model.model_id} @ {model.revision}"
        if _complete(
            model, download(model.model_id, model.revision, local_files_only=True)
        ):
            results.append((model, "cached"))
            continue
        if offline():
            raise ModelFetchError(
                f"{label} is not cached and HF_HUB_OFFLINE is set; run "
                "fetch-models with HF_HUB_OFFLINE=0."
            )
        try:
            snapshot = download(model.model_id, model.revision, local_files_only=False)
        except Exception as error:  # noqa: BLE001 - hub messages carry URLs
            raise ModelFetchError(
                f"cannot download {label} ({type(error).__name__})."
            ) from None
        if not _complete(model, snapshot):
            raise ModelFetchError(f"{label} is incomplete after download.")
        results.append((model, "fetched"))
    return results


def expected_embedder_info(config: IngestionConfig, provider: str) -> EmbedderInfo:
    """What `build_embedder(...).info` would be, without building an embedder."""
    if provider == "fake":
        return FakeEmbedder(config.embedder.fake_vector_size).info
    _check_bge_m3(config)
    return EmbedderInfo(
        model_id=BGE_M3_MODEL_ID,
        revision=config.embedder.revision.strip(),
        vector_size=BGE_M3_VECTOR_SIZE,
        normalize=True,
        is_fake=False,
    )


def check_index(
    repo_root: Path,
    ingestion: IngestionConfig,
    retrieval: RetrievalConfig,
    settings: RuntimeSettings,
    provider: str,
    client_factory: ClientFactory | None = None,
) -> str:
    """Return the collection when both indexes fit this configuration and
    knowledge. Raises `IndexBindingError` when either is missing or stale."""
    info = expected_embedder_info(ingestion, provider)
    expected = IndexIdentity.expected(ingestion, settings, provider)
    chunker = chunker_identity_for_run(ingestion, provider)
    repository = LocalDocumentRepository(LocalRepositoryConfig(repo_root=repo_root))
    tokenizer = retrieval.lexical.tokenizer
    client = (
        client_factory(settings)
        if client_factory is not None
        else retrieval_client_factory(settings, retrieval.qdrant)
    )
    with closing(client):
        # An unreachable Qdrant must abort even when the lexical file is
        # missing, because "incompatible" starts a rebuild.
        try:
            client.collection_exists(expected.collection)
        except Exception as error:
            raise_if_unavailable(error)
            raise
        with closing(
            open_standalone_lexical(settings, repo_root, expected, chunker, repository)
        ) as lexical:
            lexical.check_tokenizer(tokenizer)
        index = DenseIndex.open(
            client,
            settings.collection_base,
            ingestion.index_version,
            info,
            query_timeout_s=retrieval.qdrant.query_timeout_s,
        )
        open_bound_lexical(settings, repo_root, index, tokenizer=tokenizer).close()
    return index.collection


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m way2australia_rag.serving.deploy_tools",
        description="In-image deployment commands.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("fetch-models", "download the pinned model revisions"),
        ("check-index", "check that both indexes fit this image"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument(
            "--repo-root",
            type=Path,
            default=Path(os.environ.get("REPO_ROOT") or Path.cwd()),
        )
    return parser


def _run_fetch(
    ingestion: IngestionConfig,
    retrieval: RetrievalConfig,
    download: SnapshotDownload,
    offline: Callable[[], bool],
) -> None:
    results = fetch_models(pinned_models(ingestion, retrieval), download, offline)
    for model, outcome in results:
        print(f"{model.role}: {model.model_id} @ {model.revision} {outcome}")
    if not retrieval.rerank.enabled:
        print("reranker: skipped (rerank.enabled is false)")


def main(
    argv: Sequence[str] | None = None,
    *,
    download: SnapshotDownload = hub_snapshot,
    offline: Callable[[], bool] = hub_offline,
    client_factory: ClientFactory | None = None,
    provider: str | None = None,
) -> int:
    """`provider` is a test seam; the command line always uses the config."""
    args = _parser().parse_args(argv)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    repo_root: Path = args.repo_root.resolve()
    try:
        ingestion = load_ingestion_config(repo_root / DEFAULT_CONFIG_PATH)
        retrieval = load_retrieval_config(repo_root / RETRIEVAL_CONFIG_PATH)
        if args.command == "fetch-models":
            _run_fetch(ingestion, retrieval, download, offline)
            return EXIT_OK
        settings = load_runtime_settings(RetrievalConfigurationError)
        collection = check_index(
            repo_root,
            ingestion,
            retrieval,
            settings,
            provider or ingestion.embedder.provider,
            client_factory,
        )
    except IndexBindingError as error:
        print(
            f"INCOMPATIBLE {type(error).__name__}: {safe_text(error)}", file=sys.stderr
        )
        return EXIT_INCOMPATIBLE
    except (
        ModelFetchError,
        RetrievalError,
        IngestionError,
        DocumentRepositoryError,
    ) as error:
        print(f"ERROR {type(error).__name__}: {safe_text(error)}", file=sys.stderr)
        return EXIT_ERROR
    except Exception as error:  # noqa: BLE001 - class name only: no paths or URLs
        print(f"ERROR {type(error).__name__}", file=sys.stderr)
        return EXIT_ERROR
    print(f"compatible: {collection}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
