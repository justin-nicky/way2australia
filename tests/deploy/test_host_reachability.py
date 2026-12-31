"""Contract tests for the T7 host DNS and time reachability script.

Reads the script as text. Needs no live server, network or AWS credentials.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "infra" / "host" / "check-reachability.sh"

DNS_CHECK = "getent hosts api.anthropic.com"
TIME_COMMAND = "chronyc tracking"
TIME_REFERENCE = "169.254.169.123"
STOP_MESSAGE = "Stop and contact Justin."


def reachability_script_problems(
    path: Path,
    *,
    text: str | None = None,
) -> list[str]:
    problems: list[str] = []
    if not path.is_file():
        return ["host: check-reachability.sh is missing"]

    body = path.read_text(encoding="utf-8") if text is None else text
    first_line = body.splitlines()[0] if body else ""
    if not first_line.startswith("#!") or "bash" not in first_line:
        problems.append("host: check-reachability.sh is not executable bash logic")
    if DNS_CHECK not in body:
        problems.append("host: DNS check getent hosts api.anthropic.com is missing")
    if TIME_COMMAND not in body:
        problems.append("host: time check chronyc tracking is missing")
    if TIME_REFERENCE not in body:
        problems.append("host: NTP reference 169.254.169.123 is missing")
    if STOP_MESSAGE not in body:
        problems.append("host: failure path does not tell the operator to stop")
    lowered = body.lower()
    if "reopen" in lowered or "open port" in lowered or "open the port" in lowered:
        problems.append("host: script suggests changing security-group ports")
    if "exit 1" not in body:
        problems.append("host: script does not exit non-zero on failure")
    return problems


class TestRealScript:
    def test_script_exists_and_encodes_checks(self) -> None:
        assert reachability_script_problems(SCRIPT_PATH) == []


class TestControls:
    def test_missing_script(self, tmp_path: Path) -> None:
        missing = tmp_path / "check-reachability.sh"
        problems = reachability_script_problems(missing)
        assert any("missing" in p for p in problems)

    def test_missing_shebang(self) -> None:
        text = SCRIPT_PATH.read_text(encoding="utf-8").replace(
            "#!/usr/bin/env bash\n",
            "",
            1,
        )
        problems = reachability_script_problems(SCRIPT_PATH, text=text)
        assert any("executable bash logic" in p for p in problems)

    def test_missing_getent(self) -> None:
        text = SCRIPT_PATH.read_text(encoding="utf-8").replace(DNS_CHECK, "true")
        problems = reachability_script_problems(SCRIPT_PATH, text=text)
        assert any("getent" in p for p in problems)

    def test_missing_chronyc_reference(self) -> None:
        text = SCRIPT_PATH.read_text(encoding="utf-8").replace(
            TIME_REFERENCE,
            "0.0.0.0",
        )
        problems = reachability_script_problems(SCRIPT_PATH, text=text)
        assert any("169.254.169.123" in p for p in problems)

    def test_suggests_reopening_ports(self) -> None:
        text = SCRIPT_PATH.read_text(encoding="utf-8") + "\n# reopen SG ports\n"
        problems = reachability_script_problems(SCRIPT_PATH, text=text)
        assert any("security-group" in p for p in problems)
