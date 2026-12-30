"""`infra/deploy.json` against `config/serving.yaml` (Spec 018 R1, R6)."""

import json
from pathlib import Path
from typing import Any

import pytest
from way2australia_rag.generation.config import (
    DEFAULT_GENERATION_CONFIG,
    load_generation_config,
)
from way2australia_rag.retrieval.strategy import (
    DEFAULT_CONFIG_PATH,
    load_retrieval_config,
)
from way2australia_rag.serving.config import (
    DEFAULT_SERVING_CONFIG,
    load_serving_config,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _deploy() -> dict[str, Any]:
    return json.loads((REPO_ROOT / "infra/deploy.json").read_text(encoding="utf-8"))


def _request_s() -> float:
    serving = load_serving_config(
        REPO_ROOT / DEFAULT_SERVING_CONFIG,
        generation_config=load_generation_config(
            REPO_ROOT / DEFAULT_GENERATION_CONFIG, REPO_ROOT
        ),
        retrieval_config=load_retrieval_config(REPO_ROOT / DEFAULT_CONFIG_PATH),
    )
    return serving.budget.request_s


def _check_proxy_timeout(deploy: dict[str, Any], request_s: float) -> None:
    assert deploy["proxy_timeout_s"] > request_s, (
        "proxy_timeout_s must exceed budget.request_s"
    )


def test_deploy_config_has_the_designed_keys() -> None:
    deploy = _deploy()
    assert set(deploy) == {
        "instance_type",
        "cpu_credits",
        "startup_s",
        "proxy_timeout_s",
        "tls_mode",
    }
    assert deploy["cpu_credits"] in {"standard", "unlimited"}
    assert deploy["tls_mode"] in {"ip", "sslip"}
    assert deploy["startup_s"] > 0


def test_proxy_timeout_exceeds_request_budget() -> None:
    _check_proxy_timeout(_deploy(), _request_s())


@pytest.mark.parametrize("offset", [0, -1])
def test_proxy_timeout_check_fails_on_a_violation(offset: int) -> None:
    request_s = _request_s()
    deploy = {**_deploy(), "proxy_timeout_s": request_s + offset}
    with pytest.raises(AssertionError, match="proxy_timeout_s"):
        _check_proxy_timeout(deploy, request_s)
