import json
import os
import sys
import time
from pathlib import Path

import serial
from serial.tools import list_ports

from app.config import load_config, resolve_serial_port

USAGE = """\
usage: iomcp get all
       iomcp get <1-8>
       iomcp set <1-8> on|off
       iomcp set all on|off
       iomcp set mask <8-bit-string>

Env: IOMCP_SERIAL overrides serial_port from config.json
"""

DEFAULT_BAUD = 115200
READ_TIMEOUT_S = 2.0


def _argv_to_command(argv: list[str]) -> str:
    if not argv:
        raise ValueError("missing command")
    return " ".join(argv).upper()


def _exit_code(response: str) -> int:
    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        return 1
    if data.get("ok") is False or "error" in data:
        return 1
    return 0


def _auto_detect_port() -> str | None:
    """Return a single matching USB CDC port, or None if ambiguous/missing."""
    candidates = []
    for port in list_ports.comports():
        name = port.device
        base = Path(name).name
        if (
            base.startswith("cu.usbmodem")
            or base.startswith("cu.wchusbserial")
            or base.startswith("tty.usbmodem")
            or base.startswith("ttyACM")
        ):
            candidates.append(name)
    if len(candidates) == 1:
        return candidates[0]
    return None


def _resolve_port() -> str:
    if env := os.environ.get("IOMCP_SERIAL"):
        return env
    config = load_config()
    configured = resolve_serial_port(config)
    if configured:
        return configured
    detected = _auto_detect_port()
    if detected:
        return detected
    raise FileNotFoundError(
        "No serial port configured. Set serial_port in config.json, "
        "set IOMCP_SERIAL, or plug in a single ESP32-C3 USB device."
    )


def _transact(port: str, baud: int, command: str) -> str:
    with serial.Serial(port, baudrate=baud, timeout=READ_TIMEOUT_S) as ser:
        # USB CDC may re-enumerate briefly; drain and settle.
        time.sleep(0.05)
        ser.reset_input_buffer()
        ser.write((command + "\n").encode("utf-8"))
        ser.flush()
        raw = ser.readline()
        if not raw:
            raise TimeoutError(f"No response from {port} within {READ_TIMEOUT_S}s")
        return raw.decode("utf-8", errors="replace").strip()


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(USAGE, end="")
        return 0 if args and args[0] in ("-h", "--help") else 1

    try:
        command = _argv_to_command(args)
    except ValueError:
        print(USAGE, end="")
        return 1

    config = load_config()
    baud = int(config.get("baud", DEFAULT_BAUD))

    try:
        port = _resolve_port()
        response = _transact(port, baud, command)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1

    print(response)
    return _exit_code(response)


if __name__ == "__main__":
    raise SystemExit(main())
