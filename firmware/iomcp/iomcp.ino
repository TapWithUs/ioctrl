/*
 * iomcp — ESP32-C3 Super Mini relay controller
 *
 * Holds 8 active-LOW GPIO lines and speaks the line protocol over USB CDC:
 *   GET ALL | GET <n> | SET <n> ON|OFF | SET ALL ON|OFF | SET MASK <bits>
 *
 * Board: Esp32c3 Dev, USB CDC On Boot = Enabled
 * Pin map (ch 1-8): 0, 1, 3, 4, 5, 6, 7, 10
 */

#include "relay_controller.h"
#include "protocol.h"

static const uint8_t RELAY_PINS[NUM_RELAYS] = {0, 1, 3, 4, 5, 6, 7, 10};

static RelayController controller(RELAY_PINS);
static String lineBuf;

void setup() {
  Serial.begin(115200);
  // Wait briefly for USB CDC to enumerate after reset/flash.
  delay(500);
  controller.begin();
}

void loop() {
  while (Serial.available() > 0) {
    char c = static_cast<char>(Serial.read());
    if (c == '\r') {
      continue;
    }
    if (c == '\n') {
      String response = handleCommand(controller, lineBuf);
      Serial.println(response);
      lineBuf = "";
    } else if (lineBuf.length() < 128) {
      lineBuf += c;
    } else {
      // Overflow: discard until newline, then report error.
      lineBuf = "";
      while (Serial.available() > 0) {
        char skip = static_cast<char>(Serial.read());
        if (skip == '\n') {
          break;
        }
      }
      Serial.println(F("{\"ok\":false,\"error\":\"Line too long\"}"));
    }
  }
}
