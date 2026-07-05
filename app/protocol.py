import json
from typing import Any

from app.relay_controller import RelayController, State


def _error(message: str) -> str:
    return json.dumps({"ok": False, "error": message})


def _parse_state(token: str) -> State:
    token = token.upper()
    if token == "ON":
        return "on"
    if token == "OFF":
        return "off"
    raise ValueError(f"Invalid state: {token}")


def handle_command(controller: RelayController, line: str) -> str:
    """Parse a serial line command and return a JSON response string."""
    line = line.strip()
    if not line:
        return _error("Empty command")

    parts = line.split()
    cmd = parts[0].upper()

    try:
        if cmd == "GET":
            if len(parts) != 2:
                return _error("Usage: GET ALL | GET <n>")
            target = parts[1].upper()
            if target == "ALL":
                return json.dumps({"relays": controller.get_all()})
            channel = int(parts[1])
            state = controller.get_state(channel)
            return json.dumps({"channel": channel, "state": state})

        if cmd == "SET":
            if len(parts) < 3:
                return _error("Usage: SET <n> ON|OFF | SET ALL ON|OFF | SET MASK <bits>")

            if parts[1].upper() == "ALL":
                state = _parse_state(parts[2])
                controller.set_all(state)
                return json.dumps({"ok": True, "state": state})

            if parts[1].upper() == "MASK":
                if len(parts) != 3:
                    return _error("Usage: SET MASK <8-bit string>")
                mask = parts[2]
                controller.set_mask(mask)
                return json.dumps({"ok": True, "mask": mask})

            channel = int(parts[1])
            state = _parse_state(parts[2])
            controller.set_state(channel, state)
            return json.dumps({"channel": channel, "state": state, "ok": True})

        return _error(f"Unknown command: {cmd}")

    except ValueError as exc:
        return _error(str(exc))
    except Exception as exc:
        return _error(str(exc))


def parse_http_state(body: dict[str, Any] | None) -> State:
    if not body or "state" not in body:
        raise ValueError('Missing "state" field')
    state = str(body["state"]).lower()
    if state not in ("on", "off"):
        raise ValueError('State must be "on" or "off"')
    return state  # type: ignore[return-value]


def parse_http_mask(body: dict[str, Any] | None) -> str:
    if not body or "mask" not in body:
        raise ValueError('Missing "mask" field')
    mask = str(body["mask"])
    if len(mask) != 8 or any(c not in "01" for c in mask):
        raise ValueError("Mask must be an 8-character string of 0 and 1")
    return mask
