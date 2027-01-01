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
apt-get install -y docker.io docker-compose-v2 chrony curl ca-certificates python3 tar gzip

systemctl enable --now docker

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

"$OPT/check-reachability.sh"

printf '%s\n' "Host files installed. Store secrets, then run: /opt/w2a/w2a caddy-only"
