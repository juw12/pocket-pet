// PC test of the settings console (KedipConsole.h), the same file the firmware includes.
// Build and run: run_host_test.py console   (or: c++ -std=c++17 console_host.cpp && ./a.out)
#include <cstdio>

#include "../kedip_pet/KedipBrain.h"
#include "../kedip_pet/KedipConsole.h"

using namespace kedip;

static int checks = 0;
static int failures = 0;

static void expect(bool good, const char *what) {
  checks++;
  if (!good) {
    failures++;
    std::printf("FAIL %s\n", what);
  }
}

static bool isCommand(const char *line, ConsoleCommand command) { return parseConsole(line).command == command; }

int main() {
  expect(isCommand("", CMD_NONE), "empty line does nothing");
  expect(isCommand("   ", CMD_NONE), "spaces do nothing");
  expect(isCommand("?", CMD_HELP), "? is help");
  expect(isCommand("help", CMD_HELP), "help is help");
  expect(isCommand("watch", CMD_WATCH), "watch");
  expect(isCommand("dance", CMD_BAD), "unknown word is refused");
  expect(isCommand("meetmeetmeet", CMD_BAD), "long unknown word is refused");

  // meet: every whole number from -200 to 100 must be accepted only inside the range.
  for (int value = -200; value <= 100; value++) {
    char line[24];
    std::snprintf(line, sizeof(line), "meet %d", value);
    const ConsoleResult result = parseConsole(line);
    const bool inside = value >= MEET_MIN && value <= MEET_MAX;
    expect((result.command == CMD_MEET) == inside, "meet accepted only between -95 and -20");
    if (inside) expect(result.values[0] == value, "meet keeps the number typed");
  }
  expect(isCommand("meet", CMD_BAD), "meet with no number");
  expect(isCommand("meet -55 -60", CMD_BAD), "meet with two numbers");
  expect(isCommand("meet -5x", CMD_BAD), "meet with junk");
  expect(isCommand("meet 99999999999999999999", CMD_BAD), "meet with a huge number");
  expect(isCommand("  meet   -60  ", CMD_MEET), "extra spaces are fine");

  // pins: every triple from -1 to 22 must be accepted only when all three rules hold.
  int accepted = 0;
  for (int sda = -1; sda <= 22; sda++) {
    for (int scl = -1; scl <= 22; scl++) {
      for (int touch = -1; touch <= 22; touch++) {
        char line[32];
        std::snprintf(line, sizeof(line), "pins %d %d %d", sda, scl, touch);
        const ConsoleResult result = parseConsole(line);
        const bool screenOk = ((sda >= 0 && sda <= 10) || sda == 20 || sda == 21) &&
                              ((scl >= 0 && scl <= 10) || scl == 20 || scl == 21);
        const bool good = screenOk && touch >= 0 && touch <= 5 && sda != scl && sda != touch && scl != touch;
        expect((result.command == CMD_PINS) == good, "pins accepted only when valid");
        if (good) {
          accepted++;
          expect(result.values[0] == sda && result.values[1] == scl && result.values[2] == touch, "pins keeps the numbers");
        }
      }
    }
  }
  expect(isCommand("pins default", CMD_PINS_DEFAULT), "pins default");
  expect(isCommand("pins 20 21", CMD_BAD), "pins with two numbers");
  expect(isCommand("pins 20 21 1 3", CMD_BAD), "pins with four numbers");
  expect(isCommand("pins 18 19 1", CMD_BAD), "USB pins are refused");
  expect(isCommand("pins 20 21 8", CMD_BAD), "touch pin that cannot wake the board is refused");

  // Moving the reading must give the brain the same yes/no as moving the threshold would.
  for (int meetAt = MEET_MIN; meetAt <= MEET_MAX; meetAt++) {
    for (int rssi = -110; rssi <= 0; rssi++) {
      const bool brainSaysClose = shiftedRssi(rssi, meetAt, MEET_RSSI) >= MEET_RSSI;
      expect(brainSaysClose == (rssi >= meetAt), "shifted reading matches the chosen threshold");
    }
  }
  expect(shiftedRssi(-47, MEET_RSSI, MEET_RSSI) == -47, "built-in threshold leaves the reading alone");

  // End to end through the real brain: with meet set to -70, a pet heard at -65 becomes a friend, at -75 it does not.
  for (int rssi = -75; rssi <= -65; rssi += 10) {
    Brain brain;
    brain.selfId = 1;
    brain.begin(0, false);
    brain.shake(10);
    bool met = false;
    for (uint32_t now = 20; now < 3000 && !met; now += BEACON_MS) {
      met = brain.beacon(2, FLAG_CALLING, shiftedRssi(rssi, -70, MEET_RSSI), now);
    }
    expect(met == (rssi >= -70), "brain meets at -65 and not at -75 when meet is -70");
  }

  std::printf("{\"checks\": %d, \"failures\": %d, \"pin_sets_accepted\": %d, \"pass\": %s}\n", checks, failures, accepted,
              failures == 0 ? "true" : "false");
  return failures == 0 ? 0 : 1;
}
