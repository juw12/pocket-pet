// Draws the firmware's KedipEyes.h on a PC with the real Adafruit_GFX library (GFXcanvas1, 128x64).
// make_scripts.js draws the same script with the simulator's Eyes; run_host_test.py compares the pictures.
//
// Script lines:  N (new eyes) | X (no blink, no gaze wander) | M mood | U now random | D now friendCount
#include <stdint.h>
#include <stdio.h>

#include <Adafruit_GFX.h>

// Test-only: lets this file read the tween state and switch off blink/gaze. The firmware build never sees this.
#define private public
#include "../kedip_pet/KedipEyes.h"
#undef private

int main(int argc, char **argv) {
  if (argc < 3) {
    fprintf(stderr, "use: eyes_host <script> <frames>\n");
    return 2;
  }
  FILE *script = fopen(argv[1], "r");
  FILE *frames = fopen(argv[2], "w");
  if (!script || !frames) {
    fprintf(stderr, "cannot open files\n");
    return 2;
  }

  GFXcanvas1 canvas(128, 64);
  kedip::Eyes eyes;
  char op;
  while (fscanf(script, " %c", &op) == 1) {
    unsigned long a = 0, b = 0;
    if (op == 'N') {
      eyes = kedip::Eyes();
    } else if (op == 'X') {
      eyes.nextBlinkAt = 1000000000UL;
      eyes.nextGazeAt = 1000000000UL;
    } else if (op == 'M') {
      fscanf(script, "%lu", &a);
      eyes.setMood((kedip::Mood)a);
    } else if (op == 'U') {
      fscanf(script, "%lu %lu", &a, &b);
      eyes.update((uint32_t)a, (uint32_t)b);
    } else if (op == 'D') {
      fscanf(script, "%lu %lu", &a, &b);
      eyes.draw(canvas, (uint32_t)a, (uint8_t)b);
      fprintf(frames, "S %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f %.4f %d\n", eyes.pose.w, eyes.pose.h, eyes.pose.r,
              eyes.pose.lidTop, eyes.pose.slant, eyes.pose.smile, eyes.pose.leftH, eyes.gazeX, eyes.gazeY,
              eyes.blinking ? 1 : 0);
      const uint8_t *buffer = canvas.getBuffer();
      fputs("P ", frames);
      for (int i = 0; i < 128 * 64 / 8; i++) fprintf(frames, "%02x", buffer[i]);
      fputc('\n', frames);
    } else {
      fprintf(stderr, "unknown op %c\n", op);
      return 2;
    }
  }
  fclose(script);
  fclose(frames);
  return 0;
}
