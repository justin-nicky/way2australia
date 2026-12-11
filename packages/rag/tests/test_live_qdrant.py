"""Required-Qdrant mode of `live_qdrant.ensure_live_qdrant` (Spec 016 T1, R4).

Not `integration`-marked and needs no Qdrant: every probe targets an
unreachable URL on a freshly freed local port with a 1 s timeout, so these
tests run under `make verify`.
"""

import os
import socket
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from live_qdrant import REQUIRE_VARIABLE, ensure_live_qdrant, qdrant_required
from qdrant_client import QdrantClient

TESTS_DIR = Path(__file__).resolve().parent
TIMEOUT_S = 1


def _unreachable_url() -> str:
    """A `http://127.0.0.1:<port>` URL on a port that was just freed."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}"


def _client(url: str) -> QdrantClient:
    return QdrantClient(url=url, timeout=TIMEOUT_S)


@pytest.fixture
def unreachable_url() -> str:
    return _unreachable_url()


def test_required_flag_fails_instead_of_skipping(
    unreachable_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R4(a): W2A_REQUIRE_QDRANT=1 turns an unreachable Qdrant into a failure."""
    monkeypatch.setenv(REQUIRE_VARIABLE, "1")
    assert qdrant_required()
    with pytest.raises(pytest.fail.Exception) as excinfo:
        ensure_live_qdrant(_client(unreachable_url), unreachable_url)
    message = str(excinfo.value)
    assert unreachable_url in message
    assert REQUIRE_VARIABLE in message
    assert not isinstance(excinfo.value, pytest.skip.Exception)


def test_unset_flag_skips_with_existing_reason(
    unreachable_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R4(b): without the flag the skip reason text is unchanged."""
    monkeypatch.delenv(REQUIRE_VARIABLE, raising=False)
    assert not qdrant_required()
    with pytest.raises(pytest.skip.Exception) as excinfo:
        ensure_live_qdrant(_client(unreachable_url), unreachable_url)
    reason = str(excinfo.value)
    assert f"Qdrant is not reachable at {unreachable_url}" in reason
    assert "run `docker compose up -d qdrant`" in reason


@pytest.mark.parametrize("value", ["true", "0"])
def test_non_one_values_still_skip(
    unreachable_url: str, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    """R4(c): only the exact value "1" enables required mode."""
    monkeypatch.setenv(REQUIRE_VARIABLE, value)
    assert not qdrant_required()
    with pytest.raises(pytest.skip.Exception):
        ensure_live_qdrant(_client(unreachable_url), unreachable_url)


def _write_generated_test(tmp_path: Path, url: str) -> Path:
    test_file = tmp_path / "test_generated_require_qdrant.py"
    test_file.write_text(
        textwrap.dedent(
            f"""\
            import sys

            sys.path.insert(0, {str(TESTS_DIR)!r})

            from live_qdrant import ensure_live_qdrant
            from qdrant_client import QdrantClient


            def test_qdrant_probe():
                client = QdrantClient(url={url!r}, timeout={TIMEOUT_S})
                ensure_live_qdrant(client, {url!r})
            """
        ),
        encoding="utf-8",
    )
    return test_file


def _run_pytest(
    test_file: Path, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            str(test_file),
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        cwd=test_file.parent,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_required_flag_fails_end_to_end_through_pytest(tmp_path: Path) -> None:
    """R4(d): a one-test file fails under the flag; the control without it skips."""
    test_file = _write_generated_test(tmp_path, _unreachable_url())

    required_env = os.environ.copy()
    required_env[REQUIRE_VARIABLE] = "1"
    failed = _run_pytest(test_file, required_env)
    assert failed.returncode == 1
    assert "1 failed" in failed.stdout
    assert "skipped" not in failed.stdout

    optional_env = os.environ.copy()
    optional_env.pop(REQUIRE_VARIABLE, None)
    skipped = _run_pytest(test_file, optional_env)
    assert skipped.returncode == 0
    assert "1 skipped" in skipped.stdout
