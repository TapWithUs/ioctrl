---
name: stage-rpi
description: >-
  Stage a fresh Raspberry Pi Zero for the iomcp relay-server project: OS
  prerequisites, USB gadget serial, UART, SSH keys, deploy, systemd, verify.
  Use when setting up a new Pi, re-staging after SD reflash, replacing a dead
  Pi, or when the user mentions relay-server deploy or Pi provisioning for iomcp.
  Hostname and SSH user vary per device — ask before assuming defaults.
---

# Stage Raspberry Pi for iomcp

End-to-end workflow to bring a Pi Zero from fresh SD card to running relay-server.

**Ask the user for SSH target before staging.** Hostname and login user vary per SD card / Imager setup — do not assume `tap@raspberrypi.local` unless confirmed.

## SSH target

| Variable | Example | Notes |
|----------|---------|-------|
| `IOMCP_PI` | `pi@relay-box.local` | Full `user@host` (preferred) |
| `IOMCP_USER` | `pi` | Used with `IOMCP_HOST` if `IOMCP_PI` unset |
| `IOMCP_HOST` | `relay-box.local` | mDNS (`.local`) or IP |
| `IOMCP_DEPLOY_PATH` | `relay-server` | Remote directory under `$HOME` |

Examples:

```bash
IOMCP_PI=pi@myzero.local .cursor/skills/stage-rpi/scripts/stage.sh --reboot
IOMCP_USER=pi IOMCP_HOST=192.168.1.42 .cursor/skills/stage-rpi/scripts/verify.sh
```

## Other defaults

| Setting | Value |
|---------|-------|
| Deploy path | `~/relay-server` |
| HTTP port | `8080` |
| Serial baud | `115200` |

## Prerequisites (user, before agent runs)

1. Flash **Raspberry Pi OS Lite** (64-bit OK on Pi Zero 2; 32-bit on Pi Zero W) with Raspberry Pi Imager:
   - Hostname and user: **whatever the user chose** (note both for later)
   - Enable SSH (public-key preferred)
   - Configure WiFi (same LAN as Mac)
2. Boot the Pi, wait for `<hostname>.local` to resolve (or use its IP).
3. If SSH key auth is not pre-seeded in Imager, run once from Mac:

```bash
ssh-copy-id USER@HOSTNAME.local
```

4. Confirm passwordless SSH and sudo (replace `USER@HOST`):

```bash
ssh -o BatchMode=yes USER@HOST 'sudo -n true && echo OK'
```

If sudo needs a password, the user must run `sudo visudo` on the Pi and add:
`<USER> ALL=(ALL) NOPASSWD:ALL`

## Quick start (automated)

From the iomcp repo root on the Mac:

```bash
IOMCP_PI=USER@HOST .cursor/skills/stage-rpi/scripts/stage.sh --reboot
```

This runs boot config → deploy → verify. Pass `--reboot` to reboot after boot-config changes (required for USB gadget).

Individual steps:

```bash
.cursor/skills/stage-rpi/scripts/configure-pi-boot.sh   # SSH: boot + serial + python deps
.cursor/skills/stage-rpi/scripts/deploy-relay-server.sh # rsync + venv + systemd
.cursor/skills/stage-rpi/scripts/verify.sh               # health checks
```

## Agent workflow

Copy this checklist and track progress:

```
Staging progress:
- [ ] Phase 0: User flashed SD + Pi on network
- [ ] Phase 1: SSH + sudo verified
- [ ] Phase 2: Boot config (USB gadget + UART)
- [ ] Phase 3: Reboot (if boot config changed)
- [ ] Phase 4: Deploy relay-server
- [ ] Phase 5: Verify HTTP + serial + systemd
```

### Phase 1 — Connectivity

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 "$IOMCP_PI" \
  'echo CONNECTED; uname -m; python3 --version; sudo -n true && echo SUDO_OK'
```

(Set `IOMCP_PI=user@host` first, or export `IOMCP_USER` / `IOMCP_HOST`.)

Stop if SSH fails — user must fix network/keys first.

### Phase 2 — Boot config

Run `configure-pi-boot.sh` (idempotent). It:

- Backs up `/boot/firmware/config.txt` and `cmdline.txt`
- Ensures `enable_uart=1` under `[all]`
- Adds `dtoverlay=dwc2` under `[all]` (not `[cm5]` — stock images put dwc2 in board-specific sections Pi Zero ignores)
- Adds `modules-load=dwc2,g_serial` to `/boot/firmware/cmdline.txt` after `rootwait`
- Loads `dwc2` + `g_serial` via `/etc/modules-load.d/iomcp-gadget.conf` (belt-and-suspenders)
- Disables serial console getty so `/dev/serial0` is free
- Installs `python3-venv` if missing

**Important:** Edit `/boot/firmware/config.txt`, not `/boot/config.txt` (stub on modern Pi OS).

### Phase 3 — Reboot

If boot config changed, reboot and wait:

```bash
ssh "$IOMCP_PI" 'sudo reboot' || true
# wait ~40s, then poll until SSH returns
for i in $(seq 1 20); do
  ssh -o BatchMode=yes -o ConnectTimeout=5 "$IOMCP_PI" 'echo up' && break
  sleep 5
done
```

Confirm USB gadget:

```bash
ssh "$IOMCP_PI" 'ls /dev/ttyGS0 && ls /sys/class/udc'
```

### Phase 4 — Deploy

Run `deploy-relay-server.sh` from repo root. It rsyncs the project (excludes `.venv`), creates venv, installs deps, installs/enables systemd unit.

### Phase 5 — Verify

Run `verify.sh`. Expected:

- `relay-server.service` active
- `curl http://127.0.0.1:8080/health` returns OK on Pi
- `curl http://<host>:8080/relays` works from Mac (use `IOMCP_HOST` or hostname from `IOMCP_PI`)
- Journal shows serial listeners on `/dev/serial0` and `/dev/ttyGS0`

Manual relay test from Mac (USB cable to Pi data port):

```bash
ls /dev/cu.usb*
python3 -c "
import serial, sys
p = sys.argv[1]
s = serial.Serial(p, 115200, timeout=2)
s.write(b'GET ALL\n'); print(s.readline().decode())
" /dev/cu.usbmodemXXXX
```

## GPIO mapping

Channels 1–8 → BCM 17, 27, 22, 5, 6, 13, 19, 26 (left header column). See `config.json`.

Relays are **active-LOW**. Only one process may own GPIO — stop the service before manual GPIO tests.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| SSH timeout | Check WiFi, hostname, power; try `ping <host>` or IP; confirm `IOMCP_PI` |
| `/dev/ttyGS0` missing | Confirm `dtoverlay=dwc2` is under `[all]`, not `[cm5]`; confirm `modules-load=dwc2,g_serial` in cmdline; reboot |
| Service fails on GPIO | `sudo systemctl stop relay-server`; check pin conflicts with UART (14/15) |
| HTTP works, USB serial dead | Data-capable cable; Pi powered via PWR IN; replug USB |
| `pip` missing in venv | Script installs `python3-venv`; fallback: `sudo apt install python3-full` |

## Re-staging an existing Pi

Same workflow. Scripts are idempotent — safe to re-run after SD reflash or corruption. If the Pi responds over SSH but relay-server is missing or inactive, run `stage.sh --reboot`.
