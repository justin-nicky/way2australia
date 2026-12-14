"""Contract test for .github/workflows/ci.yml and the model-free check (016, R7).

``workflow_problems`` checks the workflow text against the R1-R3/R5 rules from
the spec design; every rule has a crafted failing control so a check that
silently passes cannot hide here. The test needs no network, no Docker and no
GitHub access: ``docker-compose.yml`` is read only for the Qdrant image tag and
``Makefile`` only for the ``UV_CACHE_DIR`` default.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "ci.yml"
COMPOSE_PATH = REPO_ROOT / "docker-compose.yml"
MAKEFILE_PATH = REPO_ROOT / "Makefile"
CHECK_SCRIPT_PATH = REPO_ROOT / "tools" / "ci" / "check_model_free_env.py"

WORKFLOW_TEXT = WORKFLOW_PATH.read_text(encoding="utf-8")
MAKEFILE_TEXT = MAKEFILE_PATH.read_text(encoding="utf-8")
COMPOSE_IMAGE = yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))["services"][
    "qdrant"
]["image"]

UV_CACHE_DIR_VALUE = "${{ github.workspace }}/.uv-cache"
USES_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")
MAKEFILE_UV_CACHE_RE = re.compile(r"UV_CACHE_DIR\s*\?=\s*\$\(CURDIR\)/\.uv-cache")
FORBIDDEN_TEXT = ("secrets.", "ANTHROPIC_API_KEY", "AWS_", "HF_TOKEN")
FORBIDDEN_MAKE_TARGETS = (
    "ask",
    "eval-generation",
    "eval-retrieval",
    "ingest",
    "index-lexical",
    "api",
    "setup-bge-m3",
    "setup-anthropic",
    "setup-bedrock",
)
VERIFY_RUN_PATTERNS = (
    r"\bmake\s+setup\b",
    r"check_model_free_env\.py",
    r"\bmake\s+verify\b",
    r"\bmake\s+validate-evaluation\b",
    r"\bmake\s+eval-security\b",
)
HF_CACHE_MKDIR = 'mkdir -p "$RUNNER_TEMP/hf-empty"'
HF_CACHE_GITHUB_ENV = 'echo "HF_HOME=$RUNNER_TEMP/hf-empty" >> "$GITHUB_ENV"'


def load_workflow(text: str) -> dict[str, Any]:
    """Parse the workflow; maps the YAML 1.1 ``True`` key (``on:``) to "on"."""
    data = yaml.safe_load(text)
    if isinstance(data, dict) and True in data:
        data["on"] = data.pop(True)
    return data


def _steps(job: Any) -> list[dict[str, Any]]:
    if not isinstance(job, dict):
        return []
    steps = job.get("steps")
    if not isinstance(steps, list):
        return []
    return [s for s in steps if isinstance(s, dict)]


def _effective_env(workflow: dict[str, Any], job: Any) -> dict[str, Any]:
    env: dict[str, Any] = {}
    wf_env = workflow.get("env")
    if isinstance(wf_env, dict):
        env.update(wf_env)
    if isinstance(job, dict):
        job_env = job.get("env")
        if isinstance(job_env, dict):
            env.update(job_env)
    return env


def workflow_problems(text: str, compose_image: str, makefile_text: str) -> list[str]:
    """Check the design's rules 1-12; return problem strings ([] when clean)."""
    try:
        workflow = load_workflow(text)
    except yaml.YAMLError as exc:
        return [f"workflow: invalid YAML ({exc})"]
    if not isinstance(workflow, dict):
        return ["workflow: not a mapping"]
    problems: list[str] = []

    raw_jobs = workflow.get("jobs")
    jobs: dict[str, Any] = raw_jobs if isinstance(raw_jobs, dict) else {}

    # Rule 1 — triggers.
    on = workflow.get("on")
    on = on if isinstance(on, dict) else {}
    push = on.get("push")
    pull_request = on.get("pull_request")
    push_branches = push.get("branches") if isinstance(push, dict) else None
    pr_branches = (
        pull_request.get("branches") if isinstance(pull_request, dict) else None
    )
    if push_branches != ["main", "spec/**", "chore/**"]:
        problems.append(
            f"triggers: push.branches is {push_branches!r}, "
            "not ['main', 'spec/**', 'chore/**']"
        )
    if pr_branches != ["main"]:
        problems.append(
            f"triggers: pull_request.branches is {pr_branches!r}, not ['main']"
        )
    extra_events = sorted(str(e) for e in set(on) - {"push", "pull_request"})
    if extra_events:
        problems.append(f"triggers: unexpected events {extra_events}")

    # Rule 2 — concurrency.
    concurrency = workflow.get("concurrency")
    concurrency = concurrency if isinstance(concurrency, dict) else {}
    group = str(concurrency.get("group", ""))
    if "github.head_ref || github.ref" not in group:
        problems.append(
            f"concurrency: group {group!r} lacks 'github.head_ref || github.ref'"
        )
    if concurrency.get("cancel-in-progress") is not True:
        problems.append("concurrency: cancel-in-progress is not true")

    # Rule 3 — permissions.
    if workflow.get("permissions") != {"contents": "read"}:
        problems.append("permissions: top level is not exactly {'contents': 'read'}")
    for name, job in jobs.items():
        if isinstance(job, dict) and "permissions" in job:
            problems.append(f"permissions: job {name!r} sets its own permissions")

    # Rule 4 — jobs.
    if set(jobs) != {"verify", "integration"}:
        problems.append(f"jobs: keys are {sorted(jobs)!r}, not verify+integration")
    for name, job in jobs.items():
        if not isinstance(job, dict):
            problems.append(f"jobs: {name} is not a mapping")
            continue
        if job.get("needs"):
            problems.append(f"jobs: {name} has 'needs' (jobs must be independent)")
        runs_on = job.get("runs-on")
        if not isinstance(runs_on, str) or runs_on.endswith("-latest"):
            problems.append(
                f"jobs: {name} runs-on {runs_on!r} is not a pinned named image"
            )
        if "timeout-minutes" not in job:
            problems.append(f"jobs: {name} has no timeout-minutes")

    # Rule 5 — every third-party action pinned to a full commit SHA.
    for name, job in jobs.items():
        for step in _steps(job):
            uses = step.get("uses")
            if uses is not None and not USES_PIN_RE.match(str(uses)):
                problems.append(
                    f"action-pin: {name}: 'uses: {uses}' is not owner/repo@<40-hex SHA>"
                )

    # Rule 6 — no secrets, keys or forbidden make targets in the raw text.
    for needle in FORBIDDEN_TEXT:
        if needle in text:
            problems.append(f"forbidden: text contains {needle!r}")
    for target in FORBIDDEN_MAKE_TARGETS:
        if re.search(rf"\bmake\s+{re.escape(target)}\b", text):
            problems.append(f"forbidden: workflow runs 'make {target}'")

    # Rule 7 — hub-offline env on both jobs; each job's "Empty HF cache"
    # step writes HF_HOME to $GITHUB_ENV before its first `make` step; no
    # workflow-level or job-level env value uses the runner context (GitHub
    # rejects it in those positions).
    wf_env = workflow.get("env")
    if isinstance(wf_env, dict):
        for key, value in wf_env.items():
            if "runner." in str(value):
                problems.append(
                    f"hub-offline: workflow env {key!r} uses the runner context"
                )
    for name, job in jobs.items():
        env = _effective_env(workflow, job)
        for var in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
            if str(env.get(var)) != "1":
                problems.append(
                    f"hub-offline: {name}: {var} is {env.get(var)!r}, not '1'"
                )
        job_env = job.get("env") if isinstance(job, dict) else None
        if isinstance(job_env, dict):
            for key, value in job_env.items():
                if "runner." in str(value):
                    problems.append(
                        f"hub-offline: {name}: env {key!r} uses the runner context"
                    )
        steps = _steps(job)
        first_make = next(
            (
                i
                for i, step in enumerate(steps)
                if re.search(r"\bmake\s", str(step.get("run", "")))
            ),
            len(steps),
        )
        hf_index = next(
            (
                i
                for i, step in enumerate(steps)
                if HF_CACHE_MKDIR in str(step.get("run", ""))
            ),
            None,
        )
        if hf_index is None:
            problems.append(f"hub-offline: {name}: no 'Empty HF cache' step")
            continue
        run = str(steps[hf_index].get("run", ""))
        if HF_CACHE_GITHUB_ENV not in run:
            problems.append(
                f"hub-offline: {name}: 'Empty HF cache' step does not write "
                "HF_HOME to $GITHUB_ENV"
            )
        if hf_index >= first_make:
            problems.append(
                f"hub-offline: {name}: 'Empty HF cache' step is not before "
                "the first make step"
            )

    # Rule 8 — verify job runs the gate commands in order.
    run_commands = [
        str(step["run"]) for step in _steps(jobs.get("verify")) if "run" in step
    ]
    index = 0
    for command in run_commands:
        if index < len(VERIFY_RUN_PATTERNS) and re.search(
            VERIFY_RUN_PATTERNS[index], command
        ):
            index += 1
    if index < len(VERIFY_RUN_PATTERNS):
        problems.append(
            "verify-steps: run steps miss or reorder the required commands "
            "(make setup, check_model_free_env.py, make verify, "
            "make validate-evaluation, make eval-security)"
        )

    # Rule 9 — integration job: compose image, health option, required Qdrant.
    integration = jobs.get("integration")
    integration = integration if isinstance(integration, dict) else {}
    services = integration.get("services")
    services = services if isinstance(services, dict) else {}
    qdrant = next(
        (
            svc
            for svc in services.values()
            if isinstance(svc, dict) and svc.get("image") == compose_image
        ),
        None,
    )
    if qdrant is None:
        problems.append(
            f"integration-job: no service image equals docker-compose's "
            f"{compose_image!r}"
        )
    elif "--health-" not in str(qdrant.get("options", "")):
        problems.append("integration-job: qdrant service has no health option")
    job_env = _effective_env(workflow, integration)
    requires_qdrant = False
    for step in _steps(integration):
        if "run" in step and re.search(
            r"\bmake\s+test-integration\b", str(step["run"])
        ):
            env = dict(job_env)
            step_env = step.get("env")
            if isinstance(step_env, dict):
                env.update(step_env)
            if str(env.get("W2A_REQUIRE_QDRANT")) == "1":
                requires_qdrant = True
    if not requires_qdrant:
        problems.append(
            "integration-job: no 'make test-integration' step with "
            "W2A_REQUIRE_QDRANT '1'"
        )

    # Rule 10 — no Hugging Face cache.
    for name, job in jobs.items():
        for step in _steps(job):
            if not str(step.get("uses", "")).startswith("actions/cache@"):
                continue
            with_ = step.get("with")
            path = str(with_.get("path", "")) if isinstance(with_, dict) else ""
            if re.search(r"huggingface|hf_home", path, re.IGNORECASE):
                problems.append(
                    f"hf-cache: {name}: actions/cache path {path!r} caches "
                    "Hugging Face data"
                )

    # Rule 11 — one explicit uv cache location, shared by workflow env,
    # setup-uv's cache-local-path and the Makefile default.
    wf_env = workflow.get("env")
    wf_env = wf_env if isinstance(wf_env, dict) else {}
    if str(wf_env.get("UV_CACHE_DIR")) != UV_CACHE_DIR_VALUE:
        problems.append(
            f"uv-cache: workflow UV_CACHE_DIR is {wf_env.get('UV_CACHE_DIR')!r}, "
            f"not {UV_CACHE_DIR_VALUE!r}"
        )
    for name, job in jobs.items():
        setup_uv = next(
            (
                s
                for s in _steps(job)
                if str(s.get("uses", "")).startswith("astral-sh/setup-uv@")
            ),
            None,
        )
        if setup_uv is None:
            problems.append(f"uv-cache: {name}: no astral-sh/setup-uv step")
            continue
        with_ = setup_uv.get("with")
        with_ = with_ if isinstance(with_, dict) else {}
        enable_cache = with_.get("enable-cache")
        if enable_cache is not True and str(enable_cache) != "true":
            problems.append(
                f"uv-cache: {name}: setup-uv enable-cache is {enable_cache!r}, not true"
            )
        if str(with_.get("cache-local-path")) != UV_CACHE_DIR_VALUE:
            problems.append(
                f"uv-cache: {name}: setup-uv cache-local-path is "
                f"{with_.get('cache-local-path')!r}, not {UV_CACHE_DIR_VALUE!r}"
            )
    if not MAKEFILE_UV_CACHE_RE.search(makefile_text):
        problems.append(
            "uv-cache: Makefile lacks 'UV_CACHE_DIR ?= $(CURDIR)/.uv-cache'"
        )

    # Rule 12 — no actions/cache step at all (user instruction, 2026-12-14):
    # the only cache is astral-sh/setup-uv's, so a plain actions/cache step
    # cannot come back silently now that the .uv-python and .pyright-cache
    # caches are removed.
    for name, job in jobs.items():
        for step in _steps(job):
            if str(step.get("uses", "")).startswith("actions/cache@"):
                problems.append(
                    f"actions-cache: {name}: step "
                    f"{step.get('name', '<unnamed>')!r} uses actions/cache"
                )

    return problems


def _mutated_text(mutator: Any) -> str:
    """Apply a mutation to the parsed real workflow and re-serialize it."""
    workflow = load_workflow(WORKFLOW_TEXT)
    mutator(workflow)
    return yaml.safe_dump(workflow, sort_keys=False)


def _problems_after(mutator: Any, makefile_text: str = MAKEFILE_TEXT) -> list[str]:
    return workflow_problems(_mutated_text(mutator), COMPOSE_IMAGE, makefile_text)


def _step_named(job: dict[str, Any], name: str) -> dict[str, Any]:
    for step in _steps(job):
        if step.get("name") == name:
            return step
    raise AssertionError(f"no step named {name!r}")


def _load_check_module() -> Any:
    spec = importlib.util.spec_from_file_location(
        "check_model_free_env", CHECK_SCRIPT_PATH
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestLoadWorkflow:
    def test_yaml_11_on_key_maps_back_to_on(self) -> None:
        assert load_workflow("on: push\n")["on"] == "push"


class TestRealWorkflow:
    def test_real_workflow_has_no_problems(self) -> None:
        assert workflow_problems(WORKFLOW_TEXT, COMPOSE_IMAGE, MAKEFILE_TEXT) == []


class TestControls:
    """One failing control per rule (rules 7 and 11 have several, rule 9 two;
    rule 12 is the 2026-12-14 user instruction that no actions/cache step
    remains at all)."""

    def test_rule1_triggers(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["on"]["push"]["branches"] = ["main"]

        assert any("triggers:" in p for p in _problems_after(mut))

    def test_rule2_concurrency(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["concurrency"]["cancel-in-progress"] = False

        assert any("concurrency:" in p for p in _problems_after(mut))

    def test_rule3_permissions(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"]["verify"]["permissions"] = {"contents": "write"}

        assert any("permissions:" in p for p in _problems_after(mut))

    def test_rule4_runner(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"]["verify"]["runs-on"] = "ubuntu-latest"

        assert any("jobs:" in p for p in _problems_after(mut))

    def test_rule5_unpinned_action(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            _step_named(wf["jobs"]["verify"], "Checkout")["uses"] = (
                "actions/checkout@v7"
            )

        assert any("action-pin:" in p for p in _problems_after(mut))

    @pytest.mark.parametrize(
        "step",
        [
            {"run": "echo $ANTHROPIC_API_KEY"},
            {"run": "make ingest"},
            {"run": "echo done", "env": {"T": "${{ secrets.TOKEN }}"}},
        ],
        ids=["api-key", "forbidden-target", "secret-ref"],
    )
    def test_rule6_forbidden_text(self, step: dict[str, Any]) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"]["verify"]["steps"].append(dict(step))

        assert any("forbidden:" in p for p in _problems_after(mut))

    def test_rule7_hub_offline(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            del wf["env"]["HF_HUB_OFFLINE"]

        assert any("hub-offline:" in p for p in _problems_after(mut))

    def test_rule7_hf_step_removed(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            job = wf["jobs"]["verify"]
            job["steps"] = [
                s for s in job["steps"] if s.get("name") != "Empty HF cache"
            ]

        assert any("hub-offline:" in p for p in _problems_after(mut))

    def test_rule7_hf_step_after_make_setup(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            job = wf["jobs"]["verify"]
            step = _step_named(job, "Empty HF cache")
            job["steps"].remove(step)
            install = next(
                i
                for i, s in enumerate(job["steps"])
                if str(s.get("run")) == "make setup"
            )
            job["steps"].insert(install + 1, step)

        assert any("hub-offline:" in p for p in _problems_after(mut))

    def test_rule7_job_env_hf_home_runner_context(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"]["verify"]["env"] = {"HF_HOME": "${{ runner.temp }}/hf-empty"}

        assert any("hub-offline:" in p for p in _problems_after(mut))

    def test_rule7_hf_step_without_github_env_write(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            _step_named(wf["jobs"]["verify"], "Empty HF cache")["run"] = (
                'mkdir -p "$RUNNER_TEMP/hf-empty"'
            )

        assert any("hub-offline:" in p for p in _problems_after(mut))

    def test_rule8_verify_step_order(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            job = wf["jobs"]["verify"]
            job["steps"] = [s for s in job["steps"] if s.get("run") != "make verify"]

        assert any("verify-steps:" in p for p in _problems_after(mut))

    def test_rule9_integration_image(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"]["integration"]["services"]["qdrant"]["image"] = (
                "qdrant/qdrant:v9.9.9"
            )

        assert any("integration-job:" in p for p in _problems_after(mut))

    def test_rule9_require_qdrant_not_one(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            _step_named(wf["jobs"]["integration"], "Integration tests")["env"][
                "W2A_REQUIRE_QDRANT"
            ] = "0"

        assert any("integration-job:" in p for p in _problems_after(mut))

    def test_rule10_hf_cache(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"]["verify"]["steps"].append(
                {
                    "uses": "actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9",
                    "with": {"path": "~/.cache/huggingface", "key": "hf"},
                }
            )

        assert any("hf-cache:" in p for p in _problems_after(mut))

    def test_rule11_differing_cache_local_path(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            _step_named(wf["jobs"]["verify"], "Set up uv")["with"][
                "cache-local-path"
            ] = "${{ github.workspace }}/.other-cache"

        assert any("uv-cache:" in p for p in _problems_after(mut))

    def test_rule11_missing_uv_cache_dir(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            del wf["env"]["UV_CACHE_DIR"]

        assert any("uv-cache:" in p for p in _problems_after(mut))

    def test_rule11_makefile_default_changed(self) -> None:
        assert any(
            "uv-cache:" in p
            for p in _problems_after(
                lambda wf: None,
                makefile_text="UV_CACHE_DIR ?= $(CURDIR)/.uv-other\n",
            )
        )

    def test_rule12_actions_cache_step(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"]["verify"]["steps"].append(
                {
                    "name": "Cache managed Python",
                    "uses": "actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9",
                    "with": {"path": ".uv-python", "key": "uv-python"},
                }
            )

        assert any("actions-cache:" in p for p in _problems_after(mut))


class TestModelFreeCheck:
    def test_absent_modules_exit_zero(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
        assert _load_check_module().main() == 0

    @pytest.mark.parametrize("present", ["torch", "sentence_transformers"])
    def test_present_module_exits_one_and_names_it(
        self, monkeypatch: pytest.MonkeyPatch, capsys: Any, present: str
    ) -> None:
        monkeypatch.setattr(
            importlib.util,
            "find_spec",
            lambda name: object() if name == present else None,
        )
        assert _load_check_module().main() == 1
        captured = capsys.readouterr()
        assert present in captured.out + captured.err

    def test_never_imports_the_modules(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Only find_spec is consulted; an absent module list must not grow.
        import sys

        before = set(sys.modules)
        monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
        assert _load_check_module().main() == 0
        added = set(sys.modules) - before
        assert "torch" not in added
        assert "sentence_transformers" not in added
