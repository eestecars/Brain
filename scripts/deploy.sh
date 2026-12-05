#!/usr/bin/env bash
# Deploy the Brain code to the car over Wi-Fi.
#
# Usage:
#   PI_HOST=192.168.50.1 PI_USER=pi PI_PATH=/home/pi/Brain ./scripts/deploy.sh check
#   ./scripts/deploy.sh pull      # the car pulls the latest master from GitHub
#   ./scripts/deploy.sh rsync     # copy the working tree as it is (quick tests only)
#
# Extra env vars:
#   SERVICE=brain     systemd unit to restart after deploy (empty = skip)
#   DEPLOY_BATCH=1    never prompt for a password (default: prompt allowed)
#   DRY_RUN=1         print the commands instead of running the remote ones
#
# Defaults target the demo image (Wi-Fi BFMCDemoCar, dashboard on 192.168.50.1).
# Confirm PI_PATH once on the real car with:  ssh pi@192.168.50.1 'ls ~'

set -euo pipefail

PI_HOST="${PI_HOST:-192.168.50.1}"
PI_USER="${PI_USER:-pi}"
PI_PATH="${PI_PATH:-/home/pi/Brain}"
SERVICE="${SERVICE:-brain}"
DRY_RUN="${DRY_RUN:-0}"

SSH_OPTS=(-o ConnectTimeout=6 -o StrictHostKeyChecking=accept-new)
if [ "${DEPLOY_BATCH:-0}" = "1" ]; then
  SSH_OPTS+=(-o BatchMode=yes)
fi

say()  { printf '\033[1;36m[deploy]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[deploy]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[deploy] %s\033[0m\n' "$*" >&2; exit 1; }

remote() { ssh "${SSH_OPTS[@]}" "${PI_USER}@${PI_HOST}" "$@"; }

usage() {
  sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

MODE="check"
for arg in "$@"; do
  case "$arg" in
    check|pull|rsync) MODE="$arg" ;;
    -h|--help|help)   usage 0 ;;
    *)                fail "unknown argument '$arg' (use: check | pull | rsync)" ;;
  esac
done

say "car: ${PI_USER}@${PI_HOST}:${PI_PATH}  mode: ${MODE}"

# 1. Reachability and SSH -------------------------------------------------------
say "checking ssh on ${PI_HOST} ..."
remote 'true' || fail "ssh to ${PI_USER}@${PI_HOST} failed.
  - are you on the BFMCDemoCar Wi-Fi?
  - is the car powered on?
  - if it asks for a password, no key is installed (see docs/deploy.md)"

# 2. The remote directory must exist and look like our checkout -----------------
say "checking ${PI_PATH} on the car ..."
remote "test -d '${PI_PATH}'" || fail "directory ${PI_PATH} does not exist on the car.
  Run: ssh ${PI_USER}@${PI_HOST} 'ls ~' and set PI_PATH to the real location."

if [ "${MODE}" = "check" ]; then
  remote "test -d '${PI_PATH}/.git'" || warn "no .git in ${PI_PATH}: 'pull' will not work there, use 'rsync'"
  remote "python3 --version" || warn "python3 not found on the car"
  say "check finished. Nothing was changed."
  exit 0
fi

# 3. Deploy ---------------------------------------------------------------------
if [ "$MODE" = "pull" ]; then
  cmd="cd '${PI_PATH}' && git fetch --all --prune && git checkout master && git pull --ff-only && git log --oneline -1"
  say "pulling master on the car"
  if [ "$DRY_RUN" = "1" ]; then
    say "dry run: ${cmd}"
  else
    remote "$cmd" || fail "git pull failed on the car (local changes or detached HEAD?)"
  fi
elif [ "$MODE" = "rsync" ]; then
  command -v rsync >/dev/null 2>&1 || fail "rsync is not installed locally"
  say "syncing the working tree"
  if [ "$DRY_RUN" = "1" ]; then
    say "dry run: rsync ./src/ -> ${PI_USER}@${PI_HOST}:${PI_PATH}/src/"
  else
    rsync -av --delete \
      --exclude '.git' --exclude '__pycache__' --exclude '.venv' --exclude 'logs' \
      ./src/ "${PI_USER}@${PI_HOST}:${PI_PATH}/src/"
  fi
fi

# 4. Restart the service if one is installed ------------------------------------
if [ -n "$SERVICE" ]; then
  say "restarting ${SERVICE} (skipped if the unit does not exist)"
  if [ "$DRY_RUN" = "1" ]; then
    say "dry run: systemctl restart ${SERVICE}"
  else
    remote "sudo systemctl restart '${SERVICE}' 2>/dev/null && echo restarted || echo 'no ${SERVICE} service, start it manually'"
  fi
fi

say "done. Dashboard: http://${PI_HOST}:4200"
