"""Model-free environment check for CI (Spec 016, R2).

Run after ``make setup`` as the workflow's "No model extras" step. The
deterministic gates never need a model, so the heavy extras must not be
importable in the default environment; if a dependency change pulls one in,
this script exits 1 and fails the job. It only checks importability via
``importlib.util.find_spec`` and never imports the modules.
"""

from __future__ import annotations

import importlib.util
import sys

HEAVY = ("torch", "sentence_transformers")


def main() -> int:
    """Return 1 (naming the importable heavy modules) or 0."""
    importable = [name for name in HEAVY if importlib.util.find_spec(name) is not None]
    if importable:
        print(
            "model-free check failed: importable model modules: "
            + ", ".join(importable),
            file=sys.stderr,
        )
        return 1
    print("model-free check: no heavy model modules importable")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
