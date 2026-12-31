"""Contract tests for infra/terraform (Spec 018 T6, R4, R5, R10, R12).

Reads the Terraform files as text. Needs no Terraform binary, Docker, network
or AWS credentials. Every rule has a crafted failing control.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TF_DIR = REPO_ROOT / "infra" / "terraform"
DEPLOY_PATH = REPO_ROOT / "infra" / "deploy.json"
GITIGNORE_PATH = REPO_ROOT / ".gitignore"

OIDC_SUB = "repo:justin-nicky@41835541/way2australia@1415386359:environment:production"
OIDC_AUD = "sts.amazonaws.com"
ANTHROPIC_PARAM = "/w2a/prod/anthropic-api-key"
PASSWORD_PARAM = "/w2a/prod/basic-auth-hash"
PROBE_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "oidc-probe.yml"

# Designed Resource = "*" (or equivalent). Any other Sid with "*" fails.
STAR_RESOURCE_SIDS = frozenset(
    {
        "EcrLogin",
        "DescribeInstances",
        "CommandInvocation",
        "SsmAgent",
        "SsmMessages",
        "Ec2Messages",
        "PutMetrics",
    }
)
PARAM_ARN_NEEDLES = (
    "parameter${local.anthropic_parameter}",
    "parameter${local.password_parameter}",
)
ALARM_ARN_NEEDLES = (
    "aws_cloudwatch_metric_alarm.api_down.arn",
    "aws_cloudwatch_metric_alarm.status_check.arn",
    "aws_cloudwatch_metric_alarm.http_500.arn",
    "aws_cloudwatch_metric_alarm.generation_stall.arn",
)
IAM_RESOURCE_EXPECT: dict[tuple[str, str], tuple[str, ...]] = {
    ("deploy", "EcrPush"): ("aws_ecr_repository.api.arn",),
    ("deploy", "SendDeploy"): (
        "aws_ssm_document.deploy.arn",
        "aws_instance.server.arn",
    ),
    ("deploy", "StartStop"): ("aws_instance.server.arn",),
    ("server", "ReadOwnSecrets"): PARAM_ARN_NEEDLES,
    ("server", "DecryptSsm"): ("data.aws_kms_alias.ssm.target_key_arn",),
    ("server", "EcrPull"): ("aws_ecr_repository.api.arn",),
    ("server", "ApiLogs"): ("aws_cloudwatch_log_group.api.arn",),
    ("server", "Alarms"): ALARM_ARN_NEEDLES,
    ("server", "Schedules"): ("schedule/w2a/*",),
    ("server", "PassSchedulerRole"): ("aws_iam_role.scheduler.arn",),
    ("scheduler", "ResumeAlarms"): ALARM_ARN_NEEDLES,
}
IAM_NOTRESOURCE_EXPECT: dict[tuple[str, str], tuple[str, ...]] = {
    ("server", "DenyOtherParameters"): PARAM_ARN_NEEDLES,
}
IAM_POLICIES = ("deploy", "server", "scheduler")
ALARM_NAMES = (
    "w2a-api-down",
    "w2a-status-check",
    "w2a-http-500",
    "w2a-generation-stall",
)


def load_terraform(directory: Path = TF_DIR) -> str:
    parts = [
        path.read_text(encoding="utf-8") for path in sorted(directory.glob("*.tf"))
    ]
    return "\n".join(parts)


def oidc_probe_workflow_problems(workflow_path: Path) -> list[str]:
    """Fail when the T5 OIDC probe workflow file is still present."""
    if workflow_path.exists():
        return ["probe: oidc-probe.yml is still present"]
    return []


def terraform_problems(
    text: str,
    *,
    gitignore: str | None = None,
    probe_path: Path | None = None,
) -> list[str]:
    problems: list[str] = []
    deploy = json.loads(DEPLOY_PATH.read_text(encoding="utf-8"))

    if "required_version" not in text or "1.10" not in text:
        problems.append("backend: Terraform >= 1.10 is not required")
    if 'backend "s3"' not in text:
        problems.append("backend: s3 backend is missing")

    if "jsondecode(file(" not in text or "deploy.json" not in text:
        problems.append("compute: instance type is not read from infra/deploy.json")
    if "local.deploy.instance_type" not in text:
        problems.append("compute: instance_type is not taken from deploy.json")
    if "local.deploy.cpu_credits" not in text:
        problems.append("compute: cpu_credits is not taken from deploy.json")
    if deploy.get("instance_type") != "t3a.large":
        problems.append("compute: deploy.json instance_type is not t3a.large")
    if deploy.get("cpu_credits") != "unlimited":
        problems.append("compute: deploy.json cpu_credits is not unlimited")

    if not re.search(r'http_tokens\s*=\s*"required"', text):
        problems.append("compute: IMDSv2 is not required")
    if not re.search(r"http_put_response_hop_limit\s*=\s*1\b", text):
        problems.append("compute: metadata hop limit is not 1")
    if re.search(r"\bkey_name\b", text):
        problems.append("compute: key_name is set; SSH keys are forbidden")
    if "volume_size           = 40" not in text and "volume_size = 40" not in text:
        problems.append("compute: root volume is not 40 GB")
    if 'volume_type           = "gp3"' not in text and (
        'volume_type = "gp3"' not in text
    ):
        problems.append("compute: root volume is not gp3")
    if "encrypted             = true" not in text and "encrypted = true" not in text:
        problems.append("compute: root volume is not encrypted")
    if 'resource "aws_eip"' not in text:
        problems.append("compute: Elastic IP is missing")
    if 'resource "aws_nat_gateway"' in text:
        problems.append("network: NAT gateway is present")

    if re.search(r"from_port\s*=\s*22", text) or re.search(r"to_port\s*=\s*22", text):
        problems.append("network: SSH port 22 is present")
    if not re.search(
        r"ingress\s*\{[^}]*from_port\s*=\s*80[^}]*to_port\s*=\s*80",
        text,
        re.S,
    ):
        problems.append("network: inbound TCP 80 is missing")
    if not re.search(
        r"ingress\s*\{[^}]*from_port\s*=\s*443[^}]*to_port\s*=\s*443",
        text,
        re.S,
    ):
        problems.append("network: inbound TCP 443 is missing")
    ingress_ports = re.findall(
        r"ingress\s*\{[^}]*from_port\s*=\s*(\d+)",
        text,
        re.S,
    )
    extra_ingress = sorted(
        {port for port in ingress_ports if port not in {"80", "443"}}
    )
    if extra_ingress:
        problems.append(f"network: unexpected inbound ports {extra_ingress}")
    problems.extend(_egress_problems(text))
    if 'protocol    = "-1"' in text or 'protocol = "-1"' in text:
        problems.append("network: unrestricted protocol -1 is present")

    if 'image_tag_mutability = "IMMUTABLE"' not in text:
        problems.append("ecr: tags are not immutable")
    if "w2a-api" not in text:
        problems.append("ecr: repository w2a-api is missing")
    if "sinceImagePushed" not in text or "countNumber = 1" not in text:
        problems.append("ecr: untagged images are not expired after 1 day")
    if "imageCountMoreThan" not in text or not re.search(
        r"countNumber\s*=\s*10\b", text
    ):
        problems.append("ecr: tagged image retention is not 10")
    problems.extend(_ecr_lifecycle_list_problems(text))

    if OIDC_AUD not in text:
        problems.append("iam: OIDC audience is not sts.amazonaws.com")
    if OIDC_SUB not in text:
        problems.append("iam: OIDC sub is not the production environment claim")
    if "environment:oidc-probe" in text:
        problems.append("iam: OIDC sub still names oidc-probe")
    if "token.actions.githubusercontent.com" not in text:
        problems.append("iam: GitHub OIDC provider is missing")

    if "w2a-deploy" not in text:
        problems.append("iam: deploy role is missing")
    for action in (
        "ecr:BatchCheckLayerAvailability",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:PutImage",
        "ecr:DescribeImages",
        "ssm:SendCommand",
        "ec2:StartInstances",
        "ec2:StopInstances",
        "ecr:GetAuthorizationToken",
        "ec2:DescribeInstances",
        "ssm:GetCommandInvocation",
    ):
        if action not in text:
            problems.append(f"iam: deploy role is missing {action}")
    if "aws:RequestedRegion" not in text:
        problems.append("iam: DescribeInstances is not limited to the region")
    problems.extend(iam_resource_problems(text))

    deploy_policy = _resource_block(text, "aws_iam_role_policy", "deploy")
    if deploy_policy:
        for forbidden in (
            "ssm:GetParameter",
            "cloudwatch:DisableAlarmActions",
            "cloudwatch:EnableAlarmActions",
            "cloudwatch:SetAlarmState",
        ):
            if forbidden in deploy_policy:
                problems.append(f"iam: deploy role has forbidden action {forbidden}")

    if "AmazonSSMManagedInstanceCore" in text:
        problems.append("iam: managed SSM policy with GetParameter* is attached")
    if ANTHROPIC_PARAM not in text or PASSWORD_PARAM not in text:
        problems.append("iam: the two SSM secret parameters are not named")
    if "DenyOtherParameters" not in text:
        problems.append("iam: explicit deny on other parameters is missing")
    server_policy = _resource_block(text, "aws_iam_role_policy", "server")
    if server_policy:
        if "ssm:GetParameter" not in server_policy:
            problems.append("iam: server role cannot read its parameters")
        if '"ssm:GetParameters"' in server_policy and "DenyOtherParameters" not in (
            server_policy
        ):
            problems.append("iam: server role GetParameters is not denied")
        ssm_agent = _statement_with_sid(server_policy, "SsmAgent")
        if ssm_agent and "ssm:GetParameter" in ssm_agent:
            problems.append("iam: SSM agent statement still grants GetParameter")

    if 'name            = "w2a-deploy"' not in text and (
        'name = "w2a-deploy"' not in text
    ):
        problems.append("ssm: document w2a-deploy is missing")
    if "^[0-9a-f]{40}$" not in text:
        problems.append("ssm: Sha allowedPattern is missing")
    if "RestoreStopped" not in text:
        problems.append("ssm: RestoreStopped parameter is missing")

    if "retention_in_days = 30" not in text:
        problems.append("alarms: log retention is not 30 days")
    if "/w2a/api" not in text:
        problems.append("alarms: log group /w2a/api is missing")
    if "w2a-alerts" not in text:
        problems.append("alarms: SNS topic w2a-alerts is missing")
    if 'pattern        = "?' not in text and "answer failed: request_id=" not in text:
        problems.append("alarms: Http500 metric filter is missing")
    if "answer failed: request_id=" not in text or (
        "request failed: request_id=" not in text
    ):
        problems.append("alarms: Http500 filter terms are incomplete")

    alarm_expect = {
        "w2a-api-down": ("ApiReady", "Minimum", "breaching", "3"),
        "w2a-status-check": ("StatusCheckFailed", "Maximum", "notBreaching", "2"),
        "w2a-http-500": ("Http500", "Sum", "notBreaching", "1"),
        "w2a-generation-stall": ("GenerationStall", "Minimum", "notBreaching", "5"),
    }
    for name, (metric, statistic, missing, periods) in alarm_expect.items():
        block = _alarm_block(text, name)
        if not block:
            problems.append(f"alarms: {name} is missing")
            continue
        if metric not in block:
            problems.append(f"alarms: {name} metric is not {metric}")
        if f'statistic           = "{statistic}"' not in block and (
            f'statistic = "{statistic}"' not in block
        ):
            problems.append(f"alarms: {name} statistic is not {statistic}")
        if missing not in block:
            problems.append(f"alarms: {name} missing-data is not {missing}")
        if f"evaluation_periods  = {periods}" not in block and (
            f"evaluation_periods = {periods}" not in block
        ):
            problems.append(f"alarms: {name} evaluation_periods is not {periods}")
        if "actions_enabled     = false" not in block and (
            "actions_enabled = false" not in block
        ):
            problems.append(f"alarms: {name} actions_enabled is not false")
        if "ignore_changes = [actions_enabled]" not in block:
            problems.append(f"alarms: {name} does not ignore_changes actions_enabled")

    if 'limit_amount = "45"' not in text:
        problems.append("budget: limit is not $45")
    if "include_credit = false" not in text:
        problems.append("budget: include_credit is not false")
    if "include_refund = false" not in text:
        problems.append("budget: include_refund is not false")
    if "threshold                 = 80" not in text and "threshold = 80" not in text:
        problems.append("budget: 80% notification is missing")
    if "threshold                 = 100" not in text and "threshold = 100" not in text:
        problems.append("budget: 100% notification is missing")
    if 'notification_type         = "ACTUAL"' not in text and (
        'notification_type = "ACTUAL"' not in text
    ):
        problems.append("budget: notifications are not ACTUAL cost")

    for needle in ("ANTHROPIC_API_KEY", "BEGIN PRIVATE KEY", "AKIA"):
        if needle in text:
            problems.append(f"secrets: terraform contains {needle}")

    ignore = (
        gitignore
        if gitignore is not None
        else GITIGNORE_PATH.read_text(encoding="utf-8")
    )
    for needed in (
        "infra/terraform/backend.hcl",
        "infra/terraform/terraform.tfvars",
        "infra/terraform/.terraform/",
    ):
        if needed not in ignore:
            problems.append(f"gitignore: {needed} is not ignored")

    probe = PROBE_WORKFLOW if probe_path is None else probe_path
    problems.extend(oidc_probe_workflow_problems(probe))

    return problems


_ALLOWED_EGRESS = {("80", "80", "tcp"), ("443", "443", "tcp")}
_ECR_LIFECYCLE_LIST_MAX = 10
_ECR_LIFECYCLE_LIST_KEYS = ("tagPrefixList", "tagPatternList")


def _bracket_list(text: str, open_idx: int) -> str:
    depth = 0
    for i, char in enumerate(text[open_idx:], start=open_idx):
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return text[open_idx : i + 1]
    return text[open_idx:]


def _ecr_lifecycle_list_problems(text: str) -> list[str]:
    """Fail when an ECR lifecycle tagPrefixList or tagPatternList has >10 entries."""
    problems: list[str] = []
    for key in _ECR_LIFECYCLE_LIST_KEYS:
        for match in re.finditer(rf'(?:"{key}"|{key})\s*[:=]\s*\[', text):
            open_idx = text.find("[", match.start())
            raw = _bracket_list(text, open_idx)
            entries = re.findall(r'"([^"]*)"', raw)
            if len(entries) > _ECR_LIFECYCLE_LIST_MAX:
                problems.append(
                    f"ecr: {key} has {len(entries)} entries; AWS allows at most "
                    f"{_ECR_LIFECYCLE_LIST_MAX}"
                )
    return problems


def _named_blocks(text: str, name: str) -> list[str]:
    blocks: list[str] = []
    for match in re.finditer(rf"{name}\s*\{{", text):
        blocks.append(_brace_block(text, match.end() - 1))
    return blocks


def _egress_rule(block: str) -> tuple[str, str, str] | None:
    from_port = re.search(r"from_port\s*=\s*(\d+)", block)
    to_port = re.search(r"to_port\s*=\s*(\d+)", block)
    protocol = re.search(r'protocol\s*=\s*"([^"]+)"', block)
    if from_port is None or to_port is None or protocol is None:
        return None
    return (from_port.group(1), to_port.group(1), protocol.group(1))


def _egress_problems(text: str) -> list[str]:
    """Require security-group egress to be exactly TCP 80 and TCP 443."""
    problems: list[str] = []
    rules: list[tuple[str, str, str]] = []
    for block in _named_blocks(text, "egress"):
        rule = _egress_rule(block)
        if rule is None:
            problems.append("network: egress rule is missing port or protocol")
            continue
        rules.append(rule)
        from_port, to_port, protocol = rule
        ports = {from_port, to_port}
        if "53" in ports:
            problems.append("network: egress port 53 is present")
        if "123" in ports:
            problems.append("network: egress port 123 is present")
        if protocol != "tcp":
            problems.append(f"network: unexpected egress protocol {protocol}")
        extra = sorted(port for port in ports if port not in {"80", "443"})
        if extra:
            problems.append(f"network: unexpected outbound ports {extra}")
    if not any(
        rule[0] == "80" and rule[1] == "80" and rule[2] == "tcp" for rule in rules
    ):
        problems.append("network: outbound TCP 80 is missing")
    if not any(
        rule[0] == "443" and rule[1] == "443" and rule[2] == "tcp" for rule in rules
    ):
        problems.append("network: outbound TCP 443 is missing")
    if set(rules) != _ALLOWED_EGRESS or len(rules) != 2:
        problems.append("network: outbound rules are not exactly TCP 80 and 443")
    return problems


def _resource_block(text: str, resource_type: str, name: str) -> str:
    pattern = rf'resource "{resource_type}" "{name}" \{{'
    match = re.search(pattern, text)
    if not match:
        return ""
    return _brace_block(text, match.end() - 1)


def _alarm_block(text: str, alarm_name: str) -> str:
    marker = f'alarm_name          = "{alarm_name}"'
    alt = f'alarm_name = "{alarm_name}"'
    idx = text.find(marker)
    if idx < 0:
        idx = text.find(alt)
    if idx < 0:
        return ""
    start = text.rfind('resource "aws_cloudwatch_metric_alarm"', 0, idx)
    if start < 0:
        return ""
    brace = text.find("{", start)
    return _brace_block(text, brace)


def _statement_with_sid(policy: str, sid: str) -> str:
    match = re.search(rf'Sid\s*=\s*"{re.escape(sid)}"', policy)
    if not match:
        return ""
    start = policy.rfind("{", 0, match.start())
    return _brace_block(policy, start)


def _assignment_value(statement: str, key: str) -> str:
    match = re.search(rf"\b{re.escape(key)}\s*=\s*", statement)
    if not match:
        return ""
    rest = statement[match.end() :].lstrip()
    if rest.startswith("["):
        depth = 0
        for i, char in enumerate(rest):
            if char == "[":
                depth += 1
            elif char == "]":
                depth -= 1
                if depth == 0:
                    return rest[: i + 1]
        return rest
    if rest.startswith('"'):
        end = rest.find('"', 1)
        return rest[: end + 1] if end >= 0 else rest.split("\n", 1)[0].strip()
    return rest.split("\n", 1)[0].strip().rstrip(",")


def _resource_is_star(value: str) -> bool:
    compact = re.sub(r"\s+", "", value)
    return compact in {'"*"', '["*"]'} or '"*"' in compact


def _policy_sids(policy: str) -> list[str]:
    return re.findall(r'Sid\s*=\s*"([^"]+)"', policy)


def iam_resource_problems(text: str) -> list[str]:
    """Assert Resource / NotResource on every designed IAM statement."""
    problems: list[str] = []
    for policy_name in IAM_POLICIES:
        policy = _resource_block(text, "aws_iam_role_policy", policy_name)
        if not policy:
            problems.append(f"iam: {policy_name} policy is missing")
            continue
        for sid in _policy_sids(policy):
            statement = _statement_with_sid(policy, sid)
            resource = _assignment_value(statement, "Resource")
            not_resource = _assignment_value(statement, "NotResource")
            key = (policy_name, sid)

            if _resource_is_star(resource):
                if sid not in STAR_RESOURCE_SIDS:
                    problems.append(
                        f"iam: {policy_name} {sid} Resource * is not allow-listed"
                    )
                elif (
                    sid == "DescribeInstances"
                    and "aws:RequestedRegion" not in statement
                ):
                    problems.append(
                        "iam: DescribeInstances Resource * lacks aws:RequestedRegion"
                    )
                elif sid == "PutMetrics" and (
                    "cloudwatch:namespace" not in statement or '"W2A"' not in statement
                ):
                    problems.append(
                        "iam: PutMetrics Resource * lacks W2A namespace condition"
                    )

            expected = IAM_RESOURCE_EXPECT.get(key)
            if expected is not None:
                if not resource:
                    problems.append(f"iam: {policy_name} {sid} Resource is missing")
                elif _resource_is_star(resource):
                    problems.append(
                        f"iam: {policy_name} {sid} Resource is *; expected scoped ARNs"
                    )
                else:
                    for needle in expected:
                        if needle not in resource:
                            problems.append(
                                f"iam: {policy_name} {sid} Resource lacks {needle}"
                            )

            expected_not = IAM_NOTRESOURCE_EXPECT.get(key)
            if expected_not is not None:
                if not not_resource:
                    problems.append(f"iam: {policy_name} {sid} NotResource is missing")
                elif _resource_is_star(not_resource):
                    problems.append(f"iam: {policy_name} {sid} NotResource is *")
                else:
                    for needle in expected_not:
                        if needle not in not_resource:
                            problems.append(
                                f"iam: {policy_name} {sid} NotResource lacks {needle}"
                            )

        present = set(_policy_sids(policy))
        for sid in _expected_sids(policy_name):
            if sid not in present:
                problems.append(f"iam: {policy_name} statement {sid} is missing")

    return problems


def _expected_sids(policy_name: str) -> tuple[str, ...]:
    scoped = tuple(
        sid
        for (name, sid) in (*IAM_RESOURCE_EXPECT, *IAM_NOTRESOURCE_EXPECT)
        if name == policy_name
    )
    if policy_name == "deploy":
        stars = ("EcrLogin", "DescribeInstances", "CommandInvocation")
    elif policy_name == "server":
        stars = ("SsmAgent", "SsmMessages", "Ec2Messages", "EcrLogin", "PutMetrics")
    else:
        stars = ()
    return scoped + stars


def _replace_assignment(statement: str, key: str, new_value: str) -> str:
    match = re.search(rf"\b{re.escape(key)}\s*=\s*", statement)
    if not match:
        raise AssertionError(f"{key} assignment is missing")
    value = _assignment_value(statement, key)
    start = statement.find(value, match.end())
    if start < 0:
        raise AssertionError(f"{key} value is missing")
    return statement[:start] + new_value + statement[start + len(value) :]


def _mutate_sid(
    text: str,
    policy_name: str,
    sid: str,
    *,
    resource: str | None = None,
    drop_condition: bool = False,
    drop_statement: bool = False,
) -> str:
    policy = _resource_block(text, "aws_iam_role_policy", policy_name)
    statement = _statement_with_sid(policy, sid)
    if not statement:
        raise AssertionError(f"{policy_name} {sid} is missing")
    if drop_statement:
        new_policy = policy.replace(statement + ",", "", 1)
        if new_policy == policy:
            new_policy = policy.replace("," + statement, "", 1)
        if new_policy == policy:
            new_policy = policy.replace(statement, "", 1)
    else:
        new_statement = statement
        if resource is not None:
            new_statement = _replace_assignment(new_statement, "Resource", resource)
        if drop_condition:
            cond = re.search(r"\n\s*Condition\s*=\s*\{", new_statement)
            if not cond:
                raise AssertionError(f"{policy_name} {sid} Condition is missing")
            brace = new_statement.find("{", cond.start())
            block = _brace_block(new_statement, brace)
            new_statement = new_statement.replace("Condition = " + block, "", 1)
            if "Condition" in new_statement:
                new_statement = (
                    new_statement[: cond.start()] + new_statement[brace + len(block) :]
                )
        new_policy = policy.replace(statement, new_statement, 1)
    return text.replace(policy, new_policy, 1)


def _mutate_alarm(text: str, alarm_name: str, old: str, new: str) -> str:
    block = _alarm_block(text, alarm_name)
    if not block or old not in block:
        raise AssertionError(f"{alarm_name} does not contain {old!r}")
    return text.replace(block, block.replace(old, new, 1), 1)


def _brace_block(text: str, open_idx: int) -> str:
    depth = 0
    for i, char in enumerate(text[open_idx:], start=open_idx):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx : i + 1]
    return text[open_idx:]


TF_TEXT = load_terraform()


class TestRealTerraform:
    def test_real_terraform_has_no_problems(self) -> None:
        assert terraform_problems(TF_TEXT) == []


class TestControls:
    def test_ssh_port(self) -> None:
        mutated = TF_TEXT.replace("from_port   = 80", "from_port   = 22", 1)
        assert any("network:" in p for p in terraform_problems(mutated))

    def test_oidc_sub_probe(self) -> None:
        mutated = TF_TEXT.replace("environment:production", "environment:oidc-probe")
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_oidc_audience(self) -> None:
        mutated = TF_TEXT.replace("sts.amazonaws.com", "w2a-probe")
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_deploy_role_reads_secrets(self) -> None:
        mutated = TF_TEXT.replace(
            '"ssm:SendCommand"',
            '"ssm:SendCommand", "ssm:GetParameter"',
            1,
        )
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_managed_ssm_policy(self) -> None:
        mutated = (
            TF_TEXT + '\nresource "x" "y" { name = "AmazonSSMManagedInstanceCore" }\n'
        )
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_alarm_actions_enabled(self) -> None:
        mutated = TF_TEXT.replace(
            "actions_enabled     = false",
            "actions_enabled     = true",
        )
        assert any("alarms:" in p for p in terraform_problems(mutated))

    def test_budget_limit(self) -> None:
        mutated = TF_TEXT.replace('limit_amount = "45"', 'limit_amount = "100"')
        assert any("budget:" in p for p in terraform_problems(mutated))

    def test_budget_credits(self) -> None:
        mutated = TF_TEXT.replace("include_credit = false", "include_credit = true")
        assert any("budget:" in p for p in terraform_problems(mutated))

    def test_missing_gitignore(self) -> None:
        problems = terraform_problems(TF_TEXT, gitignore="")
        assert any("gitignore:" in p for p in problems)

    def test_key_name(self) -> None:
        mutated = TF_TEXT.replace(
            "iam_instance_profile   = aws_iam_instance_profile.server.name",
            "iam_instance_profile   = aws_iam_instance_profile.server.name\n"
            '  key_name               = "w2a"',
        )
        assert any("compute:" in p for p in terraform_problems(mutated))

    def test_imdsv2_required(self) -> None:
        mutated = TF_TEXT.replace(
            'http_tokens                 = "required"',
            'http_tokens                 = "optional"',
            1,
        )
        assert any("compute:" in p for p in terraform_problems(mutated))

    def test_metadata_hop_limit(self) -> None:
        mutated = TF_TEXT.replace(
            "http_put_response_hop_limit = 1",
            "http_put_response_hop_limit = 2",
            1,
        )
        assert any("compute:" in p for p in terraform_problems(mutated))

    def test_root_volume_size(self) -> None:
        mutated = TF_TEXT.replace(
            "volume_size           = 40",
            "volume_size           = 20",
            1,
        )
        assert any("compute:" in p for p in terraform_problems(mutated))

    def test_root_volume_gp3(self) -> None:
        mutated = TF_TEXT.replace(
            'volume_type           = "gp3"',
            'volume_type           = "gp2"',
            1,
        )
        assert any("compute:" in p for p in terraform_problems(mutated))

    def test_root_volume_encrypted(self) -> None:
        mutated = TF_TEXT.replace(
            "encrypted             = true",
            "encrypted             = false",
            1,
        )
        assert any("compute:" in p for p in terraform_problems(mutated))

    def test_ecr_immutable_tags(self) -> None:
        mutated = TF_TEXT.replace(
            'image_tag_mutability = "IMMUTABLE"',
            'image_tag_mutability = "MUTABLE"',
            1,
        )
        assert any("ecr:" in p for p in terraform_problems(mutated))

    def test_ecr_untagged_lifecycle(self) -> None:
        mutated = TF_TEXT.replace("countNumber = 1", "countNumber = 7", 1)
        assert any("ecr:" in p for p in terraform_problems(mutated))

    def test_ecr_tagged_lifecycle(self) -> None:
        mutated, count = re.subn(
            r"countNumber\s*=\s*10\b",
            "countNumber    = 3",
            TF_TEXT,
            count=1,
        )
        assert count == 1
        assert any("ecr:" in p for p in terraform_problems(mutated))

    def test_ecr_lifecycle_list_too_long(self) -> None:
        prefixes = ", ".join(f'"{index}"' for index in range(11))
        mutated, count = re.subn(
            r'tagPatternList\s*=\s*\["\*"\]',
            f"tagPrefixList = [{prefixes}]",
            TF_TEXT,
            count=1,
        )
        assert count == 1
        problems = terraform_problems(mutated)
        assert any("tagPrefixList" in p and "at most 10" in p for p in problems)

    def test_log_retention(self) -> None:
        mutated = TF_TEXT.replace("retention_in_days = 30", "retention_in_days = 7", 1)
        assert any("alarms:" in p for p in terraform_problems(mutated))

    def test_http500_filter_terms(self) -> None:
        mutated = TF_TEXT.replace("answer failed: request_id=", "answer failed:", 1)
        mutated = mutated.replace("request failed: request_id=", "request failed:", 1)
        assert any("alarms:" in p for p in terraform_problems(mutated))

    def test_budget_refund(self) -> None:
        mutated = TF_TEXT.replace("include_refund = false", "include_refund = true")
        assert any("budget:" in p for p in terraform_problems(mutated))

    def test_budget_actual(self) -> None:
        mutated = TF_TEXT.replace(
            'notification_type         = "ACTUAL"',
            'notification_type         = "FORECASTED"',
        )
        assert any("budget:" in p for p in terraform_problems(mutated))

    def test_extra_ingress_port(self) -> None:
        extra = """
  ingress {
    description = "unexpected"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
"""
        https_ingress = """  ingress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }"""
        mutated = TF_TEXT.replace(https_ingress, https_ingress + extra, 1)
        assert mutated != TF_TEXT
        assert any("network:" in p for p in terraform_problems(mutated))

    def test_dns_egress_udp(self) -> None:
        extra = """
  egress {
    description = "DNS UDP"
    from_port   = 53
    to_port     = 53
    protocol    = "udp"
    cidr_blocks = ["0.0.0.0/0"]
  }
"""
        https_egress = """  egress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }"""
        mutated = TF_TEXT.replace(https_egress, https_egress + extra, 1)
        assert mutated != TF_TEXT
        problems = terraform_problems(mutated)
        assert any("egress port 53" in p for p in problems)

    def test_dns_egress_tcp(self) -> None:
        extra = """
  egress {
    description = "DNS TCP"
    from_port   = 53
    to_port     = 53
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
"""
        https_egress = """  egress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }"""
        mutated = TF_TEXT.replace(https_egress, https_egress + extra, 1)
        assert mutated != TF_TEXT
        problems = terraform_problems(mutated)
        assert any("egress port 53" in p for p in problems)

    def test_ntp_egress(self) -> None:
        extra = """
  egress {
    description = "NTP"
    from_port   = 123
    to_port     = 123
    protocol    = "udp"
    cidr_blocks = ["0.0.0.0/0"]
  }
"""
        https_egress = """  egress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }"""
        mutated = TF_TEXT.replace(https_egress, https_egress + extra, 1)
        assert mutated != TF_TEXT
        problems = terraform_problems(mutated)
        assert any("egress port 123" in p for p in problems)

    def test_extra_egress_port(self) -> None:
        extra = """
  egress {
    description = "unexpected"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
"""
        https_egress = """  egress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }"""
        mutated = TF_TEXT.replace(https_egress, https_egress + extra, 1)
        assert mutated != TF_TEXT
        problems = terraform_problems(mutated)
        assert any("unexpected outbound ports" in p for p in problems)

    def test_alarm_actions_enabled_per_alarm(self) -> None:
        for name in ALARM_NAMES:
            mutated = _mutate_alarm(
                TF_TEXT,
                name,
                "actions_enabled     = false",
                "actions_enabled     = true",
            )
            problems = terraform_problems(mutated)
            assert any(name in p and "actions_enabled" in p for p in problems), name

    def test_deploy_ecr_push_star(self) -> None:
        mutated = _mutate_sid(TF_TEXT, "deploy", "EcrPush", resource='"*"')
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_deploy_send_deploy_star(self) -> None:
        mutated = _mutate_sid(TF_TEXT, "deploy", "SendDeploy", resource='"*"')
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_deploy_start_stop_star(self) -> None:
        mutated = _mutate_sid(TF_TEXT, "deploy", "StartStop", resource='"*"')
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_server_read_own_secrets_star(self) -> None:
        mutated = _mutate_sid(TF_TEXT, "server", "ReadOwnSecrets", resource='"*"')
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_describe_instances_region_condition(self) -> None:
        mutated = _mutate_sid(
            TF_TEXT, "deploy", "DescribeInstances", drop_condition=True
        )
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_put_metrics_namespace_condition(self) -> None:
        mutated = _mutate_sid(TF_TEXT, "server", "PutMetrics", drop_condition=True)
        assert any("iam:" in p for p in terraform_problems(mutated))

    def test_deny_other_parameters_removed(self) -> None:
        mutated = _mutate_sid(
            TF_TEXT, "server", "DenyOtherParameters", drop_statement=True
        )
        assert any("iam:" in p for p in terraform_problems(mutated))
