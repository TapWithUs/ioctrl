# Shared SSH target for iomcp staging scripts.
# shellcheck shell=bash
#
# Set any of:
#   IOMCP_PI              full target, e.g. pi@myrelay.local
#   IOMCP_USER + IOMCP_HOST   when PI is split (defaults: tap, raspberrypi.local)

iomcp_resolve_pi() {
  if [[ -n "${IOMCP_PI:-}" ]]; then
    PI="$IOMCP_PI"
  else
    PI="${IOMCP_USER:-tap}@${IOMCP_HOST:-raspberrypi.local}"
  fi

  if [[ "$PI" == *@* ]]; then
    PI_USER="${PI%%@*}"
    PI_HOST="${PI#*@}"
  else
    PI_USER="${IOMCP_USER:-tap}"
    PI_HOST="$PI"
    PI="${PI_USER}@${PI_HOST}"
  fi
}
