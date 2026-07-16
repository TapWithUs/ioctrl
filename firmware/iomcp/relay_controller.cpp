#include "relay_controller.h"

RelayController::RelayController(const uint8_t pins[NUM_RELAYS]) {
  for (uint8_t i = 0; i < NUM_RELAYS; i++) {
    _pins[i] = pins[i];
    _state[i] = false;
  }
}

void RelayController::begin() {
  for (uint8_t i = 0; i < NUM_RELAYS; i++) {
    pinMode(_pins[i], OUTPUT);
    // Active-LOW: HIGH = relay off
    digitalWrite(_pins[i], HIGH);
    _state[i] = false;
  }
}

bool RelayController::validChannel(uint8_t channel) const {
  return channel >= 1 && channel <= NUM_RELAYS;
}

void RelayController::writePin(uint8_t index, bool on) {
  // Active-LOW: on → LOW, off → HIGH
  digitalWrite(_pins[index], on ? LOW : HIGH);
  _state[index] = on;
}

bool RelayController::getState(uint8_t channel) const {
  if (!validChannel(channel)) {
    return false;
  }
  return _state[channel - 1];
}

void RelayController::setState(uint8_t channel, bool on) {
  if (!validChannel(channel)) {
    return;
  }
  writePin(channel - 1, on);
}

void RelayController::setAll(bool on) {
  for (uint8_t i = 0; i < NUM_RELAYS; i++) {
    writePin(i, on);
  }
}

bool RelayController::setMask(const char *mask) {
  if (mask == nullptr || strlen(mask) != NUM_RELAYS) {
    return false;
  }
  for (uint8_t i = 0; i < NUM_RELAYS; i++) {
    if (mask[i] != '0' && mask[i] != '1') {
      return false;
    }
  }
  for (uint8_t i = 0; i < NUM_RELAYS; i++) {
    writePin(i, mask[i] == '1');
  }
  return true;
}
