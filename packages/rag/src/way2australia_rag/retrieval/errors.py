"""Retrieval error hierarchy. Messages never carry chunk text, paths or secrets."""

from enum import StrEnum


class RetrievalError(Exception):
    """Base class for all retrieval failures."""


class RetrievalConfigurationError(RetrievalError):
    """Retrieval configuration, role or settings are invalid or not implemented."""


class IndexBindingError(RetrievalError):
    """The index cannot be bound to the requested embedder or index version."""


class LanguageApplicabilityError(RetrievalError):
    """A retrieved hit is not applicable to the requested LOTE (fail closed).

    `document_id` is the hit's document ID.
    """

    def __init__(self, message: str, *, document_id: str) -> None:
        super().__init__(message)
        self.document_id = document_id


class RetrievalAuthorizationError(RetrievalError):
    """A retrieved hit violates the access policy (fail closed).

    `document_id` is the hit's document ID (`<unreadable>` when absent).
    """

    def __init__(self, message: str, *, document_id: str) -> None:
        super().__init__(message)
        self.document_id = document_id


class FallbackReason(StrEnum):
    """Why a retrieval leg was unavailable (Spec 008 R1; Spec 014 R3, R5).

    The `inference_*` members are internal: only the serving `ModelGuard`
    produces them, so no CLI result file can carry them (R7).
    """

    QDRANT_UNAVAILABLE = "qdrant_unavailable"
    QDRANT_TIMEOUT = "qdrant_timeout"
    MODEL_UNAVAILABLE = "model_unavailable"
    INFERENCE_TIMEOUT = "inference_timeout"
    INFERENCE_BUSY = "inference_busy"


# Reasons that must not count toward the dense circuit breaker (Spec 014 R6):
# a capped or busy model stage is not a dense outage. `retrieval/fallback.py`
# releases a probe for them instead of recording a failure.
NON_COUNTING_REASONS: frozenset[FallbackReason] = frozenset(
    {FallbackReason.INFERENCE_TIMEOUT, FallbackReason.INFERENCE_BUSY}
)

_UNAVAILABLE_MESSAGES = {
    FallbackReason.QDRANT_UNAVAILABLE: "the vector store is unavailable",
    FallbackReason.QDRANT_TIMEOUT: "the vector store timed out",
    FallbackReason.MODEL_UNAVAILABLE: (
        "the embedding model could not be loaded because of a network failure"
    ),
    FallbackReason.INFERENCE_TIMEOUT: "the embedding call exceeded its cap",
    FallbackReason.INFERENCE_BUSY: "the embedding model was busy",
}


class RetrievalUnavailableError(RetrievalError):
    """A retrieval dependency is unreachable (the only fallback-eligible error).

    The message comes from `reason` alone: never the original exception text,
    which can carry URLs or credentials.
    """

    def __init__(self, reason: FallbackReason) -> None:
        reason = FallbackReason(reason)
        super().__init__(f"{_UNAVAILABLE_MESSAGES[reason]} ({reason.value}).")
        self.reason = reason
