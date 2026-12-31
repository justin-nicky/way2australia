"""Run terraform fmt and validate in a pinned container (Spec 018 R4).

    make infra-check

Needs Docker and network for provider download. Not part of ``make verify``.
Exit 0 pass, 1 check failed, 2 the check could not run.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TF_DIR = REPO_ROOT / "infra" / "terraform"
IMAGE = "hashicorp/terraform:1.11.4"
EXIT_OK = 0
EXIT_FAIL = 1
EXIT_ERROR = 2


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, check=False, text=True)


def docker_base() -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{REPO_ROOT}:/repo",
        "-w",
        "/repo/infra/terraform",
        IMAGE,
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    if not TF_DIR.is_dir():
        print("infra-check: infra/terraform is missing", file=sys.stderr)
        return EXIT_ERROR
    try:
        fmt = _run([*docker_base(), "fmt", "-check", "-recursive"])
        if fmt.returncode != 0:
            return EXIT_FAIL
        init = _run([*docker_base(), "init", "-backend=false", "-input=false"])
        if init.returncode != 0:
            return EXIT_FAIL
        validate = _run([*docker_base(), "validate"])
        if validate.returncode != 0:
            return EXIT_FAIL
    except FileNotFoundError:
        print("infra-check: docker is not installed", file=sys.stderr)
        return EXIT_ERROR
    print("infra-check: PASS")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
