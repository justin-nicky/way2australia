"""Content check rules C1-C4, each with a failing control (Spec 018 R3)."""

import importlib.util
import json
import re
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "knowledge/manifest/document_manifest.jsonl"
APPROVED = "knowledge/public/business/business_006_mock_assessments.md"


def _load() -> ModuleType:
    path = REPO_ROOT / "tools" / "deploy" / "check_content.py"
    spec = importlib.util.spec_from_file_location("deploy_check_content", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/deploy/check_content.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


content = _load()
RULES = content.load_rules()


def _write(root: Path, path: str, text: str = "text") -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _manifest(root: Path, *records: dict[str, str]) -> None:
    _write(root, MANIFEST, "".join(json.dumps(r) + "\n" for r in records))


def _record(path: str, status: str = "approved", scope: str = "public") -> dict:
    return {"path": path, "approval_status": status, "access_scope": scope}


@pytest.fixture
def root(tmp_path: Path) -> Path:
    _manifest(tmp_path, _record(APPROVED))
    _write(tmp_path, APPROVED, "Mock tests, the mock-pool and the answer key.")
    return tmp_path


def _rules_hit(root: Path, *files: str, image: bool = False) -> list[str]:
    found = content.check_files(root, [MANIFEST, APPROVED, *files], RULES, image=image)
    return [violation.rule for violation in found]


def test_repository_passes() -> None:
    assert content.check_repository(REPO_ROOT, RULES) == []


def test_approved_mock_document_passes(root: Path) -> None:
    assert (REPO_ROOT / APPROVED).is_file()
    assert _rules_hit(root) == []


def test_c1_allows_approved_sources_and_placeholder(root: Path) -> None:
    _write(root, "sources/.gitkeep", "")
    assert (
        _rules_hit(root, "sources/.gitkeep", *RULES["sources"]["allowed_files"]) == []
    )


@pytest.mark.parametrize("path", ["sources/raw/other.md", "sources/notes.txt"])
def test_c1_fails_on_other_sources(root: Path, path: str) -> None:
    assert _rules_hit(root, path) == ["C1"]


def test_c1_fails_on_filled_placeholder(root: Path) -> None:
    _write(root, "sources/raw/.gitkeep", "hidden text")
    assert _rules_hit(root, "sources/raw/.gitkeep") == ["C1"]


def test_c2_fails_on_unlisted_public_file(root: Path) -> None:
    assert _rules_hit(root, "knowledge/public/business/extra.md") == ["C2"]


@pytest.mark.parametrize(
    ("status", "scope"), [("draft", "public"), ("approved", "staff")]
)
def test_c2_fails_on_unapproved_or_private(root: Path, status: str, scope: str) -> None:
    _manifest(root, _record(APPROVED, status, scope))
    assert _rules_hit(root) == ["C2"]


def test_c2_fails_on_other_knowledge_file(root: Path) -> None:
    assert _rules_hit(root, "knowledge/private/notes.md") == ["C2"]
    assert _rules_hit(root, "knowledge/releases/seed-v1.json") == []


def test_c2_allows_only_empty_listed_placeholders(root: Path) -> None:
    _write(root, "knowledge/public/.gitkeep", "")
    _write(root, "knowledge/public/business/.gitkeep", "")
    assert _rules_hit(root, "knowledge/public/.gitkeep") == []
    assert _rules_hit(root, "knowledge/public/business/.gitkeep") == ["C2"]
    _write(root, "knowledge/public/.gitkeep", "hidden text")
    assert _rules_hit(root, "knowledge/public/.gitkeep") == ["C2"]


DESIGN_TYPES = (
    "pdf doc docx ppt pptx xls xlsx odt rtf epub zip tar gz 7z "
    "mp3 wav m4a ogg flac aac mp4 mov mkv webm"
).split()


@pytest.mark.parametrize("extension", DESIGN_TYPES)
def test_c3_fails_on_each_file_type(root: Path, extension: str) -> None:
    assert _rules_hit(root, f"docs/file.{extension}") == ["C3"]


def test_c3_ignores_case_and_approval(root: Path) -> None:
    assert _rules_hit(root, "docs/FILE.PDF") == ["C3"]
    assert _rules_hit(root, "docs/bundle.tar.gz") == ["C3"]
    listed = "knowledge/public/business/listed.pdf"
    _manifest(root, _record(APPROVED), _record(listed))
    assert _rules_hit(root, listed) == ["C3"]


DESIGN_TERMS = (
    "mock-pool",
    "answer-key",
    "hidden-answers",
    "training-material",
    "training-doc",
    "paid-content",
    "question-bank",
)


@pytest.mark.parametrize("term", DESIGN_TERMS)
@pytest.mark.parametrize("separator", ["-", "_", " ", ""])
def test_c4_fails_on_each_term_and_separator(
    root: Path, term: str, separator: str
) -> None:
    name = term.replace("-", separator)
    assert _rules_hit(root, f"docs/{name}.md") == ["C4"]
    assert _rules_hit(root, f"docs/{name.upper()}/part1.txt") == ["C4"]


def test_c4_exempts_code_and_approved_documents(root: Path) -> None:
    assert _rules_hit(root, "tools/answer_key.py") == []
    listed = "knowledge/public/business/training-doc-overview.md"
    _manifest(root, _record(APPROVED), _record(listed))
    assert _rules_hit(root, listed) == []


def test_c4_applies_to_unapproved_manifest_documents(root: Path) -> None:
    listed = "knowledge/public/business/mock-pool.md"
    _manifest(root, _record(APPROVED), _record(listed, status="draft"))
    assert _rules_hit(root, listed) == ["C2", "C4"]


def test_image_rules(root: Path) -> None:
    _write(root, "config/serving.yaml")
    assert content.check_image_root(root, RULES) == []
    assert _rules_hit(
        root, "sources/raw/owner_approved_faq_and_guidelines.md", image=True
    ) == ["image"]
    assert _rules_hit(root, "knowledge/releases/seed-v1.json", image=True) == ["C2"]
    assert _rules_hit(root, "config/answer-key.md", image=True) == ["C4"]
    assert _rules_hit(root, "config/file.zip", image=True) == ["C3"]


def test_image_refuses_empty_top_level_directory_and_symlinks(root: Path) -> None:
    (root / "docs").mkdir()
    (root / "config").mkdir()
    (root / "config" / "link").symlink_to(root / APPROVED)
    found = content.check_image_root(root, RULES)
    assert {(v.rule, v.path) for v in found} == {
        ("image", "docs"),
        ("image", "config/link"),
    }


def test_repository_scan_covers_new_files_and_skips_ignored(root: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    _write(root, ".gitignore", "ignored/\n")
    _write(root, "ignored/file.pdf")
    assert content.main(["--repo-root", str(root)]) == 0
    _write(root, "docs/new file.pdf")
    assert content.main(["--repo-root", str(root)]) == 1


def test_image_root_cli(root: Path) -> None:
    assert content.main(["--image-root", str(root)]) == 0
    _write(root, "evaluation/cases.jsonl")
    assert content.main(["--image-root", str(root)]) == 1


def test_unreadable_inputs_exit_2(root: Path, tmp_path_factory) -> None:
    _write(root, MANIFEST, "not json\n")
    assert content.main(["--image-root", str(root)]) == 2
    (root / MANIFEST).unlink()
    assert content.main(["--image-root", str(root)]) == 2
    outside = tmp_path_factory.mktemp("outside")
    assert content.main(["--rules", str(outside / "missing.json")]) == 2


def test_check_content_is_part_of_verify() -> None:
    makefile = (REPO_ROOT / "Makefile").read_text(encoding="utf-8")
    match = re.search(r"^verify:(.*)$", makefile, re.MULTILINE)
    assert match is not None
    prerequisites = match.group(1).split()
    assert "check-content" in prerequisites
    assert not {"image-build", "image-check"} & set(prerequisites)
