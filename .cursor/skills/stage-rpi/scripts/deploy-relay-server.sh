#!/usr/bin/env bash
# Deploy iomcp relay-server to Pi from Mac.
set -euo pipefail

DEPLOY_PATH="${IOMCP_DEPLOY_PATH:-relay-server}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$SCRIPT_DIR/lib.sh"
iomcp_resolve_pi
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"

log() { echo "[deploy] $*"; }

log "Deploying from $REPO_ROOT to $PI:~/$DEPLOY_PATH"

rsync -av --delete \
  --exclude .venv \
  --exclude __pycache__ \
  --exclude .git \
  "$REPO_ROOT/" "$PI:~/$DEPLOY_PATH/"

ssh "$PI" bash -s -- "$DEPLOY_PATH" <<'REMOTE'
set -euo pipefail
DEPLOY_PATH="$1"
cd ~/"$DEPLOY_PATH"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

# Template unit hardcodes User=tap; substitute the actual login user.
USER=$(whoami)
sed "s|User=tap|User=${USER}|g; s|/home/tap|${HOME}|g" \
  systemd/relay-server.service | sudo tee /etc/systemd/system/relay-server.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable relay-server.service
sudo systemctl restart relay-server.service

sleep 2
systemctl is-active relay-server.service
REMOTE

log "Deploy complete."
