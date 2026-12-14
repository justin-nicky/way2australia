"""Shared reachability check for the Docker-Qdrant integration tests (Spec 016 T1).

`ensure_live_qdrant` replaces the duplicated `try / except / skip` block in the
four `live_client` fixtures. Behaviour is unchanged until `W2A_REQUIRE_QDRANT=1`
turns "unreachable" into a failure instead of a skip, so CI can prove the
integration tests really ran.
"""

import os

import pytest
from qdrant_client import QdrantClient

REQUIRE_VARIABLE = "W2A_REQUIRE_QDRANT"


def qdrant_required() -> bool:
    """Only the exact value "1" enables required mode; anything else keeps the skip."""
    return os.environ.get(REQUIRE_VARIABLE) == "1"


def ensure_live_qdrant(client: QdrantClient, url: str) -> QdrantClient:
    """Probe with get_collections(); return the client, or close it and skip / fail."""
    try:
        client.get_collections()
    except Exception as error:  # any connection failure means "not reachable"
        client.close()
        reason = f"Qdrant is not reachable at {url} ({type(error).__name__})"
        if qdrant_required():
            pytest.fail(f"{reason} and {REQUIRE_VARIABLE}=1 requires it", pytrace=False)
        pytest.skip(f"{reason}; run `docker compose up -d qdrant`")
    return client
