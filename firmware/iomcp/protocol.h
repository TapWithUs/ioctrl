#pragma once

#include <Arduino.h>
#include "relay_controller.h"

String handleCommand(RelayController &controller, const String &line);
