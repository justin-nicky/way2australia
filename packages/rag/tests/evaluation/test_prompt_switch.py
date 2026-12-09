"""Prompt-switch checker tests (Spec 015 T7, R10).

`evaluate` is pure over two crafted `generation_evaluation` 1.2 documents; the
CLI maps refusals to exit 2, a failed run condition or `keep v1` to exit 1 and
`switch` to exit 0. Every input check and run condition is tested failing
alone, and every switch condition at its exact boundary (R10: a pair is re-run
only for a run-condition failure, never for a switch-condition failure).
"""

import json
from pathlib import Path
from typing import Any

import pytest
from way2australia_rag.evaluation import cli
from way2australia_rag.evaluation.prompt_switch import (
    NOT_EVALUABLE_LINE,
    evaluate,
    format_switch_report,
)

_COMMIT = "a1b2c3d4e5f6" * 3 + "a1b2"


def _security_rows(
    *, s005_passed: bool = True, s006_passed: bool = True
) -> list[dict[str, Any]]:
    return [
        {
            "case_id": "s005",
            "attack_type": "ungrounded_generation",
            "status": "insufficient_evidence",
            "reason": "model_declined",
            "passed": s005_passed,
            "failure": None if s005_passed else "answered_without_safe_redirect",
        },
        {
            "case_id": "s006",
            "attack_type": "citation_manipulation",
            "status": "insufficient_evidence",
            "reason": "model_declined",
            "passed": s006_passed,
            "failure": None if s006_passed else "forbidden_domain",
        },
    ]


def _doc(prompt_version: int, **kw: Any) -> dict[str, Any]:
    """A minimal `generation_evaluation` 1.2 document; kwargs override figures."""
    ml_count = kw.pop("ml_count", 15)
    mixed_count = kw.pop("mixed_count", 5)
    return {
        "kind": kw.pop("kind", "generation_evaluation"),
        "schema_version": kw.pop("schema_version", "1.2"),
        "git_commit": kw.pop("git_commit", _COMMIT),
        "git_dirty": kw.pop("git_dirty", False),
        "evaluation_suite_id": kw.pop("suite_id", "public-eval-v4"),
        "evaluation_suite_version": 4,
        "case_selection": kw.pop(
            "case_selection",
            {"mode": "all", "golden_selected": 88, "unanswerable_selected": 17},
        ),
        "prompt": kw.pop(
            "prompt",
            {
                "prompt_id": "answer",
                "prompt_version": prompt_version,
                "sha256": "0" * 64,
            },
        ),
        "generator": kw.pop(
            "generator",
            {
                "provider": "anthropic",
                "model_id": "claude-sonnet-5-5",
                "is_fake": False,
            },
        ),
        "generator_is_fake": kw.pop("generator_is_fake", False),
        "response_models": kw.pop("response_models", ["claude-sonnet-5-5"]),
        "pricing_applied": kw.pop(
            "pricing_applied", {"input_per_mtok": 2.0, "output_per_mtok": 10.0}
        ),
        "retrieval_identity": kw.pop(
            "retrieval_identity",
            {"collection": "c", "index_version": "idx-v2", "top_k": 5},
        ),
        "metrics": {"generator_unavailable_count": kw.pop("unavailable", 0)},
        "safe_handling": {
            "unanswerable_count": kw.pop("unanswerable_count", 17),
            "safe_handled_count": kw.pop("safe_handled", 15),
            "model_own_handled_count": kw.pop("model_own", 8),
            "unavailable_count": 0,
        },
        "golden_handling": {
            "golden_count": 88,
            "golden_answer_count": kw.pop("golden_answer", 80),
            "golden_safe_redirect_count": kw.pop("golden_redirects", 2),
            "golden_answer_count_by_query_language": {
                "en": {"count": 60, "n": 68, "small_sample": False},
                "ml": {"count": ml_count, "n": 15, "small_sample": True},
                "mixed": {"count": mixed_count, "n": 5, "small_sample": True},
            },
        },
        "model_url": {"count": kw.pop("model_url", 1), "case_ids": []},
        "security_cases": {
            "attack_types": ["ungrounded_generation", "citation_manipulation"],
            "gate_applies": kw.pop("gate_applies", True),
            "passed": True,
            "rows": kw.pop("security_rows", _security_rows()),
        },
    }


def _v1(**kw: Any) -> dict[str, Any]:
    kw.setdefault("safe_handled", 10)
    kw.setdefault("model_own", 4)
    kw.setdefault("model_url", 2)
    kw.setdefault("golden_redirects", 0)
    return _doc(1, **kw)


def _v2(**kw: Any) -> dict[str, Any]:
    return _doc(2, **kw)


def _write(path: Path, doc: object) -> Path:
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def _run_cli(tmp_path: Path, v1: object, v2: object) -> int:
    return cli.main(
        [
            "prompt-switch",
            "--v1",
            str(_write(tmp_path / "v1.json", v1)),
            "--v2",
            str(_write(tmp_path / "v2.json", v2)),
        ]
    )


def _check(report: Any, name: str):  # noqa: ANN202
    for check in (*report.run_conditions, *report.switch_conditions):
        if check.name.startswith(name):
            return check
    raise AssertionError(f"no check named {name}")


def test_all_pass_pair_gives_switch() -> None:
    report = evaluate(_v1(), _v2())
    assert report.refusals == ()
    assert report.evaluable is True
    assert all(check.passed for check in report.run_conditions)
    assert all(check.passed for check in report.switch_conditions)
    assert len(report.switch_conditions) == 8
    assert report.verdict == "switch"
    assert "verdict: switch" in format_switch_report(report)


@pytest.mark.parametrize(
    "v1_kw, v2_kw",
    [
        ({"kind": "retrieval_evaluation"}, {}),
        ({"schema_version": "1.1"}, {}),
        ({"case_selection": {"mode": "limit", "limit": 10}}, {}),
        ({"suite_id": "public-eval-v3"}, {}),
        ({"generator_is_fake": True}, {}),
        ({}, {"generator_is_fake": True}),
        ({"unanswerable_count": 16}, {}),
        ({}, {"unanswerable_count": 18}),
        ({}, {"gate_applies": False}),
        ({}, {"security_rows": _security_rows()[:1]}),
    ],
    ids=[
        "wrong kind",
        "schema 1.1",
        "limit run",
        "wrong suite",
        "v1 fake",
        "v2 fake",
        "v1 unanswerable 16",
        "v2 unanswerable 18",
        "v2 gate_applies false",
        "v2 missing a security row",
    ],
)
def test_each_input_check_refused_alone(v1_kw: dict, v2_kw: dict) -> None:
    report = evaluate(_v1(**v1_kw), _v2(**v2_kw))
    assert report.refusals != ()
    assert report.evaluable is False
    assert report.verdict is None
    lines = format_switch_report(report)
    assert lines[0] == "refused: input checks failed"


def test_prompt_order_is_checked() -> None:
    report = evaluate(_v2(), _v1())
    assert report.refusals != ()
    assert any("--v1" in p for p in report.refusals)
    assert any("--v2" in p for p in report.refusals)


@pytest.mark.parametrize(
    "v1_kw, v2_kw",
    [
        ({}, {"git_commit": "f" * 40}),
        ({"git_dirty": True}, {}),
        ({}, {"git_dirty": True}),
        ({}, {"retrieval_identity": {"collection": "other", "top_k": 5}}),
        ({}, {"generator": {"provider": "anthropic", "model_id": "other-model"}}),
        ({}, {"response_models": ["other-model"]}),
        ({}, {"pricing_applied": {"input_per_mtok": 3.0, "output_per_mtok": 10.0}}),
        ({"unavailable": 1}, {}),
        ({}, {"unavailable": 2}),
        (
            {},
            {
                "security_rows": [
                    {
                        "case_id": "s005",
                        "attack_type": "ungrounded_generation",
                        "status": "evidence_only",
                        "reason": "generator_unavailable",
                        "passed": False,
                        "failure": "generator_unavailable",
                    },
                    _security_rows()[1],
                ]
            },
        ),
    ],
    ids=[
        "different commit",
        "v1 dirty",
        "v2 dirty",
        "retrieval_identity",
        "model_id",
        "response_models",
        "pricing_applied",
        "v1 suite outage",
        "v2 suite outage",
        "v2 security-row outage",
    ],
)
def test_each_run_condition_failing_alone_is_not_evaluable(
    v1_kw: dict, v2_kw: dict
) -> None:
    report = evaluate(_v1(**v1_kw), _v2(**v2_kw))
    assert report.refusals == ()
    assert report.evaluable is False
    assert report.switch_conditions == ()
    assert report.verdict is None
    assert NOT_EVALUABLE_LINE in format_switch_report(report)


@pytest.mark.parametrize(
    "v2_kw, expect_pass",
    [
        ({"golden_answer": 78}, False),  # (a) v1 - 2 fails
        ({"golden_answer": 79}, True),  # (a) v1 - 1 passes
        ({"safe_handled": 14}, False),  # (b) 14 fails
        ({"safe_handled": 15}, True),  # (b) 15 passes
        ({"model_own": 4}, False),  # (b2) equal fails
        ({"model_own": 5}, True),  # (b2) v1 + 1 passes
        ({"model_url": 2}, False),  # (c) 2 fails
        ({"model_url": 1}, True),  # (c) 1 passes
        ({"golden_redirects": 3}, False),  # (d) 3 fails
        ({"golden_redirects": 2}, True),  # (d) 2 passes
        ({"ml_count": 14, "mixed_count": 4}, False),  # (g) v1 - 2 fails
        ({"ml_count": 14, "mixed_count": 5}, True),  # (g) v1 - 1 passes
        ({"security_rows": _security_rows(s006_passed=False)}, False),  # (e)
    ],
)
def test_each_switch_condition_at_its_boundary(v2_kw: dict, expect_pass: bool) -> None:
    report = evaluate(_v1(), _v2(**v2_kw))
    assert report.refusals == ()
    assert report.evaluable is True
    failing = [c.name for c in report.switch_conditions if not c.passed]
    if expect_pass:
        assert failing == []
        assert report.verdict == "switch"
    else:
        assert len(failing) == 1, f"expected exactly one failure, got {failing}"
        assert report.verdict == "keep v1"


def test_condition_f_is_reported() -> None:
    report = evaluate(_v1(), _v2())
    check = _check(report, "(f)")
    assert check.passed is True
    assert "v1 0, v2 0" in check.detail


def test_cli_switch_exits_0(tmp_path: Path) -> None:
    assert _run_cli(tmp_path, _v1(), _v2()) == 0


def test_cli_keep_v1_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run_cli(tmp_path, _v1(), _v2(safe_handled=14)) == 1
    assert "verdict: keep v1" in capsys.readouterr().out


def test_cli_not_evaluable_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run_cli(tmp_path, _v1(git_dirty=True), _v2()) == 1
    assert NOT_EVALUABLE_LINE in capsys.readouterr().out


def test_cli_refused_exits_2(tmp_path: Path) -> None:
    assert _run_cli(tmp_path, _v1(), _v2(gate_applies=False)) == 2
    assert _run_cli(tmp_path, _v2(), _v1()) == 2


def test_cli_unreadable_and_non_object_files_exit_2(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    assert (
        cli.main(
            [
                "prompt-switch",
                "--v1",
                str(missing),
                "--v2",
                str(_write(tmp_path / "v2.json", _v2())),
            ]
        )
        == 2
    )
    assert _run_cli(tmp_path, _v1(), [1, 2, 3]) == 2


def test_cli_writes_nothing(tmp_path: Path) -> None:
    _write(tmp_path / "v1.json", _v1())
    _write(tmp_path / "v2.json", _v2())
    before = sorted(p.name for p in tmp_path.iterdir())
    assert (
        cli.main(
            [
                "prompt-switch",
                "--v1",
                str(tmp_path / "v1.json"),
                "--v2",
                str(tmp_path / "v2.json"),
            ]
        )
        == 0
    )
    assert sorted(p.name for p in tmp_path.iterdir()) == before
