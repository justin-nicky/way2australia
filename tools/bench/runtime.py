"""Shared loaders for the T1 benchmark scripts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from way2australia_rag.evaluation.cli import DEFAULT_SUITE
from way2australia_rag.evaluation.retrieval_eval import active_golden_cases
from way2australia_rag.evaluation.suite import load_suite
from way2australia_rag.generation.config import (
    DEFAULT_GENERATION_CONFIG,
    load_generation_config,
)
from way2australia_rag.generation.prompts import PromptRegistry
from way2australia_rag.ingestion.config import (
    DEFAULT_CONFIG_PATH,
    load_ingestion_config,
    load_runtime_settings,
)
from way2australia_rag.languages import active_lote_codes
from way2australia_rag.retrieval.access import guest_access, resolve_access
from way2australia_rag.retrieval.applicability import ResolvedLote, resolve_lote
from way2australia_rag.retrieval.errors import RetrievalConfigurationError
from way2australia_rag.retrieval.strategy import (
    DEFAULT_CONFIG_PATH as RETRIEVAL_CONFIG,
)
from way2australia_rag.retrieval.strategy import RetrievalConfig, load_retrieval_config
from way2australia_rag.serving.config import (
    DEFAULT_SERVING_CONFIG,
    load_serving_config,
)
from way2australia_rag.serving.stack import ServingInputs

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RESULT = REPO_ROOT / "experiments" / "results" / "cpu-bench.json"


def resolve_bench_lote(repo_root: Path, code: str) -> ResolvedLote:
    lote = resolve_lote(code, active_lote_codes(repo_root))
    if lote is None:
        raise RetrievalConfigurationError("lote is required")
    return lote


def golden_queries(repo_root: Path) -> list[str]:
    suite = load_suite(repo_root, DEFAULT_SUITE)
    return [case.query for case in active_golden_cases(suite)]


def load_retrieval(repo_root: Path) -> RetrievalConfig:
    return load_retrieval_config(repo_root / RETRIEVAL_CONFIG)


def with_depth(config: RetrievalConfig, depth: int) -> RetrievalConfig:
    rerank = config.rerank.model_copy(update={"depth": depth, "enabled": True})
    return config.model_copy(update={"rerank": rerank})


def guest(settings: Any) -> Any:
    return resolve_access(guest_access(settings))


def serving_inputs_for_startup(repo_root: Path) -> ServingInputs:
    """Real embedder and reranker; fake generator only (design §1)."""
    retrieval = load_retrieval(repo_root)
    ingestion = load_ingestion_config(repo_root / DEFAULT_CONFIG_PATH)
    generation = load_generation_config(
        repo_root / DEFAULT_GENERATION_CONFIG, repo_root
    )
    serving = load_serving_config(
        repo_root / DEFAULT_SERVING_CONFIG,
        generation_config=generation,
        retrieval_config=retrieval,
        generator_provider="fake",
    )
    prompt = PromptRegistry(repo_root).get(
        generation.prompt.id, generation.prompt.version
    )
    runtime = load_runtime_settings(RetrievalConfigurationError)
    return ServingInputs(
        settings=runtime,
        ingestion_config=ingestion,
        retrieval_config=retrieval,
        generation_config=generation,
        serving_config=serving,
        repo_root=repo_root,
        provider=ingestion.embedder.provider,
        reranker_provider=None,
        generator_provider="fake",
        prompt_version=prompt,
    )


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{path.name} is not a JSON object")
    return raw


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8")


def top_level_credit_mode(phase: str, credit_mode: str) -> str | None:
    """Load/idle keep the top-level mode; throttled stores its own field."""
    if not credit_mode or phase == "throttled":
        return None
    return credit_mode


def merge_result(path: Path, update: dict[str, Any]) -> dict[str, Any]:
    current = read_json(path)
    current.update(update)
    write_json(path, current)
    return current
