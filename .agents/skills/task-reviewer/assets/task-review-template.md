### Review
- Model: <model id>
- Verdict: PASS | FAIL
- Commands: `make verify` → pass (N tests); `W2A_REQUIRE_QDRANT=1 make test-integration` → pass (M collected) when the task requires it; `<task check>` → pass
- Findings: F1 [BLOCKING|MAJOR|MINOR, IMPLEMENTATION|SPEC_DEFECT|NOT_VERIFIED, R#] <what> → <expected fix> (none on PASS)
- Summary for user (PASS only):
  - Changed: <what and where>
  - Verified by: <commands, tests>
  - Worth your attention: <decisions, risks, deviations; "nothing" if none>
  - Reading order (follow the flow: entry point → core logic → models/errors/config → tests):
    1. `<path>` → `<Class.method>`: <its role in the flow>
    2. ...
    N. Supporting edits: <test doubles, Makefile, docs>
- Usage: (orchestrator)
