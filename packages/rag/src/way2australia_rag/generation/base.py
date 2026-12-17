"""Generator interface, identity and usage (Spec 012 R4)."""

from typing import TYPE_CHECKING, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

if TYPE_CHECKING:
    from way2australia_rag.generation.prompts import RenderedPrompt


class GeneratorInfo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    provider: Literal["bedrock", "anthropic", "fake"]
    model_id: str
    model_id_source: Literal["config", "cli", "env"]
    endpoint: str | None
    region: str | None
    inference_profile: str | None
    effort: str | None
    max_tokens: int
    request_timeout_s: float
    retries: int
    deadline_s: float
    is_fake: bool


class GeneratorUsage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    input_tokens: int | None = None
    output_tokens: int | None = None
    attempts: int = Field(ge=1)
    # Spec 017 R2: attempts the per-attempt cap abandoned before this output.
    abandoned_attempts: int = Field(default=0, ge=0)


class GeneratorOutput(BaseModel):
    """Parsed structured output plus usage; citations are validated later."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    answerable: bool
    answer: str
    citations: list[str]
    # Spec 015 R3: model-set flag read as `AnswerResponse.handling`; absent under
    # a schema without the key (v1), so it parses as False.
    safe_redirect: bool = False
    usage: GeneratorUsage
    stop_reason: str | None = None
    # The response's `model` (2026-11-10); None for the fake.
    response_model: str | None = None


class Generator(Protocol):
    info: GeneratorInfo

    @property
    def deadline_s(self) -> float | None:
        """Configured wall-clock cap, or None when this generator has none."""
        ...

    @property
    def abandoned_attempts_in_flight(self) -> int:
        """Abandoned attempt threads still running (Spec 017 R2; 0 default)."""
        return 0

    def generate(
        self, prompt: "RenderedPrompt", *, deadline_s: float | None = None
    ) -> GeneratorOutput: ...

    def close(self) -> None: ...
