#!/usr/bin/env python3
import json
import logging
import signal
import sys
import threading
from pathlib import Path

from waitress import serve

from app.http_api import create_app
from app.relay_controller import RelayController
from app.serial_server import start_serial_servers

logger = logging.getLogger(__name__)


def load_config(path: Path) -> dict:
    with path.open() as f:
        return json.load(f)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    config_path = Path(__file__).parent / "config.json"
    config = load_config(config_path)

    controller = RelayController(config["gpio_pins"])
    stop_event = threading.Event()

    serial_ports = config.get("serial_ports", [])
    serial_baud = config.get("serial_baud", 115200)
    serial_servers = start_serial_servers(
        serial_ports, serial_baud, controller, stop_event
    )

    http_host = config.get("http_host", "0.0.0.0")
    http_port = config.get("http_port", 8080)
    app = create_app(controller)

    def shutdown(signum, frame):
        logger.info("Shutting down (signal %s)", signum)
        stop_event.set()
        controller.close()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    logger.info("HTTP server starting on %s:%d", http_host, http_port)
    try:
        serve(app, host=http_host, port=http_port, threads=4)
    finally:
        stop_event.set()
        controller.close()
        for server in serial_servers:
            server.join(timeout=2)

    return 0


if __name__ == "__main__":
    sys.exit(main())
