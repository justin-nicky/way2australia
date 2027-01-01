#!/usr/bin/env bash
# Install Way2Australia host files on Ubuntu 24.04 (Spec 018 T7).
# Does not start Caddy: secrets are stored after install. Does not change
# security-group ports. On DNS/time failure, stop and contact Justin.

set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  printf '%s\n' "install.sh must run as root" >&2
  exit 1
fi

HERE="$(cd "$(dirname "$0")" && pwd)"
OPT=/opt/w2a
SRV=/srv/w2a

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-compose-v2 chrony curl ca-certificates python3 tar gzip unzip gnupg

systemctl enable --now docker

# AWS CLI v2 is required at boot: /opt/w2a/w2a runs `aws ssm get-parameter`.
# Ubuntu 24.04 has no awscli deb. Outbound is TCP 80/443 only, so the official
# versioned Linux x86_64 zip is fetched over HTTPS.
# Pin: AWS CLI v2 2.39.6 (same version as the operator CLI recorded 2027-01-01).
# Bundle: https://awscli.amazonaws.com/awscli-exe-linux-x86_64-2.39.6.zip
# Verify: AWS-published detached PGP signature (.sig) and the AWS CLI team
# key fingerprint FB5D B77F D5C1 18B8 0511 ADA8 A631 0ACC 4672 475C.
# Fail closed if download, fingerprint, signature, install, PATH, or
# `aws --version` fails. Do not change security-group ports.
install_aws_cli_v2() {
  local version="2.39.6"
  local zip_name="awscli-exe-linux-x86_64-${version}.zip"
  local zip_url="https://awscli.amazonaws.com/${zip_name}"
  local sig_url="${zip_url}.sig"
  local key_url="https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html"
  local expected_fpr="FB5DB77FD5C118B80511ADA8A6310ACC4672475C"
  local work
  work="$(mktemp -d)"
  trap 'rm -rf "$work"' RETURN

  if [[ "$(uname -m)" != "x86_64" ]]; then
    printf '%s\n' "AWS CLI install failed: host is not x86_64." >&2
    exit 1
  fi

  if ! curl -fsSL "$zip_url" -o "$work/$zip_name"; then
    printf '%s\n' "AWS CLI install failed: could not download ${zip_url}." >&2
    exit 1
  fi
  if ! curl -fsSL "$sig_url" -o "$work/${zip_name}.sig"; then
    printf '%s\n' "AWS CLI install failed: could not download ${sig_url}." >&2
    exit 1
  fi
  if ! curl -fsSL "$key_url" -o "$work/aws-cli-install.html"; then
    printf '%s\n' "AWS CLI install failed: could not download the AWS CLI public key page." >&2
    exit 1
  fi
  if ! python3 - "$work/aws-cli-install.html" "$work/aws-cli-public-key.asc" <<'PY'
import pathlib
import re
import sys

html = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
text = re.sub(r"<[^>]+>", "", html)
match = re.search(
    r"-----BEGIN PGP PUBLIC KEY BLOCK-----.*?-----END PGP PUBLIC KEY BLOCK-----",
    text,
    re.S,
)
if match is None:
    raise SystemExit(1)
pathlib.Path(sys.argv[2]).write_text(match.group(0).strip() + "\n", encoding="utf-8")
PY
  then
    printf '%s\n' "AWS CLI install failed: AWS CLI public key block was not found." >&2
    exit 1
  fi

  export GNUPGHOME="$work/gnupg"
  mkdir -m 0700 "$GNUPGHOME"
  if ! gpg --batch --import "$work/aws-cli-public-key.asc"; then
    printf '%s\n' "AWS CLI install failed: could not import the AWS CLI public key." >&2
    exit 1
  fi
  actual_fpr="$(gpg --batch --with-colons --fingerprint | awk -F: '/^fpr:/ { print $10; exit }')"
  if [[ "$actual_fpr" != "$expected_fpr" ]]; then
    printf '%s\n' "AWS CLI install failed: public key fingerprint mismatch." >&2
    exit 1
  fi
  if ! gpg --batch --verify "$work/${zip_name}.sig" "$work/$zip_name"; then
    printf '%s\n' "AWS CLI install failed: PGP signature verification failed." >&2
    exit 1
  fi
  unset GNUPGHOME

  if ! unzip -q "$work/$zip_name" -d "$work"; then
    printf '%s\n' "AWS CLI install failed: could not unzip the verified bundle." >&2
    exit 1
  fi
  if ! "$work/aws/install" --update; then
    printf '%s\n' "AWS CLI install failed: aws/install did not succeed." >&2
    exit 1
  fi
}

install_aws_cli_v2

if ! command -v aws >/dev/null; then
  printf '%s\n' "AWS CLI install failed: aws is not on PATH." >&2
  exit 1
fi
if ! aws --version >/dev/null; then
  printf '%s\n' "AWS CLI install failed: aws --version failed." >&2
  exit 1
fi
if ! aws --version 2>&1 | grep -F -q 'aws-cli/2.39.6'; then
  printf '%s\n' "AWS CLI install failed: aws --version is not the pinned 2.39.6." >&2
  exit 1
fi

# Amazon Time Sync. T6 closed outbound UDP 123, so public NTP pools cannot
# be reached. Do not change security-group ports.
install -d -m 0755 /etc/chrony/sources.d
printf '%s\n' 'server 169.254.169.123 prefer iburst' \
  > /etc/chrony/sources.d/amazon-time-sync.sources
if [[ -f /etc/chrony/sources.d/ubuntu-ntp-pools.sources ]]; then
  mv /etc/chrony/sources.d/ubuntu-ntp-pools.sources \
    /etc/chrony/sources.d/ubuntu-ntp-pools.sources.disabled
fi
if [[ -f /etc/chrony/chrony.conf ]]; then
  sed -i -E 's/^(pool|server|peer)[[:space:]]/# \1 /' /etc/chrony/chrony.conf
fi
systemctl enable chrony
systemctl restart chrony

install -d -m 0755 "$OPT" "$OPT/caddy"
install -d -m 0755 \
  "$SRV/hf-cache" \
  "$SRV/qdrant" \
  "$SRV/lexical" \
  "$SRV/caddy-data" \
  "$SRV/state"
install -d -m 0750 /var/lib/way2australia
chown 10001:10001 "$SRV/hf-cache" "$SRV/lexical" /var/lib/way2australia

install -m 0755 "$HERE/w2a.py" "$OPT/w2a"
install -m 0644 "$HERE/compose.yaml" "$OPT/compose.yaml"
install -m 0644 "$HERE/Caddyfile.tmpl" "$OPT/Caddyfile.tmpl"
install -m 0644 "$HERE/w2a.service" /etc/systemd/system/w2a.service
install -m 0755 "$HERE/check-reachability.sh" "$OPT/check-reachability.sh"

if [[ -f "$HERE/deploy.json" ]]; then
  install -m 0644 "$HERE/deploy.json" "$OPT/deploy.json"
elif [[ -f "$HERE/../deploy.json" ]]; then
  install -m 0644 "$HERE/../deploy.json" "$OPT/deploy.json"
else
  printf '%s\n' "deploy.json is missing" >&2
  exit 1
fi

systemctl daemon-reload
systemctl enable w2a.service

# chrony may need a short wait after restart before Amazon Time Sync is
# the selected reference. Poll, then run the same stop-on-failure check.
synced=0
for _ in $(seq 1 60); do
  if tracking="$(chronyc -n tracking 2>/dev/null)" \
    && printf '%s\n' "$tracking" | grep -F -q '169.254.169.123'; then
    synced=1
    break
  fi
  sleep 1
done
if [[ "$synced" -ne 1 ]]; then
  printf '%s\n' "Time check failed: chronyc tracking does not show reference 169.254.169.123." >&2
  printf '%s\n' "Stop and contact Justin." >&2
  exit 1
fi

"$OPT/check-reachability.sh"

printf '%s\n' "Host files installed. Store secrets, then run: /opt/w2a/w2a caddy-only"
