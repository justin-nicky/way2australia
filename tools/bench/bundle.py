"""Pack the working tree for the T1 EC2 upload (Spec 018 design §1).

Includes tracked files and new non-ignored files. Writes
`experiments/results/tmp/w2a-bench-bundle.tar.gz`.
"""

from __future__ import annotations

import subprocess
import tarfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT = REPO_ROOT / "experiments" / "results" / "tmp" / "w2a-bench-bundle.tar.gz"


def working_tree_files(repo_root: Path) -> list[str]:
    listed = subprocess.check_output(
        ["git", "ls-files", "-co", "--exclude-standard"],
        cwd=repo_root,
        text=True,
    )
    paths = []
    for line in listed.splitlines():
        relative = line.strip()
        if not relative:
            continue
        path = repo_root / relative
        if path.is_file():
            paths.append(relative)
    return paths


def write_bundle(repo_root: Path, output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    files = working_tree_files(repo_root)
    with tarfile.open(output, "w:gz") as archive:
        for relative in files:
            archive.add(repo_root / relative, arcname=relative)
    return output


def main() -> int:
    path = write_bundle(REPO_ROOT, OUTPUT)
    print(path.relative_to(REPO_ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
