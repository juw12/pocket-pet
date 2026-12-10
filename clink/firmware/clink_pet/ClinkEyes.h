// Clink pocket pet - eye drawing for a 128x64 monochrome display.
// Written from scratch on Adafruit_GFX (BSD licence). The browser simulator
// clink/simulator/clink_core.js (class Eyes) mirrors this file: same table, same shapes.
#pragma once
#include <Adafruit_GFX.h>
#include <math.h>
#include "ClinkBrain.h"

namespace clink {

enum EyeStyle : uint8_t { STYLE_ROUND, STYLE_HEART, STYLE_RING, STYLE_STAR, STYLE_CAT, STYLE_COUNT };

struct EyePose {
  EyeStyle style;
  float w, h, r;  // size and corner radius of a round eye, in pixels
  float lidTop;   // pixels hidden by a flat upper lid
  float slant;    // >0 sad (outer corners droop), <0 cross
  float smile;    // 0..1, cheek rising into the eye from below
  float leftH;    // height factor of the left eye only (wink)
};

const EyePose MOOD_TABLE[MOOD_TOTAL] = {
    /* NEUTRAL   */ {STYLE_ROUND, 36, 40, 12, 0, 0, 0, 1},
    /* HAPPY     */ {STYLE_ROUND, 38, 32, 12, 0, 0, 1, 1},
    /* SLEEPY    */ {STYLE_ROUND, 36, 40, 12, 20, 0, 0, 1},
    /* DIZZY     */ {STYLE_RING, 36, 36, 18, 0, 0, 0, 1},
    /* LOVE      */ {STYLE_HEART, 36, 36, 12, 0, 0, 0, 1},
    /* SURPRISED */ {STYLE_ROUND, 30, 48, 15, 0, 0, 0, 1},
    /* SAD       */ {STYLE_ROUND, 36, 34, 11, 5, 12, 0, 1},
    /* SLEEP     */ {STYLE_ROUND, 38, 5, 2, 0, 0, 0, 1},
    /* WINK      */ {STYLE_ROUND, 36, 40, 12, 0, 0, 0, 0.12f},
    /* STAR      */ {STYLE_STAR, 36, 36, 12, 0, 0, 0, 1},
    /* CAT       */ {STYLE_CAT, 36, 36, 18, 0, 0, 0, 1},
    /* COUNT     */ {STYLE_COUNT, 36, 40, 12, 0, 0, 0, 1},
};

const int16_t EYE_CENTRE_X = 64;
const int16_t EYE_SPACING = 27;  // each eye centre is this far from the screen centre
const int16_t EYE_CENTRE_Y = 32;
const uint16_t DIGITS[10] = {0x7b6f, 0x2c97, 0x73e7, 0x73cf, 0x5bc9, 0x79cf, 0x79ef, 0x7249, 0x7bef, 0x7bcf};

class Eyes {
 public:
  void setMood(Mood next) { mood = next; }

  // randomValue: any fresh 32-bit random number per frame
  void update(uint32_t now, uint32_t randomValue) {
    const EyePose &target = MOOD_TABLE[mood];
    const float k = 0.35f;
    pose.w += (target.w - pose.w) * k;
    pose.h += (target.h - pose.h) * k;
    pose.r += (target.r - pose.r) * k;
    pose.lidTop += (target.lidTop - pose.lidTop) * k;
    pose.slant += (target.slant - pose.slant) * k;
    pose.smile += (target.smile - pose.smile) * k;
    pose.leftH += (target.leftH - pose.leftH) * k;

    const bool wanders = mood == NEUTRAL || mood == CAT;
    if (!wanders) {
      gazeTargetX = 0;
      gazeTargetY = mood == SAD ? 3 : 0;
    } else if ((int32_t)(now - nextGazeAt) >= 0) {
      nextGazeAt = now + 2500 + (randomValue % 3500);
      if ((randomValue >> 12) % 10 < 6) {
        gazeTargetX = 0;
        gazeTargetY = 0;
      } else {
        gazeTargetX = (float)((randomValue >> 16) % 17) - 8;
        gazeTargetY = (float)((randomValue >> 24) % 9) - 4;
      }
    }
    gazeX += (gazeTargetX - gazeX) * 0.25f;
    gazeY += (gazeTargetY - gazeY) * 0.25f;

    const bool blinks = mood == NEUTRAL || mood == HAPPY || mood == SAD || mood == SURPRISED || mood == CAT;
    if (!blinking && blinks && (int32_t)(now - nextBlinkAt) >= 0) {
      blinking = true;
      blinkStart = now;
    }
    if (blinking && now - blinkStart > 180) {
      blinking = false;
      nextBlinkAt = now + 2000 + ((randomValue >> 4) % 3000);
    }
  }

  void draw(Adafruit_GFX &g, uint32_t now, uint8_t friendCount) {
    g.fillScreen(0);
    const EyeStyle style = MOOD_TABLE[mood].style;
    if (style == STYLE_COUNT) {
      drawCount(g, friendCount);
      return;
    }
    for (int side = -1; side <= 1; side += 2) {
      const float cx = EYE_CENTRE_X + side * EYE_SPACING + gazeX;
      float cy = EYE_CENTRE_Y + gazeY;
      if (style == STYLE_HEART) {
        drawHeart(g, cx, cy, 34 + 3 * sinf(now / 160.0f));
      } else if (style == STYLE_RING) {
        const float a = (now % 100000) / 120.0f * side;
        g.fillCircle(px(cx), px(cy), 18, 1);
        g.fillCircle(px(cx + 7 * cosf(a)), px(cy + 7 * sinf(a)), 9, 0);
      } else if (style == STYLE_STAR) {
        drawStar(g, cx, cy, 16 + 3 * sinf(now / 140.0f + side));
      } else if (style == STYLE_CAT) {
        const float h = 36 * blinkFactor(now);
        roundRect(g, cx - 18, cy - h / 2, 36, h, 18, 1);
        if (h > 12) roundRect(g, cx - 3 + gazeX * 0.4f, cy - h / 2 + 5, 6, h - 10, 3, 0);
      } else {
        if (mood == HAPPY) cy += 2 * sinf(now / 150.0f);
        if (mood == SLEEP) cy += 6;
        drawRound(g, cx, cy, side, now);
      }
    }
    if (mood == SLEEP) drawZzz(g, now);
  }

 private:
  Mood mood = NEUTRAL;
  EyePose pose = MOOD_TABLE[NEUTRAL];
  float gazeX = 0, gazeY = 0, gazeTargetX = 0, gazeTargetY = 0;
  uint32_t nextGazeAt = 0;
  bool blinking = false;
  uint32_t blinkStart = 0;
  uint32_t nextBlinkAt = 2000;

  static int16_t px(float v) { return (int16_t)lroundf(v); }

  static void roundRect(Adafruit_GFX &g, float x, float y, float w, float h, float r, uint16_t c) {
    const int16_t wi = px(w);
    const int16_t hi = px(h);
    if (wi < 1 || hi < 1) return;
    int16_t ri = px(r);
    const int16_t limit = (wi < hi ? wi : hi) / 2;
    if (ri > limit) ri = limit;
    if (ri < 0) ri = 0;
    g.fillRoundRect(px(x), px(y), wi, hi, ri, c);
  }

  float blinkFactor(uint32_t now) const {
    if (!blinking) return 1;
    float t = (now - blinkStart) / 180.0f;
    if (t > 1) t = 1;
    return 1 - 0.9f * sinf(3.14159265f * t);
  }

  void drawRound(Adafruit_GFX &g, float cx, float cy, int side, uint32_t now) {
    float h = pose.h * blinkFactor(now);
    if (side < 0) h *= pose.leftH;
    if (h < 3) h = 3;
    const float w = pose.w;
    const float x0 = cx - w / 2;
    const float y0 = cy - h / 2;
    roundRect(g, x0, y0, w, h, pose.r, 1);

    float lid = pose.lidTop;
    if (mood == SLEEPY) lid += 2 * sinf(now / 600.0f);
    if (lid > h - 3) lid = h - 3;
    if (lid >= 1) g.fillRect(px(x0 - 1), px(y0 - 1), px(w + 2), px(lid + 1), 0);

    if (fabsf(pose.slant) >= 1 && h > 8) {
      const float outerX = side < 0 ? x0 - 1 : x0 + w + 1;
      const float innerX = side < 0 ? x0 + w + 1 : x0 - 1;
      const float top = y0 + (lid > 0 ? lid : 0) - 1;
      float drop = fabsf(pose.slant);
      if (drop > h - 4) drop = h - 4;
      if (pose.slant > 0) {
        g.fillTriangle(px(outerX), px(top), px(innerX), px(top), px(outerX), px(top + drop), 0);  // sad
      } else {
        g.fillTriangle(px(outerX), px(top), px(innerX), px(top), px(innerX), px(top + drop), 0);  // cross
      }
    }

    if (pose.smile > 0.05f && h > 8) {
      const float cheek = w * 0.62f;
      g.fillCircle(px(cx), px(y0 + h + cheek - pose.smile * h * 0.55f), px(cheek), 0);
    }
  }

  void drawHeart(Adafruit_GFX &g, float cx, float cy, float size) {
    const int16_t lobe = px(size * 0.27f);
    g.fillCircle(px(cx - size * 0.25f), px(cy - size * 0.15f), lobe, 1);
    g.fillCircle(px(cx + size * 0.25f), px(cy - size * 0.15f), lobe, 1);
    g.fillTriangle(px(cx - size * 0.5f), px(cy - size * 0.02f), px(cx + size * 0.5f), px(cy - size * 0.02f), px(cx),
                   px(cy + size * 0.5f), 1);
  }

  void drawStar(Adafruit_GFX &g, float cx, float cy, float radius) {
    const float waist = radius * 0.4f;
    g.fillTriangle(px(cx), px(cy - radius), px(cx - waist), px(cy), px(cx + waist), px(cy), 1);
    g.fillTriangle(px(cx), px(cy + radius), px(cx - waist), px(cy), px(cx + waist), px(cy), 1);
    g.fillTriangle(px(cx - radius), px(cy), px(cx), px(cy - waist), px(cx), px(cy + waist), 1);
    g.fillTriangle(px(cx + radius), px(cy), px(cx), px(cy - waist), px(cx), px(cy + waist), 1);
  }

  void drawZzz(Adafruit_GFX &g, uint32_t now) {
    const int16_t drift = (now / 250) % 8;
    for (int16_t i = 0; i < 3; i++) {
      const int16_t size = 4 + 2 * i;
      const int16_t x = 92 + 7 * i + drift;
      const int16_t y = 26 - 9 * i - drift;
      g.drawLine(x, y, x + size, y, 1);
      g.drawLine(x + size, y, x, y + size, 1);
      g.drawLine(x, y + size, x + size, y + size, 1);
    }
  }

  void drawDigit(Adafruit_GFX &g, int16_t x, int16_t y, uint8_t digit, int16_t scale) {
    const uint16_t bits = DIGITS[digit];
    for (int16_t row = 0; row < 5; row++) {
      for (int16_t col = 0; col < 3; col++) {
        if (bits & (1 << (14 - (row * 3 + col)))) g.fillRect(x + col * scale, y + row * scale, scale, scale, 1);
      }
    }
  }

  void drawCount(Adafruit_GFX &g, uint8_t friendCount) {
    drawHeart(g, 38, 30, 30);
    const uint8_t count = friendCount > 99 ? 99 : friendCount;
    const int16_t scale = 6;
    if (count >= 10) {
      drawDigit(g, 62, 17, count / 10, scale);
      drawDigit(g, 86, 17, count % 10, scale);
    } else {
      drawDigit(g, 72, 17, count, scale);
    }
  }
};

}  // namespace clink
