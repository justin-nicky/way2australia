"""Contract tests for isolated Terraform data in `make infra-check` (Spec 018 T6)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load() -> ModuleType:
    path = REPO_ROOT / "tools" / "deploy" / "infra_check.py"
    spec = importlib.util.spec_from_file_location("deploy_infra_check", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/deploy/infra_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


infra_check = _load()


def tf_data_dir_value(args: list[str]) -> str | None:
    for index, arg in enumerate(args):
        if arg == "-e" and index + 1 < len(args):
            value = args[index + 1]
            if value.startswith("TF_DATA_DIR="):
                return value.split("=", 1)[1]
        if arg.startswith("TF_DATA_DIR="):
            return arg.split("=", 1)[1]
    return None


def docker_tf_data_dir_problems(args: list[str]) -> list[str]:
    value = tf_data_dir_value(args)
    if value is None:
        return ["docker invocation omits TF_DATA_DIR"]
    if not value.startswith("/"):
        return ["TF_DATA_DIR must be an absolute container path"]
    if value == "/repo" or value.startswith("/repo/"):
        return ["TF_DATA_DIR must point outside /repo"]
    return []


def test_docker_base_sets_tf_data_dir_outside_repo() -> None:
    assert docker_tf_data_dir_problems(infra_check.docker_base()) == []


def test_omitted_tf_data_dir_fails_the_assertion() -> None:
    args = [
        arg
        for arg in infra_check.docker_base()
        if arg != "-e" and not arg.startswith("TF_DATA_DIR=")
    ]
    problems = docker_tf_data_dir_problems(args)
    assert problems
    assert any("omits TF_DATA_DIR" in problem for problem in problems)
