"""Unit tests for T1 benchmark arithmetic (Spec 018 R1)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

RULES_PATH = Path(__file__).resolve().parents[2] / "tools" / "bench" / "rules.py"


def _load_rules() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bench_rules", RULES_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/bench/rules.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rules = _load_rules()


def test_d104_example_matches_recorded_caps() -> None:
    caps = rules.derive_caps(slots=4, embed_p95_s=0.1074, rerank_p95_s=0.962)
    assert caps["embed_cap_s"] == 2.0
    assert caps["rerank_cap_s"] == 6.0
    assert caps["retrieval_s"] == 11.0
    assert caps["request_s"] == 45.0


def test_ceiling_marks_values_above_limits() -> None:
    marks = rules.ceiling_marks(
        {
            "embed_cap_s": 30.5,
            "rerank_cap_s": 60.0,
            "retrieval_s": 120.0,
            "request_s": 600.0,
        }
    )
    assert marks["embed_cap_s"] is True
    assert marks["rerank_cap_s"] is False
    over = rules.ceiling_marks(
        {
            "embed_cap_s": 2.0,
            "rerank_cap_s": 60.5,
            "retrieval_s": 121.0,
            "request_s": 605.0,
        }
    )
    assert over == {
        "embed_cap_s": False,
        "rerank_cap_s": True,
        "retrieval_s": True,
        "request_s": True,
    }


def test_stop_rule_on_depth20_one_slot() -> None:
    ok = rules.derive_caps(slots=1, embed_p95_s=0.2, rerank_p95_s=47.2)
    assert ok["rerank_cap_s"] == 60.0
    assert rules.stop_rule_applies(ok) is False
    over = rules.derive_caps(slots=1, embed_p95_s=0.2, rerank_p95_s=47.3)
    assert over["rerank_cap_s"] > 60.0
    assert rules.stop_rule_applies(over) is True


def test_swap_rule_fraction_memory_and_oom() -> None:
    quiet = [
        {"swap_in": 0, "swap_out": 0, "mem_available_mib": 2048},
        {"swap_in": 0, "swap_out": 0, "mem_available_mib": 2048},
        {"swap_in": 0, "swap_out": 0, "mem_available_mib": 2048},
    ]
    assert rules.swaps_regularly(quiet) is False
    busy = [
        {"swap_in": 0, "swap_out": 0, "mem_available_mib": 2048},
        {"swap_in": 1, "swap_out": 0, "mem_available_mib": 2048},
        {"swap_in": 2, "swap_out": 0, "mem_available_mib": 2048},
    ]
    assert rules.swaps_regularly(busy) is True
    low_mem = [
        {"swap_in": 0, "swap_out": 0, "mem_available_mib": 400},
        {"swap_in": 0, "swap_out": 0, "mem_available_mib": 400},
    ]
    assert rules.swaps_regularly(low_mem) is True
    assert rules.swaps_regularly(quiet, oom_killed=True) is True


def test_steadiness_within_fifteen_percent() -> None:
    steady = [10.0] * 30
    assert rules.is_steady(steady) is True
    drifted = [10.0] * 20 + [12.0] * 10
    assert rules.is_steady(drifted) is False


def test_credit_recommendation_threshold() -> None:
    cheap = rules.credit_costs(
        queries_per_day=200,
        hours=24,
        vcpu_seconds_per_query=1.0,
        startup_vcpu_seconds=10.0,
        idle_vcpu_per_wall_second=0.05,
        credits_per_hour=36.0,
        surplus_price_per_vcpu_hour=0.05,
    )
    assert cheap["monthly_surplus_usd"] >= 0.0
    assert rules.recommend_credit_mode(1.5, 2.9) == "unlimited"
    assert rules.recommend_credit_mode(3.0, 0.1) == "unlimited"
    assert rules.recommend_credit_mode(3.01, 0.1) == "standard"
    assert rules.six_questions_exceed_one_minute(10.0) is False
    assert rules.six_questions_exceed_one_minute(10.1) is True
