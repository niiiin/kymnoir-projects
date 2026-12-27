#!/usr/bin/env bash
# KYM CORE: passive local inventory for a newly provisioned Ubuntu host.
# No network requests, service probes, credentials, or configuration changes.
set -uo pipefail
printf 'KYM CORE host readiness (passive inventory only)\n'
printf 'UTC: '; date -u +'%Y-%m-%dT%H:%M:%SZ'
printf 'Hostname: '; hostname
printf 'OS: '; . /etc/os-release && printf '%s %s\n' "$ID" "$VERSION_ID"
printf 'Architecture: '; uname -m
printf 'User: '; id -un
printf 'Root user: '; if [ "$(id -u)" -eq 0 ]; then echo 'YES (do not install OpenClaw as root)'; else echo no; fi
printf 'Available RAM: '; awk '/MemAvailable:/ {printf "%.0f MiB\n",$2/1024}' /proc/meminfo
printf 'Free root disk: '; df -h / | awk 'NR==2 {print $4}'
for cmd in git python3 node npm docker openclaw nginx certbot ufw; do
  if command -v "$cmd" >/dev/null 2>&1; then
    printf '%s: installed (not executed)\n' "$cmd"
  else
    printf '%s: missing\n' "$cmd"
  fi
done
printf 'No network or service checks were performed. No configuration changes made.\n'
printf 'Do not paste credentials or tokens into reports.\n'
