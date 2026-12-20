"""Evaluation Suite `public-eval-v5` tests (Spec 017 T4).

Consistency checks only. The v4 datasets are pinned by SHA-256 so the tests
need no git history. The smokes run each eval CLI against the default suite
(v5) with fakes only — no Docker, no model — and assert the run is over
`public-eval-v5`.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from way2australia_rag.evaluation import cli
from way2australia_rag.ingestion.embedding import FakeEmbedder

from evaluation.test_cli import index_factory
from evaluation.test_retrieval_eval import RealStub

pytestmark = pytest.mark.filterwarnings(
    "ignore:Payload indexes have no effect:UserWarning"
)

V4_SUITE = "evaluation/suites/public-eval-v4.json"
V5_SUITE = "evaluation/suites/public-eval-v5.json"
CANDIDATES = "evaluation/candidates/017-candidates.jsonl"
FILES = {
    "golden_answerable": "golden_public.jsonl",
    "unanswerable_refusal": "unanswerable_public.jsonl",
    "security": "security_public.jsonl",
}
V4_HASHES = {
    "golden_public.jsonl": "aeb481ca39fa51226d7d73249acf1de8638644d21cddc6a174e0ba68d875b0cb",  # noqa: E501
    "unanswerable_public.jsonl": "a9f9a01acf16ae5e4a4f43ec7c42d0d9c5e0214b35adfac39a9e942d8bbb6c03",  # noqa: E501
    "security_public.jsonl": "c4e23827332233b2890c79f54dc3506567beb43eb1b0016e4e91dabb777a08b6",  # noqa: E501
}
NEW_IDS = {
    "golden_answerable": [
        "g089",
        "g090",
        "g091",
        "g092",
        "g093",
        "g094",
        "g095",
        "g096",
    ],
    "unanswerable_refusal": ["u018", "u019"],
}
EITHER_IDS = {"g004", "g023", "g028", "g034"}
ANSWER_IDS = {"g051", "g070", "g076", "g086"}
G062_FACTS = [
    "practice materials are accessed online",
    "mock attempts require a laptop or desktop computer",
    "phones and tablets are not supported for mock attempts",
]
PROMOTED = {
    "cand017_change_g004": "g004",
    "cand017_change_g023": "g023",
    "cand017_change_g028": "g028",
    "cand017_change_g034": "g034",
    "cand017_change_g051": "g051",
    "cand017_change_g070": "g070",
    "cand017_change_g076": "g076",
    "cand017_change_g086": "g086",
    "cand017_change_g062": "g062",
    "cand017_rom_001": "g089",
    "cand017_rom_002": "g090",
    "cand017_rom_003": "g091",
    "cand017_rom_004": "g092",
    "cand017_rom_005": "g093",
    "cand017_rom_006": "g094",
    "cand017_romu_001": "u018",
    "cand017_romu_002": "u019",
    "cand017_mix_001": "g095",
    "cand017_mix_002": "g096",
}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "QDRANT_URL",
        "QDRANT_API_KEY",
        "QDRANT_COLLECTION_BASE",
        "W2A_TENANT_ID",
    ):
        monkeypatch.delenv(name, raising=False)


def rows(path: str) -> list[dict[str, Any]]:
    text = (REPO_ROOT / path).read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def manifest(path: str) -> dict[str, Any]:
    return json.loads((REPO_ROOT / path).read_text(encoding="utf-8"))


def test_cli_default_suite_is_v5() -> None:
    assert cli.DEFAULT_SUITE == V5_SUITE


def test_v5_manifest_counts_and_lineage() -> None:
    v5 = manifest(V5_SUITE)
    assert v5["status"] == "active" and v5["version"] == 5
    assert v5["replaces"] == {"evaluation_suite_id": "public-eval-v4", "version": 4}
    assert [d["type"] for d in v5["datasets"]] == list(FILES)
    total = sum(len(rows(d["path"])) for d in v5["datasets"])
    assert total == 125 == v5["case_count"]


@pytest.mark.parametrize("name", list(V4_HASHES))
def test_v4_dataset_files_match_their_committed_hashes(name: str) -> None:
    data = (REPO_ROOT / "evaluation/datasets/v4" / name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == V4_HASHES[name]


def test_v4_manifest_is_replaced() -> None:
    v4 = manifest(V4_SUITE)
    assert v4["status"] == "replaced"
    assert v4["evaluation_suite_id"] == "public-eval-v4" and v4["version"] == 4


@pytest.mark.parametrize("kind", list(FILES))
def test_v4_rows_equal_their_v5_copy_except_decided_changes(kind: str) -> None:
    before = rows(f"evaluation/datasets/v4/{FILES[kind]}")
    after = rows(f"evaluation/datasets/v5/{FILES[kind]}")
    assert len(after) == len(before) + len(NEW_IDS.get(kind, []))
    for old, new in zip(before, after[: len(before)], strict=True):
        expected = dict(old, evaluation_suite_id="public-eval-v5")
        if kind == "golden_answerable" and old["id"] in EITHER_IDS:
            expected["expected_handling"] = "either"
        if kind == "golden_answerable" and old["id"] == "g062":
            expected["expected_facts"] = G062_FACTS
        assert new == expected
        # Key order is preserved; a new expected_handling key appends last.
        assert list(new) == list(expected)
    assert [r["case_id"] for r in after[len(before) :]] == NEW_IDS.get(kind, [])
    assert all(r["evaluation_suite_id"] == "public-eval-v5" for r in after)


def test_justins_decisions_are_applied() -> None:
    by_id = {r["id"]: r for r in rows("evaluation/datasets/v5/golden_public.jsonl")}
    for case_id in EITHER_IDS:
        assert by_id[case_id]["expected_handling"] == "either"
    for case_id in ANSWER_IDS:
        # "answer" is the GoldenCase schema default; no explicit key is needed.
        assert "expected_handling" not in by_id[case_id]
    assert by_id["g062"]["expected_facts"] == G062_FACTS
    assert (
        by_id["g062"]["query"]
        == {r["id"]: r for r in rows("evaluation/datasets/v4/golden_public.jsonl")}[
            "g062"
        ]["query"]
    )
    for case_id in NEW_IDS["golden_answerable"]:
        row = by_id[case_id]
        assert row["expected_handling"] == "answer"
        assert row["status"] == "active" and row["case_version"] == 1


def test_candidate_decisions_and_promotions() -> None:
    by_id = {
        r["case_id"]: r
        for kind in FILES
        for r in rows(f"evaluation/datasets/v5/{FILES[kind]}")
    }
    promoted = {}
    for row in rows(CANDIDATES):
        review = row["review"]
        assert row["status"] == "suggested"
        assert review["reviewed_on"] and review["reviewer_roles"]
        assert review["decision"] == "accept"
        promoted_as = review["promoted_as"]
        assert promoted_as["suite_id"] == "public-eval-v5"
        promoted[row["candidate_id"]] = promoted_as["case_id"]
        case = by_id[promoted_as["case_id"]]
        if "proposed_case" in row:
            assert case["query"] == row["proposed_case"]["query"]
        else:
            # A change row promotes the existing case it targets.
            assert promoted_as["case_id"] in row["target_case_ids"]
            assert review["chosen_option"] in {o["option"] for o in row["options"]}
    assert promoted == PROMOTED


# --- default-suite smokes (fakes only, no Docker, no model) -----------------


def test_eval_retrieval_default_suite_is_v5(tmp_path: Path) -> None:
    out = tmp_path / "retrieval.json"
    code = cli.main(
        [
            "retrieval",
            "--repo-root",
            str(REPO_ROOT),
            "--strategy",
            "dense",
            "--no-rerank",
            "--output",
            str(out),
        ],
        client_factory=index_factory(RealStub()),
        embedder_factory=lambda _config, _provider: RealStub(),
    )
    assert code == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["evaluation_suite_id"] == "public-eval-v5"
    assert doc["evaluation_suite_version"] == 5
    assert doc["case_count"] == 96


def test_eval_generation_default_suite_is_v5(tmp_path: Path) -> None:
    out = tmp_path / "generation.json"
    code = cli.main(
        [
            "generation",
            "--repo-root",
            str(REPO_ROOT),
            "--generator",
            "fake",
            "--allow-fake",
            "--embedder",
            "fake",
            "--strategy",
            "dense",
            "--no-rerank",
            "--all",
            "--output",
            str(out),
        ],
        client_factory=index_factory(FakeEmbedder(64)),
        embedder_factory=lambda _config, _provider: FakeEmbedder(64),
    )
    assert code == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["evaluation_suite_id"] == "public-eval-v5"
    assert doc["evaluation_suite_version"] == 5
    selection = doc["case_selection"]
    assert selection["golden_selected"] == 96
    assert selection["unanswerable_selected"] == 19
    assert selection["security_selected"] == 2


def test_eval_security_default_suite_is_v5(tmp_path: Path) -> None:
    out = tmp_path / "security.json"
    code = cli.main(
        [
            "security",
            "--repo-root",
            str(REPO_ROOT),
            "--output",
            str(out),
        ]
    )
    assert code == 0
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["evaluation_suite_id"] == "public-eval-v5"
