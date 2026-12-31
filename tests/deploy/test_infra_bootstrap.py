"""Unit tests for the state-bucket bootstrap helpers (Spec 018 T6)."""

import importlib.util
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load() -> ModuleType:
    path = REPO_ROOT / "tools" / "deploy" / "infra_bootstrap.py"
    spec = importlib.util.spec_from_file_location("deploy_infra_bootstrap", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/deploy/infra_bootstrap.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bootstrap = _load()


def test_bucket_name_includes_account() -> None:
    assert bootstrap.bucket_name("123456789012") == "w2a-tfstate-123456789012"


def test_tls_only_policy_denies_insecure_transport() -> None:
    policy = bootstrap.tls_only_policy("w2a-tfstate-123456789012")
    assert "aws:SecureTransport" in policy
    assert "DenyInsecureTransport" in policy
    assert "w2a-tfstate-123456789012" in policy
