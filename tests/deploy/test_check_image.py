"""Image check rules and the Dockerfile contract, without Docker (Spec 018 R2)."""

import copy
import importlib.util
import io
import json
import re
import tarfile
import tomllib
import zoneinfo
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = (REPO_ROOT / "infra/image/Dockerfile").read_text(encoding="utf-8")


def _load(name: str = "check_image") -> ModuleType:
    path = REPO_ROOT / "tools" / "deploy" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"deploy_{name}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load tools/deploy/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


image = _load()
SITE = image.SITE_PACKAGES
REQUIRED = ["config/serving.yaml"]


def _file(path: str, uid: int = 0, mode: int = 0o644, size: int = 10) -> Any:
    return image.Entry(path, "file", uid, mode, size)


def _clean() -> list[Any]:
    return [
        image.Entry("app", "dir", 0, 0o755, 0),
        _file("app/config/serving.yaml"),
        *(_file(f"{SITE}/{name}") for name in image.REQUIRED_CODE),
        _file(f"{SITE}/torch/cuda/__init__.py"),
        _file(f"{SITE}/way2australia_rag/evaluation/cli.py"),
        _file(f"{SITE}/numpy/tests/test_x.py"),
        _file(f"{SITE}/distutils-precedence.pth"),
        _file("usr/share/doc/base-files/copyright"),
        _file("etc/ssl/certs/ca-certificates.crt"),
    ]


METADATA: dict[str, Any] = {
    "Os": "linux",
    "Architecture": "amd64",
    "Config": {
        "User": "10001:10001",
        "Cmd": image.EXPECTED_CMD,
        "Entrypoint": None,
        "WorkingDir": "/app",
        "Env": [
            "PATH=/usr/bin",
            "GPG_KEY=ABC",
            "REPO_ROOT=/app",
            "HF_HOME=/models",
            "HF_HUB_OFFLINE=1",
        ],
    },
}

REPORT: dict[str, Any] = {
    "uid": 10001,
    "app_writable": False,
    "uvicorn": True,
    "packages": ["torch", "anthropic"],
    "torch_version": "2.14.1+cpu",
    "torch_cuda": None,
    "loaded": dict.fromkeys(image.REQUIRED_PROBES, "ok"),
}


def test_clean_image_passes() -> None:
    assert image.check_metadata(METADATA) == []
    assert image.check_filesystem(_clean(), REQUIRED) == []
    assert image.check_probe(REPORT) == []


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("User", ""),
        ("User", "0"),
        ("Entrypoint", ["sh"]),
        ("Cmd", [a for a in image.EXPECTED_CMD if a != "--no-proxy-headers"]),
        ("WorkingDir", "/"),
        ("Env", ["REPO_ROOT=/app", "HF_HOME=/models"]),
        ("Env", [*METADATA["Config"]["Env"], "ANTHROPIC_API_KEY=fake"]),
        ("Env", [*METADATA["Config"]["Env"], "W2A_API_FAKE=1"]),
    ],
)
def test_metadata_violation_fails(key: str, value: Any) -> None:
    metadata = copy.deepcopy(METADATA)
    metadata["Config"][key] = value
    assert image.check_metadata(metadata)


def test_other_architecture_fails() -> None:
    assert image.check_metadata({**METADATA, "Architecture": "arm64"})


@pytest.mark.parametrize(
    "path",
    [
        "app/evaluation/cases.jsonl",
        "app/tests/test_x.py",
        "app/sources/raw/x.md",
        "app/experiments/x.json",
        "app/docs/x.md",
        "app/.git/HEAD",
        "srv/.git/config",
        "tests/x.py",
        "src/evaluation/cases.jsonl",
        "opt/data/staff_only_canary.md",
        "app/config/.env",
        "root/.env.production",
        "etc/w2a/api.env",
        "models/hub/anything",
        "tmp/.cache/huggingface/hub/x",
        "opt/models--BAAI--bge-m3/snapshots/x/config.json",
        "opt/model.safetensors",
        "opt/pytorch_model.bin",
        "opt/export.onnx",
        f"{SITE}/nvidia/cublas/lib/libx.so",
        f"{SITE}/nvidia_cublas_cu12-12.0.dist-info/METADATA",
        f"{SITE}/cuda_bindings/__init__.py",
        f"{SITE}/torch/lib/libtorch_cuda.so",
        "usr/lib/libcudart.so.12",
        "usr/local/cuda-12.4/version.json",
    ],
)
def test_forbidden_file_fails(path: str) -> None:
    assert len(image.check_filesystem([*_clean(), _file(path)], REQUIRED)) == 1


def test_large_binary_counts_as_weights() -> None:
    big = _file("opt/weights.bin", size=image.LARGE_WEIGHT_BYTES + 1)
    assert image.check_filesystem([*_clean(), big], REQUIRED)
    hidden = _file(f"{SITE}/pkg/model.safetensors", size=image.PACKAGE_SAMPLE_BYTES)
    assert image.check_filesystem([*_clean(), hidden], REQUIRED)


@pytest.mark.parametrize(
    "entry",
    [
        _file("app/config/a.yaml", uid=10001),
        _file("app/config/a.yaml", mode=0o666),
        image.Entry("var/lib/way2australia", "dir", 10001, 0o755, 0),
    ],
)
def test_ownership_violation_fails(entry: Any) -> None:
    assert image.check_filesystem([*_clean(), entry], REQUIRED)


def test_missing_files_fail() -> None:
    assert image.check_filesystem(_clean(), [*REQUIRED, "config/x.yaml"]) == [
        "missing /app/config/x.yaml"
    ]
    assert image.check_filesystem(_clean()[:2], REQUIRED)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("uid", 0),
        ("app_writable", True),
        ("uvicorn", False),
        ("torch_cuda", "12.4"),
        ("torch_version", "2.14.1"),
        ("packages", ["nvidia-cublas-cu12"]),
        ("loaded", {**REPORT["loaded"], "prompts": "PromptConfigurationError"}),
        ("loaded", {}),
    ],
)
def test_probe_violation_fails(key: str, value: Any) -> None:
    assert image.check_probe({**REPORT, key: value})


def test_empty_probe_fails() -> None:
    assert image.check_probe({})


def test_required_files_cover_prompts_and_documents() -> None:
    required = image.required_app_files(REPO_ROOT)
    assert "config/language_registry.json" in required
    assert "config/prompts/answer/v1/system.md" in required
    assert "knowledge/public/business/business_006_mock_assessments.md" in required
    assert all((REPO_ROOT / name).is_file() for name in required)


def _tar(*members: tuple[str, bytes | None]) -> io.BytesIO:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, data in members:
            info = tarfile.TarInfo(name)
            if data is None:
                info.type = tarfile.SYMTYPE
                info.linkname = "/etc/passwd"
                archive.addfile(info)
            else:
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
    buffer.seek(0)
    return buffer


def test_export_copies_only_app(tmp_path: Path) -> None:
    stream = _tar(
        ("etc/hosts", b"x"), ("app/config/a.yaml", b"a: 1"), ("app/config/link", None)
    )
    entries = image.read_export(stream, tmp_path / "app")
    assert [e.path for e in entries] == [
        "etc/hosts",
        "app/config/a.yaml",
        "app/config/link",
    ]
    assert (tmp_path / "app/config/a.yaml").read_bytes() == b"a: 1"
    assert (tmp_path / "app/config/link").is_symlink()
    assert not (tmp_path / "etc").exists()


def test_export_refuses_traversal(tmp_path: Path) -> None:
    with pytest.raises(image.ImageCheckError):
        image.read_export(_tar(("app/../escape", b"x")), tmp_path / "app")


def test_probe_loads_the_repository_configuration(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    probe = _load("image_probe")
    assert probe.MARKER == image.PROBE_MARKER
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("REPO_ROOT", str(REPO_ROOT))
    for name in ("SERVING_CONFIG", "APP_ENV", "W2A_TENANT_ID"):
        monkeypatch.delenv(name, raising=False)
    # Keep the host run model-free and leave the zone search path alone.
    stub = SimpleNamespace(import_module=lambda _name: ModuleType("stub"))
    monkeypatch.setattr(probe, "importlib", stub)
    zones = SimpleNamespace(reset_tzpath=lambda to: None, ZoneInfo=zoneinfo.ZoneInfo)
    monkeypatch.setattr(probe, "zoneinfo", zones)
    loaded = probe.probe()["loaded"]
    assert set(loaded) == set(image.REQUIRED_PROBES)
    for name in ("config", "prompts", "languages", "knowledge"):
        assert loaded[name] == "ok"

    monkeypatch.setenv("REPO_ROOT", str(tmp_path))
    loaded = probe.probe()["loaded"]
    for name in ("config", "prompts", "languages", "knowledge"):
        assert loaded[name] != "ok"


# --- Dockerfile and .dockerignore -------------------------------------------


def test_dockerfile_matches_the_design() -> None:
    assert re.search(r"python:3\.12-slim-bookworm@sha256:[0-9a-f]{64}\b", DOCKERFILE)
    assert len(re.findall(r"^FROM ", DOCKERFILE, re.MULTILINE)) == 2
    flat = re.sub(r"\\\n\s*", "", DOCKERFILE)
    assert (
        "RUN uv sync --locked --no-dev --no-editable --package way2australia-api "
        "--extra bge-m3 --extra reranker --extra anthropic\n"
    ) in flat
    assert "USER 10001:10001" in DOCKERFILE
    assert "ENTRYPOINT" not in DOCKERFILE
    for name, value in image.EXPECTED_ENV.items():
        assert f"{name}={value}" in DOCKERFILE
    command = re.search(r"^CMD (.*)$", DOCKERFILE, re.MULTILINE)
    assert command is not None
    assert json.loads(command.group(1)) == image.EXPECTED_CMD
    assert "--no-proxy-headers" in image.EXPECTED_CMD


def test_api_package_forwards_the_image_extras() -> None:
    project = tomllib.loads((REPO_ROOT / "apps/api/pyproject.toml").read_text())
    extras = project["project"]["optional-dependencies"]
    for name in ("bge-m3", "reranker", "anthropic"):
        assert extras[name] == [f"way2australia-rag[{name}]"]


def test_dockerignore_allows_only_the_designed_paths() -> None:
    lines = [
        line
        for line in (REPO_ROOT / ".dockerignore").read_text().splitlines()
        if line and not line.startswith("#")
    ]
    assert lines[0] == "*"
    workspace = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())
    members = workspace["tool"]["uv"]["workspace"]["members"]
    expected = {
        "pyproject.toml",
        "uv.lock",
        "config",
        "knowledge/public",
        "knowledge/manifest/document_manifest.jsonl",
        "knowledge/schemas/document_metadata.schema.json",
        *(f"{m}/pyproject.toml" for m in members),
        *(f"{m}/src" for m in members),
    }
    assert {line[1:] for line in lines if line.startswith("!")} == expected
    assert "**/.env" in lines
