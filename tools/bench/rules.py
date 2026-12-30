"""Pure T1 benchmark arithmetic (Spec 018 R1, design §1).

Cap derivation, ceiling marks, the stop rule, swap and steadiness, and the
CPU credit-mode recommendation. No I/O and no model calls.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

DEPTHS = (20, 10, 5)
SLOT_COUNTS = (1, 2, 3, 4)

EMBED_CAP_CEILING_S = 30.0
RERANK_CAP_CEILING_S = 60.0
RETRIEVAL_CEILING_S = 120.0
REQUEST_CEILING_S = 600.0

SWAP_SAMPLE_FRACTION = 0.10
MIN_AVAILABLE_MIB = 512.0
STEADY_TOLERANCE = 0.15
UNLIMITED_MONTHLY_USD = 3.0
DAYS_PER_MONTH = 30

# Baseline credits earned per hour (1 credit = 1 vCPU-minute).
CREDITS_PER_HOUR = {
    "t3a.large": 36.0,  # 2 vCPU × 30%
    "t3a.xlarge": 96.0,  # 4 vCPU × 40%
}


def ceil_half(value: float) -> float:
    """Round `value` up to the next 0.5."""
    return math.ceil(value * 2.0 - 1e-12) / 2.0


def ceil_five(value: float) -> float:
    """Round `value` up to the next multiple of 5."""
    return math.ceil(value / 5.0 - 1e-12) * 5.0


def percentile(samples: Sequence[float], p: float) -> float:
    """Nearest-rank percentile. `p` is in 0..100. Empty input is refused."""
    if not samples:
        raise ValueError("percentile needs at least one sample")
    if not 0.0 < p <= 100.0:
        raise ValueError("percentile p must be in (0, 100]")
    ordered = sorted(samples)
    rank = math.ceil(p / 100.0 * len(ordered))
    return ordered[rank - 1]


def derive_caps(
    *,
    slots: int,
    embed_p95_s: float,
    rerank_p95_s: float,
) -> dict[str, float]:
    """D104 caps plus the design §1 retrieval and request budgets."""
    if slots < 1:
        raise ValueError("slots must be at least 1")
    embed_cap_s = ceil_half(slots * embed_p95_s * 1.25 + 1.0)
    rerank_cap_s = ceil_half(slots * rerank_p95_s * 1.25 + 1.0)
    retrieval_s = float(math.ceil(3.0 + embed_cap_s + rerank_cap_s - 1e-12))
    request_s = max(45.0, ceil_five(retrieval_s + 30.0 + 2.0 + 2.0))
    return {
        "embed_cap_s": embed_cap_s,
        "rerank_cap_s": rerank_cap_s,
        "retrieval_s": retrieval_s,
        "request_s": request_s,
    }


def ceiling_marks(caps: Mapping[str, float]) -> dict[str, bool]:
    """True when a derived value is above its serving-config ceiling."""
    return {
        "embed_cap_s": caps["embed_cap_s"] > EMBED_CAP_CEILING_S,
        "rerank_cap_s": caps["rerank_cap_s"] > RERANK_CAP_CEILING_S,
        "retrieval_s": caps["retrieval_s"] > RETRIEVAL_CEILING_S,
        "request_s": caps["request_s"] > REQUEST_CEILING_S,
    }


def stop_rule_applies(depth20_one_slot: Mapping[str, float]) -> bool:
    """R1 stop rule: depth 20, one slot, any derived value above its ceiling."""
    marks = ceiling_marks(depth20_one_slot)
    return any(marks.values())


def swaps_regularly(
    samples: Sequence[Mapping[str, Any]],
    *,
    oom_killed: bool = False,
) -> bool:
    """Load-phase swap rule from design §1.

    Each sample has `swap_in`, `swap_out` (cumulative counters) and
    `mem_available_mib`. Swap activity is a rise in either counter versus
    the previous sample.
    """
    if oom_killed:
        return True
    if not samples:
        return False
    low_memory = any(
        float(sample["mem_available_mib"]) < MIN_AVAILABLE_MIB for sample in samples
    )
    if low_memory:
        return True
    active = 0
    previous = samples[0]
    compared = 0
    for sample in samples[1:]:
        compared += 1
        swapped = float(sample["swap_in"]) > float(previous["swap_in"]) or float(
            sample["swap_out"]
        ) > float(previous["swap_out"])
        if swapped:
            active += 1
        previous = sample
    if compared == 0:
        return False
    return (active / compared) > SWAP_SAMPLE_FRACTION


def thirds(samples: Sequence[float]) -> tuple[list[float], list[float], list[float]]:
    """Split a time-ordered series into first, middle and last thirds."""
    n = len(samples)
    if n < 3:
        raise ValueError("steadiness needs at least three samples")
    first_end = n // 3
    last_start = n - n // 3
    return (
        list(samples[:first_end]),
        list(samples[first_end:last_start]),
        list(samples[last_start:]),
    )


def is_steady(rerank_ms_depth20: Sequence[float]) -> bool:
    """Last-third rerank p50 is within 15% of the middle-third p50."""
    _first, middle, last = thirds(rerank_ms_depth20)
    mid_p50 = percentile(middle, 50)
    last_p50 = percentile(last, 50)
    if mid_p50 == 0.0:
        return last_p50 == 0.0
    return abs(last_p50 - mid_p50) / mid_p50 <= STEADY_TOLERANCE


def credit_costs(
    *,
    queries_per_day: float,
    hours: float,
    vcpu_seconds_per_query: float,
    startup_vcpu_seconds: float,
    idle_vcpu_per_wall_second: float,
    credits_per_hour: float,
    surplus_price_per_vcpu_hour: float,
    days: int = DAYS_PER_MONTH,
) -> dict[str, float]:
    """One credit-mode scenario. `hours` is running hours per day."""
    n = queries_per_day
    used = (
        n * vcpu_seconds_per_query
        + startup_vcpu_seconds
        + idle_vcpu_per_wall_second * hours * 3600.0
    )
    earned = credits_per_hour * 60.0 * hours
    extra_vcpu_hours = max(0.0, used - earned) / 3600.0
    daily = extra_vcpu_hours * surplus_price_per_vcpu_hour
    return {
        "used_vcpu_seconds": used,
        "earned_vcpu_seconds": earned,
        "extra_vcpu_hours": extra_vcpu_hours,
        "daily_surplus_usd": daily,
        "monthly_surplus_usd": daily * days,
    }


def recommend_credit_mode(
    monthly_continuous_usd: float, monthly_session_usd: float
) -> str:
    """Recommend `unlimited` when the larger depth-20 monthly figure is ≤ $3."""
    larger = max(monthly_continuous_usd, monthly_session_usd)
    if larger <= UNLIMITED_MONTHLY_USD:
        return "unlimited"
    return "standard"


def six_questions_exceed_one_minute(query_p95_s: float) -> bool:
    """True when six sequential questions at the measured p95 exceed 60 s."""
    return 6.0 * query_p95_s > 60.0
