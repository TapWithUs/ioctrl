---
name: control-relays
description: >-
  Control iomcp relay channels 1-8 on an ESP32-C3 Super Mini via the iomcp CLI
  over USB CDC serial. Use when an agent needs to read or set relay state.
disable-model-invocation: true
---

# Control Relays

Control relays through the Mac-side `iomcp` CLI. The ESP32-C3 firmware must be
flashed and plugged in over USB-C (it holds GPIO so state persists until power loss).

## What this controls

- 8 relay channels (`1`–`8`)
- Active-LOW hardware (CLI `on` = relay ON)
- JSON responses on stdout
- Transport: USB CDC serial (`/dev/cu.usbmodem*`)

## Run on the Mac

Plug the Super Mini in via USB-C, then from the repo:

```bash
source .venv/bin/activate
python iomcp.py get all
python iomcp.py set 1 on
python iomcp.py set mask 10110000
```

Or with an explicit port:

```bash
IOMCP_SERIAL=/dev/cu.usbmodemXXXX python iomcp.py get all
```

## Command reference

- `iomcp get all`
- `iomcp get <n>` where `<n>` is `1`–`8`
- `iomcp set <n> on|off`
- `iomcp set all on|off`
- `iomcp set mask <bits>` — exactly 8 chars, e.g. `10110000`

## Recommended workflow

1. Confirm the board is present: `ls /dev/cu.usbmodem*`
2. Read state: `python iomcp.py get all`
3. Apply smallest change (single channel, all, or mask)
4. Re-read and verify

## Troubleshooting

- `No serial port configured` / auto-detect failed: set `serial_port` in `config.json` or `IOMCP_SERIAL`
- No response / timeout: close any other serial session (`screen`, Arduino Serial Monitor); unplug/replug
- Upload issues: hold BOOT, tap RST, release BOOT, then reflash (see AGENTS.md)
- Unexpected relay behavior: hardware is active-LOW; CLI `on` still means relay ON
