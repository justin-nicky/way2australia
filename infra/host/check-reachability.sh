#!/usr/bin/env bash
# Confirm DNS and VPC time sync on the production host after apply.
# On failure, stop and contact Justin. Do not change security-group rules.

set -euo pipefail

fail() {
  printf '%s\n' "$1" >&2
  printf '%s\n' "Stop and contact Justin." >&2
  exit 1
}

if ! getent hosts api.anthropic.com >/dev/null; then
  fail "DNS check failed: getent hosts api.anthropic.com did not succeed."
fi

if ! tracking="$(chronyc tracking)"; then
  fail "Time check failed: chronyc tracking did not succeed."
fi

if ! printf '%s\n' "$tracking" | grep -F -q '169.254.169.123'; then
  fail "Time check failed: chronyc tracking does not show reference 169.254.169.123."
fi

printf '%s\n' "DNS and time checks passed."
