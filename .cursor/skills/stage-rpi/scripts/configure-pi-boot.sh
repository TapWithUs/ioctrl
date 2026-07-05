#!/usr/bin/env bash
# Configure Pi boot for iomcp: USB gadget serial, hardware UART, python deps.
# Run on the Pi (invoked via SSH from stage.sh or directly).
set -euo pipefail

CONFIG="/boot/firmware/config.txt"
CMDLINE="/boot/firmware/cmdline.txt"
MODULES="/etc/modules-load.d/iomcp-gadget.conf"
CHANGED=0

log() { echo "[configure-pi-boot] $*"; }

backup() {
  local f="$1"
  if [[ -f "$f" && ! -f "${f}.iomcp.bak" ]]; then
    sudo cp "$f" "${f}.iomcp.bak"
    log "Backed up $f"
  fi
}

ensure_line_in_section() {
  local file="$1" section="$2" line="$3"
  if grep -qxF "$line" "$file" 2>/dev/null; then
    return 0
  fi
  backup "$file"
  if grep -qxF "[$section]" "$file"; then
    sudo sed -i "/\\[$section\\]/a $line" "$file"
  else
    echo -e "\n[$section]\n$line" | sudo tee -a "$file" >/dev/null
  fi
  log "Added to [$section]: $line"
  CHANGED=1
}

log "Configuring boot for iomcp..."

if [[ ! -f "$CONFIG" ]]; then
  echo "ERROR: $CONFIG not found — is this Raspberry Pi OS?" >&2
  exit 1
fi

backup "$CONFIG"
backup "$CMDLINE"

# Hardware UART
ensure_line_in_section "$CONFIG" "all" "enable_uart=1"

# USB gadget (Pi Zero data port → /dev/ttyGS0)
# dwc2 must live under [all] — stock images put a host-mode dwc2 under [cm5] which
# Pi Zero ignores, leaving g_serial with no UDC.
if awk '/^\[all\]/{found=1} found && /^dtoverlay=dwc2/{exit 0} END{exit 1}' "$CONFIG"; then
  log "dwc2 already in [all]"
else
  ensure_line_in_section "$CONFIG" "all" "dtoverlay=dwc2"
fi

# cmdline modules-load ensures dwc2 binds before g_serial (modules-load.d alone is too late)
if ! grep -q 'modules-load=dwc2,g_serial' "$CMDLINE"; then
  backup "$CMDLINE"
  sudo sed -i 's/rootwait/rootwait modules-load=dwc2,g_serial/' "$CMDLINE"
  log "Added modules-load=dwc2,g_serial to cmdline"
  CHANGED=1
fi

# Kernel modules for USB serial gadget
if [[ ! -f "$MODULES" ]] || ! grep -q g_serial "$MODULES" 2>/dev/null; then
  echo -e "dwc2\ng_serial" | sudo tee "$MODULES" >/dev/null
  log "Wrote $MODULES"
  CHANGED=1
fi

# Free hardware UART for relay protocol (disable login console on serial)
for unit in serial-getty@ttyAMA0.service serial-getty@ttyS0.service; do
  if systemctl is-enabled "$unit" &>/dev/null; then
    sudo systemctl disable --now "$unit" || true
    log "Disabled $unit"
    CHANGED=1
  fi
done

# Python venv support
if ! dpkg -s python3-venv &>/dev/null; then
  log "Installing python3-venv..."
  sudo apt-get update -qq
  sudo apt-get install -y python3-venv
fi

if [[ "$CHANGED" -eq 1 ]]; then
  log "Boot config changed — reboot required for USB gadget."
  echo "REBOOT_REQUIRED"
else
  log "Boot config already correct."
  # Still report if ttyGS0 is missing despite config being set
  if [[ ! -e /dev/ttyGS0 ]]; then
    echo "REBOOT_REQUIRED"
  else
    echo "OK"
  fi
fi
