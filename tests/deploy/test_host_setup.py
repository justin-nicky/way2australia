"""Contract tests for T7 host files, hash validation and Caddy rendering.

Reads committed files and rendered samples. Needs no live server, AWS or
Docker. Every rule has a failing control.
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import stat
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOST_DIR = REPO_ROOT / "infra" / "host"
COMPOSE_PATH = HOST_DIR / "compose.yaml"
CADDY_TMPL = HOST_DIR / "Caddyfile.tmpl"
SERVICE_PATH = HOST_DIR / "w2a.service"
INSTALL_PATH = HOST_DIR / "install.sh"
W2A_PATH = HOST_DIR / "w2a.py"
DEPLOY_PATH = REPO_ROOT / "infra" / "deploy.json"
SERVING_PATH = REPO_ROOT / "config" / "serving.yaml"
LOCAL_COMPOSE = REPO_ROOT / "docker-compose.yml"

FAKE_HASH = "$2a$14$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
SAMPLE_IP = "203.0.113.10"


def _load_w2a() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("w2a_host", str(W2A_PATH))
    spec = importlib.util.spec_from_loader("w2a_host", loader)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load infra/host/w2a.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


w2a = _load_w2a()


def compose_problems(text: str) -> list[str]:
    problems: list[str] = []
    if "subnet: 172.30.0.0/24" not in text:
        problems.append("compose: bridge subnet 172.30.0.0/24 is missing")
    if "ipv4_address: 172.30.0.2" not in text:
        problems.append("compose: Caddy address 172.30.0.2 is missing")
    if "ipv4_address: 172.30.0.3" not in text:
        problems.append("compose: API address 172.30.0.3 is missing")
    if "ipv4_address: 172.30.0.4" not in text:
        problems.append("compose: Qdrant address 172.30.0.4 is missing")
    if "127.0.0.1:8000:8000" not in text:
        problems.append("compose: API is not bound to localhost")
    if "qdrant/qdrant:v1.19.2" not in text:
        problems.append("compose: Qdrant image is not pinned")
    if not re.search(r"caddy:2\.11\.9@sha256:[0-9a-f]{64}\b", text):
        problems.append("compose: Caddy image is not pinned by digest")
    if 'max-size: "10m"' not in text or 'max-file: "3"' not in text:
        problems.append("compose: json-file rotation is missing")
    if "no-new-privileges:true" not in text:
        problems.append("compose: no-new-privileges is missing")
    if "cap_drop:" not in text or "- ALL" not in text:
        problems.append("compose: API does not drop all capabilities")
    if "restart: on-failure" not in text:
        problems.append("compose: restart on-failure is missing")
    if "6333:6333" in text or "6334:6334" in text:
        problems.append("compose: Qdrant publishes a port")
    if '"80:80"' not in text or '"443:443"' not in text:
        problems.append("compose: Caddy does not publish 80 and 443")
    return problems


def caddy_template_problems(text: str) -> list[str]:
    problems: list[str] = []
    required = (
        "admin off",
        "persist_config off",
        "default_sni <public-host>",
        "profile shortlived",
        "basic_auth",
        "w2a <hash>",
        "header_up -Authorization",
        "header_up -Forwarded",
        "header_up X-W2A-Client-IP {remote_host}",
        "response_header_timeout <proxy-timeout>s",
        "reverse_proxy 172.30.0.3:8000",
        "handle {",
        "respond 404",
    )
    for item in required:
        if item not in text:
            problems.append(f"caddy: missing {item}")
    if "log" in text.lower() and "access" in text.lower():
        problems.append("caddy: access log must stay off")
    return problems


def service_problems(text: str) -> list[str]:
    problems: list[str] = []
    if "ExecStart=/opt/w2a/w2a start" not in text:
        problems.append("service: ExecStart is missing")
    if "RuntimeDirectory=w2a" not in text:
        problems.append("service: RuntimeDirectory is missing")
    if "After=docker.service" not in text:
        problems.append("service: Docker ordering is missing")
    return problems


class FakeRunner:
    def __init__(self, values: dict[str, str | None]) -> None:
        self.values = values
        self.calls: list[list[str]] = []

    def run(
        self,
        args: list[str] | tuple[str, ...],
        *,
        input_text: str | None = None,
        check: bool = True,
        env: dict[str, str] | None = None,
    ) -> Any:
        self.calls.append(list(args))
        completed = SimpleNamespace(returncode=0, stdout="", stderr="")
        if args[:3] == ["aws", "ssm", "get-parameter"]:
            name = args[args.index("--name") + 1]
            value = self.values.get(name)
            if value is None:
                completed.returncode = 1
            else:
                completed.stdout = value
        if args[:3] == ["docker", "image", "inspect"]:
            completed.returncode = 1
        if check and completed.returncode != 0:
            raise w2a.HostError(f"command_failed:{args[0]}")
        return completed


def test_host_files_exist() -> None:
    for path in (
        COMPOSE_PATH,
        CADDY_TMPL,
        SERVICE_PATH,
        INSTALL_PATH,
        W2A_PATH,
        HOST_DIR / "check-reachability.sh",
    ):
        assert path.is_file(), path


def test_compose_matches_design() -> None:
    assert compose_problems(COMPOSE_PATH.read_text(encoding="utf-8")) == []


def test_compose_control_published_qdrant() -> None:
    text = (
        COMPOSE_PATH.read_text(encoding="utf-8") + '\n    ports:\n      - "6333:6333"\n'
    )
    assert any("Qdrant" in item for item in compose_problems(text))


def test_compose_control_missing_rotation() -> None:
    text = COMPOSE_PATH.read_text(encoding="utf-8").replace('max-size: "10m"', "")
    assert any("rotation" in item for item in compose_problems(text))


def test_compose_control_caddy_tag_without_digest() -> None:
    text = COMPOSE_PATH.read_text(encoding="utf-8")
    mutated = re.sub(r"caddy:2\.11\.9@sha256:[0-9a-f]{64}", "caddy:2.11.9", text)
    assert any("digest" in item for item in compose_problems(mutated))


def test_caddy_template_matches_design() -> None:
    assert caddy_template_problems(CADDY_TMPL.read_text(encoding="utf-8")) == []


def test_caddy_template_control_drops_auth() -> None:
    text = CADDY_TMPL.read_text(encoding="utf-8").replace("basic_auth", "no_auth")
    assert any("basic_auth" in item for item in caddy_template_problems(text))


def test_service_orders_boot() -> None:
    assert service_problems(SERVICE_PATH.read_text(encoding="utf-8")) == []


def test_service_control_missing_runtime_dir() -> None:
    text = SERVICE_PATH.read_text(encoding="utf-8").replace(
        "RuntimeDirectory=w2a\n",
        "",
    )
    assert any("RuntimeDirectory" in item for item in service_problems(text))


def installer_problems(text: str) -> list[str]:
    problems: list[str] = []
    if "check-reachability.sh" not in text:
        problems.append("install: reachability check is missing")
    if "server 169.254.169.123 prefer iburst" not in text:
        problems.append("install: Amazon Time Sync is not configured")
    if "/etc/chrony/sources.d/" not in text:
        problems.append("install: chrony sources.d is not used")
    if "systemctl restart chrony" not in text:
        problems.append("install: chrony is not restarted")
    if "chronyc -n tracking" not in text:
        problems.append("install: chrony sync poll is missing")
    if "seq 1 60" not in text:
        problems.append("install: chrony poll is not bounded to about 60s")
    poll_at = text.find("chronyc -n tracking")
    check_at = text.rfind('"$OPT/check-reachability.sh"')
    if poll_at == -1 or check_at == -1 or poll_at > check_at:
        problems.append("install: chrony poll does not run before reachability check")
    lowered = text.lower()
    if "reopen" in lowered or "open port" in lowered:
        problems.append("install: installer mentions opening ports")
    if "authorize-security-group" in lowered:
        problems.append("install: installer changes security-group ports")
    return problems


def test_installer_runs_reachability_and_does_not_open_ports() -> None:
    assert installer_problems(INSTALL_PATH.read_text(encoding="utf-8")) == []


def test_installer_configures_amazon_time_sync() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8")
    assert installer_problems(text) == []
    assert "ubuntu-ntp-pools.sources" in text


def test_installer_control_missing_amazon_time_sync() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8").replace(
        "server 169.254.169.123 prefer iburst",
        "pool ntp.ubuntu.com iburst",
    )
    assert any("Amazon Time Sync" in item for item in installer_problems(text))


def test_installer_polls_chrony_before_reachability() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8")
    assert installer_problems(text) == []
    assert text.find("chronyc -n tracking") < text.rfind('"$OPT/check-reachability.sh"')
    assert "Stop and contact Justin." in text


def test_installer_control_missing_chrony_poll() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8").replace(
        "chronyc -n tracking",
        "chronyc tracking",
    )
    assert any("chrony sync poll" in item for item in installer_problems(text))


def aws_cli_install_problems(text: str) -> list[str]:
    problems: list[str] = []
    if "awscli-exe-linux-x86_64-" not in text:
        problems.append("install: official AWS CLI Linux x86_64 bundle is missing")
    if "2.39.6" not in text:
        problems.append("install: AWS CLI version pin is missing")
    if "https://awscli.amazonaws.com/" not in text:
        problems.append("install: AWS CLI download URL is missing")
    if ".sig" not in text or "gpg --batch --verify" not in text:
        problems.append("install: AWS CLI PGP verify step is missing")
    if "FB5DB77FD5C118B80511ADA8A6310ACC4672475C" not in text:
        problems.append("install: AWS CLI public key fingerprint pin is missing")
    if "command -v aws" not in text:
        problems.append("install: post-install aws PATH check is missing")
    if "aws --version" not in text:
        problems.append("install: post-install aws --version check is missing")
    if "unzip" not in text or "gnupg" not in text:
        problems.append("install: unzip/gnupg packages for AWS CLI are missing")
    return problems


def test_installer_installs_pinned_aws_cli_v2() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8")
    assert aws_cli_install_problems(text) == []
    assert "awscli-exe-linux-x86_64-${version}.zip" in text
    assert 'version="2.39.6"' in text


def test_installer_control_missing_aws_cli_verify() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8").replace(
        "gpg --batch --verify",
        "gpg --batch --list-keys",
    )
    assert any("PGP verify" in item for item in aws_cli_install_problems(text))


def test_installer_control_missing_aws_cli_path_check() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8").replace(
        "command -v aws",
        "command -v python3",
    )
    assert any("PATH check" in item for item in aws_cli_install_problems(text))


def test_installer_control_missing_aws_cli_version_pin() -> None:
    text = INSTALL_PATH.read_text(encoding="utf-8").replace("2.39.6", "latest")
    assert any("version pin" in item for item in aws_cli_install_problems(text))


def test_local_compose_is_unchanged_qdrant_only() -> None:
    text = LOCAL_COMPOSE.read_text(encoding="utf-8")
    assert "qdrant/qdrant:v1.19.2" in text
    assert "caddy:" not in text


@pytest.mark.parametrize(
    "value",
    [
        FAKE_HASH,
        "$2b$12$abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWX12.",
        "$2y$10$./ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvw12",
    ],
)
def test_hash_regex_accepts_bcrypt(value: str) -> None:
    assert w2a.validate_hash(value) == value


@pytest.mark.parametrize(
    "value",
    [
        "",
        "plaintext-password",
        "$2a$14$tooshort",
        "$2c$14$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
        "$2a$14$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA!",
        FAKE_HASH + "x",
    ],
)
def test_hash_regex_rejects_invalid(value: str) -> None:
    with pytest.raises(w2a.HostError, match="hash_invalid"):
        w2a.validate_hash(value)


def test_rendered_caddyfile_uses_proxy_timeout_from_deploy(tmp_path: Path) -> None:
    deploy = json.loads(DEPLOY_PATH.read_text(encoding="utf-8"))
    target = w2a.render_sample(
        repo_root=REPO_ROOT,
        out_dir=tmp_path,
        public_ipv4=SAMPLE_IP,
        password_hash=FAKE_HASH,
    )
    text = target.read_text(encoding="utf-8")
    assert f"response_header_timeout {deploy['proxy_timeout_s']}s" in text
    assert SAMPLE_IP in text
    assert FAKE_HASH in text
    assert "profile shortlived" in text
    serving = SERVING_PATH.read_text(encoding="utf-8")
    assert "request_s: 50" in serving
    assert deploy["proxy_timeout_s"] > 50


def _copy_render_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    host = repo / "infra" / "host"
    host.mkdir(parents=True)
    (repo / "config").mkdir()
    shutil.copy(CADDY_TMPL, host / "Caddyfile.tmpl")
    shutil.copy(COMPOSE_PATH, host / "compose.yaml")
    shutil.copy(DEPLOY_PATH, repo / "infra" / "deploy.json")
    shutil.copy(SERVING_PATH, repo / "config" / "serving.yaml")
    return repo


def test_proxy_timeout_control_fails_when_not_above_request_s(tmp_path: Path) -> None:
    repo = _copy_render_repo(tmp_path)
    deploy_path = repo / "infra" / "deploy.json"
    deploy = json.loads(deploy_path.read_text(encoding="utf-8"))
    deploy["proxy_timeout_s"] = 50
    deploy_path.write_text(json.dumps(deploy), encoding="utf-8")
    with pytest.raises(w2a.HostError, match="proxy_timeout_too_small"):
        w2a.render_sample(
            repo_root=repo,
            out_dir=tmp_path / "out",
            public_ipv4=SAMPLE_IP,
            password_hash=FAKE_HASH,
        )


def test_sslip_render_uses_plain_acme(tmp_path: Path) -> None:
    target = w2a.render_sample(
        repo_root=REPO_ROOT,
        out_dir=tmp_path,
        public_ipv4=SAMPLE_IP,
        password_hash=FAKE_HASH,
        tls_mode="sslip",
    )
    text = target.read_text(encoding="utf-8")
    assert "203-0-113-10.sslip.io" in text
    assert "profile shortlived" not in text
    assert "issuer acme" in text


def test_boot_writes_restricted_secret_files(tmp_path: Path) -> None:
    opt = tmp_path / "opt"
    run_dir = tmp_path / "run"
    opt.mkdir()
    (opt / "deploy.json").write_text(DEPLOY_PATH.read_text(encoding="utf-8"))
    (opt / "Caddyfile.tmpl").write_text(CADDY_TMPL.read_text(encoding="utf-8"))
    runner = FakeRunner(
        {
            w2a.ANTHROPIC_PARAM: "fake-test-key-not-real",
            w2a.PASSWORD_PARAM: FAKE_HASH,
        }
    )
    host = w2a.Host(
        opt=opt,
        run_dir=run_dir,
        runner=runner,
        public_ipv4=SAMPLE_IP,
    )
    status = host.boot()
    assert status == {"key_ok": True, "hash_ok": True}
    env_mode = host.api_env_path.stat().st_mode
    caddy_mode = host.caddyfile_path.stat().st_mode
    assert stat.S_IMODE(env_mode) == 0o600
    assert stat.S_IMODE(caddy_mode) == 0o400
    env_text = host.api_env_path.read_text(encoding="utf-8")
    assert env_text.startswith("ANTHROPIC_API_KEY=")
    assert FAKE_HASH in host.caddyfile_path.read_text(encoding="utf-8")
    printed = " ".join(" ".join(call) for call in runner.calls)
    assert "fake-test-key-not-real" not in printed
    assert FAKE_HASH not in printed


def test_boot_refuses_invalid_hash(tmp_path: Path) -> None:
    opt = tmp_path / "opt"
    run_dir = tmp_path / "run"
    opt.mkdir()
    (opt / "deploy.json").write_text(DEPLOY_PATH.read_text(encoding="utf-8"))
    (opt / "Caddyfile.tmpl").write_text(CADDY_TMPL.read_text(encoding="utf-8"))
    runner = FakeRunner(
        {
            w2a.ANTHROPIC_PARAM: "fake-test-key-not-real",
            w2a.PASSWORD_PARAM: "not-a-hash",
        }
    )
    host = w2a.Host(
        opt=opt,
        run_dir=run_dir,
        runner=runner,
        public_ipv4=SAMPLE_IP,
    )
    status = host.boot()
    assert status["hash_ok"] is False
    assert not host.caddyfile_path.exists()
    with pytest.raises(w2a.HostError, match="caddy_not_started"):
        host.caddy_only()


def test_boot_missing_hash_does_not_write_caddyfile(tmp_path: Path) -> None:
    opt = tmp_path / "opt"
    run_dir = tmp_path / "run"
    opt.mkdir()
    (opt / "deploy.json").write_text(DEPLOY_PATH.read_text(encoding="utf-8"))
    (opt / "Caddyfile.tmpl").write_text(CADDY_TMPL.read_text(encoding="utf-8"))
    runner = FakeRunner({w2a.ANTHROPIC_PARAM: "fake-test-key-not-real"})
    host = w2a.Host(
        opt=opt,
        run_dir=run_dir,
        runner=runner,
        public_ipv4=SAMPLE_IP,
    )
    status = host.boot()
    assert status["hash_ok"] is False
    assert not host.caddyfile_path.exists()


def test_install_script_is_bash() -> None:
    first = INSTALL_PATH.read_text(encoding="utf-8").splitlines()[0]
    assert first.startswith("#!")
    assert "bash" in first
    assert os.access(INSTALL_PATH, os.R_OK)
