"""Check a built API image (Spec 018 R2, R3; design §2).

    make image-check [IMAGE=<tag>]

Exports the image filesystem, checks it and the image configuration, applies
the content rules to `/app`, and loads configuration and prompts inside a
container without network. Exit 0 pass, 1 violations, 2 the check could not run.
"""

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Iterable, Sequence
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import IO, Any, NamedTuple

import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
PROBE = HERE / "image_probe.py"
PROBE_MARKER = "W2A_PROBE "

UID = 10001
SITE_PACKAGES = "opt/venv/lib/python3.12/site-packages"
EXPECTED_CMD = (
    "uvicorn way2australia_api.main:app --host 0.0.0.0 --port 8000 --workers 1 "
    "--no-proxy-headers --no-access-log --timeout-graceful-shutdown 20"
).split()
EXPECTED_ENV = {"REPO_ROOT": "/app", "HF_HOME": "/models", "HF_HUB_OFFLINE": "1"}
FORBIDDEN_ENV = re.compile(
    r"API_KEY|SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|^AWS_|^W2A_API_FAKE$"
)

MANIFEST = "knowledge/manifest/document_manifest.jsonl"
REGISTRY = "config/prompts/registry.yaml"
REQUIRED_APP_FILES = (
    "config/ingestion.yaml",
    "config/retrieval.yaml",
    "config/generation.yaml",
    "config/serving.yaml",
    "config/language_registry.json",
    REGISTRY,
    MANIFEST,
    "knowledge/schemas/document_metadata.schema.json",
)
REQUIRED_CODE = (
    "way2australia_api/main.py",
    "way2australia_core/__init__.py",
    "way2australia_rag/serving/deploy_tools.py",
    "way2australia_rag/ingestion/cli.py",
    "way2australia_rag/lexical/cli.py",
)
REQUIRED_PROBES = (
    "torch",
    "sentence_transformers",
    "anthropic",
    "tzdata",
    "way2australia_api.main",
    "way2australia_rag.serving.deploy_tools",
    "way2australia_rag.ingestion.cli",
    "way2australia_rag.lexical.cli",
    "config",
    "prompts",
    "languages",
    "knowledge",
)

EXCLUDED_DIRS = ("evaluation", "tests", "sources", "experiments", "docs")
EXCLUDED_FILES = (
    "staff_only_canary.md",
    "poisoned_public_document.md",
    "owner_approved_faq_and_guidelines.md",
    "website_snapshot_extracted.txt",
)
# Places a build could have left repository files outside /app.
STRAY_ROOTS = ("src", "build", "opt", "srv", "home", "root", "tmp", "workspace")
WEIGHT_SUFFIXES = (".safetensors", ".ckpt", ".gguf", ".onnx", ".onnx_data")
WEIGHT_NAMES = re.compile(
    r"(pytorch_model|tf_model|flax_model|model|adapter_model|colbert_linear"
    r"|sparse_linear)[\w.-]*\.(bin|pt|pth|h5|msgpack)"
)
LARGE_WEIGHT_BYTES = 50 * 1024 * 1024
PACKAGE_SAMPLE_BYTES = 1024 * 1024
GPU_PACKAGE = re.compile(r"^(nvidia|cuda|cupy|triton|pytorch[-_]triton)")
GPU_LIBRARY = re.compile(r"^lib(cuda|cublas|cudnn|cudart|nccl|nvrtc|torch_cuda)")


class ImageCheckError(Exception):
    """The check itself could not run."""


class Entry(NamedTuple):
    path: str
    kind: str  # "file", "dir" or "link"
    uid: int
    mode: int
    size: int


def _load_content() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "deploy_check_content", HERE / "check_content.py"
    )
    if spec is None or spec.loader is None:
        raise ImageCheckError("cannot load check_content.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_export(stream: IO[bytes], app_root: Path) -> list[Entry]:
    """List every exported entry and copy `/app` into `app_root`."""
    entries: list[Entry] = []
    app_root.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for member in archive:
            path = member.name.removeprefix("./").strip("/")
            if not path or path == ".":
                continue
            kind = "dir" if member.isdir() else "file" if member.isreg() else "link"
            entries.append(Entry(path, kind, member.uid, member.mode, member.size))
            if not path.startswith("app/"):
                continue
            relative = PurePosixPath(path.removeprefix("app/"))
            if ".." in relative.parts or relative.is_absolute():
                raise ImageCheckError("unsafe path in the exported image")
            target = app_root / relative
            if kind == "dir":
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if kind == "link":
                # Kept as a dangling link so the content check reports it.
                target.symlink_to("/nonexistent-w2a-link")
                continue
            source = archive.extractfile(member)
            if source is None:
                raise ImageCheckError(f"cannot read {path}")
            target.write_bytes(source.read())
    return entries


def check_metadata(metadata: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    config = metadata.get("Config") or {}
    platform = f"{metadata.get('Os')}/{metadata.get('Architecture')}"
    if platform != "linux/amd64":
        problems.append(f"platform is {platform}, expected linux/amd64")
    if str(config.get("User") or "").split(":")[0] != str(UID):
        problems.append(f"user is {config.get('User')!r}, expected {UID}")
    if config.get("Entrypoint"):
        problems.append("an entrypoint is set; expected only CMD")
    if config.get("Cmd") != EXPECTED_CMD:
        problems.append(f"command differs from the design: {config.get('Cmd')}")
    if config.get("WorkingDir") != "/app":
        problems.append("working directory is not /app")
    env = {
        name: value
        for name, _, value in (i.partition("=") for i in config.get("Env") or [])
    }
    for name, value in EXPECTED_ENV.items():
        if env.get(name) != value:
            problems.append(f"{name} is not {value}")
    for name in sorted(env):
        if FORBIDDEN_ENV.search(name.upper()):
            problems.append(f"forbidden environment variable {name}")
    return problems


def required_app_files(repo_root: Path) -> list[str]:
    """Fixed files plus every listed prompt file and manifest document."""
    try:
        registry = yaml.safe_load((repo_root / REGISTRY).read_text("utf-8"))
        prompts = [
            f"config/prompts/{name}"
            for entry in registry["versions"]
            for name in entry["files"]
        ]
        documents = [
            json.loads(line)["path"]
            for line in (repo_root / MANIFEST).read_text("utf-8").splitlines()
            if line.strip()
        ]
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as error:
        raise ImageCheckError(
            f"cannot list required files ({type(error).__name__})"
        ) from None
    return [*REQUIRED_APP_FILES, *prompts, *documents]


def _is_env_file(name: str) -> bool:
    return name == ".env" or name.startswith(".env.") or name.endswith(".env")


def _is_weights(entry: Entry, parts: tuple[str, ...]) -> bool:
    name = parts[-1].lower()
    if any(p.startswith("models--") for p in parts) or ".cache/huggingface" in (
        entry.path
    ):
        return True
    if parts[0] == "models" and len(parts) > 1:
        return True
    if entry.kind != "file":
        return False
    # Dependencies may ship tiny sample files; real weights are far larger.
    if "site-packages" in parts and entry.size < PACKAGE_SAMPLE_BYTES:
        return False
    if name.endswith(WEIGHT_SUFFIXES) or WEIGHT_NAMES.fullmatch(name):
        return True
    return name.endswith((".bin", ".pt", ".pth")) and entry.size > LARGE_WEIGHT_BYTES


def _is_excluded(parts: tuple[str, ...]) -> bool:
    if ".git" in parts or parts[-1] in EXCLUDED_FILES:
        return True
    if parts[0] in EXCLUDED_DIRS:
        return True
    if parts[0] == "app" and any(p in EXCLUDED_DIRS for p in parts[1:2]):
        return True
    if parts[0] in STRAY_ROOTS and "site-packages" not in parts:
        return any(p in EXCLUDED_DIRS for p in parts[1:])
    return False


def _is_gpu(parts: tuple[str, ...]) -> bool:
    if "site-packages" in parts:
        index = parts.index("site-packages") + 1
        if index < len(parts) and GPU_PACKAGE.match(parts[index].lower()):
            return True
    if "/".join(parts[:3]).startswith("usr/local/cuda"):
        return True
    return bool(GPU_LIBRARY.match(parts[-1].lower()))


def check_filesystem(entries: Iterable[Entry], required: Iterable[str]) -> list[str]:
    problems: list[str] = []
    files: set[str] = set()
    reported: set[str] = set()

    def once(key: str, message: str) -> None:
        if key not in reported:
            reported.add(key)
            problems.append(message)

    for entry in entries:
        parts = tuple(entry.path.split("/"))
        if entry.kind == "file":
            files.add(entry.path)
        if _is_excluded(parts):
            once("x" + "/".join(parts[:2]), f"excluded path /{entry.path}")
        if _is_env_file(parts[-1].lower()):
            problems.append(f"environment file /{entry.path}")
        if _is_weights(entry, parts):
            once("w" + "/".join(parts[:3]), f"model weights /{entry.path}")
        if _is_gpu(parts):
            once("g" + "/".join(parts[:6]), f"CUDA or NVIDIA file /{entry.path}")
        if parts[0] == "app" and entry.kind != "link":
            if entry.uid != 0 or entry.mode & 0o022:
                problems.append(f"/{entry.path} is not root-owned and read-only")
        if entry.path == "var/lib/way2australia" and entry.uid == UID:
            problems.append("/var/lib/way2australia must come from a host mount")

    for name in required:
        if f"app/{name}" not in files:
            problems.append(f"missing /app/{name}")
    for name in REQUIRED_CODE:
        if f"{SITE_PACKAGES}/{name}" not in files:
            problems.append(f"missing installed module {name}")
    return problems


def check_probe(report: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    if report.get("uid") != UID:
        problems.append(f"container runs as uid {report.get('uid')}")
    if report.get("app_writable") is not False:
        problems.append("/app is writable inside the container")
    if report.get("uvicorn") is not True:
        problems.append("uvicorn is not on PATH")
    if report.get("torch_cuda", "unknown") is not None:
        problems.append(f"torch.version.cuda is {report.get('torch_cuda')!r}")
    if not str(report.get("torch_version") or "").endswith("+cpu"):
        problems.append(f"torch {report.get('torch_version')!r} is not a CPU build")
    for package in report.get("packages") or []:
        if GPU_PACKAGE.match(package):
            problems.append(f"CUDA or NVIDIA package {package}")
    loaded = report.get("loaded") or {}
    for name in REQUIRED_PROBES:
        outcome = loaded.get(name, "not checked")
        if outcome != "ok":
            problems.append(f"{name} failed in the container: {outcome}")
    return problems


def _docker(*args: str, stdin: str | None = None) -> str:
    try:
        result = subprocess.run(
            ["docker", *args], input=stdin, capture_output=True, text=True
        )
    except OSError as error:
        raise ImageCheckError(f"cannot run docker ({type(error).__name__})") from None
    if result.returncode != 0:
        raise ImageCheckError(
            f"docker {args[0]} failed: {result.stderr.strip()[-500:]}"
        )
    return result.stdout


def export_image(image: str, app_root: Path) -> list[Entry]:
    container = _docker("create", "--platform", "linux/amd64", image).strip()
    try:
        with subprocess.Popen(
            ["docker", "export", container], stdout=subprocess.PIPE
        ) as process:
            assert process.stdout is not None
            try:
                entries = read_export(process.stdout, app_root)
            except tarfile.TarError as error:
                raise ImageCheckError(
                    f"cannot read the export ({type(error).__name__})"
                ) from None
            process.stdout.read()
        if process.returncode != 0:
            raise ImageCheckError("docker export failed")
        return entries
    finally:
        _docker("rm", "-f", container)


def run_probe(image: str) -> dict[str, Any]:
    output = _docker(
        "run",
        "--rm",
        "-i",
        "--platform",
        "linux/amd64",
        "--network",
        "none",
        image,
        "python",
        "-",
        stdin=PROBE.read_text(encoding="utf-8"),
    )
    for line in output.splitlines():
        if line.startswith(PROBE_MARKER):
            return json.loads(line.removeprefix(PROBE_MARKER))
    raise ImageCheckError("the container probe printed no result")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a built API image.")
    parser.add_argument("--image", default="w2a-api:local")
    args = parser.parse_args(argv)
    content = _load_content()
    try:
        metadata = json.loads(_docker("image", "inspect", args.image))[0]
        problems = check_metadata(metadata)
        with tempfile.TemporaryDirectory(prefix="w2a-image-") as scratch:
            app_root = Path(scratch) / "app"
            entries = export_image(args.image, app_root)
            problems += check_filesystem(entries, required_app_files(REPO_ROOT))
            try:
                found = content.check_image_root(app_root, content.load_rules())
                problems += [f"content {violation}" for violation in found]
            except content.ContentCheckError as error:
                problems.append(f"content check: {error}")
        report = run_probe(args.image)
        problems += check_probe(report)
    except ImageCheckError as error:
        print(f"ERROR image-check: {error}", file=sys.stderr)
        return 2
    size = sum(e.size for e in entries if e.kind == "file")
    print(f"image: {args.image}")
    print(
        f"size: {size / 1e6:.0f} MB exported ({metadata.get('Size', 0) / 1e6:.0f} "
        "MB reported by docker)"
    )
    print(f"torch: {report.get('torch_version')} (cuda: {report.get('torch_cuda')})")
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    if problems:
        print(f"image-check: FAIL ({len(problems)} problem(s))", file=sys.stderr)
        return 1
    print("image-check: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
