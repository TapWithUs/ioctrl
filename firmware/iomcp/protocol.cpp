#include "protocol.h"

static String errorJson(const char *message) {
  String out = F("{\"ok\":false,\"error\":\"");
  out += message;
  out += F("\"}");
  return out;
}

static bool parseOnOff(const String &token, bool &on, String &err) {
  String t = token;
  t.toUpperCase();
  if (t == "ON") {
    on = true;
    return true;
  }
  if (t == "OFF") {
    on = false;
    return true;
  }
  err = F("Invalid state: ");
  err += token;
  return false;
}

static String stateStr(bool on) { return on ? F("on") : F("off"); }

String handleCommand(RelayController &controller, const String &lineIn) {
  String line = lineIn;
  line.trim();
  if (line.length() == 0) {
    return errorJson("Empty command");
  }

  // Split on whitespace into up to 3 tokens (cmd, arg1, arg2).
  String parts[3];
  int n = 0;
  int start = 0;
  while (n < 3 && start < static_cast<int>(line.length())) {
    while (start < static_cast<int>(line.length()) && line.charAt(start) == ' ') {
      start++;
    }
    if (start >= static_cast<int>(line.length())) {
      break;
    }
    int end = start;
    while (end < static_cast<int>(line.length()) && line.charAt(end) != ' ') {
      end++;
    }
    parts[n++] = line.substring(start, end);
    start = end;
  }
  // Trailing junk beyond 3 tokens is ignored for GET/SET forms we support.

  if (n < 1) {
    return errorJson("Empty command");
  }

  String cmd = parts[0];
  cmd.toUpperCase();

  if (cmd == "GET") {
    if (n != 2) {
      return errorJson("Usage: GET ALL | GET <n>");
    }
    String target = parts[1];
    target.toUpperCase();
    if (target == "ALL") {
      String out = F("{\"relays\":[");
      for (uint8_t ch = 1; ch <= NUM_RELAYS; ch++) {
        if (ch > 1) {
          out += ',';
        }
        out += F("{\"channel\":");
        out += ch;
        out += F(",\"state\":\"");
        out += stateStr(controller.getState(ch));
        out += F("\"}");
      }
      out += F("]}");
      return out;
    }
    bool okDigits = true;
    for (unsigned i = 0; i < parts[1].length(); i++) {
      if (!isDigit(parts[1].charAt(i))) {
        okDigits = false;
        break;
      }
    }
    int channel = parts[1].toInt();
    if (!okDigits || channel < 1 || channel > NUM_RELAYS) {
      return errorJson("Channel must be 1-8");
    }
    String out = F("{\"channel\":");
    out += channel;
    out += F(",\"state\":\"");
    out += stateStr(controller.getState(static_cast<uint8_t>(channel)));
    out += F("\"}");
    return out;
  }

  if (cmd == "SET") {
    if (n < 3) {
      return errorJson("Usage: SET <n> ON|OFF | SET ALL ON|OFF | SET MASK <bits>");
    }

    String arg1 = parts[1];
    arg1.toUpperCase();

    if (arg1 == "ALL") {
      bool on = false;
      String err;
      if (!parseOnOff(parts[2], on, err)) {
        return errorJson(err.c_str());
      }
      controller.setAll(on);
      String out = F("{\"ok\":true,\"state\":\"");
      out += stateStr(on);
      out += F("\"}");
      return out;
    }

    if (arg1 == "MASK") {
      if (n != 3) {
        return errorJson("Usage: SET MASK <8-bit string>");
      }
      if (!controller.setMask(parts[2].c_str())) {
        return errorJson("Mask must be an 8-character string of 0 and 1");
      }
      String out = F("{\"ok\":true,\"mask\":\"");
      out += parts[2];
      out += F("\"}");
      return out;
    }

    bool okDigits = true;
    for (unsigned i = 0; i < parts[1].length(); i++) {
      if (!isDigit(parts[1].charAt(i))) {
        okDigits = false;
        break;
      }
    }
    int channel = parts[1].toInt();
    if (!okDigits || channel < 1 || channel > NUM_RELAYS) {
      return errorJson("Channel must be 1-8");
    }
    bool on = false;
    String err;
    if (!parseOnOff(parts[2], on, err)) {
      return errorJson(err.c_str());
    }
    controller.setState(static_cast<uint8_t>(channel), on);
    String out = F("{\"channel\":");
    out += channel;
    out += F(",\"state\":\"");
    out += stateStr(on);
    out += F("\",\"ok\":true}");
    return out;
  }

  String msg = F("Unknown command: ");
  msg += cmd;
  return errorJson(msg.c_str());
}
