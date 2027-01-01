"""Operator commands for the production server (Spec 018 T7, design §5).

Justin runs these with his AWS profile. Agents do not call AWS.

    make server-install REF=<commit>
    make server-shell
    make secret-set-anthropic
    make secret-set-password

Secrets are read with hidden input and sent as SSM JSON from a private
temp file, never as process arguments. Exit 0 ok, 2 error.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import time
import tty
from collections.abc import Callable, Sequence
from typing import Any

REGION = "ap-south-1"
INSTANCE_TAG = "w2a-server"
GITHUB_ARCHIVE = "https://github.com/justin-nicky/way2australia/archive/{ref}.tar.gz"
ANTHROPIC_PARAM = "/w2a/prod/anthropic-api-key"
PASSWORD_PARAM = "/w2a/prod/basic-auth-hash"
HASH_RE = re.compile(r"^\$2[aby]\$\d\d\$[./A-Za-z0-9]{53}$")
HASH_FIND_RE = re.compile(r"\$2[aby]\$\d\d\$[./A-Za-z0-9]{53}")
REF_RE = re.compile(r"^[0-9a-f]{40}$")
CADDY_IMAGE = (
    "caddy:2.11.9@sha256:"
    "ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7"
)
SSM_DOCUMENT = "AWS-RunShellScript"
INSTALL_WAIT_SECONDS = 15 * 60
INSTALL_POLL_SECONDS = 5
INSTALL_HEREDOC = "W2A_INSTALL"
FAILED_STATUSES = frozenset({"Failed", "Cancelled", "TimedOut"})
REDACTED = "[redacted]"
HASH_PARTIAL_RE = re.compile(r"^\$[./A-Za-z0-9$]*$")

EXIT_OK = 0
EXIT_ERROR = 2

InputFn = Callable[[str], str]
HashFn = Callable[[], str]


class ServerError(Exception):
    """An operator command could not run."""


def aws_args(*parts: str) -> list[str]:
    return ["aws", *parts, "--region", REGION]


def describe_instances_args() -> list[str]:
    return aws_args(
        "ec2",
        "describe-instances",
        "--filters",
        f"Name=tag:Name,Values={INSTANCE_TAG}",
        "Name=instance-state-name,Values=pending,running,stopping,stopped",
        "--output",
        "json",
    )


def parse_instance_id(payload: dict[str, Any]) -> str:
    ids: list[str] = []
    for reservation in payload.get("Reservations", []):
        for instance in reservation.get("Instances", []):
            instance_id = instance.get("InstanceId")
            if isinstance(instance_id, str):
                ids.append(instance_id)
    if len(ids) != 1:
        raise ServerError("expected exactly one w2a-server instance")
    return ids[0]


def start_session_args(instance_id: str) -> list[str]:
    return aws_args("ssm", "start-session", "--target", instance_id)


def send_command_args(instance_id: str, commands: Sequence[str]) -> list[str]:
    parameters = json.dumps({"commands": list(commands)})
    return aws_args(
        "ssm",
        "send-command",
        "--instance-ids",
        instance_id,
        "--document-name",
        SSM_DOCUMENT,
        "--parameters",
        parameters,
        "--output",
        "json",
    )


def get_parameter_put_payload(name: str, value: str) -> str:
    return json.dumps(
        {
            "Name": name,
            "Value": value,
            "Type": "SecureString",
            "Overwrite": True,
        }
    )


def put_parameter_args(path: str) -> list[str]:
    return aws_args(
        "ssm",
        "put-parameter",
        "--cli-input-json",
        f"file://{path}",
    )


def redact_secrets(text: str, secrets: Sequence[str]) -> str:
    redacted = text
    for secret in secrets:
        if secret:
            redacted = redacted.replace(secret, REDACTED)
    return redacted


def _cli_input_json_url(path: str) -> str:
    return os.path.abspath(path)


def hash_password_args() -> list[str]:
    return ["docker", "run", "--rm", "-it", CADDY_IMAGE, "caddy", "hash-password"]


def install_commands(ref: str) -> list[str]:
    if not REF_RE.fullmatch(ref):
        raise ServerError("REF must be a 40-character commit SHA")
    url = GITHUB_ARCHIVE.format(ref=ref)
    # AWS-RunShellScript runs the command list under /bin/sh (dash on Ubuntu).
    # dash rejects `set -o pipefail`, so SSM only starts bash; the body is unchanged.
    body = [
        "set -euo pipefail",
        "tmpdir=$(mktemp -d)",
        f'curl -fsSL {url} -o "$tmpdir/src.tar.gz"',
        'tar -xzf "$tmpdir/src.tar.gz" -C "$tmpdir"',
        'src=$(find "$tmpdir" -mindepth 1 -maxdepth 1 -type d | head -n 1)',
        "install -d /tmp/w2a-install",
        'cp -a "$src/infra/host/." /tmp/w2a-install/',
        'cp "$src/infra/deploy.json" /tmp/w2a-install/deploy.json',
        "bash /tmp/w2a-install/install.sh",
    ]
    return [f"bash -s <<'{INSTALL_HEREDOC}'", *body, INSTALL_HEREDOC]


def validate_hash(value: str) -> str:
    stripped = value.strip()
    if not HASH_RE.fullmatch(stripped):
        raise ServerError("password hash is missing or invalid")
    return stripped


def _print_invocation_output(payload: dict[str, Any]) -> None:
    stdout = payload.get("StandardOutputContent") or ""
    stderr = payload.get("StandardErrorContent") or ""
    if stdout:
        print(str(stdout).rstrip())
    if stderr:
        print(str(stderr).rstrip(), file=sys.stderr)


class AwsCli:
    def __init__(
        self,
        run: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    ) -> None:
        self._run = run or subprocess.run

    def run(
        self,
        args: Sequence[str],
        *,
        input_text: str | None = None,
        check: bool = True,
        redact: Sequence[str] = (),
    ) -> subprocess.CompletedProcess[str]:
        try:
            completed = self._run(
                list(args),
                check=False,
                capture_output=True,
                text=True,
                input=input_text,
            )
        except FileNotFoundError as exc:
            raise ServerError(f"{args[0]} is not installed") from exc
        if check and completed.returncode != 0:
            stderr = completed.stderr or ""
            if stderr:
                print(redact_secrets(str(stderr).rstrip(), redact), file=sys.stderr)
            raise ServerError(f"{args[0]} command failed")
        return completed

    def instance_id(self) -> str:
        completed = self.run(describe_instances_args())
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise ServerError("describe-instances returned invalid JSON") from exc
        if not isinstance(payload, dict):
            raise ServerError("describe-instances returned invalid JSON")
        return parse_instance_id(payload)

    def put_secret(self, name: str, value: str) -> None:
        payload = get_parameter_put_payload(name, value)
        tmpdir = tempfile.mkdtemp(prefix="w2a-ssm-")
        path = os.path.join(tmpdir, "put-parameter.json")
        try:
            os.chmod(tmpdir, 0o700)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.chmod(path, 0o600)
            self.run(
                put_parameter_args(_cli_input_json_url(path)),
                redact=(value, payload),
            )
        finally:
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            shutil.rmtree(tmpdir, ignore_errors=True)

    def run_session(self, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        try:
            completed = self._run(
                list(args),
                check=False,
                text=True,
            )
        except FileNotFoundError as exc:
            raise ServerError(f"{args[0]} is not installed") from exc
        return completed

    def wait_command(
        self,
        instance_id: str,
        command_id: str,
        *,
        timeout_s: float = INSTALL_WAIT_SECONDS,
        poll_s: float = INSTALL_POLL_SECONDS,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        deadline = monotonic() + timeout_s
        while monotonic() < deadline:
            completed = self.run(
                aws_args(
                    "ssm",
                    "get-command-invocation",
                    "--command-id",
                    command_id,
                    "--instance-id",
                    instance_id,
                    "--output",
                    "json",
                ),
                check=False,
            )
            status = "Pending"
            payload: dict[str, Any] | None = None
            if completed.returncode == 0:
                try:
                    parsed = json.loads(completed.stdout)
                except json.JSONDecodeError:
                    parsed = None
                if isinstance(parsed, dict):
                    payload = parsed
                    raw_status = parsed.get("Status")
                    if isinstance(raw_status, str) and raw_status:
                        status = raw_status
            print(f"server-install: waiting ({status})", flush=True)
            if payload is not None and status == "Success":
                stdout = payload.get("StandardOutputContent") or ""
                if stdout:
                    print(stdout.rstrip())
                return
            if status in FAILED_STATUSES:
                if payload is not None:
                    _print_invocation_output(payload)
                raise ServerError("remote install failed")
            sleep(poll_s)
        raise ServerError("remote install timed out")


def cmd_install(cli: AwsCli, ref: str) -> None:
    commands = install_commands(ref)
    instance_id = cli.instance_id()
    completed = cli.run(send_command_args(instance_id, commands))
    try:
        payload = json.loads(completed.stdout)
        command_id = payload["Command"]["CommandId"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ServerError("send-command returned invalid JSON") from exc
    if not isinstance(command_id, str):
        raise ServerError("send-command returned invalid JSON")
    cli.wait_command(instance_id, command_id)
    print("server-install finished")


def cmd_shell(cli: AwsCli) -> None:
    instance_id = cli.instance_id()
    completed = cli.run_session(start_session_args(instance_id))
    if completed.returncode != 0:
        raise ServerError("ssm start-session failed")


def cmd_secret_anthropic(cli: AwsCli, read_secret: InputFn) -> None:
    value = read_secret("Anthropic API key: ")
    if not value:
        raise ServerError("empty Anthropic API key")
    cli.put_secret(ANTHROPIC_PARAM, value)
    print("anthropic parameter stored")


def _maybe_bcrypt_prefix(tail: str) -> bool:
    return bool(HASH_PARTIAL_RE.fullmatch(tail))


def split_safe_stdout(pending: str, *, final: bool) -> tuple[str, str]:
    """Return (bytes-safe text to print, held suffix). Never emits a bcrypt hash."""
    cleaned = HASH_FIND_RE.sub("", pending)
    start = 0
    dollar = -1
    while True:
        found = cleaned.find("$", start)
        if found == -1:
            break
        tail = cleaned[found:]
        if len(tail) < 60 and _maybe_bcrypt_prefix(tail):
            dollar = found
            break
        start = found + 1
    if dollar == -1:
        return cleaned, ""
    tail = cleaned[dollar:]
    if final:
        return cleaned[:dollar], ""
    return cleaned[:dollar], tail


def _write_safe_stdout(
    stdout_fd: int, pending: str, chunk: bytes, *, final: bool
) -> str:
    pending += chunk.decode("utf-8", errors="replace")
    emit, held = split_safe_stdout(pending, final=final)
    if emit:
        os.write(stdout_fd, emit.encode("utf-8"))
    return held


def _relay_pty(master_fd: int, proc: subprocess.Popen[bytes]) -> bytes:
    captured = bytearray()
    pending = ""
    stdin_fd = sys.stdin.fileno()
    stdout_fd = sys.stdout.fileno()
    old_term = None
    if sys.stdin.isatty():
        old_term = termios.tcgetattr(stdin_fd)
        tty.setraw(stdin_fd)
    try:
        while True:
            readers = [master_fd]
            if sys.stdin.isatty():
                readers.append(stdin_fd)
            ready, _, _ = select.select(readers, [], [], 0.1)
            if master_fd in ready:
                try:
                    chunk = os.read(master_fd, 1024)
                except OSError:
                    chunk = b""
                if not chunk:
                    break
                captured.extend(chunk)
                pending = _write_safe_stdout(stdout_fd, pending, chunk, final=False)
            if stdin_fd in ready:
                try:
                    typed = os.read(stdin_fd, 1024)
                except OSError:
                    typed = b""
                if typed:
                    os.write(master_fd, typed)
            if proc.poll() is not None and master_fd not in ready:
                try:
                    leftover = os.read(master_fd, 1024)
                except OSError:
                    leftover = b""
                if leftover:
                    captured.extend(leftover)
                    pending = _write_safe_stdout(
                        stdout_fd, pending, leftover, final=False
                    )
                    continue
                break
        pending = _write_safe_stdout(stdout_fd, pending, b"", final=True)
    finally:
        if old_term is not None:
            termios.tcsetattr(stdin_fd, termios.TCSADRAIN, old_term)
    proc.wait()
    return bytes(captured)


def default_hash_password() -> str:
    args = hash_password_args()
    try:
        master_fd, slave_fd = pty.openpty()
    except OSError as exc:
        raise ServerError("could not allocate a TTY for caddy hash-password") from exc
    try:
        proc = subprocess.Popen(
            args,
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            close_fds=True,
        )
    except FileNotFoundError as exc:
        os.close(master_fd)
        os.close(slave_fd)
        raise ServerError("docker is not installed") from exc
    os.close(slave_fd)
    try:
        captured = _relay_pty(master_fd, proc)
    finally:
        os.close(master_fd)
    if proc.returncode != 0:
        raise ServerError("caddy hash-password failed")
    text = captured.decode("utf-8", errors="replace")
    found = HASH_FIND_RE.findall(text)
    if not found:
        raise ServerError("caddy hash-password failed")
    return found[-1]


def cmd_secret_password(cli: AwsCli, hash_password: HashFn) -> None:
    hashed = validate_hash(hash_password())
    cli.put_secret(PASSWORD_PARAM, hashed)
    print("password hash stored")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="server")
    sub = parser.add_subparsers(dest="command", required=True)
    install = sub.add_parser("install")
    install.add_argument("--ref", required=True)
    sub.add_parser("shell")
    sub.add_parser("secret-set-anthropic")
    sub.add_parser("secret-set-password")
    args = parser.parse_args(argv)
    cli = AwsCli()
    try:
        if args.command == "install":
            cmd_install(cli, args.ref)
        elif args.command == "shell":
            cmd_shell(cli)
        elif args.command == "secret-set-anthropic":
            cmd_secret_anthropic(cli, getpass.getpass)
        elif args.command == "secret-set-password":
            cmd_secret_password(cli, default_hash_password)
        return EXIT_OK
    except ServerError as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
