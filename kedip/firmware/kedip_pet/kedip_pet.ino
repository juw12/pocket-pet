// Kedip pocket pet - MVP firmware for the ESP32-C3 SuperMini.
//
// Board package : "esp32 by Espressif Systems" 3.x  (Arduino IDE: Boards Manager)
// Board         : ESP32C3 Dev Module, "USB CDC On Boot: Enabled"
// Libraries     : Adafruit SSD1306, Adafruit GFX Library, Adafruit BusIO
//
// Wiring (see kedip/docs/BUILD.md):
//   OLED SSD1306 0.96" I2C : SDA -> GPIO6, SCL -> GPIO7, VCC -> 3V3, GND -> GND
//   TTP223 touch pad       : OUT -> GPIO3 (HIGH while touched), VCC -> 3V3
//   SW-18010P shake switch : one leg -> GPIO4, other leg -> GND
//   Haptic coin motor      : GPIO10 -> 1 k -> S8050 base (10 k base to GND), motor on the collector
//
// Second wiring, for the ready-made "Mochi" desk boards (build with -DKEDIP_BOARD_MOCHI=1):
//   OLED SDA -> GPIO20, SCL -> GPIO21, touch pad OUT -> GPIO1, no shake switch, no motor.
//   A double tap replaces the shake, and the pet calls for friends once when it is plugged in.
//
// Behaviour lives in KedipBrain.h, drawing in KedipEyes.h, the serial settings commands in KedipConsole.h.
// This file is only the hardware glue: inputs, display, radio, friend storage and deep sleep.
//
// Settings you can change over USB with no rebuild (type ? in a serial console at 115200 baud):
//   meet -55        how strong another pet's call must be to count as touching
//   pins 20 21 1    Mochi build only: screen SDA, screen SCL, touch pin
//   watch           Mochi build only: shows which pin the touch pad is on

#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <esp_sleep.h>
#include <Preferences.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#include "KedipBrain.h"
#include "KedipConsole.h"
#include "KedipEyes.h"

// ---------------------------------------------------------------- settings you may change
#ifndef KEDIP_BOARD_MOCHI
#define KEDIP_BOARD_MOCHI 0    // 1 = the ready-made "Mochi" desk board wiring (see the top of this file)
#endif

#if KEDIP_BOARD_MOCHI
const uint8_t DEFAULT_SDA = 20;    // tried the other way round too, some boards swap SDA and SCL
const uint8_t DEFAULT_SCL = 21;
const uint8_t DEFAULT_TOUCH = 1;   // must be GPIO0-5 to wake the C3 from deep sleep
uint8_t PIN_SDA = DEFAULT_SDA;     // these three are replaced by the "pins" command (kept in flash)
uint8_t PIN_SCL = DEFAULT_SCL;
uint8_t PIN_TOUCH = DEFAULT_TOUCH;
const uint8_t PIN_SHAKE = 4;   // not fitted
const uint8_t PIN_HAPTIC = 10; // not fitted, never driven
const bool HAS_SHAKE = false;
const bool HAS_HAPTIC = false;
const uint32_t DOUBLE_TAP_MS = 450;  // two taps closer than this = call for friends
#else
const uint8_t PIN_SDA = 6;
const uint8_t PIN_SCL = 7;
const uint8_t PIN_TOUCH = 3;   // must be GPIO0-5 to wake the C3 from deep sleep
const uint8_t PIN_SHAKE = 4;   // must be GPIO0-5 to wake the C3 from deep sleep
const uint8_t PIN_HAPTIC = 10;
const bool HAS_SHAKE = true;
const bool HAS_HAPTIC = true;        // false if you left the motor out
#endif

const bool FLIP_DISPLAY = false;     // true if the eyes come out upside down in your shell
const uint8_t OLED_ADDRESS = 0x3C;   // most 0.96" modules; a few are 0x3D
const uint8_t OLED_CONTRAST = 0x60;  // 0x00-0xFF; lower saves battery
const bool DEBUG_SERIAL = true;      // prints RSSI of every beacon and takes the settings commands

const uint8_t ESPNOW_CHANNEL = 1;
const uint8_t SHAKE_PULSES = 4;         // switch closures inside SHAKE_WINDOW_MS that count as a shake
const uint32_t SHAKE_WINDOW_MS = 600;
const uint32_t HOLD_MS = 1200;          // touch longer than this = show friend count
const uint32_t SHAKE_REARM_S = 300;     // after a shake-wake, ignore shakes this long (bag protection)
const uint32_t FRAME_MS = 33;

// ---------------------------------------------------------------- state
using kedip::Brain;
using kedip::Eyes;

Adafruit_SSD1306 display(128, 64, &Wire, -1);
Preferences store;
Brain brain;
Eyes eyes;

struct __attribute__((packed)) Beacon {
  char magic[4];  // "KDP1"
  uint32_t id;
  uint8_t flags;
  uint8_t friendCount;
};

struct ReceivedBeacon {
  uint32_t id;
  uint8_t flags;
  int8_t rssi;
};

const uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
QueueHandle_t beaconQueue = nullptr;
volatile uint16_t shakePulses = 0;
bool radioOn = false;
bool startedAsPeek = false;
bool wasTouched = false;
bool holdFired = false;
bool sessionTouched = false;
uint32_t touchStart = 0;
uint32_t shakeWindowStart = 0;
uint32_t shakeQuietUntil = 0;
uint32_t nextBeaconAt = 0;
int8_t meetRssi = kedip::MEET_RSSI;  // replaced by the "meet" command (kept in flash)
bool displayReady = false;
char consoleLine[32];
uint8_t consoleLength = 0;
uint8_t hapticQueue = 0;
uint32_t hapticEdgeAt = 0;
bool hapticHigh = false;
#if KEDIP_BOARD_MOCHI
uint32_t lastTapAt = 0;
bool tapPending = false;
#endif

// ---------------------------------------------------------------- settings and friend book (flash)
void loadSettings() {
  store.begin("kedip", false);
  const int storedMeet = store.getChar("meet", kedip::MEET_RSSI);
  if (storedMeet >= kedip::MEET_MIN && storedMeet <= kedip::MEET_MAX) meetRssi = (int8_t)storedMeet;
#if KEDIP_BOARD_MOCHI
  const int sda = store.getUChar("sda", DEFAULT_SDA);
  const int scl = store.getUChar("scl", DEFAULT_SCL);
  const int touch = store.getUChar("touch", DEFAULT_TOUCH);
  if (kedip::pinsAreValid(sda, scl, touch)) {
    PIN_SDA = (uint8_t)sda;
    PIN_SCL = (uint8_t)scl;
    PIN_TOUCH = (uint8_t)touch;
  }
#endif
}

void loadFriends() {
  const size_t bytes = store.getBytesLength("friends");
  if (bytes >= sizeof(uint32_t) && bytes <= sizeof(brain.friends)) {
    store.getBytes("friends", brain.friends, bytes);
    brain.friendCount = bytes / sizeof(uint32_t);
  }
}

void saveFriends() {
  if (brain.friendCount == 0) {
    store.remove("friends");
  } else {
    store.putBytes("friends", brain.friends, brain.friendCount * sizeof(uint32_t));
  }
  brain.dirty = false;
}

// ---------------------------------------------------------------- radio (ESP-NOW broadcast, only while calling)
void onBeacon(const esp_now_recv_info_t *info, const uint8_t *data, int length) {
  if (length != sizeof(Beacon) || memcmp(data, "KDP1", 4) != 0) return;
  Beacon packet;
  memcpy(&packet, data, sizeof(packet));
  ReceivedBeacon received = {packet.id, packet.flags, (int8_t)info->rx_ctrl->rssi};
  xQueueSend(beaconQueue, &received, 0);
}

void radioStart() {
  if (radioOn) return;
  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);  // short range is the point; also kinder to the SuperMini antenna
  esp_wifi_set_channel(ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) {
    WiFi.mode(WIFI_OFF);
    return;
  }
  esp_now_register_recv_cb(onBeacon);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BROADCAST, 6);
  peer.channel = ESPNOW_CHANNEL;
  peer.ifidx = WIFI_IF_STA;
  peer.encrypt = false;
  esp_now_add_peer(&peer);
  radioOn = true;
}

void radioStop() {
  if (!radioOn) return;
  esp_now_deinit();
  WiFi.mode(WIFI_OFF);
  radioOn = false;
}

void sendBeacon() {
  Beacon packet;
  memcpy(packet.magic, "KDP1", 4);
  packet.id = brain.selfId;
  packet.flags = kedip::FLAG_CALLING;
  packet.friendCount = brain.friendCount;
  esp_now_send(BROADCAST, (const uint8_t *)&packet, sizeof(packet));
}

// ---------------------------------------------------------------- deep sleep
// armShake = true : wake on touch or shake.
// armShake = false: wake on touch, or on a timer that only re-arms the shake switch.
void powerDown(bool armShake, bool displayReady) {
  if (displayReady) display.ssd1306_command(SSD1306_DISPLAYOFF);
  radioStop();
  if (HAS_HAPTIC) digitalWrite(PIN_HAPTIC, LOW);
  esp_deep_sleep_enable_gpio_wakeup(1ULL << PIN_TOUCH, ESP_GPIO_WAKEUP_GPIO_HIGH);
  if (!HAS_SHAKE) {
    // touch is the only way to wake this board
  } else if (armShake) {
    esp_deep_sleep_enable_gpio_wakeup(1ULL << PIN_SHAKE, ESP_GPIO_WAKEUP_GPIO_LOW);
  } else {
    esp_sleep_enable_timer_wakeup((uint64_t)SHAKE_REARM_S * 1000000ULL);
  }
  if (DEBUG_SERIAL) Serial.flush();
  esp_deep_sleep_start();
}

void IRAM_ATTR onShakePulse() {
  shakePulses = shakePulses + 1;
}

// ---------------------------------------------------------------- setup
void setup() {
  loadSettings();  // first: the pins may come from flash
  if (HAS_HAPTIC) {
    pinMode(PIN_HAPTIC, OUTPUT);
    digitalWrite(PIN_HAPTIC, LOW);
  }
  pinMode(PIN_TOUCH, INPUT_PULLDOWN);
  if (HAS_SHAKE) pinMode(PIN_SHAKE, INPUT_PULLUP);

  const esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
  if (cause == ESP_SLEEP_WAKEUP_TIMER) {
    powerDown(true, false);  // the timer only re-arms the shake switch; the display stays off
  }
  if (cause == ESP_SLEEP_WAKEUP_GPIO) {
    const uint64_t pins = esp_sleep_get_gpio_wakeup_status();
    startedAsPeek = (pins & (1ULL << PIN_SHAKE)) && !(pins & (1ULL << PIN_TOUCH));
  }

  setCpuFrequencyMhz(80);  // enough for the eyes and ESP-NOW, saves a few mA
  if (DEBUG_SERIAL) Serial.begin(115200);

  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);
  bool displayFound = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS);
#if KEDIP_BOARD_MOCHI
  if (!displayFound) {
    Wire.end();
    Wire.begin(PIN_SCL, PIN_SDA);
    Wire.setClock(400000);
    displayFound = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS);
  }
#endif
  if (!displayFound) {
    // No display found: blink the on-board LED (GPIO8, active low) so the fault is visible,
    // say so on USB, and keep taking commands so the pins can be changed without a rebuild.
    pinMode(8, OUTPUT);
    uint32_t lastNote = 0;
    for (;;) {
      digitalWrite(8, !digitalRead(8));
      const uint32_t now = millis();
      if (DEBUG_SERIAL && now - lastNote >= 3000) {
        lastNote = now;
        Serial.printf("no screen answered on SDA %u / SCL %u (address 0x%02X). Type ? for the settings.\n",
                      PIN_SDA, PIN_SCL, OLED_ADDRESS);
      }
      readSerial(now);
      delay(150);
    }
  }
  displayReady = true;
  display.setRotation(FLIP_DISPLAY ? 2 : 0);
  display.ssd1306_command(SSD1306_SETCONTRAST);
  display.ssd1306_command(OLED_CONTRAST);
  display.clearDisplay();
  display.display();

  beaconQueue = xQueueCreate(8, sizeof(ReceivedBeacon));
  brain.selfId = (uint32_t)(ESP.getEfuseMac() >> 16);
  loadFriends();
  randomSeed(esp_random());
  if (HAS_SHAKE) attachInterrupt(digitalPinToInterrupt(PIN_SHAKE), onShakePulse, FALLING);

  const uint32_t now = millis();
  shakeQuietUntil = now + 1500;  // the pulses of the wake-up shake itself are not a second shake
  brain.begin(now, startedAsPeek);
#if KEDIP_BOARD_MOCHI
  // No shake switch: call once when plugged in, so two boards on one desk can meet with no input at all.
  if (cause != ESP_SLEEP_WAKEUP_GPIO) brain.shake(now);
  if (DEBUG_SERIAL) {
    Serial.printf("board: Mochi wiring (screen SDA %u SCL %u, touch %u); double tap = call for friends\n",
                  PIN_SDA, PIN_SCL, PIN_TOUCH);
  }
#endif
  if (DEBUG_SERIAL) {
    Serial.printf("Kedip %08lX  friends=%u  peek=%d  meet at %d dBm\n", (unsigned long)brain.selfId, brain.friendCount,
                  startedAsPeek, meetRssi);
    Serial.println("keys: r = forget all friends, + = add a fake friend (test unlocks), s = sleep now, ? = settings");
  }
}

// ---------------------------------------------------------------- inputs
void readTouch(uint32_t now) {
  const bool touched = digitalRead(PIN_TOUCH) == HIGH;
  if (touched && !wasTouched) {
    touchStart = now;
    holdFired = false;
  }
  if (touched && !holdFired && now - touchStart >= HOLD_MS) {
    holdFired = true;
    sessionTouched = true;
    brain.hold(now);
  }
  if (!touched && wasTouched && !holdFired && now - touchStart >= 30) {
    sessionTouched = true;
#if KEDIP_BOARD_MOCHI
    if (tapPending && now - lastTapAt <= DOUBLE_TAP_MS) {
      tapPending = false;
      brain.shake(now);  // second tap in time: this board's stand-in for a shake
    } else {
      tapPending = true;
      lastTapAt = now;
      brain.touch(now);
    }
#else
    brain.touch(now);
#endif
  }
  wasTouched = touched;
}

void readShake(uint32_t now) {
  if (!HAS_SHAKE) return;
  noInterrupts();
  const uint16_t pulses = shakePulses;
  interrupts();
  if ((int32_t)(now - shakeQuietUntil) < 0) {
    noInterrupts();
    shakePulses = 0;
    interrupts();
    shakeWindowStart = now;
    return;
  }
  if (pulses >= SHAKE_PULSES) {
    brain.shake(now);
    shakeQuietUntil = now + 2000;
  } else if (now - shakeWindowStart > SHAKE_WINDOW_MS) {
    noInterrupts();
    shakePulses = 0;
    interrupts();
    shakeWindowStart = now;
  }
}

void printSettings() {
  Serial.printf("meet at %d dBm (built in: %d)\n", meetRssi, kedip::MEET_RSSI);
#if KEDIP_BOARD_MOCHI
  Serial.printf("pins: screen SDA %u, SCL %u, touch %u (built in: %u, %u, %u)\n", PIN_SDA, PIN_SCL, PIN_TOUCH,
                DEFAULT_SDA, DEFAULT_SCL, DEFAULT_TOUCH);
#endif
  Serial.println("commands, each followed by Enter:");
  Serial.println("  meet -55       how strong a call must be to count as touching, -95 to -20; kept after power off");
#if KEDIP_BOARD_MOCHI
  Serial.println("  pins 20 21 1   screen SDA, screen SCL, touch pin; kept, then the board restarts");
  Serial.println("  pins default   back to the built-in pins");
  Serial.println("  watch          for 15 s, print which of GPIO0-5 changes when you touch the pad");
#endif
  Serial.println("keys, no Enter needed: r = forget all friends, + = add a fake friend, s = sleep now");
}

#if KEDIP_BOARD_MOCHI
// Finds the touch pad's pin on a board whose wiring is unknown: prints every change on GPIO0-5 for 15 s.
void watchPins() {
  bool last[6] = {false, false, false, false, false, false};
  for (uint8_t pin = 0; pin <= 5; pin++) {
    if (pin == PIN_SDA || pin == PIN_SCL) continue;
    pinMode(pin, INPUT_PULLDOWN);
    last[pin] = digitalRead(pin) == HIGH;
  }
  Serial.println("watch: touch the pad a few times in the next 15 s");
  const uint32_t start = millis();
  while (millis() - start < 15000) {
    for (uint8_t pin = 0; pin <= 5; pin++) {
      if (pin == PIN_SDA || pin == PIN_SCL) continue;
      const bool high = digitalRead(pin) == HIGH;
      if (high != last[pin]) {
        last[pin] = high;
        Serial.printf("  GPIO%u went %s\n", pin, high ? "HIGH" : "low");
      }
    }
    delay(10);
  }
  Serial.printf("watch done. If one pin followed your finger, type: pins %u %u <that pin>\n", PIN_SDA, PIN_SCL);
}

void restartWithPins() {
  Serial.println("kept; restarting");
  Serial.flush();
  delay(200);
  ESP.restart();
}
#endif

void runConsoleLine(const char *line) {
  const kedip::ConsoleResult result = kedip::parseConsole(line);
  switch (result.command) {
    case kedip::CMD_NONE:
      break;
    case kedip::CMD_HELP:
      printSettings();
      break;
    case kedip::CMD_MEET:
      meetRssi = (int8_t)result.values[0];
      store.putChar("meet", meetRssi);
      Serial.printf("meet at %d dBm, kept\n", meetRssi);
      break;
    case kedip::CMD_BAD:
      Serial.println(result.error);
      break;
#if KEDIP_BOARD_MOCHI
    case kedip::CMD_PINS:
      store.putUChar("sda", (uint8_t)result.values[0]);
      store.putUChar("scl", (uint8_t)result.values[1]);
      store.putUChar("touch", (uint8_t)result.values[2]);
      restartWithPins();
      break;
    case kedip::CMD_PINS_DEFAULT:
      store.remove("sda");
      store.remove("scl");
      store.remove("touch");
      restartWithPins();
      break;
    case kedip::CMD_WATCH:
      watchPins();
      break;
#else
    default:
      Serial.println("pins and watch are in the Mochi build only; this build's pins follow the wiring in BUILD.md");
      break;
#endif
  }
}

// One-key actions, taken at once when they are the first character of a line.
bool runKey(int key, uint32_t now) {
  if (key == '?') {
    printSettings();
  } else if (key == 'r') {
    brain.friendCount = 0;
    saveFriends();
    Serial.println("friends cleared");
  } else if (key == '+') {
    // Pretend a new pet is right here: lets you see every unlock with only one or two units.
    const uint32_t fakeId = 0xF0000000UL | (esp_random() & 0x00FFFFFFUL);
    brain.shake(now);
    brain.beacon(fakeId, kedip::FLAG_CALLING, -30, now);
    brain.beacon(fakeId, kedip::FLAG_CALLING, -30, now + 1);
    Serial.printf("fake friend added, friends=%u\n", brain.friendCount);
  } else if (key == 's') {
    powerDown(true, displayReady);
  } else {
    return false;
  }
  return true;
}

void readSerial(uint32_t now) {
  if (!DEBUG_SERIAL) return;
  while (Serial.available()) {
    const int key = Serial.read();
    if (key == '\n' || key == '\r') {
      consoleLine[consoleLength] = 0;
      consoleLength = 0;
      runConsoleLine(consoleLine);
    } else if (consoleLength == 0 && runKey(key, now)) {
      // done
    } else if (consoleLength < sizeof(consoleLine) - 1) {
      consoleLine[consoleLength++] = (char)key;
    }
  }
}

void runHaptic(uint32_t now) {
  if (brain.hapticPulses) {
    hapticQueue += brain.hapticPulses;
    brain.hapticPulses = 0;
  }
  if (!HAS_HAPTIC) {
    hapticQueue = 0;
    return;
  }
  if ((int32_t)(now - hapticEdgeAt) < 0) return;
  if (hapticHigh) {
    digitalWrite(PIN_HAPTIC, LOW);
    hapticHigh = false;
    hapticEdgeAt = now + 110;
  } else if (hapticQueue) {
    digitalWrite(PIN_HAPTIC, HIGH);
    hapticHigh = true;
    hapticQueue -= 1;
    hapticEdgeAt = now + 70;
  }
}

// ---------------------------------------------------------------- loop
void loop() {
  const uint32_t frameStart = millis();
  uint32_t now = frameStart;

  readTouch(now);
  readShake(now);
  readSerial(now);

  if (brain.calling) {
    radioStart();
    if (radioOn && (int32_t)(now - nextBeaconAt) >= 0) {
      nextBeaconAt = now + kedip::BEACON_MS;
      sendBeacon();
    }
  } else {
    radioStop();
  }

  ReceivedBeacon received;
  while (xQueueReceive(beaconQueue, &received, 0) == pdTRUE) {
    if (DEBUG_SERIAL) {
      Serial.printf("beacon %08lX rssi %d (%s, meet at %d)\n", (unsigned long)received.id, received.rssi,
                    received.rssi >= meetRssi ? "close enough" : "too far", meetRssi);
    }
    brain.beacon(received.id, received.flags, kedip::shiftedRssi(received.rssi, meetRssi, kedip::MEET_RSSI), now);
  }

  brain.tick(now, esp_random());
  if (brain.dirty) saveFriends();
  runHaptic(now);

  eyes.setMood(brain.mood);
  eyes.update(now, esp_random());
  eyes.draw(display, now, brain.friendCount);
  display.display();

  if (brain.wantsSleep) {
    // A shake-wake that nobody touched came from a pocket or bag: stay deaf to shakes for a while.
    powerDown(!(startedAsPeek && !sessionTouched), true);
  }

  const uint32_t spent = millis() - frameStart;
  if (spent < FRAME_MS) delay(FRAME_MS - spent);
}
