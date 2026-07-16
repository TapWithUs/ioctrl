#pragma once

#include <Arduino.h>

static const uint8_t NUM_RELAYS = 8;

class RelayController {
 public:
  explicit RelayController(const uint8_t pins[NUM_RELAYS]);

  void begin();
  bool getState(uint8_t channel) const;  // true = on
  void setState(uint8_t channel, bool on);
  void setAll(bool on);
  bool setMask(const char *mask);  // false if invalid

 private:
  uint8_t _pins[NUM_RELAYS];
  bool _state[NUM_RELAYS];

  bool validChannel(uint8_t channel) const;
  void writePin(uint8_t index, bool on);
};
