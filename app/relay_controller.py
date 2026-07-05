import os
import threading
from typing import Literal

State = Literal["on", "off"]


class RelayController:
    """Thread-safe 8-channel relay controller (active-LOW GPIO)."""

    def __init__(self, pins: list[int]):
        if len(pins) != 8:
            raise ValueError("Expected exactly 8 GPIO pins")
        self._pins = list(pins)
        self._lock = threading.Lock()
        self._devices = self._init_devices()

    def _init_devices(self):
        mock = os.environ.get("RELAY_MOCK_GPIO", "").strip() in ("1", "true", "yes")
        if mock:
            from gpiozero.pins.mock import MockFactory
            from gpiozero import Device

            Device.pin_factory = MockFactory()

        from gpiozero import OutputDevice

        return [
            OutputDevice(pin, active_high=False, initial_value=False)
            for pin in self._pins
        ]

    def _channel_index(self, channel: int) -> int:
        if channel < 1 or channel > 8:
            raise ValueError(f"Channel must be 1-8, got {channel}")
        return channel - 1

    def _device_on(self, device) -> bool:
        return bool(device.value)

    def get_state(self, channel: int) -> State:
        with self._lock:
            idx = self._channel_index(channel)
            return "on" if self._device_on(self._devices[idx]) else "off"

    def set_state(self, channel: int, state: State) -> None:
        with self._lock:
            idx = self._channel_index(channel)
            device = self._devices[idx]
            if state == "on":
                device.on()
            else:
                device.off()

    def get_all(self) -> list[dict]:
        with self._lock:
            return [
                {"channel": ch, "state": "on" if self._device_on(dev) else "off"}
                for ch, dev in enumerate(self._devices, start=1)
            ]

    def set_all(self, state: State) -> None:
        with self._lock:
            for device in self._devices:
                if state == "on":
                    device.on()
                else:
                    device.off()

    def set_mask(self, mask: str) -> None:
        if len(mask) != 8 or any(c not in "01" for c in mask):
            raise ValueError("Mask must be an 8-character string of 0 and 1")
        with self._lock:
            for i, bit in enumerate(mask):
                device = self._devices[i]
                if bit == "1":
                    device.on()
                else:
                    device.off()

    def close(self) -> None:
        with self._lock:
            for device in self._devices:
                device.close()
