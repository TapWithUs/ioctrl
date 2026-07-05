#!/usr/bin/env bash
# Verify iomcp relay-server on Pi.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$SCRIPT_DIR/lib.sh"
iomcp_resolve_pi
FAIL=0

check() {
  local desc="$1"
  shift
  if "$@"; then
    echo "OK  $desc"
  else
    echo "FAIL $desc"
    FAIL=1
  fi
}

echo "=== iomcp Pi verification ($PI) ==="

check "SSH reachable" \
  ssh -o BatchMode=yes -o ConnectTimeout=10 "$PI" 'true'

check "relay-server active" \
  ssh -o BatchMode=yes "$PI" 'systemctl is-active relay-server.service' 2>/dev/null

check "HTTP /health on Pi" \
  ssh -o BatchMode=yes "$PI" 'curl -sf --max-time 5 http://127.0.0.1:8080/health | grep -q ok'

HTTP="http://${PI_HOST}:8080"

check "HTTP /relays from Mac" \
  bash -c 'resp=$(curl -sf --max-time 5 "$1/relays") && [[ "$resp" == *relays* ]]' _ "$HTTP"

check "/dev/serial0 exists" \
  ssh -o BatchMode=yes "$PI" 'test -e /dev/serial0'

check "/dev/ttyGS0 exists" \
  ssh -o BatchMode=yes "$PI" 'test -e /dev/ttyGS0'

check "Serial listener in journal" \
  ssh -o BatchMode=yes "$PI" \
  'journalctl -u relay-server.service --no-pager -n 50 | grep -q "Serial server listening"'

echo "--- relay states ---"
curl -sf --max-time 5 "$HTTP/relays" 2>/dev/null || true
echo

if [[ "$FAIL" -eq 0 ]]; then
  echo "=== All checks passed ==="
  exit 0
else
  echo "=== Some checks failed ==="
  ssh -o BatchMode=yes "$PI" 'journalctl -u relay-server.service -n 15 --no-pager' 2>/dev/null || true
  exit 1
fi
