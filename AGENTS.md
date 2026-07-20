# iomcp — ESP32-C3 Relay Control

Python CLI on the Mac talks to Arduino firmware on an **ESP32-C3 Super Mini**. The firmware holds 8 active-LOW GPIO lines so relay state persists until power loss; commands go over USB-C CDC serial.

## Architecture

- `firmware/iomcp/` — Arduino sketch; owns GPIO, parses line commands, replies with JSON
- `iomcp` — Mac CLI client; one shot per invocation over USB serial
- Shared wire protocol: `GET` / `SET` lines in, one JSON line out

```
iomcp set 1 on  →  USB CDC serial  →  ESP32-C3 firmware  →  GPIO (held)
```

## Hardware

| Item | Detail |
|---|---|
| Board | [ESP32-C3 Super Mini](https://www.espboards.dev/esp32/esp32-c3-super-mini/) (RISC-V, 4 MB flash, USB-C) |
| Power | USB-C powers the MCU; relay coils need a separate supply |
| Logic | 3.3 V active-LOW (GPIO low = relay on) |

GPIO map (channels 1–8 → pins):

`0, 1, 3, 4, 5, 6, 7, 10`

Reserved — do not wire relays to: `2, 8, 9` (strapping; 8 = blue LED, 9 = BOOT), `20, 21` (UART0), `18, 19` (USB D-/D+).

Active-LOW boot glitch: between reset and `setup()` driving pins HIGH, a relay may momentarily click. Rely on the module's onboard pull-ups, or add external pull-ups to 3.3 V.

## Dev environment (macOS)

### Firmware toolchain

Project-local config: [`firmware/arduino-cli.yaml`](firmware/arduino-cli.yaml) (Espressif board URL). The heavy ESP32 core still installs under `~/Library/Arduino15` by default.

```bash
brew install arduino-cli

# Optional: avoid repeating --config-file on every command
export ARDUINO_CONFIG_FILE="$PWD/firmware/arduino-cli.yaml"

arduino-cli --config-file firmware/arduino-cli.yaml core update-index
arduino-cli --config-file firmware/arduino-cli.yaml core install esp32:esp32
```

No external Arduino libraries. No USB driver — the C3 enumerates as `/dev/cu.usbmodemXXXX`.

### Host CLI

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Flash the firmware

FQBN with USB CDC enabled: `esp32:esp32:esp32c3:CDCOnBoot=cdc`.

```bash
# 1. Plug USB-C, find the port
ls /dev/cu.usbmodem*

# 2. Compile
arduino-cli --config-file firmware/arduino-cli.yaml \
  compile --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc firmware/iomcp

# 3. Upload (replace port)
arduino-cli --config-file firmware/arduino-cli.yaml \
  upload -p /dev/cu.usbmodemXXXX \
  --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc firmware/iomcp
```

If upload fails to enter the bootloader: hold **BOOT**, tap **RST**, release **BOOT**, retry.

After flash the board resets and may re-enumerate as a new `/dev/cu.usbmodem*`.

Sanity check without the CLI:

```bash
arduino-cli --config-file firmware/arduino-cli.yaml \
  monitor -p /dev/cu.usbmodemXXXX -c baudrate=115200
# then type: GET ALL
```

## Configuration

Edit `config.json`:

- `gpio_pins` — documentation of the firmware pin map (firmware hardcodes the same list)
- `serial_port` — empty string = auto-detect a single `cu.usbmodem*` / `cu.wchusbserial*` device
- `baud` — default `115200`

Override port with `IOMCP_SERIAL=/dev/cu.usbmodemXXXX`.

## Commands

```
iomcp get all
iomcp get 1
iomcp set 1 on
iomcp set all off
iomcp set mask 10110000
```

JSON on stdout; exit 0 on success.

## Notes for agents

- Relays are **active-LOW**: GPIO low = relay on; CLI `on` still means relay ON.
- Firmware holds state until power cycle (no NVS in v1).
- USB-C is both power and the command channel — not a Linux login shell.
- Only one process should open the serial port at a time (close `arduino-cli monitor` / `screen` before running `iomcp`).
- For end-to-end board setup, use the project skill at `.cursor/skills/provision-esp32/SKILL.md`.
