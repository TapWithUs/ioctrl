---
name: provision-esp32
description: >-
  Provision a new ESP32-C3 Super Mini for the iomcp project: detect USB serial
  port, install toolchain, compile and flash firmware, verify with the iomcp
  CLI. Use when setting up a new board, first-time flash, reflashing firmware,
  or when the user mentions provisioning, flashing, or uploading to ESP32.
disable-model-invocation: true
---

# Provision ESP32 Board

End-to-end setup for a new **ESP32-C3 Super Mini** in the iomcp repo: toolchain,
compile, flash, and verify over USB-C CDC serial.

## Hardware


| Item     | Detail                                          |
| -------- | ----------------------------------------------- |
| Board    | ESP32-C3 Super Mini (RISC-V, 4 MB flash, USB-C) |
| Serial   | `/dev/cu.usbmodem*` or `/dev/cu.wchusbserial*`  |
| FQBN     | `esp32:esp32:esp32c3:CDCOnBoot=cdc`             |
| Firmware | `firmware/iomcp/`                               |
| Config   | `firmware/arduino-cli.yaml`                     |


Only one process may hold the serial port at a time. Close `arduino-cli monitor`,
`screen`, or Arduino Serial Monitor before upload or CLI verification.

## Provisioning checklist

Copy and track progress:

```
Task Progress:
- [ ] Step 1: Prerequisites (arduino-cli, ESP32 core, Python venv)
- [ ] Step 2: Detect USB serial port
- [ ] Step 3: Compile firmware
- [ ] Step 4: Flash firmware
- [ ] Step 5: Verify with iomcp CLI
```

Run all commands from the **repo root**.

---



## Step 1: Prerequisites



### arduino-cli

```bash
which arduino-cli || brew install arduino-cli
```



### ESP32 core

```bash
export ARDUINO_CONFIG_FILE="$PWD/firmware/arduino-cli.yaml"

arduino-cli --config-file firmware/arduino-cli.yaml core update-index
arduino-cli --config-file firmware/arduino-cli.yaml core install esp32:esp32
```

Confirm the core is present:

```bash
arduino-cli --config-file firmware/arduino-cli.yaml core list | grep esp32:esp32
```



### Python venv

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---



## Step 2: Detect USB serial port

Plug the board in via USB-C, then:

```bash
ls /dev/cu.usbmodem* /dev/cu.wchusbserial* 2>/dev/null
```

- **One port** — use it for upload and verification.
- **No port** — try another cable (data-capable), another USB port, or bootloader recovery (see Troubleshooting).
- **Multiple ports** — ask the user which device, or set `IOMCP_SERIAL` explicitly.

Save the port as `PORT` for later steps:

```bash
PORT=/dev/cu.usbmodemXXXX   # replace with actual device
```

---



## Step 3: Compile firmware

```bash
arduino-cli --config-file firmware/arduino-cli.yaml \
  compile --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc firmware/iomcp
```

Fix compile errors before proceeding. A successful compile prints `Sketch uses ...`.

---



## Step 4: Flash firmware

```bash
arduino-cli --config-file firmware/arduino-cli.yaml \
  upload -p "$PORT" \
  --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc firmware/iomcp
```

On success the board resets. The port may **re-enumerate** with a new name — re-run Step 2 and update `PORT` if upload succeeded but the old path is gone.

If upload fails to enter the bootloader: hold **BOOT**, tap **RST**, release **BOOT**, retry.

---



## Step 5: Verify with iomcp CLI

Wait a few seconds after reset, confirm the port, then:

```bash
source .venv/bin/activate
python3 iomcp.py get all
```

Or with an explicit port:

```bash
IOMCP_SERIAL="$PORT" python3 iomcp.py get all
```

**Success:** JSON on stdout, exit code 0. Example shape:

```json
{"ok": true, "channels": {"1": "off", "2": "off", ...}}
```

Optional sanity check without the Python CLI:

```bash
arduino-cli --config-file firmware/arduino-cli.yaml \
  monitor -p "$PORT" -c baudrate=115200
# type: GET ALL
# expect one JSON line back; Ctrl-C to exit monitor before running iomcp
```

After provisioning, relay control is documented in [control-relays/SKILL.md](../control-relays/SKILL.md).

---



## Troubleshooting



### Upload fails / board not in bootloader

1. Hold **BOOT**
2. Tap **RST**
3. Release **BOOT**
4. Retry Step 4 immediately



### Port busy / permission errors

- Close every other serial session (`arduino-cli monitor`, `screen`, IDE serial tools).
- Only one process may open the port.
- Unplug and replug USB-C, then re-detect the port.



### Port disappeared after flash

Normal — the board resets and may enumerate as a new `/dev/cu.usbmodem*`. Re-run Step 2.

### `No serial port configured` / auto-detect failed

- Set `serial_port` in `config.json`, or
- Export `IOMCP_SERIAL=/dev/cu.usbmodemXXXX` for the CLI session.



### Multiple serial devices

Do not guess. List ports, ask the user, or use `IOMCP_SERIAL` for the correct device.

### CLI timeout / no JSON response

1. Confirm firmware was flashed (Step 4 succeeded).
2. Confirm CDC FQBN (`CDCOnBoot=cdc`) was used — without it, serial over USB will not work.
3. Close competing serial sessions and retry Step 5.



### Compile errors about missing board

Re-run Step 1 ESP32 core install:

```bash
arduino-cli --config-file firmware/arduino-cli.yaml core install esp32:esp32
```

---



## Quick reference


| Constant      | Value                               |
| ------------- | ----------------------------------- |
| Config file   | `firmware/arduino-cli.yaml`         |
| Sketch path   | `firmware/iomcp/`                   |
| FQBN          | `esp32:esp32:esp32c3:CDCOnBoot=cdc` |
| Baud          | `115200` (default in `config.json`) |
| CLI verify    | `python3 iomcp.py get all`          |
| Port override | `IOMCP_SERIAL=/dev/cu.usbmodemXXXX` |


