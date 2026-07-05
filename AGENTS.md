# iomcp — Raspberry Pi Relay Control Server

Python service for a Raspberry Pi Zero that drives an 8-channel GPIO relay module (Makerfabs, active-LOW) and exposes identical GET/SET control over WiFi HTTP and wired serial.

## Architecture

- `RelayController` — thread-safe GPIO layer (`gpiozero`, active-LOW outputs)
- `app/protocol.py` — shared line-based command parser/formatter
- `app/serial_server.py` — one thread per serial port (`/dev/serial0`, `/dev/ttyGS0`)
- `app/http_api.py` — Flask REST API served by Waitress
- `main.py` — loads `config.json`, starts serial threads + HTTP server

All interfaces share one `RelayController` instance.

## Configuration

Edit `config.json`:

- `gpio_pins` — BCM pin numbers, one per relay channel (1–8)
- `serial_ports` — list of device paths to listen on
- `serial_baud` — baud rate (default 115200)
- `http_host` / `http_port` — HTTP bind address (default `0.0.0.0:8080`)

Current GPIO mapping (left header column): channels 1–8 → BCM 17, 27, 22, 5, 6, 13, 19, 26.

## Protocol

**Serial** — newline-terminated text commands, JSON responses:

```
GET ALL
GET 1
SET 1 ON
SET ALL OFF
SET MASK 10110000
```

**HTTP** — JSON REST on port 8080:

```
GET  /health
GET  /relays
GET  /relays/<n>
POST /relays/<n>   {"state":"on"}
POST /relays       {"state":"off"}
POST /relays/mask  {"mask":"10110000"}
```

## USB serial (Pi Zero → host Mac/PC)

The Pi Zero **USB** (data) port can act as a USB serial gadget. On the Pi this is `/dev/ttyGS0`; the relay server listens on it at 115200 baud (same line protocol as above).

### Hardware

| Pi Zero port | Use |
|---|---|
| **USB** (data) | Micro-USB cable to host — exposes a virtual COM port |
| **PWR IN** | Separate power supply (recommended while using the data port) |

### Pi boot config (required for USB serial)

- `/boot/firmware/config.txt` under `[all]`: `dtoverlay=dwc2` and `enable_uart=1`
- `/boot/firmware/cmdline.txt`: `modules-load=dwc2,g_serial` after `rootwait`

After changes, reboot. Confirm on the Pi: `ls /dev/ttyGS0` and `ls /sys/class/udc`.

For full staging from a fresh SD card, use the **stage-rpi** skill (`.cursor/skills/stage-rpi/`).

### Connect from macOS

1. Plug Pi **USB** port into the Mac (power via **PWR IN**).
2. Find the device:

```bash
ls /dev/cu.usb*
```

3. Open a serial session at **115200, 8N1**:

```bash
screen /dev/cu.usbmodemXXXX 115200
```

Or with Python (`pip install pyserial`):

```python
import serial
s = serial.Serial("/dev/cu.usbmodemXXXX", 115200, timeout=1)
s.write(b"GET ALL\n")
print(s.readline().decode())
s.write(b"SET 1 ON\n")
print(s.readline().decode())
```

### USB serial vs hardware UART

| Interface | Pi device | Connection |
|---|---|---|
| USB gadget | `/dev/ttyGS0` | Pi **USB** port → host USB cable |
| Hardware UART | `/dev/serial0` | GPIO14 (TX, pin 8) / GPIO15 (RX, pin 10) |

### Troubleshooting

| Problem | Check |
|---|---|
| No `/dev/cu.usbmodem*` on Mac | Data-capable cable; replug; `ls /dev/tty.*` |
| No response to commands | `systemctl status relay-server` on Pi; confirm it logs `Serial server listening on /dev/ttyGS0` |
| `/dev/ttyGS0` missing on Pi | Reboot; verify `dtoverlay=dwc2` and `g_serial` module |

## Local development

Off-Pi development uses mock GPIO (no hardware required):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
RELAY_MOCK_GPIO=1 python main.py
```

Test HTTP locally:

```bash
curl http://127.0.0.1:8080/relays
curl -X POST http://127.0.0.1:8080/relays/1 -H 'Content-Type: application/json' -d '{"state":"on"}'
```

## Deploy to Pi

Default example target: `tap@raspberrypi.local` — **hostname and user depend on Imager settings.** Override with `IOMCP_PI=user@host` when using the stage-rpi skill scripts.

Deployed to `~/relay-server` on the Pi.

```bash
IOMCP_PI=tap@raspberrypi.local  # set to your user@host
rsync -av --exclude .venv ./ "$IOMCP_PI:~/relay-server/"
ssh "$IOMCP_PI" 'cd ~/relay-server && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt'
ssh "$IOMCP_PI" 'sudo systemctl restart relay-server.service'
```

Install systemd unit (first time only):

```bash
ssh "$IOMCP_PI" 'sudo cp ~/relay-server/systemd/relay-server.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now relay-server.service'
```

Or run the full staging workflow: `.cursor/skills/stage-rpi/scripts/stage.sh --reboot`

## Notes for agents

- Relays are **active-LOW**: GPIO low = relay on.
- Only one process may own the GPIO lines; stop the service before running manual GPIO tests.
- Serial ports are opened exclusively — end-to-end serial client tests require an external host, not a second process on the Pi.
- USB gadget serial (`/dev/ttyGS0`) requires `dtoverlay=dwc2` and `g_serial` on the Pi boot config.
- Hardware UART (`/dev/serial0`) uses GPIO14 (TX) / GPIO15 (RX); keep relay pins off those lines.
- No authentication on the HTTP API — intended for trusted local networks only.
