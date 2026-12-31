"""Content check for the repository and the image (Spec 018 R3, design §3).

Rules live in `content_rules.json`. The check reads file paths and the
knowledge manifest only; it never inspects prose.

    python tools/deploy/check_content.py              # repository (git ls-files)
    python tools/deploy/check_content.py --image-root DIR   # exported /app

Exit codes: 0 clean, 1 violations, 2 the check could not run.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path, PurePosixPath
from typing import Any, NamedTuple

REPO_ROOT = Path(__file__).resolve().parents[2]
RULES_PATH = Path(__file__).resolve().with_name("content_rules.json")

EXIT_OK = 0
EXIT_VIOLATIONS = 1
EXIT_ERROR = 2


class ContentCheckError(Exception):
    """The check itself could not run (rules, manifest or file listing)."""


class Violation(NamedTuple):
    rule: str
    path: str
    reason: str

    def __str__(self) -> str:
        return f"{self.rule} {self.path}: {self.reason}"


def load_rules(path: Path = RULES_PATH) -> dict[str, Any]:
    try:
        rules = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ContentCheckError(
            f"cannot read content rules ({type(error).__name__})"
        ) from None
    if not isinstance(rules, dict) or rules.get("schema_version") != "1.0":
        raise ContentCheckError("content rules must be schema 1.0")
    for section in ("sources", "knowledge", "file_types", "names", "image"):
        if not isinstance(rules.get(section), dict):
            raise ContentCheckError(f"content rules lack '{section}'")
    return rules


def repository_files(repo_root: Path) -> list[str]:
    """Tracked files plus new files git does not ignore."""
    try:
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=repo_root,
            capture_output=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        raise ContentCheckError(
            f"git ls-files failed ({type(error).__name__})"
        ) from None
    return sorted({os.fsdecode(name) for name in listed.split(b"\0") if name})


def tree_files(root: Path) -> list[str]:
    """Every file and symlink under `root`, without following symlinks."""
    if not root.is_dir():
        raise ContentCheckError("image root is not a directory")
    found: list[str] = []
    for directory, subdirectories, files in os.walk(root):
        base = Path(directory)
        links = [name for name in subdirectories if (base / name).is_symlink()]
        for name in (*files, *links):
            found.append((base / name).relative_to(root).as_posix())
    return sorted(found)


def approved_documents(root: Path, rules: dict[str, Any]) -> set[str]:
    """Paths the manifest lists as approved and public."""
    knowledge = rules["knowledge"]
    try:
        lines = (root / knowledge["manifest"]).read_text("utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise ContentCheckError(
            f"cannot read the knowledge manifest ({type(error).__name__})"
        ) from None
    approved: set[str] = set()
    refused: set[str] = set()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            raise ContentCheckError(f"manifest line {number} is not JSON") from None
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ContentCheckError(f"manifest line {number} has no path")
        if (
            record.get("approval_status") == knowledge["approval_status"]
            and record.get("access_scope") == knowledge["access_scope"]
        ):
            approved.add(record["path"])
        else:
            refused.add(record["path"])
    return approved - refused


def _under(path: str, directory: str) -> bool:
    return path == directory or path.startswith(directory + "/")


def _is_empty_file(root: Path, path: str) -> bool:
    target = root / path
    return not target.is_symlink() and target.is_file() and target.stat().st_size == 0


def _name_pattern(rules: dict[str, Any]) -> re.Pattern[str]:
    names = rules["names"]
    separators = "|".join(re.escape(s) for s in names["separators"])
    terms = [
        f"(?:{separators})".join(re.escape(part) for part in term.lower().split("-"))
        for term in names["excluded_terms"]
    ]
    return re.compile("|".join(terms))


def check_files(
    root: Path,
    files: Iterable[str],
    rules: dict[str, Any],
    *,
    image: bool = False,
) -> list[Violation]:
    """Apply C1-C4 (and, for the image, the top-level allow-list)."""
    sources = rules["sources"]
    knowledge = rules["knowledge"]
    approved = approved_documents(root, rules)
    allowed_sources = set(sources["allowed_files"])
    allowed_knowledge = set(
        knowledge["image_allowed_files" if image else "allowed_files"]
    )
    placeholders = set(knowledge["public_placeholders"])
    excluded_types = {e.lower() for e in rules["file_types"]["excluded_extensions"]}
    code_types = {e.lower() for e in rules["names"]["code_extensions"]}
    top_level = set(rules["image"]["top_level"])
    pattern = _name_pattern(rules)

    violations: list[Violation] = []
    for path in sorted(set(files)):
        pure = PurePosixPath(path)
        suffix = pure.suffix.lower()

        if image and pure.parts[0] not in top_level:
            violations.append(
                Violation("image", path, "top-level path is not allowed in /app")
            )
        if image and (root / path).is_symlink():
            violations.append(Violation("image", path, "symlink in /app"))

        if _under(path, sources["root"]) and path not in allowed_sources:
            if not (
                pure.name == sources["placeholder_name"] and _is_empty_file(root, path)
            ):
                violations.append(
                    Violation("C1", path, "file under sources/ is not approved")
                )

        if _under(path, knowledge["public_root"]):
            if path not in approved and not (
                path in placeholders and _is_empty_file(root, path)
            ):
                violations.append(
                    Violation(
                        "C2", path, "not an approved public document in the manifest"
                    )
                )
        elif _under(path, knowledge["root"]) and path not in allowed_knowledge:
            violations.append(
                Violation("C2", path, "knowledge file is not on the allow-list")
            )

        if suffix in excluded_types:
            violations.append(Violation("C3", path, f"excluded file type {suffix}"))

        if path not in approved and suffix not in code_types:
            match = pattern.search(path.lower())
            if match:
                violations.append(
                    Violation("C4", path, f"excluded name '{match.group(0)}'")
                )
    return violations


def check_repository(repo_root: Path, rules: dict[str, Any]) -> list[Violation]:
    return check_files(repo_root, repository_files(repo_root), rules)


def check_image_root(root: Path, rules: dict[str, Any]) -> list[Violation]:
    violations = check_files(root, tree_files(root), rules, image=True)
    allowed = set(rules["image"]["top_level"])
    reported = {PurePosixPath(v.path).parts[0] for v in violations}
    for entry in sorted(root.iterdir()):
        if entry.name not in allowed and entry.name not in reported:
            violations.append(
                Violation("image", entry.name, "top-level path is not allowed in /app")
            )
    return violations


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check content boundaries.")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--rules", type=Path, default=RULES_PATH)
    parser.add_argument(
        "--image-root",
        type=Path,
        default=None,
        help="check an exported /app directory instead of the git working tree",
    )
    args = parser.parse_args(argv)
    try:
        rules = load_rules(args.rules)
        if args.image_root is not None:
            violations = check_image_root(args.image_root, rules)
        else:
            violations = check_repository(args.repo_root, rules)
    except ContentCheckError as error:
        print(f"ERROR check-content: {error}", file=sys.stderr)
        return EXIT_ERROR
    for violation in violations:
        print(f"FAIL {violation}", file=sys.stderr)
    if violations:
        print(f"check-content: {len(violations)} violation(s)", file=sys.stderr)
        return EXIT_VIOLATIONS
    print("check-content: OK")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
