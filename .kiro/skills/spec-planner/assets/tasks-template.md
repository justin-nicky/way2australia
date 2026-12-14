# <NNN> — <Feature> Tasks

Status: draft

## T1 — <Task>

**State:** not started
**Requirements:** R1

- [ ] ...

### Verification

- `make ...` / named test or check

## T<N> — Final verification and handoff

**State:** not started
**Requirements:** Definition of Done

- [ ] Run spec-wide checks (`make verify` and `W2A_REQUIRE_QDRANT=1 make test-integration`, plus any spec-specific commands).
- [ ] Update `docs/project/CURRENT_STATE.md` (state: all tasks approved, or verified after merge).
- [ ] Record durable decisions in `docs/project/DECISIONS.md` if needed.

### Verification

- All commands above pass; results recorded in the implementer handoff.
