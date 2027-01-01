#!/usr/bin/env python3
"""Way2Australia host program skeleton (Spec 018 T7, design §4–§6).

Standard library only. Calls the ``aws`` and ``docker`` CLIs through one
injectable runner. Output is limited to step names and reason codes.
Deploy, index-build, monitor and rollback stay for later tasks.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

HASH_RE = re.compile(r"^\$2[aby]\$\d\d\$[./A-Za-z0-9]{53}$")
REQUEST_S_RE = re.compile(
    r"(?m)^[ \t]*request_s:[ \t]*([0-9]+(?:\.[0-9]+)?)[ \t]*(?:#.*)?$"
)
ANTHROPIC_PARAM = "/w2a/prod/anthropic-api-key"
PASSWORD_PARAM = "/w2a/prod/basic-auth-hash"
REGION = "ap-south-1"
CADDY_IMAGE = (
    "caddy:2.11.9@sha256:"
    "ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7"
)
COMPOSE_FILE_NAME = "compose.yaml"
TEMPLATE_NAME = "Caddyfile.tmpl"
DEPLOY_NAME = "deploy.json"
QDRANT_READY_URL = "http://172.30.0.4:6333/readyz"
IMDS_TOKEN_URL = "http://169.254.169.254/latest/api/token"
IMDS_IPV4_URL = "http://169.254.169.254/latest/meta-data/public-ipv4"
API_IMAGE_DEFAULT = "w2a-api:local"

EXIT_OK = 0
EXIT_ERROR = 2

UrlOpen = Callable[..., Any]


class HostError(Exception):
    """A host step failed. The message is a reason code, never a secret."""


class Runner:
    """Run host CLIs. Tests replace this with a fake."""

    def run(
        self,
        args: Sequence[str],
        *,
        input_text: str | None = None,
        check: bool = True,
        env: Mapping[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        try:
            completed = subprocess.run(
                list(args),
                check=False,
                capture_output=True,
                text=True,
                input=input_text,
                env=None if env is None else dict(env),
            )
        except FileNotFoundError as exc:
            raise HostError(f"missing_command:{args[0]}") from exc
        if check and completed.returncode != 0:
            raise HostError(f"command_failed:{args[0]}")
        return completed


def validate_hash(value: str) -> str:
    if not HASH_RE.fullmatch(value):
        raise HostError("hash_invalid")
    return value


def load_request_s(path: Path) -> float:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise HostError("request_s_unreadable") from exc
    match = REQUEST_S_RE.search(text)
    if match is None:
        raise HostError("request_s_unreadable")
    return float(match.group(1))


def require_proxy_timeout(proxy_timeout_s: int, request_s: float) -> None:
    if proxy_timeout_s <= request_s:
        raise HostError("proxy_timeout_too_small")


def load_deploy(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HostError("deploy_json_unreadable") from exc
    if not isinstance(payload, dict):
        raise HostError("deploy_json_invalid")
    for key in ("proxy_timeout_s", "tls_mode"):
        if key not in payload:
            raise HostError("deploy_json_invalid")
    if payload["tls_mode"] not in {"ip", "sslip"}:
        raise HostError("tls_mode_invalid")
    timeout = payload["proxy_timeout_s"]
    if not isinstance(timeout, int) or timeout <= 0:
        raise HostError("proxy_timeout_invalid")
    return payload


def public_host(ipv4: str, tls_mode: str) -> str:
    parts = ipv4.split(".")
    if len(parts) != 4 or not all(part.isdigit() for part in parts):
        raise HostError("public_ip_invalid")
    if tls_mode == "sslip":
        return "-".join(parts) + ".sslip.io"
    return ipv4


def render_caddyfile(
    template: str,
    *,
    host: str,
    password_hash: str,
    proxy_timeout_s: int,
    tls_mode: str,
) -> str:
    validate_hash(password_hash)
    body = template
    if tls_mode == "sslip":
        body = body.replace("\t\t\tprofile shortlived\n", "")
        body = body.replace("\tdefault_sni <public-host>\n", "")
    rendered = (
        body.replace("<public-host>", host)
        .replace("<hash>", password_hash)
        .replace("<proxy-timeout>", str(proxy_timeout_s))
    )
    if "<" in rendered and ">" in rendered:
        leftover = re.findall(r"<[^>]+>", rendered)
        leftover = [item for item in leftover if item != "{remote_host}"]
        if leftover:
            raise HostError("caddyfile_placeholder")
    return rendered


def _write_secret(path: Path, text: str, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    fd = os.open(path, flags, mode)
    try:
        os.write(fd, text.encode("utf-8"))
    finally:
        os.close(fd)
    os.chmod(path, mode)


class Host:
    def __init__(
        self,
        *,
        opt: Path | None = None,
        run_dir: Path | None = None,
        srv: Path | None = None,
        runner: Runner | None = None,
        urlopen: UrlOpen | None = None,
        public_ipv4: str | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.opt = Path(opt or os.environ.get("W2A_OPT", "/opt/w2a"))
        self.run_dir = Path(run_dir or os.environ.get("W2A_RUN", "/run/w2a"))
        self.srv = Path(srv or os.environ.get("W2A_SRV", "/srv/w2a"))
        self.runner = runner or Runner()
        self.urlopen = urlopen or urllib.request.urlopen
        self.public_ipv4 = public_ipv4 or os.environ.get("W2A_PUBLIC_IPV4")
        self.sleep = sleep or time.sleep

    @property
    def api_env_path(self) -> Path:
        return self.run_dir / "api.env"

    @property
    def caddy_dir(self) -> Path:
        return self.run_dir / "caddy"

    @property
    def caddyfile_path(self) -> Path:
        return self.caddy_dir / "Caddyfile"

    def compose_args(self, *extra: str) -> list[str]:
        return [
            "docker",
            "compose",
            "-f",
            str(self.opt / COMPOSE_FILE_NAME),
            "--project-directory",
            str(self.opt),
            *extra,
        ]

    def fetch_parameter(self, name: str) -> str | None:
        completed = self.runner.run(
            [
                "aws",
                "ssm",
                "get-parameter",
                "--region",
                REGION,
                "--name",
                name,
                "--with-decryption",
                "--query",
                "Parameter.Value",
                "--output",
                "text",
            ],
            check=False,
        )
        if completed.returncode != 0:
            return None
        value = completed.stdout.strip()
        if not value or value == "None":
            return None
        return value

    def discover_public_ipv4(self) -> str:
        if self.public_ipv4:
            return self.public_ipv4
        token_req = urllib.request.Request(
            IMDS_TOKEN_URL,
            method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "21600"},
        )
        try:
            with self.urlopen(token_req, timeout=2) as response:
                token = response.read().decode("utf-8")
            ip_req = urllib.request.Request(
                IMDS_IPV4_URL,
                headers={"X-aws-ec2-metadata-token": token},
            )
            with self.urlopen(ip_req, timeout=2) as response:
                ipv4 = response.read().decode("utf-8").strip()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise HostError("public_ip_unavailable") from exc
        return ipv4

    def boot(self) -> dict[str, bool]:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.run_dir, 0o700)
        deploy = load_deploy(self.opt / DEPLOY_NAME)
        template = (self.opt / TEMPLATE_NAME).read_text(encoding="utf-8")

        key = self.fetch_parameter(ANTHROPIC_PARAM)
        key_ok = bool(key)
        if key_ok and key is not None:
            _write_secret(self.api_env_path, f"ANTHROPIC_API_KEY={key}\n", 0o600)
        elif self.api_env_path.exists():
            self.api_env_path.unlink()

        password_hash = self.fetch_parameter(PASSWORD_PARAM)
        hash_ok = False
        if password_hash is not None:
            try:
                validate_hash(password_hash)
            except HostError:
                hash_ok = False
            else:
                hash_ok = True
        if hash_ok and password_hash is not None:
            ipv4 = self.discover_public_ipv4()
            host = public_host(ipv4, str(deploy["tls_mode"]))
            rendered = render_caddyfile(
                template,
                host=host,
                password_hash=password_hash,
                proxy_timeout_s=int(deploy["proxy_timeout_s"]),
                tls_mode=str(deploy["tls_mode"]),
            )
            self.caddy_dir.mkdir(parents=True, exist_ok=True)
            os.chmod(self.caddy_dir, 0o700)
            _write_secret(self.caddyfile_path, rendered, 0o400)
        elif self.caddyfile_path.exists():
            self.caddyfile_path.unlink()

        print("boot secrets loaded")
        if not key_ok:
            print("boot anthropic_missing")
        if not hash_ok:
            print("boot hash_invalid")
        return {"key_ok": key_ok, "hash_ok": hash_ok}

    def image_present(self, image: str) -> bool:
        completed = self.runner.run(
            ["docker", "image", "inspect", image],
            check=False,
        )
        return completed.returncode == 0

    def wait_qdrant(self, timeout_s: float = 60.0) -> None:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            try:
                with self.urlopen(QDRANT_READY_URL, timeout=2) as response:
                    if getattr(response, "status", 200) == 200:
                        print("qdrant ready")
                        return
            except (urllib.error.URLError, TimeoutError, OSError):
                pass
            self.sleep(1)
        raise HostError("qdrant_timeout")

    def start_caddy(self) -> None:
        if not self.caddyfile_path.is_file():
            raise HostError("caddy_not_configured")
        mode = self.caddyfile_path.stat().st_mode
        if mode & (stat.S_IRWXG | stat.S_IRWXO):
            raise HostError("caddyfile_mode")
        self.runner.run(self.compose_args("up", "-d", "caddy"))
        print("caddy started")

    def caddy_only(self) -> None:
        status = self.boot()
        if not status["hash_ok"]:
            raise HostError("caddy_not_started")
        self.start_caddy()

    def start(self) -> None:
        status = self.boot()
        self.runner.run(self.compose_args("up", "-d", "qdrant"))
        print("qdrant starting")
        self.wait_qdrant()
        image = os.environ.get("W2A_API_IMAGE", API_IMAGE_DEFAULT)
        if status["key_ok"] and self.image_present(image):
            self.runner.run(self.compose_args("up", "-d", "api"))
            print("api started")
        else:
            print("api skipped")
        if status["hash_ok"]:
            self.start_caddy()
        else:
            print("caddy skipped")
            raise HostError("caddy_not_started")

    def stop(self) -> None:
        self.runner.run(self.compose_args("down"), check=False)
        print("compose stopped")


def render_sample(
    *,
    repo_root: Path,
    out_dir: Path,
    public_ipv4: str,
    password_hash: str,
    tls_mode: str | None = None,
) -> Path:
    host_dir = repo_root / "infra" / "host"
    deploy = load_deploy(repo_root / "infra" / "deploy.json")
    require_proxy_timeout(
        int(deploy["proxy_timeout_s"]),
        load_request_s(repo_root / "config" / "serving.yaml"),
    )
    mode = tls_mode or str(deploy["tls_mode"])
    template = (host_dir / TEMPLATE_NAME).read_text(encoding="utf-8")
    rendered = render_caddyfile(
        template,
        host=public_host(public_ipv4, mode),
        password_hash=password_hash,
        proxy_timeout_s=int(deploy["proxy_timeout_s"]),
        tls_mode=mode,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    caddy_dir = out_dir / "caddy"
    caddy_dir.mkdir(parents=True, exist_ok=True)
    target = caddy_dir / "Caddyfile"
    target.write_text(rendered, encoding="utf-8")
    compose_src = (host_dir / COMPOSE_FILE_NAME).read_text(encoding="utf-8")
    sample_compose = (
        compose_src.replace("/run/w2a/caddy", str(caddy_dir))
        .replace("/run/w2a/api.env", str(out_dir / "api.env"))
        .replace("/srv/w2a/caddy-data", str(out_dir / "caddy-data"))
        .replace("/srv/w2a/hf-cache", str(out_dir / "hf-cache"))
        .replace("/srv/w2a/lexical", str(out_dir / "lexical"))
        .replace("/srv/w2a/qdrant", str(out_dir / "qdrant"))
        .replace("/var/lib/way2australia", str(out_dir / "limits"))
    )
    (out_dir / COMPOSE_FILE_NAME).write_text(sample_compose, encoding="utf-8")
    (out_dir / "api.env").write_text(
        "ANTHROPIC_API_KEY=fake-test-key-not-real\n",
        encoding="utf-8",
    )
    for name in ("caddy-data", "hf-cache", "lexical", "qdrant", "limits"):
        (out_dir / name).mkdir(exist_ok=True)
    return target


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="w2a")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("boot")
    sub.add_parser("start")
    sub.add_parser("stop")
    sub.add_parser("caddy-only")
    sample = sub.add_parser("render-sample")
    sample.add_argument("--repo-root", type=Path, required=True)
    sample.add_argument("--out", type=Path, required=True)
    sample.add_argument("--public-ipv4", default="203.0.113.10")
    sample.add_argument(
        "--hash",
        default="$2a$14$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    )
    sample.add_argument("--tls-mode", choices=("ip", "sslip"), default=None)
    args = parser.parse_args(argv)
    try:
        if args.command == "render-sample":
            render_sample(
                repo_root=args.repo_root,
                out_dir=args.out,
                public_ipv4=args.public_ipv4,
                password_hash=args.hash,
                tls_mode=args.tls_mode,
            )
            print("sample rendered")
            return EXIT_OK
        host = Host()
        if args.command == "boot":
            host.boot()
        elif args.command == "start":
            host.start()
        elif args.command == "stop":
            host.stop()
        elif args.command == "caddy-only":
            host.caddy_only()
        return EXIT_OK
    except HostError as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
