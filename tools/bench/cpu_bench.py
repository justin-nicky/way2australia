"""CPU retrieval benchmark for T1 (Spec 018 R1, design §1).

Opens hybrid retrieval at depths 20, 10 and 5 with one uncapped embedder and
reranker. Records embed and rerank times from `stage_record()`. Makes no
Anthropic calls. `--lote` is required.
"""

from __future__ import annotations

import argparse
import sys
import threading
import time
from pathlib import Path
from typing import Any

from disk import disk_usage
from proc_sample import cpu_ticks, peak_memory, sample, vcpu_seconds_between
from rules import DEPTHS, is_steady, percentile, swaps_regularly
from runtime import (
    DEFAULT_RESULT,
    REPO_ROOT,
    golden_queries,
    guest,
    load_retrieval,
    merge_result,
    resolve_bench_lote,
    top_level_credit_mode,
    with_depth,
)
from way2australia_rag.ingestion.cli import build_embedder
from way2australia_rag.ingestion.config import (
    DEFAULT_CONFIG_PATH,
    load_ingestion_config,
    load_runtime_settings,
)
from way2australia_rag.rerank.build import build_reranker
from way2australia_rag.retrieval.base import Strategy
from way2australia_rag.retrieval.errors import RetrievalConfigurationError
from way2australia_rag.retrieval.opening import OpenedRetrieval, open_retrieval
from way2australia_rag.serving.locks import LockedEmbedder, LockedReranker
from way2australia_rag.serving.timing import RecordingRetriever, stage_record

LOAD_SECONDS = 45 * 60
EXTEND_SECONDS = 15 * 60
MAX_EXTENSIONS = 2
MIN_SAMPLES_PER_DEPTH = 40
IDLE_SECONDS = 10 * 60
THROTTLED_QUERIES = 10
SAMPLE_EVERY_S = 5.0
TOP_K = 5


class Sampler:
    def __init__(self) -> None:
        self.samples: list[dict[str, Any]] = []
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._run, name="bench-sampler", daemon=True
        )

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> list[dict[str, Any]]:
        self._stop.set()
        self._thread.join(timeout=SAMPLE_EVERY_S + 1.0)
        return list(self.samples)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.samples.append(sample())
            except Exception as error:  # noqa: BLE001
                print(f"ERROR sampler: {type(error).__name__}", file=sys.stderr)
                return
            self._stop.wait(SAMPLE_EVERY_S)


def _invalidate(result: Any) -> str | None:
    if result.fallback_reason is not None:
        return f"fallback:{result.fallback_reason}"
    if result.embedder_is_fake:
        return "fake_embedder"
    record = result.rerank
    if record is None:
        return "rerank_missing"
    if record.skipped_reason is not None:
        return f"rerank_skipped:{record.skipped_reason}"
    if record.is_fake:
        return "fake_reranker"
    return None


def _open_stacks(
    repo_root: Path,
) -> tuple[LockedEmbedder, LockedReranker, dict[int, OpenedRetrieval], Any, Any]:
    ingestion = load_ingestion_config(repo_root / DEFAULT_CONFIG_PATH)
    if ingestion.embedder.provider == "fake":
        raise RetrievalConfigurationError("cpu_bench needs the real BGE-M3 embedder")
    settings = load_runtime_settings(RetrievalConfigurationError)
    retrieval = load_retrieval(repo_root)
    if retrieval.rerank.provider == "fake":
        raise RetrievalConfigurationError("cpu_bench needs the real reranker")
    embedder = LockedEmbedder(build_embedder(ingestion, ingestion.embedder.provider))
    reranker = LockedReranker(build_reranker(retrieval.rerank, None))
    reranker.load()
    opened: dict[int, OpenedRetrieval] = {}
    try:
        for depth in DEPTHS:
            config = with_depth(retrieval, depth)
            stack = open_retrieval(
                Strategy.HYBRID,
                settings=settings,
                ingestion_config=ingestion,
                retrieval_config=config,
                provider=ingestion.embedder.provider,
                repo_root=repo_root,
                embedder_factory=lambda _c, _p, locked=embedder: locked,
                rerank=True,
                reranker_factory=lambda _c, _p, locked=reranker: locked,
                top_k=TOP_K,
            )
            if stack.fallback_reason is not None:
                stack.close()
                raise RuntimeError(f"open fell back: {stack.fallback_reason}")
            if stack.rerank_open_skip is not None:
                stack.close()
                raise RuntimeError(f"rerank skipped at open: {stack.rerank_open_skip}")
            stack.retriever = RecordingRetriever(stack.retriever)
            opened[depth] = stack
    except BaseException:
        for stack in opened.values():
            stack.close()
        embedder.close()
        reranker.close()
        raise
    return embedder, reranker, opened, settings, retrieval


def _close_stacks(
    embedder: LockedEmbedder,
    reranker: LockedReranker,
    opened: dict[int, OpenedRetrieval],
) -> None:
    for stack in opened.values():
        stack.close()
    embedder.close()
    reranker.close()


def _one_query(
    stack: OpenedRetrieval,
    query: str,
    access: Any,
    lote: Any,
) -> dict[str, Any]:
    started = time.perf_counter()
    busy_start, _total = cpu_ticks()
    with stage_record() as record:
        result = stack.retriever.retrieve(query, access, TOP_K, lote=lote)
    busy_end, _total_end = cpu_ticks()
    wall_s = time.perf_counter() - started
    reason = _invalidate(result)
    if reason is not None:
        raise RuntimeError(f"run invalidated: {reason}")
    if record.embed_ms is None or record.rerank_ms is None:
        raise RuntimeError("run invalidated: missing stage timings")
    return {
        "embed_ms": record.embed_ms,
        "rerank_ms": record.rerank_ms,
        "wall_s": wall_s,
        "vcpu_seconds": vcpu_seconds_between(busy_start, busy_end),
    }


def _summarise(rows: list[dict[str, Any]]) -> dict[str, float]:
    embed = [row["embed_ms"] / 1000.0 for row in rows]
    rerank = [row["rerank_ms"] / 1000.0 for row in rows]
    wall = [row["wall_s"] for row in rows]
    vcpu = [row["vcpu_seconds"] for row in rows]
    return {
        "n": float(len(rows)),
        "embed_p50_s": percentile(embed, 50),
        "embed_p95_s": percentile(embed, 95),
        "rerank_p50_s": percentile(rerank, 50),
        "rerank_p95_s": percentile(rerank, 95),
        "wall_p50_s": percentile(wall, 50),
        "wall_p95_s": percentile(wall, 95),
        "vcpu_seconds_per_query": sum(vcpu) / len(vcpu),
    }


def run_load(repo_root: Path, lote_code: str, output: Path) -> dict[str, Any]:
    queries = golden_queries(repo_root)
    if not queries:
        raise RuntimeError("no active golden queries")
    lote = resolve_bench_lote(repo_root, lote_code)
    embedder, reranker, opened, settings, _retrieval = _open_stacks(repo_root)
    access = guest(settings)
    sampler = Sampler()
    by_depth: dict[int, list[dict[str, Any]]] = {depth: [] for depth in DEPTHS}
    query_index = 0
    started = time.monotonic()
    busy_start, _ = cpu_ticks()
    sampler.start()
    extensions = 0
    try:

        def one_cycle() -> None:
            nonlocal query_index
            query = queries[query_index % len(queries)]
            query_index += 1
            for depth in DEPTHS:
                by_depth[depth].append(_one_query(opened[depth], query, access, lote))

        while True:
            elapsed = time.monotonic() - started
            counts_ok = all(
                len(by_depth[depth]) >= MIN_SAMPLES_PER_DEPTH for depth in DEPTHS
            )
            if elapsed >= LOAD_SECONDS and counts_ok:
                rerank_ms = [row["rerank_ms"] for row in by_depth[20]]
                if is_steady(rerank_ms) or extensions >= MAX_EXTENSIONS:
                    break
                extensions += 1
                extra_until = time.monotonic() + EXTEND_SECONDS
                while time.monotonic() < extra_until:
                    one_cycle()
                continue
            one_cycle()
    finally:
        samples = sampler.stop()
        busy_end, _ = cpu_ticks()
        _close_stacks(embedder, reranker, opened)

    oom = False
    if samples:
        oom = samples[-1]["oom_kill"] > samples[0]["oom_kill"]
    payload = {
        "lote": lote_code,
        "load": {
            "elapsed_s": time.monotonic() - started,
            "extensions": extensions,
            "steady": is_steady([row["rerank_ms"] for row in by_depth[20]]),
            "swaps_regularly": swaps_regularly(samples, oom_killed=oom),
            "memory": peak_memory(samples),
            "sample_count": len(samples),
            "vcpu_seconds": vcpu_seconds_between(busy_start, busy_end),
            "depths": {str(depth): _summarise(by_depth[depth]) for depth in DEPTHS},
            "samples": {
                str(depth): [
                    {
                        "embed_ms": row["embed_ms"],
                        "rerank_ms": row["rerank_ms"],
                        "wall_s": row["wall_s"],
                    }
                    for row in by_depth[depth]
                ]
                for depth in DEPTHS
            },
        },
        "disk": disk_usage(repo_root),
    }
    merge_result(output, payload)
    return payload


def run_idle(repo_root: Path, lote_code: str, output: Path) -> dict[str, Any]:
    resolve_bench_lote(repo_root, lote_code)
    embedder, reranker, opened, _settings, _retrieval = _open_stacks(repo_root)
    sampler = Sampler()
    started = time.monotonic()
    busy_start, _ = cpu_ticks()
    sampler.start()
    try:
        time.sleep(IDLE_SECONDS)
    finally:
        samples = sampler.stop()
        busy_end, _ = cpu_ticks()
        elapsed = time.monotonic() - started
        _close_stacks(embedder, reranker, opened)
    vcpu = vcpu_seconds_between(busy_start, busy_end)
    payload = {
        "idle": {
            "elapsed_s": elapsed,
            "vcpu_seconds": vcpu,
            "idle_vcpu_per_wall_second": vcpu / elapsed if elapsed else 0.0,
            "memory": peak_memory(samples),
            "sample_count": len(samples),
        }
    }
    merge_result(output, payload)
    return payload


def run_throttled(
    repo_root: Path, lote_code: str, output: Path, credit_mode: str
) -> dict[str, Any]:
    queries = golden_queries(repo_root)
    lote = resolve_bench_lote(repo_root, lote_code)
    embedder, reranker, opened, settings, _retrieval = _open_stacks(repo_root)
    access = guest(settings)
    rows: list[dict[str, Any]] = []
    sampler = Sampler()
    sampler.start()
    try:
        for index in range(THROTTLED_QUERIES):
            rows.append(
                _one_query(opened[20], queries[index % len(queries)], access, lote)
            )
    finally:
        samples = sampler.stop()
        _close_stacks(embedder, reranker, opened)
    payload = {
        "throttled": {
            "depth": 20,
            "n": len(rows),
            "summary": _summarise(rows),
            "memory": peak_memory(samples),
            "credit_mode": credit_mode or "standard",
        }
    }
    merge_result(output, payload)
    return payload


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="T1 CPU retrieval benchmark")
    parser.add_argument("--lote", required=True, help="LOTE code, e.g. ml")
    parser.add_argument(
        "--phase",
        choices=("load", "idle", "throttled"),
        required=True,
    )
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_RESULT)
    parser.add_argument("--instance-type", default="")
    parser.add_argument("--credit-mode", default="")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    repo_root = args.repo_root.resolve()
    meta: dict[str, Any] = {"lote": args.lote}
    if args.instance_type:
        meta["instance_type"] = args.instance_type
    recorded_mode = top_level_credit_mode(args.phase, args.credit_mode)
    if recorded_mode is not None:
        meta["credit_mode"] = recorded_mode
    merge_result(args.output, meta)
    try:
        if args.phase == "load":
            run_load(repo_root, args.lote, args.output)
        elif args.phase == "idle":
            run_idle(repo_root, args.lote, args.output)
        else:
            run_throttled(repo_root, args.lote, args.output, args.credit_mode)
    except Exception as error:  # noqa: BLE001
        print(f"ERROR {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    print(args.output)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
