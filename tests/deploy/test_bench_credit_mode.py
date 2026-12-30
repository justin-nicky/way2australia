"""T1 credit-mode fields in the result JSON (Spec 018 R1, round 2 F4)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

RUNTIME_PATH = Path(__file__).resolve().parents[2] / "tools" / "bench" / "runtime.py"


def _load_runtime() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bench_runtime", RUNTIME_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/bench/runtime.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_throttled_phase_does_not_set_top_level_credit_mode() -> None:
    runtime = _load_runtime()
    assert runtime.top_level_credit_mode("load", "unlimited") == "unlimited"
    assert runtime.top_level_credit_mode("idle", "unlimited") == "unlimited"
    assert runtime.top_level_credit_mode("throttled", "standard") is None
    assert runtime.top_level_credit_mode("load", "") is None


def test_throttled_merge_keeps_load_credit_mode(tmp_path: Path) -> None:
    runtime = _load_runtime()
    path = tmp_path / "cpu-bench.json"
    runtime.merge_result(path, {"lote": "ml", "credit_mode": "unlimited"})
    runtime.merge_result(
        path,
        {
            "throttled": {
                "depth": 20,
                "n": 10,
                "credit_mode": "standard",
                "summary": {"rerank_p95_s": 1.0, "embed_p95_s": 0.2},
            }
        },
    )
    result = runtime.read_json(path)
    assert result["credit_mode"] == "unlimited"
    assert result["throttled"]["credit_mode"] == "standard"
