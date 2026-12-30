"""Turn a T1 result JSON into the design §1 tables."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from rules import (
    CREDITS_PER_HOUR,
    DEPTHS,
    SLOT_COUNTS,
    ceiling_marks,
    credit_costs,
    derive_caps,
    recommend_credit_mode,
    six_questions_exceed_one_minute,
    stop_rule_applies,
)
from runtime import DEFAULT_RESULT, read_json


def _mark(value: float, over: bool) -> str:
    text = f"{value:g}"
    return f"{text}*" if over else text


def render(result: dict[str, Any], surplus_price: float) -> str:
    load = result.get("load")
    if not isinstance(load, dict):
        raise ValueError("result JSON has no load phase")
    depths = load.get("depths")
    if not isinstance(depths, dict):
        raise ValueError("result JSON has no per-depth summaries")
    instance = str(result.get("instance_type") or "t3a.large")
    credits = CREDITS_PER_HOUR.get(instance)
    if credits is None:
        raise ValueError(f"unknown instance type {instance}")
    idle_raw = result.get("idle")
    idle: dict[str, Any] = idle_raw if isinstance(idle_raw, dict) else {}
    startup_raw = result.get("startup")
    startup: dict[str, Any] = startup_raw if isinstance(startup_raw, dict) else {}
    idle_rate = float(idle.get("idle_vcpu_per_wall_second") or 0.0)
    startup_vcpu = float(startup.get("slowest_vcpu_seconds") or 0.0)

    lines = [
        f"instance: {instance}",
        f"credit_mode: {result.get('credit_mode') or 'unrecorded'}",
        f"lote: {result.get('lote') or 'unrecorded'}",
        f"startup_s (slowest of 3): {startup.get('slowest_s', 'unrecorded')}",
        f"load_s: {load.get('elapsed_s')}",
        f"steady: {load.get('steady')}",
        f"swaps_regularly: {load.get('swaps_regularly')}",
        f"memory: {load.get('memory')}",
        f"disk: {result.get('disk')}",
        "",
        "depth  n  embed_p50  embed_p95  rerank_p50  rerank_p95  wall_p95",
    ]
    depth20_p95_wall = None
    depth20_q = None
    for depth in DEPTHS:
        summary = depths[str(depth)]
        lines.append(
            f"{depth:>5}  {int(summary['n']):>2}  "
            f"{summary['embed_p50_s']:.3f}  {summary['embed_p95_s']:.3f}  "
            f"{summary['rerank_p50_s']:.3f}  {summary['rerank_p95_s']:.3f}  "
            f"{summary['wall_p95_s']:.3f}"
        )
        if depth == 20:
            depth20_p95_wall = float(summary["wall_p95_s"])
            depth20_q = float(summary["vcpu_seconds_per_query"])

    lines.extend(
        [
            "",
            "depth  slots  embed_cap_s  rerank_cap_s  retrieval_s  request_s",
        ]
    )
    stop = False
    derived_depth20_one: dict[str, float] | None = None
    for depth in DEPTHS:
        summary = depths[str(depth)]
        for slots in SLOT_COUNTS:
            caps = derive_caps(
                slots=slots,
                embed_p95_s=float(summary["embed_p95_s"]),
                rerank_p95_s=float(summary["rerank_p95_s"]),
            )
            marks = ceiling_marks(caps)
            lines.append(
                f"{depth:>5}  {slots:>5}  "
                f"{_mark(caps['embed_cap_s'], marks['embed_cap_s']):>11}  "
                f"{_mark(caps['rerank_cap_s'], marks['rerank_cap_s']):>12}  "
                f"{_mark(caps['retrieval_s'], marks['retrieval_s']):>11}  "
                f"{_mark(caps['request_s'], marks['request_s']):>9}"
            )
            if depth == 20 and slots == 1:
                derived_depth20_one = caps
                stop = stop_rule_applies(caps)

    lines.append("")
    lines.append("credit-mode scenarios (30 days); surplus USD / month")
    lines.append("depth  continuous_200q_24h  session_20q_1h")
    monthly_depth20: tuple[float, float] | None = None
    for depth in DEPTHS:
        q = float(depths[str(depth)]["vcpu_seconds_per_query"])
        continuous = credit_costs(
            queries_per_day=200,
            hours=24,
            vcpu_seconds_per_query=q,
            startup_vcpu_seconds=startup_vcpu,
            idle_vcpu_per_wall_second=idle_rate,
            credits_per_hour=credits,
            surplus_price_per_vcpu_hour=surplus_price,
        )
        session = credit_costs(
            queries_per_day=20,
            hours=1,
            vcpu_seconds_per_query=q,
            startup_vcpu_seconds=startup_vcpu,
            idle_vcpu_per_wall_second=idle_rate,
            credits_per_hour=credits,
            surplus_price_per_vcpu_hour=surplus_price,
        )
        lines.append(
            f"{depth:>5}  {continuous['monthly_surplus_usd']:.4f}  "
            f"{session['monthly_surplus_usd']:.4f}"
        )
        if depth == 20:
            monthly_depth20 = (
                continuous["monthly_surplus_usd"],
                session["monthly_surplus_usd"],
            )

    throttled = result.get("throttled")
    if isinstance(throttled, dict) and isinstance(throttled.get("summary"), dict):
        summary = throttled["summary"]
        throttled_mode = throttled.get("credit_mode") or "unrecorded"
        lines.append(
            f"throttled depth 20 ({throttled_mode}): "
            f"rerank_p95_s={summary['rerank_p95_s']:.3f} "
            f"embed_p95_s={summary['embed_p95_s']:.3f}"
        )
    else:
        lines.append("throttled: not recorded (credits may not have drained)")

    recommendation = "unrecorded"
    if monthly_depth20 is not None:
        recommendation = recommend_credit_mode(*monthly_depth20)
    lines.append(f"credit_mode_recommendation: {recommendation}")
    lines.append(f"stop_rule: {stop}")
    six = False
    if depth20_p95_wall is not None:
        six = six_questions_exceed_one_minute(depth20_p95_wall)
    lines.append(f"six_questions_exceed_one_minute: {six}")
    if derived_depth20_one is not None:
        lines.append(f"depth20_one_slot: {derived_depth20_one}")
    if depth20_q is not None:
        lines.append(f"depth20_vcpu_seconds_per_query: {depth20_q:.4f}")
    lines.append("values marked * are above the serving-config ceiling")
    return "\n".join(lines) + "\n"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="T1 benchmark report")
    parser.add_argument("--result", type=Path, default=DEFAULT_RESULT)
    parser.add_argument(
        "--surplus-price",
        type=float,
        required=True,
        help="USD per surplus vCPU-hour from the AWS pricing page",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        text = render(read_json(args.result), args.surplus_price)
    except Exception as error:  # noqa: BLE001
        print(f"ERROR {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
