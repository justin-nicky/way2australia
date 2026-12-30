"""`config/serving.yaml` (Spec 013 R5-R10; Spec 014 R2; schema 1.2, Spec 018
R8): strict loader and cross-file budget checks.

Messages name fields only: never a path, a value or parser text.
"""

from functools import cache
from pathlib import Path
from typing import Literal
from zoneinfo import available_timezones

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)

from way2australia_rag.generation.config import GenerationConfig
from way2australia_rag.retrieval.strategy import RetrievalConfig

DEFAULT_SERVING_CONFIG = "config/serving.yaml"


class ServingConfigurationError(Exception):
    """The serving configuration is invalid. The message is path- and value-free."""


class _Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class RequestLimits(_Strict):
    max_query_chars: int = Field(ge=1, le=4000)
    max_body_bytes: int = Field(ge=1024, le=1_048_576)


class ConcurrencyConfig(_Strict):
    max_in_flight: int = Field(ge=1, le=64)
    retry_after_busy_s: int = Field(ge=1, le=300)
    retry_after_not_ready_s: int = Field(ge=1, le=300)


class BudgetConfig(_Strict):
    request_s: float = Field(gt=0, le=600)
    min_generation_s: float = Field(ge=0, le=60)
    retrieval_s: float = Field(gt=0, le=120)
    embed_cap_s: float = Field(gt=0, le=30)
    rerank_cap_s: float = Field(gt=0, le=60)


class BreakerConfig(_Strict):
    failure_threshold: int = Field(ge=1, le=20)
    cooldown_s: float = Field(ge=1, le=600)


class WarmupConfig(_Strict):
    """Idle keep-warm period: `0` switches it off, otherwise 30..86400 s."""

    idle_interval_s: float = Field(ge=0, le=86400)

    @field_validator("idle_interval_s")
    @classmethod
    def _zero_or_a_real_interval(cls, value: float) -> float:
        if 0 < value < 30:
            raise ValueError("idle_interval_s is 0 (off) or at least 30")
        return value


@cache
def _iana_zones() -> frozenset[str]:
    return frozenset(available_timezones())


class LimitsConfig(_Strict):
    """Per-visitor rate limit and shared daily cap (Spec 018 R8)."""

    enabled: bool
    per_visitor_per_minute: int = Field(ge=1, le=60)
    daily_cap: int = Field(ge=1, le=10000)
    daily_reset_timezone: str
    store_path: str

    @field_validator("daily_reset_timezone")
    @classmethod
    def _known_zone(cls, value: str) -> str:
        if value not in _iana_zones():
            raise ValueError("daily_reset_timezone must be an IANA zone")
        return value

    @field_validator("store_path")
    @classmethod
    def _persistent_path(cls, value: str) -> str:
        if not value.strip() or value.strip() == ":memory:":
            raise ValueError("store_path must name a file")
        return value


class ServingConfig(_Strict):
    schema_version: Literal["1.2"]
    request: RequestLimits
    concurrency: ConcurrencyConfig
    budget: BudgetConfig
    breaker: BreakerConfig
    warmup: WarmupConfig
    limits: LimitsConfig


def generator_deadline_s(config: GenerationConfig, provider: str | None) -> float:
    """The configured deadline of the generator that will serve (0 for `fake`).

    `provider` overrides `default_generator`, as `build_generator` resolves it.
    """
    chosen = provider or config.default_generator
    if chosen == "bedrock":
        return float(config.bedrock.deadline_s)
    if chosen == "anthropic":
        return float(config.anthropic.deadline_s)
    return 0.0


def check_budget(
    serving: ServingConfig,
    generation: GenerationConfig,
    retrieval: RetrievalConfig,
    generator_provider: str | None = None,
) -> None:
    """The two R2 cross-file checks. The retrieval share must fit one bounded
    Qdrant call plus both model caps, and the request budget must fit the
    retrieval share, one full generator deadline and the generation minimum:
    `retrieval_s >= query_timeout_s + embed_cap_s + rerank_cap_s` and
    `request_s >= retrieval_s + deadline_s + min_generation_s`. Together they
    imply the Spec 013 check, which they replace."""
    needed_retrieval = (
        retrieval.qdrant.query_timeout_s
        + serving.budget.embed_cap_s
        + serving.budget.rerank_cap_s
    )
    if serving.budget.retrieval_s < needed_retrieval:
        raise ServingConfigurationError(
            "serving config: check budget.retrieval_s (below "
            "qdrant.query_timeout_s plus budget.embed_cap_s plus "
            "budget.rerank_cap_s)"
        )
    needed_request = (
        serving.budget.retrieval_s
        + generator_deadline_s(generation, generator_provider)
        + serving.budget.min_generation_s
    )
    if serving.budget.request_s < needed_request:
        raise ServingConfigurationError(
            "serving config: check budget.request_s (below budget.retrieval_s "
            "plus the generator deadline_s plus budget.min_generation_s)"
        )


def load_serving_config(
    path: Path,
    *,
    generation_config: GenerationConfig,
    retrieval_config: RetrievalConfig,
    generator_provider: str | None = None,
) -> ServingConfig:
    """Load, validate strictly and run the cross-file budget check."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ServingConfigurationError(
            f"cannot read serving config '{path.name}' ({type(error).__name__})"
        ) from None
    if not isinstance(raw, dict):
        raise ServingConfigurationError(
            f"serving config '{path.name}' must be a YAML mapping"
        )
    try:
        config = ServingConfig.model_validate(raw)
    except ValidationError as error:
        fields = sorted(
            {
                ".".join(str(part) for part in e["loc"]) or "<root>"
                for e in error.errors()
            }
        )
        raise ServingConfigurationError(
            f"invalid serving config '{path.name}': check {', '.join(fields)}"
        ) from None
    check_budget(config, generation_config, retrieval_config, generator_provider)
    return config
