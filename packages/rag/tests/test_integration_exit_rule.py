"""`make test-integration` exit rule under `W2A_REQUIRE_QDRANT` (Spec 016 T1, R4).

`INTEGRATION_ARGS="-k w2a_no_such_test"` collects no test, so pytest exits 5
without touching Qdrant; the flag decides whether make still maps that to 0.
Not `integration`-marked: the runs only collect, so they belong to `make verify`.
"""

import os
import subprocess

from conftest import REPO_ROOT

NO_MATCH = "INTEGRATION_ARGS=-k w2a_no_such_test"


def _run_make(extra_env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.pop("W2A_REQUIRE_QDRANT", None)
    # A `make` argument (make verify W2A_REQUIRE_QDRANT=1) reaches the nested
    # make through MAKEFLAGS/MAKEOVERRIDES instead of the environment.
    env.pop("MAKEFLAGS", None)
    env.pop("MAKEOVERRIDES", None)
    env.update(extra_env)
    return subprocess.run(
        ["make", "test-integration", NO_MATCH],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )


def test_empty_collection_exits_nonzero_under_flag() -> None:
    """R4(d): with W2A_REQUIRE_QDRANT=1 an empty collection is a failure."""
    result = _run_make({"W2A_REQUIRE_QDRANT": "1"})
    assert result.returncode != 0
    # pytest exited 5 (collection emptied by -k); make must not map it to 0.
    assert "Error 5" in result.stderr
    assert "deselected" in result.stdout


def test_empty_collection_still_exits_zero_without_flag() -> None:
    """Control: without the flag the old 5 → 0 mapping stays."""
    result = _run_make({})
    assert result.returncode == 0
    assert "deselected" in result.stdout
