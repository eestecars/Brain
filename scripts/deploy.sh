#!/usr/bin/env bash
# Deploy the Brain code to the car over Wi-Fi.
#
# Usage:
#   PI_HOST=192.168.50.1 PI_USER=pi PI_PATH=/home/pi/Brain ./scripts/deploy.sh
#
# Defaults target the demo image (Wi-Fi BFMCDemoCar, dashboard on 192.168.50.1).
# Confirm PI_PATH once on the real car with:  ssh pi@192.168.50.1 'ls ~'
#
# Two modes:
#   pull   (default) - the car pulls the latest main from GitHub
#   rsync             - copy the working tree as it is (use for quick tests, not for merging)

set -euo pipefail

PI_HOST="${PI_HOST:-192.168.50.1}"
PI_USER="${PI_USER:-pi}"
PI_PATH="${PI_PATH:-/home/pi/Brain}"
MODE="${1:-pull}"

say() { printf '\033[1;36m[deploy]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[deploy] %s\033[0m\n' "$*" >&2; exit 1; }

say "car: ${PI_USER}@${PI_HOST}:${PI_PATH}, mode: ${MODE}"

# 1. Reachability
ping -c 1 -W 2 "$PI_HOST" >/dev/null 2>&1 \
  || fail "cannot reach ${PI_HOST}. Are you on the BFMCDemoCar Wi-Fi?"

ssh -o ConnectTimeout=5 -o BatchMode=yes "${PI_USER}@${PI_HOST}" 'true' 2>/dev/null \
  || fail "ssh to ${PI_USER}@${PI_HOST} failed. Check the key or the password auth."

case "$MODE" in
  pull)
    say "pulling master on the car"
    ssh "${PI_USER}@${PI_HOST}" "cd '${PI_PATH}' && git fetch --all --prune && git checkout master && git pull --ff-only"
    ;;
  rsync)
    say "syncing the working tree"
    command -v rsync >/dev/null 2>&1 || fail "rsync is not installed locally"
    rsync -av --delete \
      --exclude '.git' --exclude '__pycache__' --exclude '.venv' --exclude 'logs' \
      ./src/ "${PI_USER}@${PI_HOST}:${PI_PATH}/src/"
    ;;
  *)
    fail "unknown mode '${MODE}'. Use 'pull' or 'rsync'."
    ;;
esac

# 2. Restart the Brain service, if it is installed as a service.
say "restarting the Brain service (ignore the error if it is not a service yet)"
ssh "${PI_USER}@${PI_HOST}" 'sudo systemctl restart brain 2>/dev/null || echo "no brain service, start it manually"' || true

say "done. Open the dashboard at http://${PI_HOST}:4200"
