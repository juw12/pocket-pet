// Kedip settings console: the text commands typed over USB serial (the flasher page has a console).
// Pure C++ with no Arduino calls, so the PC test in kedip/firmware/host_test/console_host.cpp runs this very file.
#pragma once

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

namespace kedip {

const int MEET_MIN = -95;  // dBm; weaker than this is noise
const int MEET_MAX = -20;  // dBm; stronger than this cannot be reached even when the pets touch

enum ConsoleCommand : uint8_t { CMD_NONE, CMD_HELP, CMD_MEET, CMD_PINS, CMD_PINS_DEFAULT, CMD_WATCH, CMD_BAD };

struct ConsoleResult {
  ConsoleCommand command;
  int values[3];      // meet: [0] = dBm.  pins: SDA, SCL, touch.
  const char *error;  // set when command == CMD_BAD
};

// ESP32-C3 pins a screen can sit on (GPIO18/19 are the USB port, GPIO11-17 are the flash chip).
inline bool isScreenPin(int pin) { return (pin >= 0 && pin <= 10) || pin == 20 || pin == 21; }
// Only GPIO0-5 can wake the C3 from deep sleep.
inline bool isTouchPin(int pin) { return pin >= 0 && pin <= 5; }

inline bool pinsAreValid(int sda, int scl, int touch) {
  return isScreenPin(sda) && isScreenPin(scl) && isTouchPin(touch) && sda != scl && sda != touch && scl != touch;
}

// Reads whole numbers separated by spaces. Returns how many were read (at most `wanted`), or -1 on anything else.
inline int readNumbers(const char *text, int *values, int wanted) {
  int count = 0;
  for (;;) {
    while (*text == ' ') text++;
    if (*text == 0) return count;
    if (count == wanted) return -1;
    char *end = nullptr;
    const long value = strtol(text, &end, 10);
    if (end == text || (*end != ' ' && *end != 0) || value < -1000 || value > 1000) return -1;
    values[count++] = (int)value;
    text = end;
  }
}

inline ConsoleResult parseConsole(const char *line) {
  ConsoleResult result = {CMD_NONE, {0, 0, 0}, nullptr};
  while (*line == ' ') line++;
  char word[8] = {0};
  size_t length = 0;
  while (line[length] && line[length] != ' ') length++;
  if (length == 0) return result;
  if (length >= sizeof(word)) {
    result.command = CMD_BAD;
    result.error = "unknown command; type ? for the list";
    return result;
  }
  memcpy(word, line, length);
  const char *rest = line + length;
  while (*rest == ' ') rest++;

  if (strcmp(word, "?") == 0 || strcmp(word, "help") == 0) {
    result.command = CMD_HELP;
  } else if (strcmp(word, "watch") == 0) {
    result.command = CMD_WATCH;
  } else if (strcmp(word, "meet") == 0) {
    const int count = readNumbers(rest, result.values, 1);
    if (count != 1) {
      result.command = CMD_BAD;
      result.error = "meet needs one number, for example: meet -55";
    } else if (result.values[0] < MEET_MIN || result.values[0] > MEET_MAX) {
      result.command = CMD_BAD;
      result.error = "meet must be between -95 and -20";
    } else {
      result.command = CMD_MEET;
    }
  } else if (strcmp(word, "pins") == 0) {
    if (strcmp(rest, "default") == 0) {
      result.command = CMD_PINS_DEFAULT;
    } else if (readNumbers(rest, result.values, 3) != 3) {
      result.command = CMD_BAD;
      result.error = "pins needs three numbers (screen SDA, screen SCL, touch), for example: pins 20 21 1";
    } else if (!pinsAreValid(result.values[0], result.values[1], result.values[2])) {
      result.command = CMD_BAD;
      result.error = "pins: screen pins must be 0-10, 20 or 21; touch must be 0-5; all three different";
    } else {
      result.command = CMD_PINS;
    }
  } else {
    result.command = CMD_BAD;
    result.error = "unknown command; type ? for the list";
  }
  return result;
}

// The brain compares a reading against its built-in MEET_RSSI. Moving the reading by the difference
// gives the same answer as moving the threshold, and leaves the tested brain file untouched.
inline int shiftedRssi(int rssi, int meetAt, int builtInMeetAt) {
  return rssi + (builtInMeetAt - meetAt);
}

}  // namespace kedip
