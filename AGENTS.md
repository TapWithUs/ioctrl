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

Target: `tap@raspberrypi.local`, deployed to `~/relay-server`.

```bash
rsync -av --exclude .venv ./ tap@raspberrypi.local:~/relay-server/
ssh tap@raspberrypi.local 'cd ~/relay-server && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt'
ssh tap@raspberrypi.local 'sudo systemctl restart relay-server.service'
```

Install systemd unit (first time only):

```bash
ssh tap@raspberrypi.local 'sudo cp ~/relay-server/systemd/relay-server.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now relay-server.service'
```

## Notes for agents

- Relays are **active-LOW**: GPIO low = relay on.
- Only one process may own the GPIO lines; stop the service before running manual GPIO tests.
- Serial ports are opened exclusively — end-to-end serial client tests require an external host, not a second process on the Pi.
- USB gadget serial (`/dev/ttyGS0`) requires `dtoverlay=dwc2` and `g_serial` on the Pi boot config.
- Hardware UART (`/dev/serial0`) uses GPIO14 (TX) / GPIO15 (RX); keep relay pins off those lines.
- No authentication on the HTTP API — intended for trusted local networks only.
