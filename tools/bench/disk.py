"""Disk usage for the T1 benchmark (models, lexical index, Qdrant volume).

Compose stores Qdrant data in the named volume `qdrant_storage`, not in a
repository directory. Measurement uses the running container or that volume.
`make verify` stays Docker-free: callers inject a command runner in tests.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

QDRANT_CONTAINER = "way2australia-qdrant"
QDRANT_DEST = "/qdrant/storage"
VOLUME_NAME = "qdrant_storage"

Runner = Callable[[list[str]], subprocess.CompletedProcess[str]]


def default_runner(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        check=False,
    )


def disk_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(root) / name).stat().st_size
            except OSError:
                continue
    return total


def _docker(runner: Runner, *parts: str) -> subprocess.CompletedProcess[str]:
    return runner(["docker", *parts])


def _readable_bytes(path: Path) -> int | None:
    try:
        if not path.exists():
            return None
        if path.is_dir():
            next(path.iterdir(), None)
        return disk_bytes(path)
    except OSError:
        return None


def _du_in_container(runner: Runner) -> int | None:
    result = _docker(runner, "exec", QDRANT_CONTAINER, "du", "-sb", QDRANT_DEST)
    if result.returncode != 0:
        return None
    text = result.stdout.strip()
    if not text:
        return None
    first = text.split()[0]
    try:
        return int(first)
    except ValueError:
        return None


def _mountpoint_from_container(runner: Runner) -> Path | None:
    result = _docker(
        runner, "inspect", QDRANT_CONTAINER, "--format", "{{json .Mounts}}"
    )
    if result.returncode != 0:
        return None
    try:
        mounts = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(mounts, list):
        return None
    for mount in mounts:
        if not isinstance(mount, dict):
            continue
        if mount.get("Destination") != QDRANT_DEST:
            continue
        source = mount.get("Source")
        if isinstance(source, str) and source:
            return Path(source)
    return None


def _volume_names(runner: Runner) -> list[str]:
    listed = _docker(runner, "volume", "ls", "-q")
    if listed.returncode != 0:
        return [VOLUME_NAME]
    names = [line.strip() for line in listed.stdout.splitlines() if line.strip()]
    matched = [
        name
        for name in names
        if name == VOLUME_NAME or name.endswith(f"_{VOLUME_NAME}")
    ]
    return matched or [VOLUME_NAME]


def _mountpoint_from_volume(runner: Runner) -> Path | None:
    for name in _volume_names(runner):
        inspected = _docker(
            runner, "volume", "inspect", name, "--format", "{{.Mountpoint}}"
        )
        if inspected.returncode != 0:
            continue
        text = inspected.stdout.strip()
        if text:
            return Path(text)
    return None


def qdrant_disk(runner: Runner | None = None) -> dict[str, Any]:
    """Measure the Compose named volume, or record why it was not measured."""
    run = runner or default_runner
    measured = _du_in_container(run)
    if measured is not None:
        return {
            "qdrant_storage_bytes": measured,
            "qdrant_storage_source": "docker_exec",
        }
    mount = _mountpoint_from_container(run) or _mountpoint_from_volume(run)
    if mount is not None:
        walked = _readable_bytes(mount)
        if walked is not None:
            return {
                "qdrant_storage_bytes": walked,
                "qdrant_storage_source": "docker_volume_mount",
            }
        reason = (
            f"Qdrant volume mount {mount} is not readable from this process, "
            "and `docker exec` could not measure `/qdrant/storage`"
        )
    else:
        reason = (
            "Qdrant named volume `qdrant_storage` was not found. Start it with "
            "`docker compose up -d qdrant` before the load phase"
        )
    return {
        "qdrant_storage_bytes": None,
        "qdrant_storage_source": "unmeasured",
        "qdrant_storage_unmeasured_reason": reason,
    }


def disk_usage(repo_root: Path, runner: Runner | None = None) -> dict[str, Any]:
    hf_home = Path(
        os.environ.get("HF_HOME", str(Path.home() / ".cache" / "huggingface"))
    )
    lexical = Path(
        os.environ.get("W2A_LEXICAL_INDEX_DIR", str(repo_root / ".local" / "lexical"))
    )
    payload: dict[str, Any] = {
        "hf_home_bytes": disk_bytes(hf_home),
        "lexical_bytes": disk_bytes(lexical),
    }
    payload.update(qdrant_disk(runner))
    return payload
