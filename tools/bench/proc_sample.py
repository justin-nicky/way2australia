"""Linux `/proc` samples for the T1 benchmark (design §1)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

MEMINFO = Path("/proc/meminfo")
VMSTAT = Path("/proc/vmstat")
STAT = Path("/proc/stat")
CLK_TCK = 100.0


def _require_linux() -> None:
    if not MEMINFO.is_file():
        raise RuntimeError("T1 sampling needs Linux /proc (run this on the EC2 host)")


def _meminfo_kib() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in MEMINFO.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 2:
            values[parts[0].rstrip(":")] = int(parts[1])
    return values


def _vmstat() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in VMSTAT.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2:
            values[parts[0]] = int(parts[1])
    return values


def cpu_ticks() -> tuple[int, int]:
    """Return (busy ticks, total ticks) from the aggregate `cpu` line."""
    first = STAT.read_text(encoding="utf-8").splitlines()[0]
    fields = [int(part) for part in first.split()[1:]]
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
    total = sum(fields)
    busy = total - idle
    return busy, total


def vcpu_seconds_between(start_busy: int, end_busy: int) -> float:
    return max(0.0, (end_busy - start_busy) / CLK_TCK)


def sample() -> dict[str, Any]:
    _require_linux()
    mem = _meminfo_kib()
    vm = _vmstat()
    available_kib = mem.get("MemAvailable", mem.get("MemFree", 0))
    swap_total = mem.get("SwapTotal", 0)
    swap_free = mem.get("SwapFree", 0)
    busy, total = cpu_ticks()
    return {
        "mem_available_mib": available_kib / 1024.0,
        "swap_used_mib": max(0, swap_total - swap_free) / 1024.0,
        "swap_in": vm.get("pswpin", 0),
        "swap_out": vm.get("pswpout", 0),
        "oom_kill": vm.get("oom_kill", 0),
        "cpu_busy_ticks": busy,
        "cpu_total_ticks": total,
    }


def peak_memory(samples: list[dict[str, Any]]) -> dict[str, float]:
    if not samples:
        return {"min_mem_available_mib": 0.0, "peak_swap_used_mib": 0.0}
    return {
        "min_mem_available_mib": min(float(s["mem_available_mib"]) for s in samples),
        "peak_swap_used_mib": max(float(s["swap_used_mib"]) for s in samples),
    }
