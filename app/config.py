import json
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.json"


def load_config(path: Path | None = None) -> dict:
    config_path = path or DEFAULT_CONFIG
    with config_path.open() as f:
        return json.load(f)


def resolve_serial_port(config: dict) -> str | None:
    """Return configured serial port path, or None to auto-detect."""
    raw = config.get("serial_port")
    if raw is None or str(raw).strip() == "":
        return None
    return str(raw).strip()
