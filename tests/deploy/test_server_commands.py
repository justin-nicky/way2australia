"""Operator command construction for T7 (no AWS calls)."""

from __future__ import annotations

import importlib.util
import inspect
import json
import os
import stat
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MAKEFILE = REPO_ROOT / "Makefile"
COMMANDS = REPO_ROOT / "docs" / "project" / "COMMANDS.md"
FAKE_HASH = "$2a$14$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"


def _load() -> ModuleType:
    path = REPO_ROOT / "tools" / "deploy" / "server.py"
    spec = importlib.util.spec_from_file_location("deploy_server", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/deploy/server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


server = _load()


class FakeCli:
    def __init__(self) -> None:
        self.calls: list[tuple[list[str], str | None]] = []
        self.instance = "i-0123456789abcdef0"

    def instance_id(self) -> str:
        return self.instance

    def put_secret(self, name: str, value: str) -> None:
        payload = server.get_parameter_put_payload(name, value)
        self.calls.append(
            (server.put_parameter_args("/tmp/w2a-fake-put-parameter.json"), payload)
        )

    def run(
        self,
        args: list[str],
        *,
        input_text: str | None = None,
        check: bool = True,
    ) -> Any:
        self.calls.append((list(args), input_text))
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"Command": {"CommandId": "cmd-1"}}),
            stderr="",
        )

    def wait_command(self, instance_id: str, command_id: str) -> None:
        self.calls.append((["wait", instance_id, command_id], None))

    def run_session(self, args: list[str]) -> Any:
        self.calls.append((list(args), None))
        return SimpleNamespace(returncode=0, stdout="", stderr="")


def test_makefile_has_t7_targets() -> None:
    text = MAKEFILE.read_text(encoding="utf-8")
    for target in (
        "server-install",
        "server-shell",
        "secret-set-anthropic",
        "secret-set-password",
    ):
        assert f"{target}:" in text
    assert "infra/host" in text


def test_commands_md_lists_t7_targets() -> None:
    text = COMMANDS.read_text(encoding="utf-8")
    assert "make server-install" in text
    assert "make server-shell" in text
    assert "make secret-set-anthropic" in text
    assert "make secret-set-password" in text
    assert "Session Manager plugin" in text
    assert "caddyserver.com/docs" in text
    assert "file:///dev/stdin" not in text
    assert "cli-input-json file://" in text


def test_put_parameter_uses_file_json_not_argv() -> None:
    args = server.put_parameter_args("/tmp/w2a-fake-put-parameter.json")
    assert "--cli-input-json" in args
    assert "file:///tmp/w2a-fake-put-parameter.json" in args
    assert "file:///dev/stdin" not in args
    payload = server.get_parameter_put_payload(server.ANTHROPIC_PARAM, "fake-secret")
    parsed = json.loads(payload)
    assert parsed["Type"] == "SecureString"
    assert parsed["Value"] == "fake-secret"
    joined = " ".join(args)
    assert "fake-secret" not in joined


def test_put_parameter_control_stdin_path_fails() -> None:
    args = server.put_parameter_args("/tmp/w2a-fake-put-parameter.json")
    assert "file:///dev/stdin" not in args
    stdin_args = server.aws_args(
        "ssm",
        "put-parameter",
        "--cli-input-json",
        "file:///dev/stdin",
    )
    assert "file:///dev/stdin" in stdin_args


def test_put_parameter_control_would_fail_if_secret_were_an_argument() -> None:
    bad = server.aws_args(
        "ssm",
        "put-parameter",
        "--value",
        "fake-secret",
    )
    assert "fake-secret" in " ".join(bad)
    assert "--cli-input-json" not in bad


def test_install_refuses_non_sha() -> None:
    with pytest.raises(server.ServerError, match="40-character"):
        server.install_commands("spec/018")


def test_install_commands_download_host_files() -> None:
    ref = "a" * 40
    commands = server.install_commands(ref)
    blob = "\n".join(commands)
    assert ref in blob
    assert "infra/host" in blob
    assert "infra/deploy.json" in blob
    assert "install.sh" in blob


def _install_runs_under_bash(commands: list[str]) -> None:
    assert commands[0] == f"bash -s <<'{server.INSTALL_HEREDOC}'"
    assert commands[-1] == server.INSTALL_HEREDOC
    assert commands[1] == "set -euo pipefail"
    assert commands[0] != "set -euo pipefail"
    blob = "\n".join(commands)
    assert "curl -fsSL" in blob
    assert 'tar -xzf "$tmpdir/src.tar.gz"' in blob
    assert "install -d /tmp/w2a-install" in blob
    assert 'cp -a "$src/infra/host/." /tmp/w2a-install/' in blob
    assert 'cp "$src/infra/deploy.json" /tmp/w2a-install/deploy.json' in blob
    assert "bash /tmp/w2a-install/install.sh" in blob


def test_install_commands_run_under_bash() -> None:
    _install_runs_under_bash(server.install_commands("a" * 40))


def test_install_commands_control_bare_pipefail_fails() -> None:
    with pytest.raises(AssertionError):
        _install_runs_under_bash(
            [
                "set -euo pipefail",
                "tmpdir=$(mktemp -d)",
                "bash /tmp/w2a-install/install.sh",
            ]
        )


def test_hash_password_uses_pinned_caddy() -> None:
    args = server.hash_password_args()
    assert args[:4] == ["docker", "run", "--rm", "-it"]
    assert server.CADDY_IMAGE in args
    assert server.CADDY_IMAGE.startswith("caddy:2.11.9@sha256:")
    assert "hash-password" in args
    assert "--plaintext" not in args


def test_default_hash_password_uses_tty_form() -> None:
    source = inspect.getsource(server.default_hash_password)
    assert "hash_password_args()" in source
    assert "pty.openpty" in source
    assert "tty=False" not in source


def test_hash_password_control_without_tty() -> None:
    args = ["docker", "run", "--rm", "-i", "caddy:2.11.9", "caddy", "hash-password"]
    assert "-it" not in args
    assert "-t" not in args
    assert "-it" in server.hash_password_args()


def test_secret_password_rejects_invalid_hash() -> None:
    cli = FakeCli()
    with pytest.raises(server.ServerError, match="invalid"):
        server.cmd_secret_password(cli, lambda: "not-a-hash")
    assert cli.calls == []


def test_secret_password_stores_only_the_hash() -> None:
    cli = FakeCli()
    server.cmd_secret_password(cli, lambda: FAKE_HASH + "\n")
    assert len(cli.calls) == 1
    args, payload = cli.calls[0]
    assert "--cli-input-json" in args
    assert "file:///dev/stdin" not in args
    assert FAKE_HASH in (payload or "")
    assert FAKE_HASH not in " ".join(args)


def test_secret_anthropic_does_not_put_key_on_argv() -> None:
    cli = FakeCli()
    server.cmd_secret_anthropic(cli, lambda _prompt: "fake-test-key-not-real")
    args, payload = cli.calls[0]
    assert "fake-test-key-not-real" not in " ".join(args)
    assert "fake-test-key-not-real" in (payload or "")


def test_parse_instance_id_requires_one() -> None:
    payload = {
        "Reservations": [
            {"Instances": [{"InstanceId": "i-0123456789abcdef0"}]},
        ]
    }
    assert server.parse_instance_id(payload) == "i-0123456789abcdef0"
    with pytest.raises(server.ServerError):
        server.parse_instance_id({"Reservations": []})


def test_shell_uses_start_session() -> None:
    args = server.start_session_args("i-0123456789abcdef0")
    assert "start-session" in args
    assert "i-0123456789abcdef0" in args


def test_cmd_shell_does_not_capture_session_io() -> None:
    calls: list[dict[str, Any]] = []

    def fake_run(args: list[str], **kwargs: Any) -> Any:
        calls.append({"args": list(args), "kwargs": kwargs})
        if "describe-instances" in args:
            payload = {
                "Reservations": [
                    {"Instances": [{"InstanceId": "i-0123456789abcdef0"}]},
                ]
            }
            return SimpleNamespace(
                returncode=0,
                stdout=json.dumps(payload),
                stderr="",
            )
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    cli = server.AwsCli(run=fake_run)
    server.cmd_shell(cli)
    session_calls = [item for item in calls if "start-session" in item["args"]]
    assert len(session_calls) == 1
    kwargs = session_calls[0]["kwargs"]
    assert kwargs.get("capture_output") is not True
    assert kwargs.get("stdout") is None
    assert kwargs.get("stderr") is None


def test_install_wait_is_at_least_fifteen_minutes() -> None:
    assert server.INSTALL_WAIT_SECONDS >= 15 * 60


def test_wait_command_timeout_is_failure_not_success() -> None:
    def fake_run(args: list[str], **kwargs: Any) -> Any:
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"Status": "InProgress"}),
            stderr="",
        )

    cli = server.AwsCli(run=fake_run)
    clock = {"now": 0.0}

    def monotonic() -> float:
        return clock["now"]

    def sleep(seconds: float) -> None:
        clock["now"] += seconds

    with pytest.raises(server.ServerError, match="timed out"):
        cli.wait_command(
            "i-0123456789abcdef0",
            "cmd-1",
            timeout_s=10,
            poll_s=5,
            sleep=sleep,
            monotonic=monotonic,
        )


def test_wait_command_failed_status_is_not_success() -> None:
    def fake_run(args: list[str], **kwargs: Any) -> Any:
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"Status": "Failed"}),
            stderr="",
        )

    cli = server.AwsCli(run=fake_run)
    with pytest.raises(server.ServerError, match="failed"):
        cli.wait_command(
            "i-0123456789abcdef0",
            "cmd-1",
            timeout_s=10,
            poll_s=1,
            sleep=lambda _seconds: None,
        )


@pytest.mark.parametrize("status", ["Failed", "Cancelled", "TimedOut"])
def test_wait_command_prints_remote_output_on_failure(
    status: str, capsys: pytest.CaptureFixture[str]
) -> None:
    remote_out = "install stdout from the server"
    remote_err = "set: Illegal option -o pipefail"

    def fake_run(args: list[str], **kwargs: Any) -> Any:
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "Status": status,
                    "StandardOutputContent": remote_out,
                    "StandardErrorContent": remote_err,
                }
            ),
            stderr="",
        )

    cli = server.AwsCli(run=fake_run)
    with pytest.raises(server.ServerError, match="failed"):
        cli.wait_command(
            "i-0123456789abcdef0",
            "cmd-1",
            timeout_s=10,
            poll_s=1,
            sleep=lambda _seconds: None,
        )
    captured = capsys.readouterr()
    assert remote_out in captured.out
    assert remote_err in captured.err


def test_wait_command_failure_output_control_without_payload_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fake_run(args: list[str], **kwargs: Any) -> Any:
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"Status": "Failed"}),
            stderr="",
        )

    cli = server.AwsCli(run=fake_run)
    with pytest.raises(server.ServerError, match="failed"):
        cli.wait_command(
            "i-0123456789abcdef0",
            "cmd-1",
            timeout_s=10,
            poll_s=1,
            sleep=lambda _seconds: None,
        )
    captured = capsys.readouterr()
    assert "install stdout from the server" not in captured.out
    assert "set: Illegal option -o pipefail" not in captured.err


def _json_file_path(args: list[str]) -> str:
    raw = args[args.index("--cli-input-json") + 1]
    assert raw.startswith("file://")
    return raw[len("file://") :]


def test_put_secret_writes_private_temp_file_and_deletes_it() -> None:
    seen: dict[str, Any] = {}

    def fake_run(args: list[str], **kwargs: Any) -> Any:
        path = _json_file_path(list(args))
        seen["path"] = path
        seen["args"] = list(args)
        seen["input"] = kwargs.get("input")
        seen["file_mode"] = stat.S_IMODE(os.stat(path).st_mode)
        seen["dir_mode"] = stat.S_IMODE(os.stat(os.path.dirname(path)).st_mode)
        seen["payload"] = Path(path).read_text(encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    cli = server.AwsCli(run=fake_run)
    cli.put_secret(server.ANTHROPIC_PARAM, "fake-test-key-not-real")
    assert seen["file_mode"] == 0o600
    assert seen["dir_mode"] == 0o700
    assert seen["input"] is None
    assert "fake-test-key-not-real" not in " ".join(seen["args"])
    assert "fake-test-key-not-real" in seen["payload"]
    assert "file:///dev/stdin" not in seen["args"]
    assert not Path(seen["path"]).exists()
    assert not Path(seen["path"]).parent.exists()


def test_put_secret_deletes_temp_file_when_aws_fails() -> None:
    seen: dict[str, str] = {}

    def fake_run(args: list[str], **kwargs: Any) -> Any:
        path = _json_file_path(list(args))
        seen["path"] = path
        return SimpleNamespace(
            returncode=1,
            stdout="",
            stderr="Error parsing parameter '--cli-input-json': Invalid JSON",
        )

    cli = server.AwsCli(run=fake_run)
    with pytest.raises(server.ServerError, match="command failed"):
        cli.put_secret(server.ANTHROPIC_PARAM, "fake-test-key-not-real")
    assert not Path(seen["path"]).exists()


def test_aws_failure_prints_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fake_run(args: list[str], **kwargs: Any) -> Any:
        return SimpleNamespace(
            returncode=255,
            stdout="",
            stderr="Unable to locate credentials",
        )

    cli = server.AwsCli(run=fake_run)
    with pytest.raises(server.ServerError, match="command failed"):
        cli.run(server.describe_instances_args())
    captured = capsys.readouterr()
    assert "Unable to locate credentials" in captured.err


def test_put_secret_failure_redacts_secret_from_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    secret = "fake-test-key-not-real"

    def fake_run(args: list[str], **kwargs: Any) -> Any:
        return SimpleNamespace(
            returncode=1,
            stdout="",
            stderr=f"Invalid JSON near {secret}",
        )

    cli = server.AwsCli(run=fake_run)
    with pytest.raises(server.ServerError, match="command failed"):
        cli.put_secret(server.ANTHROPIC_PARAM, secret)
    captured = capsys.readouterr()
    assert secret not in captured.err
    assert secret not in captured.out
    assert server.REDACTED in captured.err
    assert "Invalid JSON near" in captured.err


def test_aws_failure_redaction_control_unredacted_stderr_would_leak() -> None:
    leaked = "Invalid JSON near fake-test-key-not-real"
    assert "fake-test-key-not-real" in leaked
    redacted = server.redact_secrets(leaked, ("fake-test-key-not-real",))
    assert "fake-test-key-not-real" not in redacted


def test_split_safe_stdout_hides_bcrypt_hash() -> None:
    text = f"Enter password: \nConfirm password: \n{FAKE_HASH}\n"
    emit, held = server.split_safe_stdout(text, final=True)
    assert FAKE_HASH not in emit
    assert "Enter password:" in emit
    assert "Confirm password:" in emit
    assert held == ""


def test_split_safe_stdout_holds_partial_hash() -> None:
    emit, held = server.split_safe_stdout("Enter password: $2a$14$AAA", final=False)
    assert "$2a$" not in emit
    assert "Enter password:" in emit
    assert held.startswith("$2a$")


def test_hash_echo_control_unfiltered_output_contains_hash() -> None:
    raw = f"Enter password: \n{FAKE_HASH}\n"
    assert FAKE_HASH in raw
    emit, _held = server.split_safe_stdout(raw, final=True)
    assert FAKE_HASH not in emit


def test_relay_pty_does_not_write_raw_pty_bytes() -> None:
    source = inspect.getsource(server._relay_pty)
    assert "os.write(stdout_fd, chunk)" not in source
    assert "os.write(stdout_fd, leftover)" not in source
    assert "_write_safe_stdout" in source
