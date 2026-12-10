// Minimal stand-in for Arduino.h so the real Adafruit_GFX.cpp compiles on a PC.
// Test use only (clink/firmware/host_test). Nothing here goes on the pet.
#pragma once
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifndef PROGMEM
#define PROGMEM
#endif

// Arduino math helpers that Adafruit_GFX.cpp uses (same definitions as the Arduino core)
#ifndef PI
#define PI 3.1415926535897932384626433832795
#endif
#ifndef DEG_TO_RAD
#define DEG_TO_RAD 0.017453292519943295769236907684886
#endif
#ifndef RAD_TO_DEG
#define RAD_TO_DEG 57.295779513082320876798154814105
#endif
#ifndef radians
#define radians(deg) ((deg) * DEG_TO_RAD)
#endif
#ifndef degrees
#define degrees(rad) ((rad) * RAD_TO_DEG)
#endif
#ifndef constrain
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))
#endif

typedef bool boolean;
typedef uint8_t byte;

class __FlashStringHelper;
#define F(text) (reinterpret_cast<const __FlashStringHelper *>(text))

class String {
 public:
  String(const char *text = "") : text_(text) {}
  const char *c_str() const { return text_; }
  unsigned int length() const { return (unsigned int)strlen(text_); }

 private:
  const char *text_;
};
