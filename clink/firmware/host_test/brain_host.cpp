// Runs the firmware's ClinkBrain.h on a PC and prints its state after every event.
// make_scripts.js runs the same events through the simulator's Brain; run_host_test.py compares the two.
//
// Script lines:  R selfId | F friendId | B now peek | T now | H now | S now | N id flags rssi now | K now random | D
#include <stdint.h>
#include <stdio.h>

#include "../clink_pet/ClinkBrain.h"

int main(int argc, char **argv) {
  if (argc < 3) {
    fprintf(stderr, "use: brain_host <script> <trace>\n");
    return 2;
  }
  FILE *script = fopen(argv[1], "r");
  FILE *trace = fopen(argv[2], "w");
  if (!script || !trace) {
    fprintf(stderr, "cannot open files\n");
    return 2;
  }

  clink::Brain brain;
  char op;
  while (fscanf(script, " %c", &op) == 1) {
    unsigned long a = 0, b = 0, d = 0;
    long c = 0;
    int result = 0;
    if (op == 'R') {
      fscanf(script, "%lu", &a);
      brain = clink::Brain();
      brain.selfId = (uint32_t)a;
      continue;
    }
    if (op == 'F') {
      fscanf(script, "%lu", &a);
      brain.friends[brain.friendCount++] = (uint32_t)a;
      continue;
    }
    if (op == 'D') {
      fprintf(trace, "friends");
      for (uint8_t i = 0; i < brain.friendCount; i++) fprintf(trace, " %lu", (unsigned long)brain.friends[i]);
      fprintf(trace, "\n");
      continue;
    }
    if (op == 'B') {
      fscanf(script, "%lu %lu", &a, &b);
      brain.begin((uint32_t)a, b != 0);
    } else if (op == 'T') {
      fscanf(script, "%lu", &a);
      brain.touch((uint32_t)a);
    } else if (op == 'H') {
      fscanf(script, "%lu", &a);
      brain.hold((uint32_t)a);
    } else if (op == 'S') {
      fscanf(script, "%lu", &a);
      brain.shake((uint32_t)a);
    } else if (op == 'N') {
      fscanf(script, "%lu %lu %ld %lu", &a, &b, &c, &d);
      result = brain.beacon((uint32_t)a, (uint8_t)b, (int)c, (uint32_t)d) ? 1 : 0;
    } else if (op == 'K') {
      fscanf(script, "%lu %lu", &a, &b);
      brain.tick((uint32_t)a, (uint32_t)b);
    } else {
      fprintf(stderr, "unknown op %c\n", op);
      return 2;
    }
    fprintf(trace, "%u %d %d %u %u %d %d\n", (unsigned)brain.mood, brain.calling ? 1 : 0, brain.wantsSleep ? 1 : 0,
            (unsigned)brain.friendCount, (unsigned)brain.hapticPulses, brain.dirty ? 1 : 0, result);
    // the firmware glue plays the pulses and saves the friend book every loop, then clears both
    brain.hapticPulses = 0;
    brain.dirty = false;
  }
  fclose(script);
  fclose(trace);
  return 0;
}
