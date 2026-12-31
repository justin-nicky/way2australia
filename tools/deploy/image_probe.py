"""Runs inside the API container for `make image-check` (Spec 018 R2).

`check_image.py` feeds this file to `python -` on stdin. It prints one JSON
line with what it observed; `check_image.py` judges the result. No model is
loaded and no generator is built.
"""

import asyncio
import importlib
import json
import os
import shutil
import zoneinfo
from importlib.metadata import distributions
from pathlib import Path
from typing import Any

MARKER = "W2A_PROBE "


def _attempt(report: dict[str, Any], name: str, action: Any) -> None:
    try:
        action()
        report["loaded"][name] = "ok"
    except Exception as error:  # noqa: BLE001 - reported, judged by the caller
        report["loaded"][name] = f"{type(error).__name__}: {error}"[:300]


def probe() -> dict[str, Any]:
    report: dict[str, Any] = {
        "uid": os.getuid(),
        "app_writable": os.access("/app", os.W_OK) or os.access("/app/config", os.W_OK),
        "uvicorn": shutil.which("uvicorn") is not None,
        "packages": sorted({d.metadata["Name"].lower() for d in distributions()}),
        "torch_version": None,
        "torch_cuda": "unknown",
        "loaded": {},
    }

    def torch_info() -> None:
        torch = importlib.import_module("torch")
        report["torch_version"] = str(torch.__version__)
        report["torch_cuda"] = torch.version.cuda

    _attempt(report, "torch", torch_info)
    for module in (
        "sentence_transformers",
        "anthropic",
        "tzdata",
        "way2australia_api.main",
        "way2australia_rag.serving.deploy_tools",
        "way2australia_rag.ingestion.cli",
        "way2australia_rag.lexical.cli",
    ):
        _attempt(report, module, lambda m=module: importlib.import_module(m))

    root = Path(os.environ.get("REPO_ROOT", "/app"))

    def config() -> None:
        from way2australia_api.config import Settings
        from way2australia_rag.generation.config import (
            DEFAULT_GENERATION_CONFIG,
            load_generation_config,
        )
        from way2australia_rag.ingestion.config import (
            DEFAULT_CONFIG_PATH,
            load_ingestion_config,
            load_runtime_settings,
        )
        from way2australia_rag.retrieval.strategy import (
            DEFAULT_CONFIG_PATH as RETRIEVAL_CONFIG,
        )
        from way2australia_rag.retrieval.strategy import load_retrieval_config
        from way2australia_rag.serving.config import load_serving_config

        settings = Settings()
        if settings.repo_root != root:
            raise RuntimeError("REPO_ROOT is not applied")
        # Resolve zones from the tzdata package alone.
        zoneinfo.reset_tzpath(to=[])
        zoneinfo.ZoneInfo.clear_cache()
        load_ingestion_config(root / DEFAULT_CONFIG_PATH)
        retrieval = load_retrieval_config(root / RETRIEVAL_CONFIG)
        generation = load_generation_config(root / DEFAULT_GENERATION_CONFIG, root)
        serving = load_serving_config(
            root / settings.serving_config,
            generation_config=generation,
            retrieval_config=retrieval,
        )
        zoneinfo.ZoneInfo(serving.limits.daily_reset_timezone)
        load_runtime_settings()

    def prompts() -> None:
        import yaml
        from way2australia_rag.generation.prompts import PromptRegistry

        registry = PromptRegistry(root)
        listed = yaml.safe_load((root / "config/prompts/registry.yaml").read_text())
        for entry in listed["versions"]:
            registry.get(entry["prompt_id"], entry["prompt_version"])

    def languages() -> None:
        from way2australia_rag.languages import active_lote_codes

        if not active_lote_codes(root):
            raise RuntimeError("no active language")

    def knowledge() -> None:
        from way2australia_rag.repositories import (
            LocalDocumentRepository,
            LocalRepositoryConfig,
        )

        repository = LocalDocumentRepository(LocalRepositoryConfig(repo_root=root))
        if not asyncio.run(repository.list_documents()):
            raise RuntimeError("no documents")

    _attempt(report, "config", config)
    _attempt(report, "prompts", prompts)
    _attempt(report, "languages", languages)
    _attempt(report, "knowledge", knowledge)
    return report


if __name__ == "__main__":
    print(MARKER + json.dumps(probe()))
