#!/usr/bin/env bash
# Full iomcp Pi staging: boot config → optional reboot → deploy → verify.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$SCRIPT_DIR/lib.sh"
iomcp_resolve_pi
DO_REBOOT=0

for arg in "$@"; do
  case "$arg" in
    --reboot) DO_REBOOT=1 ;;
    -h|--help)
      echo "Usage: $0 [--reboot]"
      echo "  Stage Pi at \$IOMCP_PI or \$IOMCP_USER@\$IOMCP_HOST"
      echo "  (defaults: tap@raspberrypi.local — ask the user; these often differ)"
      exit 0
      ;;
  esac
done

log() { echo "[stage] $*"; }

log "Phase 1: SSH check"
ssh -o BatchMode=yes -o ConnectTimeout=10 "$PI" \
  'echo CONNECTED; uname -m; python3 --version; sudo -n true && echo SUDO_OK'

log "Phase 2: Boot config"
RESULT=$(ssh "$PI" 'bash -s' < "$SCRIPT_DIR/configure-pi-boot.sh")
echo "$RESULT"

if echo "$RESULT" | grep -q REBOOT_REQUIRED; then
  DO_REBOOT=1
fi

if [[ "$DO_REBOOT" -eq 1 ]]; then
  log "Phase 3: Rebooting Pi..."
  ssh "$PI" 'sudo reboot' 2>/dev/null || true
  log "Waiting for Pi to come back..."
  for i in $(seq 1 24); do
    if ssh -o BatchMode=yes -o ConnectTimeout=5 "$PI" 'echo up' 2>/dev/null; then
      log "Pi is back after ${i} attempts"
      break
    fi
    sleep 5
    if [[ "$i" -eq 24 ]]; then
      echo "ERROR: Pi did not return after reboot" >&2
      exit 1
    fi
  done
  sleep 3
  ssh "$PI" 'ls -la /dev/ttyGS0 /dev/serial0; ls /sys/class/udc'
else
  log "Phase 3: Skipping reboot (not needed)"
fi

log "Phase 4: Deploy relay-server"
"$SCRIPT_DIR/deploy-relay-server.sh"

log "Phase 5: Verify"
"$SCRIPT_DIR/verify.sh"

log "Staging complete."
