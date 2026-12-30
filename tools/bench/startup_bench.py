"""Startup timing for T1 (Spec 018 design §1).

Times a fresh process from start until `open_serving_stack` returns. Uses
`generator_provider="fake"` only here; embedder and reranker stay real.
`--lote` is required and recorded. Runs three times; the report uses the
slowest.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from proc_sample import cpu_ticks, sample, vcpu_seconds_between
from runtime import (
    DEFAULT_RESULT,
    REPO_ROOT,
    merge_result,
    resolve_bench_lote,
    serving_inputs_for_startup,
)
from way2australia_rag.serving.readiness import Readiness
from way2australia_rag.serving.stack import open_serving_stack

RUNS = 3


def run_once(repo_root: Path) -> dict[str, Any]:
    started = time.perf_counter()
    busy_start, _ = cpu_ticks()
    before = sample()
    inputs = serving_inputs_for_startup(repo_root)
    readiness = Readiness()
    holder = open_serving_stack(inputs, readiness)
    try:
        readiness.set_ready()
        snapshot = readiness.snapshot()
        elapsed_s = time.perf_counter() - started
        busy_end, _ = cpu_ticks()
        after = sample()
        return {
            "elapsed_s": elapsed_s,
            "vcpu_seconds": vcpu_seconds_between(busy_start, busy_end),
            "ready_status": snapshot.status,
            "http_status": snapshot.http_status,
            "degraded_reasons": list(snapshot.degraded_reasons),
            "dense": holder.dense,
            "mem_available_mib": min(
                float(before["mem_available_mib"]), float(after["mem_available_mib"])
            ),
            "swap_used_mib": max(
                float(before["swap_used_mib"]), float(after["swap_used_mib"])
            ),
        }
    finally:
        holder.close()


def run_three(repo_root: Path, lote: str, output: Path) -> dict[str, Any]:
    resolve_bench_lote(repo_root, lote)
    runs: list[dict[str, Any]] = []
    script = Path(__file__).resolve()
    for _ in range(RUNS):
        started = time.perf_counter()
        completed = subprocess.run(
            [
                sys.executable,
                str(script),
                "--once",
                "--lote",
                lote,
                "--repo-root",
                str(repo_root),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        wall_s = time.perf_counter() - started
        if completed.returncode != 0:
            sys.stderr.write(completed.stderr)
            raise RuntimeError("startup run failed")
        payload = json.loads(completed.stdout)
        payload["process_wall_s"] = wall_s
        runs.append(payload)
    slowest = max(runs, key=lambda row: float(row["process_wall_s"]))
    result = {
        "lote": lote,
        "startup": {
            "runs": runs,
            "slowest_s": slowest["process_wall_s"],
            "slowest_vcpu_seconds": slowest["vcpu_seconds"],
            "ready_status": slowest["ready_status"],
        },
    }
    merge_result(output, result)
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="T1 startup benchmark")
    parser.add_argument("--lote", required=True)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_RESULT)
    parser.add_argument("--once", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    repo_root = args.repo_root.resolve()
    try:
        resolve_bench_lote(repo_root, args.lote)
        if args.once:
            print(json.dumps(run_once(repo_root)))
            return 0
        run_three(repo_root, args.lote, args.output)
    except Exception as error:  # noqa: BLE001
        print(f"ERROR {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
