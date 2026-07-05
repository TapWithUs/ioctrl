import logging
import threading
from typing import Callable

import serial

from app.protocol import handle_command
from app.relay_controller import RelayController

logger = logging.getLogger(__name__)


class SerialPortServer:
    """Read line-based commands from one serial port and write JSON responses."""

    def __init__(
        self,
        port: str,
        baud: int,
        controller: RelayController,
        stop_event: threading.Event,
    ):
        self.port = port
        self.baud = baud
        self.controller = controller
        self.stop_event = stop_event
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(
            target=self._run,
            name=f"serial-{self.port}",
            daemon=True,
        )
        self._thread.start()

    def join(self, timeout: float | None = None) -> None:
        if self._thread:
            self._thread.join(timeout=timeout)

    def _run(self) -> None:
        while not self.stop_event.is_set():
            try:
                with serial.Serial(
                    self.port,
                    self.baud,
                    timeout=1,
                ) as ser:
                    logger.info("Serial server listening on %s @ %d", self.port, self.baud)
                    self._serve(ser)
            except serial.SerialException as exc:
                if self.stop_event.is_set():
                    break
                logger.warning("Serial port %s unavailable: %s; retrying in 5s", self.port, exc)
                self.stop_event.wait(5)

    def _serve(self, ser: serial.Serial) -> None:
        while not self.stop_event.is_set():
            try:
                raw = ser.readline()
            except serial.SerialException:
                break
            if not raw:
                continue
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            response = handle_command(self.controller, line)
            ser.write((response + "\n").encode("utf-8"))
            ser.flush()


def start_serial_servers(
    ports: list[str],
    baud: int,
    controller: RelayController,
    stop_event: threading.Event,
) -> list[SerialPortServer]:
    servers = [
        SerialPortServer(port, baud, controller, stop_event)
        for port in ports
    ]
    for server in servers:
        server.start()
    return servers
