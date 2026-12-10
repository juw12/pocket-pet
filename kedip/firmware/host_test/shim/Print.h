// Minimal stand-in for Arduino's Print class (host test only).
#pragma once
#include "Arduino.h"

class Print {
 public:
  virtual ~Print() {}
  virtual size_t write(uint8_t) = 0;
  virtual size_t write(const uint8_t *bytes, size_t total) {
    size_t written = 0;
    while (total--) written += write(*bytes++);
    return written;
  }
  size_t print(const char *text) { return write((const uint8_t *)text, strlen(text)); }
};
