"""Contract test for .github/workflows/oidc-probe.yml (018 T5, R10).

``workflow_problems`` checks the probe workflow against design §9. Every rule
has a crafted failing control. The test needs no network, Docker or GitHub
access.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "oidc-probe.yml"
WORKFLOW_TEXT = WORKFLOW_PATH.read_text(encoding="utf-8")

USES_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")
TOKEN_JOB = "token-claims"
APPROVAL_JOB = "approval-settings"


def load_workflow(text: str) -> dict[str, Any]:
    """Parse the workflow; maps the YAML 1.1 ``True`` key (``on:``) to "on"."""
    data = yaml.safe_load(text)
    if isinstance(data, dict) and True in data:
        data["on"] = data.pop(True)
    return data


def _jobs(workflow: dict[str, Any]) -> dict[str, Any]:
    jobs = workflow.get("jobs")
    return jobs if isinstance(jobs, dict) else {}


def _steps(job: Any) -> list[dict[str, Any]]:
    if not isinstance(job, dict):
        return []
    steps = job.get("steps")
    if not isinstance(steps, list):
        return []
    return [s for s in steps if isinstance(s, dict)]


def _job_run_text(job: Any) -> str:
    return "\n".join(str(step.get("run", "")) for step in _steps(job))


def workflow_problems(text: str) -> list[str]:
    """Check the T5 probe rules; return problem strings ([] when clean)."""
    try:
        workflow = load_workflow(text)
    except yaml.YAMLError as exc:
        return [f"workflow: invalid YAML ({exc})"]
    if not isinstance(workflow, dict):
        return ["workflow: not a mapping"]
    problems: list[str] = []
    jobs = _jobs(workflow)

    on = workflow.get("on")
    on = on if isinstance(on, dict) else {}
    push = on.get("push")
    push_branches = push.get("branches") if isinstance(push, dict) else None
    if push_branches != ["spec/018"]:
        problems.append(
            f"triggers: push.branches is {push_branches!r}, not ['spec/018']"
        )
    extra_events = sorted(str(e) for e in set(on) - {"push"})
    if extra_events:
        problems.append(f"triggers: unexpected events {extra_events}")

    if workflow.get("permissions") != {}:
        problems.append("permissions: top level is not exactly {}")

    if set(jobs) != {TOKEN_JOB, APPROVAL_JOB}:
        problems.append(
            f"jobs: keys are {sorted(jobs)!r}, not {TOKEN_JOB}+{APPROVAL_JOB}"
        )

    for name, job in jobs.items():
        if not isinstance(job, dict):
            problems.append(f"jobs: {name} is not a mapping")
            continue
        runs_on = job.get("runs-on")
        if not isinstance(runs_on, str) or runs_on.endswith("-latest"):
            problems.append(
                f"jobs: {name} runs-on {runs_on!r} is not a pinned named image"
            )
        if "timeout-minutes" not in job:
            problems.append(f"jobs: {name} has no timeout-minutes")
        for step in _steps(job):
            uses = step.get("uses")
            if uses is not None and not USES_PIN_RE.match(str(uses)):
                problems.append(
                    f"action-pin: {name}: 'uses: {uses}' is not owner/repo@<40-hex SHA>"
                )

    token_job = jobs.get(TOKEN_JOB)
    token_job = token_job if isinstance(token_job, dict) else {}
    if token_job.get("environment") != "oidc-probe":
        problems.append(
            f"oidc: {TOKEN_JOB} environment is {token_job.get('environment')!r}, "
            "not 'oidc-probe'"
        )
    if token_job.get("permissions") != {"id-token": "write"}:
        problems.append(
            f"oidc: {TOKEN_JOB} permissions are {token_job.get('permissions')!r}, "
            "not {{'id-token': 'write'}}"
        )
    token_env: dict[str, Any] = {}
    for step in _steps(token_job):
        step_env = step.get("env")
        if isinstance(step_env, dict):
            token_env.update(step_env)
    if str(token_env.get("AUDIENCE")) != "w2a-probe":
        problems.append(
            f"oidc: token job audience is {token_env.get('AUDIENCE')!r}, "
            "not 'w2a-probe'"
        )
    token_run = _job_run_text(token_job)
    if 'required = ("sub", "aud", "repository_id", "repository_owner_id")' not in (
        token_run
    ):
        problems.append("oidc: token job does not restrict printed claims")
    if 'print(f"{name}={claims[name]}")' not in token_run:
        problems.append("oidc: token job does not print the allowed claims")
    if re.search(r"print\(\s*token\b", token_run):
        problems.append("oidc: token job prints the raw token")

    approval_job = jobs.get(APPROVAL_JOB)
    approval_job = approval_job if isinstance(approval_job, dict) else {}
    if "environment" in approval_job:
        problems.append(
            f"approval: {APPROVAL_JOB} sets environment "
            f"{approval_job.get('environment')!r}; production must stay closed"
        )
    if approval_job.get("permissions") != {"contents": "read", "actions": "read"}:
        problems.append(
            f"approval: {APPROVAL_JOB} permissions are "
            f"{approval_job.get('permissions')!r}, "
            "not {{'contents': 'read', 'actions': 'read'}}"
        )
    approval_run = _job_run_text(approval_job)
    for needle in (
        "/repos/justin-nicky/way2australia/environments/production",
        (
            "/repos/justin-nicky/way2australia/environments/production/"
            "deployment-branch-policies"
        ),
        "prevent_self_review",
        "can_admins_bypass",
        "justin-nicky",
        "main",
    ):
        if needle not in approval_run:
            problems.append(f"approval: job does not check {needle!r}")

    if "environment: production" in text or "environment:production" in text:
        problems.append("approval: workflow opens the production environment")

    for needle in ("secrets.", "ANTHROPIC_API_KEY", "AWS_"):
        if needle in text:
            problems.append(f"forbidden: text contains {needle!r}")

    return problems


def _mutated_text(mutator: Any) -> str:
    workflow = load_workflow(WORKFLOW_TEXT)
    mutator(workflow)
    return yaml.safe_dump(workflow, sort_keys=False)


def _problems_after(mutator: Any) -> list[str]:
    return workflow_problems(_mutated_text(mutator))


class TestLoadWorkflow:
    def test_yaml_11_on_key_maps_back_to_on(self) -> None:
        assert load_workflow("on: push\n")["on"] == "push"


class TestRealWorkflow:
    def test_real_workflow_has_no_problems(self) -> None:
        assert workflow_problems(WORKFLOW_TEXT) == []


class TestControls:
    def test_triggers(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["on"]["push"]["branches"] = ["main"]

        assert any("triggers:" in p for p in _problems_after(mut))

    def test_top_level_permissions(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["permissions"] = {"contents": "read"}

        assert any("permissions:" in p for p in _problems_after(mut))

    def test_token_job_environment(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"][TOKEN_JOB]["environment"] = "production"

        problems = _problems_after(mut)
        assert any("oidc:" in p or "approval:" in p for p in problems)

    def test_token_job_permissions(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"][TOKEN_JOB]["permissions"] = {"contents": "read"}

        assert any("oidc:" in p for p in _problems_after(mut))

    def test_token_job_audience(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"][TOKEN_JOB]["steps"][0]["env"]["AUDIENCE"] = "sts.amazonaws.com"

        assert any("oidc:" in p for p in _problems_after(mut))

    def test_approval_job_opens_production(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"][APPROVAL_JOB]["environment"] = "production"

        assert any("approval:" in p for p in _problems_after(mut))

    def test_approval_job_permissions(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"][APPROVAL_JOB]["permissions"] = {"contents": "read"}

        assert any("approval:" in p for p in _problems_after(mut))

    def test_unpinned_action(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"][TOKEN_JOB]["steps"].insert(
                0,
                {"name": "Checkout", "uses": "actions/checkout@v7"},
            )

        assert any("action-pin:" in p for p in _problems_after(mut))

    def test_missing_timeout(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            del wf["jobs"][TOKEN_JOB]["timeout-minutes"]

        assert any("jobs:" in p for p in _problems_after(mut))

    def test_printed_claims_restricted(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            step = wf["jobs"][TOKEN_JOB]["steps"][0]
            step["run"] = str(step["run"]).replace(
                'required = ("sub", "aud", "repository_id", "repository_owner_id")',
                'required = ("sub",)',
            )

        assert any("oidc:" in p for p in _problems_after(mut))

    def test_forbidden_aws_text(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            wf["jobs"][APPROVAL_JOB]["steps"][0]["run"] += "\necho $AWS_REGION\n"

        assert any("forbidden:" in p for p in _problems_after(mut))

    def test_approval_missing_prevent_self_review(self) -> None:
        def mut(wf: dict[str, Any]) -> None:
            step = wf["jobs"][APPROVAL_JOB]["steps"][0]
            step["run"] = str(step["run"]).replace(
                "prevent_self_review", "self_review_flag"
            )

        assert any("approval:" in p for p in _problems_after(mut))
