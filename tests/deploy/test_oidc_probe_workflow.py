"""T6 removes the T5 OIDC probe; this file keeps verify green after that removal."""

import importlib.util
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_contract() -> ModuleType:
    path = Path(__file__).with_name("test_terraform_contract.py")
    spec = importlib.util.spec_from_file_location("deploy_terraform_contract", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tests/deploy/test_terraform_contract.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contract = _load_contract()


def test_oidc_probe_workflow_is_removed() -> None:
    path = REPO_ROOT / ".github" / "workflows" / "oidc-probe.yml"
    assert contract.oidc_probe_workflow_problems(path) == []
    assert not path.exists(), "T6 deletes the OIDC probe workflow"


def test_oidc_probe_workflow_removal_control(tmp_path: Path) -> None:
    probe = tmp_path / ".github" / "workflows" / "oidc-probe.yml"
    probe.parent.mkdir(parents=True)
    probe.write_text("name: oidc-probe\n", encoding="utf-8")
    assert contract.oidc_probe_workflow_problems(probe) == [
        "probe: oidc-probe.yml is still present"
    ]
    problems = contract.terraform_problems(contract.TF_TEXT, probe_path=probe)
    assert any("probe:" in p for p in problems)

    probe.unlink()
    assert contract.oidc_probe_workflow_problems(probe) == []
    assert contract.terraform_problems(contract.TF_TEXT, probe_path=probe) == []
