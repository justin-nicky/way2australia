"""T1 Qdrant disk measurement (Spec 018 R1, round 2 F2)."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType

DISK_PATH = Path(__file__).resolve().parents[2] / "tools" / "bench" / "disk.py"


def _load_disk() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bench_disk", DISK_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/bench/disk.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


disk = _load_disk()


def _completed(
    args: list[str], returncode: int, stdout: str = "", stderr: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args, returncode, stdout, stderr)


def test_qdrant_bytes_come_from_container_du() -> None:
    def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["docker", "exec", "way2australia-qdrant"]:
            return _completed(args, 0, "4096\t/qdrant/storage\n")
        return _completed(args, 1, stderr="unexpected")

    measured = disk.qdrant_disk(runner)
    assert measured["qdrant_storage_bytes"] == 4096
    assert measured["qdrant_storage_source"] == "docker_exec"
    assert "qdrant_storage_unmeasured_reason" not in measured


def test_qdrant_bytes_from_volume_mount_when_exec_fails(tmp_path: Path) -> None:
    storage = tmp_path / "volume"
    storage.mkdir()
    (storage / "index.bin").write_bytes(b"abcd")

    def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[1] == "exec":
            return _completed(args, 1, stderr="no container")
        if args[1] == "inspect":
            payload = (
                '[{"Destination": "/qdrant/storage", "Source": "' + str(storage) + '"}]'
            )
            return _completed(args, 0, payload)
        return _completed(args, 1)

    measured = disk.qdrant_disk(runner)
    assert measured["qdrant_storage_bytes"] == 4
    assert measured["qdrant_storage_source"] == "docker_volume_mount"


def test_repo_qdrant_storage_directory_is_ignored(tmp_path: Path) -> None:
    decoy = tmp_path / "qdrant_storage"
    decoy.mkdir()
    (decoy / "not-the-volume.bin").write_bytes(b"x" * 100)

    def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        return _completed(args, 1, stderr="docker missing")

    usage = disk.disk_usage(tmp_path, runner)
    assert usage["qdrant_storage_bytes"] is None
    assert usage["qdrant_storage_source"] == "unmeasured"
    assert "qdrant_storage" in usage["qdrant_storage_unmeasured_reason"]
    assert usage["qdrant_storage_bytes"] != 100


def test_unmeasured_when_volume_mount_is_unreadable(tmp_path: Path) -> None:
    missing = tmp_path / "no-such-mount"

    def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[1] == "exec":
            return _completed(args, 1)
        if args[1] == "inspect":
            payload = (
                '[{"Destination": "/qdrant/storage", "Source": "' + str(missing) + '"}]'
            )
            return _completed(args, 0, payload)
        return _completed(args, 1)

    measured = disk.qdrant_disk(runner)
    assert measured["qdrant_storage_bytes"] is None
    assert measured["qdrant_storage_source"] == "unmeasured"
    assert "not readable" in measured["qdrant_storage_unmeasured_reason"]
