/* Kedip pocket pet - shared behaviour core (simulator side).
 *
 * This file mirrors the firmware headers line for line in behaviour:
 *   kedip/firmware/kedip_pet/KedipBrain.h  <->  class Brain
 *   kedip/firmware/kedip_pet/KedipEyes.h   <->  class Eyes
 * Change a constant here, change it there. The node test (test_core.js) checks this side.
 *
 * Works in the browser (window.Kedip) and in node (module.exports).
 */
(function (root) {
  'use strict';

  const SCREEN_W = 128;
  const SCREEN_H = 64;

  const Mood = Object.freeze({
    NEUTRAL: 0,
    HAPPY: 1,
    SLEEPY: 2,
    DIZZY: 3,
    LOVE: 4,
    SURPRISED: 5,
    SAD: 6,
    SLEEP: 7,
    WINK: 8,
    STAR: 9,
    CAT: 10,
    COUNT: 11,
  });
  const MOOD_NAMES = Object.keys(Mood);

  const Style = Object.freeze({ ROUND: 0, HEART: 1, RING: 2, STAR: 3, CAT: 4, COUNT: 5 });

  // style, w, h, r, lidTop, slant, smile, leftH   (ROUND eyes tween between these numbers)
  const MOOD_TABLE = [
    /* NEUTRAL   */ [Style.ROUND, 36, 40, 12, 0, 0, 0, 1],
    /* HAPPY     */ [Style.ROUND, 38, 32, 12, 0, 0, 1, 1],
    /* SLEEPY    */ [Style.ROUND, 36, 40, 12, 20, 0, 0, 1],
    /* DIZZY     */ [Style.RING, 36, 36, 18, 0, 0, 0, 1],
    /* LOVE      */ [Style.HEART, 36, 36, 12, 0, 0, 0, 1],
    /* SURPRISED */ [Style.ROUND, 30, 48, 15, 0, 0, 0, 1],
    /* SAD       */ [Style.ROUND, 36, 34, 11, 5, 12, 0, 1],
    /* SLEEP     */ [Style.ROUND, 38, 5, 2, 0, 0, 0, 1],
    /* WINK      */ [Style.ROUND, 36, 40, 12, 0, 0, 0, 0.12],
    /* STAR      */ [Style.STAR, 36, 36, 12, 0, 0, 0, 1],
    /* CAT       */ [Style.CAT, 36, 36, 18, 0, 0, 0, 1],
    /* COUNT     */ [Style.COUNT, 36, 40, 12, 0, 0, 0, 1],
  ];

  // Timing and radio constants (ms unless noted). Keep equal to KedipBrain.h.
  const K = Object.freeze({
    IDLE_SLEEPY_MS: 20000,
    IDLE_SLEEP_MS: 45000,
    PEEK_MS: 10000,
    SLEEP_SHOW_MS: 1500,
    CALL_MS: 8000,
    CALL_LINGER_MS: 1500,
    BEACON_MS: 200,
    MEET_RSSI: -50,
    MEET_HITS: 2,
    MEET_WINDOW_MS: 1500,
    MAX_FRIENDS: 64,
    CANDIDATES: 4,
    MEETS_PER_CALL: 8,
    FLAG_CALLING: 0x01,
    TRICK_MIN_MS: 6000,
    TRICK_SPAN_MS: 6000,
  });

  // friends needed -> expression unlocked
  const MILESTONES = [
    [1, Mood.WINK],
    [3, Mood.STAR],
    [5, Mood.CAT],
  ];

  // ---------------------------------------------------------------- Brain

  class Brain {
    constructor(selfId) {
      this.selfId = selfId >>> 0;
      this.friends = [];
      this.mood = Mood.NEUTRAL;
      this.steps = [];
      this.stepIndex = 0;
      this.stepEnd = 0;
      this.lastInteraction = 0;
      this.sessionLimit = K.IDLE_SLEEP_MS;
      this.calling = false;
      this.callUntil = 0;
      this.metIds = []; // pets met during the current call (one meet per pet per call)
      this.candidates = [];
      this.sleepAt = 0;
      this.nextTrickAt = 0;
      this.wantsSleep = false;
      this.dirty = false;
      this.hapticPulses = 0;
    }

    get friendCount() {
      return this.friends.length;
    }

    begin(now, peek) {
      this.lastInteraction = now;
      this.sessionLimit = peek ? K.PEEK_MS : K.IDLE_SLEEP_MS;
      this.nextTrickAt = now + K.TRICK_MIN_MS;
      this.wantsSleep = false;
      if (peek) {
        this.shake(now);
      } else {
        this.play(now, [[Mood.SURPRISED, 700]]);
      }
    }

    play(now, steps) {
      this.steps = steps;
      this.stepIndex = 0;
      this.stepEnd = now + steps[0][1];
      this.mood = steps[0][0];
    }

    isFriend(id) {
      return this.friends.indexOf(id >>> 0) !== -1;
    }

    unlockedMoods() {
      return MILESTONES.filter((m) => this.friends.length >= m[0]).map((m) => m[1]);
    }

    touch(now) {
      if (this.wantsSleep) return;
      const wasDrowsy = this.mood === Mood.SLEEPY || this.mood === Mood.SLEEP;
      this.lastInteraction = now;
      this.sessionLimit = K.IDLE_SLEEP_MS;
      this.hapticPulses += 1;
      if (wasDrowsy) {
        this.play(now, [[Mood.SURPRISED, 900], [Mood.HAPPY, 1800]]);
      } else {
        this.play(now, [[Mood.HAPPY, 2500]]);
      }
    }

    hold(now) {
      if (this.wantsSleep) return;
      this.lastInteraction = now;
      this.sessionLimit = K.IDLE_SLEEP_MS;
      this.play(now, [[Mood.COUNT, 3000]]);
    }

    shake(now) {
      if (this.wantsSleep) return;
      this.lastInteraction = now;
      this.calling = true;
      this.callUntil = now + K.CALL_MS;
      this.metIds = [];
      this.candidates = [];
      this.play(now, [[Mood.DIZZY, 3000]]);
    }

    // A beacon from another pet. Returns true when this beacon completes a meet.
    beacon(id, flags, rssi, now) {
      id = id >>> 0;
      if (!this.calling || this.metIds.length >= K.MEETS_PER_CALL) return false;
      if (!(flags & K.FLAG_CALLING) || id === this.selfId || rssi < K.MEET_RSSI) return false;
      if (this.metIds.indexOf(id) !== -1) return false;

      let slot = this.candidates.find((c) => c.id === id);
      if (slot && now - slot.first > K.MEET_WINDOW_MS) {
        slot.hits = 0;
        slot.first = now;
      }
      if (!slot) {
        slot = { id: id, hits: 0, first: now };
        if (this.candidates.length >= K.CANDIDATES) this.candidates.shift();
        this.candidates.push(slot);
      }
      slot.hits += 1;
      if (slot.hits < K.MEET_HITS) return false;
      this.meet(id, now);
      return true;
    }

    meet(id, now) {
      const firstMeetOfCall = this.metIds.length === 0;
      this.metIds.push(id);
      // keep calling a little longer so the other pet completes too (friendship must be mutual)
      this.callUntil = Math.max(this.callUntil, now + K.CALL_LINGER_MS);
      this.lastInteraction = now;
      this.sessionLimit = K.IDLE_SLEEP_MS;
      if (this.isFriend(id) || this.friends.length >= K.MAX_FRIENDS) {
        this.hapticPulses += 1;
        // an old friend never interrupts the celebration for a new one
        if (firstMeetOfCall) this.play(now, [[Mood.HAPPY, 3000]]);
        return;
      }
      this.friends.push(id);
      this.dirty = true;
      this.hapticPulses += 2;
      const steps = [[Mood.LOVE, 3500], [Mood.COUNT, 2000]];
      const unlocked = MILESTONES.find((m) => m[0] === this.friends.length);
      if (unlocked) steps.push([unlocked[1], 3000]);
      this.play(now, steps);
    }

    tick(now, rnd) {
      if (this.calling && now >= this.callUntil) {
        this.calling = false;
        if (this.metIds.length === 0) this.play(now, [[Mood.SAD, 1500]]);
      }

      if (this.steps.length && now >= this.stepEnd) {
        this.stepIndex += 1;
        if (this.stepIndex < this.steps.length) {
          this.mood = this.steps[this.stepIndex][0];
          this.stepEnd = now + this.steps[this.stepIndex][1];
        } else {
          this.steps = [];
        }
      }
      if (this.steps.length) return;

      const idle = now - this.lastInteraction;
      if (idle >= this.sessionLimit && !this.calling) {
        if (this.mood !== Mood.SLEEP) {
          this.mood = Mood.SLEEP;
          this.sleepAt = now + K.SLEEP_SHOW_MS;
        } else if (now >= this.sleepAt) {
          this.wantsSleep = true;
        }
        return;
      }
      if (this.sessionLimit > K.PEEK_MS && idle >= K.IDLE_SLEEPY_MS) {
        this.mood = Mood.SLEEPY;
        return;
      }
      this.mood = Mood.NEUTRAL;
      if (now >= this.nextTrickAt) {
        this.nextTrickAt = now + K.TRICK_MIN_MS + Math.floor(rnd() * K.TRICK_SPAN_MS);
        const extras = this.unlockedMoods();
        if (extras.length) {
          const pick = extras[Math.floor(rnd() * extras.length) % extras.length];
          this.play(now, [[pick, 1800]]);
        }
      }
    }
  }

  // ---------------------------------------------------------------- tiny GFX (same calls as Adafruit_GFX)

  // Drawing surface with the same integer rules as the firmware's library.
  // fillCircle, fillRoundRect, fillTriangle and drawLine follow the algorithms of Adafruit_GFX
  // (Copyright (c) 2013 Adafruit Industries, BSD licence), so the simulator lights the same pixels
  // as the pet's screen. kedip/firmware/host_test checks that against the real library.
  // All coordinates must already be whole numbers: round with px() first, as KedipEyes.h does.
  class Gfx {
    constructor() {
      this.buffer = new Uint8Array(SCREEN_W * SCREEN_H);
    }
    clear() {
      this.buffer.fill(0);
    }
    pixel(x, y, c) {
      if (x < 0 || y < 0 || x >= SCREEN_W || y >= SCREEN_H) return;
      this.buffer[y * SCREEN_W + x] = c ? 1 : 0;
    }
    vline(x, y, h, c) {
      if (h < 0) {
        h = -h;
        y -= h - 1;
        if (y < 0) {
          h += y;
          y = 0;
        }
      }
      if (x < 0 || x >= SCREEN_W || y >= SCREEN_H || y + h - 1 < 0) return;
      if (y < 0) {
        h += y;
        y = 0;
      }
      if (y + h > SCREEN_H) h = SCREEN_H - y;
      for (let i = 0; i < h; i++) this.buffer[(y + i) * SCREEN_W + x] = c ? 1 : 0;
    }
    hlineW(x, y, w, c) {
      if (w < 0) {
        w = -w;
        x -= w - 1;
        if (x < 0) {
          w += x;
          x = 0;
        }
      }
      if (y < 0 || y >= SCREEN_H || x >= SCREEN_W || x + w - 1 < 0) return;
      if (x < 0) {
        w += x;
        x = 0;
      }
      if (x + w >= SCREEN_W) w = SCREEN_W - x;
      for (let i = 0; i < w; i++) this.buffer[y * SCREEN_W + x + i] = c ? 1 : 0;
    }
    fillRect(x, y, w, h, c) {
      for (let i = x; i < x + w; i++) this.vline(i, y, h, c);
    }
    fillCircle(x0, y0, r, c) {
      this.vline(x0, y0 - r, 2 * r + 1, c);
      this.fillCircleHelper(x0, y0, r, 3, 0, c);
    }
    fillCircleHelper(x0, y0, r, corners, delta, c) {
      let f = 1 - r;
      let ddFx = 1;
      let ddFy = -2 * r;
      let x = 0;
      let y = r;
      let prevX = x;
      let prevY = y;
      delta++;
      while (x < y) {
        if (f >= 0) {
          y--;
          ddFy += 2;
          f += ddFy;
        }
        x++;
        ddFx += 2;
        f += ddFx;
        if (x < y + 1) {
          if (corners & 1) this.vline(x0 + x, y0 - y, 2 * y + delta, c);
          if (corners & 2) this.vline(x0 - x, y0 - y, 2 * y + delta, c);
        }
        if (y !== prevY) {
          if (corners & 1) this.vline(x0 + prevY, y0 - prevX, 2 * prevX + delta, c);
          if (corners & 2) this.vline(x0 - prevY, y0 - prevX, 2 * prevX + delta, c);
          prevY = y;
        }
        prevX = x;
      }
    }
    fillRoundRect(x, y, w, h, r, c) {
      const maxRadius = Math.trunc(Math.min(w, h) / 2);
      if (r > maxRadius) r = maxRadius;
      this.fillRect(x + r, y, w - 2 * r, h, c);
      this.fillCircleHelper(x + w - r - 1, y + r, r, 1, h - 2 * r - 1, c);
      this.fillCircleHelper(x + r, y + r, r, 2, h - 2 * r - 1, c);
    }
    fillTriangle(x0, y0, x1, y1, x2, y2, c) {
      if (y0 > y1) [x0, y0, x1, y1] = [x1, y1, x0, y0];
      if (y1 > y2) [x1, y1, x2, y2] = [x2, y2, x1, y1];
      if (y0 > y1) [x0, y0, x1, y1] = [x1, y1, x0, y0];
      let a;
      let b;
      if (y0 === y2) {
        a = b = x0;
        if (x1 < a) a = x1;
        else if (x1 > b) b = x1;
        if (x2 < a) a = x2;
        else if (x2 > b) b = x2;
        this.hlineW(a, y0, b - a + 1, c);
        return;
      }
      const dx01 = x1 - x0;
      const dy01 = y1 - y0;
      const dx02 = x2 - x0;
      const dy02 = y2 - y0;
      const dx12 = x2 - x1;
      const dy12 = y2 - y1;
      let sa = 0;
      let sb = 0;
      const last = y1 === y2 ? y1 : y1 - 1;
      let y = y0;
      for (; y <= last; y++) {
        a = x0 + Math.trunc(sa / dy01);
        b = x0 + Math.trunc(sb / dy02);
        sa += dx01;
        sb += dx02;
        if (a > b) [a, b] = [b, a];
        this.hlineW(a, y, b - a + 1, c);
      }
      sa = dx12 * (y - y1);
      sb = dx02 * (y - y0);
      for (; y <= y2; y++) {
        a = x1 + Math.trunc(sa / dy12);
        b = x0 + Math.trunc(sb / dy02);
        sa += dx12;
        sb += dx02;
        if (a > b) [a, b] = [b, a];
        this.hlineW(a, y, b - a + 1, c);
      }
    }
    drawLine(x0, y0, x1, y1, c) {
      if (x0 === x1) {
        this.vline(x0, Math.min(y0, y1), Math.abs(y1 - y0) + 1, c);
        return;
      }
      if (y0 === y1) {
        this.hlineW(Math.min(x0, x1), y0, Math.abs(x1 - x0) + 1, c);
        return;
      }
      const steep = Math.abs(y1 - y0) > Math.abs(x1 - x0);
      if (steep) {
        [x0, y0] = [y0, x0];
        [x1, y1] = [y1, x1];
      }
      if (x0 > x1) {
        [x0, x1] = [x1, x0];
        [y0, y1] = [y1, y0];
      }
      const dx = x1 - x0;
      const dy = Math.abs(y1 - y0);
      let err = Math.trunc(dx / 2);
      const ystep = y0 < y1 ? 1 : -1;
      for (; x0 <= x1; x0++) {
        if (steep) this.pixel(y0, x0, c);
        else this.pixel(x0, y0, c);
        err -= dy;
        if (err < 0) {
          y0 += ystep;
          err += dx;
        }
      }
    }
    litCount(xFrom, xTo) {
      let n = 0;
      for (let y = 0; y < SCREEN_H; y++) {
        for (let x = xFrom; x < xTo; x++) n += this.buffer[y * SCREEN_W + x];
      }
      return n;
    }
  }

  // The firmware computes in 32-bit floats. These helpers do the same so that a value sitting exactly
  // on a half pixel rounds the same way in both places.
  const f32 = Math.fround;
  const add = (a, b) => f32(a + b);
  const sub = (a, b) => f32(a - b);
  const mul = (a, b) => f32(a * b);
  const div = (a, b) => f32(a / b);
  const sin32 = (x) => f32(Math.sin(x));
  const cos32 = (x) => f32(Math.cos(x));
  const px = (v) => (v < 0 ? -Math.round(-v) : Math.round(v)); // lroundf: halves go away from zero
  const tween = (value, target, k) => add(value, mul(sub(f32(target), value), k));

  // ---------------------------------------------------------------- Eyes

  const EYE_CENTRE_X = 64;
  const EYE_SPACING = 27; // each eye centre is this far from the screen centre
  const EYE_CENTRE_Y = 32;
  const DIGITS = [0x7b6f, 0x2c97, 0x73e7, 0x73cf, 0x5bc9, 0x79cf, 0x79ef, 0x7249, 0x7bef, 0x7bcf];

  class Eyes {
    constructor() {
      this.mood = Mood.NEUTRAL;
      const base = MOOD_TABLE[Mood.NEUTRAL];
      this.w = f32(base[1]);
      this.h = f32(base[2]);
      this.r = f32(base[3]);
      this.lidTop = f32(base[4]);
      this.slant = f32(base[5]);
      this.smile = f32(base[6]);
      this.leftH = f32(base[7]);
      this.gazeX = 0;
      this.gazeY = 0;
      this.gazeTargetX = 0;
      this.gazeTargetY = 0;
      this.nextGazeAt = 0;
      this.blinkStart = -1;
      this.nextBlinkAt = 2000;
    }

    setMood(mood) {
      this.mood = mood;
    }

    update(now, rnd) {
      const target = MOOD_TABLE[this.mood];
      const k = f32(0.35);
      this.w = tween(this.w, target[1], k);
      this.h = tween(this.h, target[2], k);
      this.r = tween(this.r, target[3], k);
      this.lidTop = tween(this.lidTop, target[4], k);
      this.slant = tween(this.slant, target[5], k);
      this.smile = tween(this.smile, target[6], k);
      this.leftH = tween(this.leftH, target[7], k);

      const wanders = this.mood === Mood.NEUTRAL || this.mood === Mood.CAT;
      if (!wanders) {
        this.gazeTargetX = 0;
        this.gazeTargetY = this.mood === Mood.SAD ? 3 : 0;
      } else if (now >= this.nextGazeAt) {
        this.nextGazeAt = now + 2500 + Math.floor(rnd() * 3500);
        if (rnd() < 0.6) {
          this.gazeTargetX = 0;
          this.gazeTargetY = 0;
        } else {
          this.gazeTargetX = Math.floor(rnd() * 17) - 8;
          this.gazeTargetY = Math.floor(rnd() * 9) - 4;
        }
      }
      this.gazeX = tween(this.gazeX, this.gazeTargetX, 0.25);
      this.gazeY = tween(this.gazeY, this.gazeTargetY, 0.25);

      const blinks =
        this.mood === Mood.NEUTRAL ||
        this.mood === Mood.HAPPY ||
        this.mood === Mood.SAD ||
        this.mood === Mood.SURPRISED ||
        this.mood === Mood.CAT;
      if (this.blinkStart < 0 && blinks && now >= this.nextBlinkAt) this.blinkStart = now;
      if (this.blinkStart >= 0 && now - this.blinkStart > 180) {
        this.blinkStart = -1;
        this.nextBlinkAt = now + 2000 + Math.floor(rnd() * 3000);
      }
    }

    blinkFactor(now) {
      if (this.blinkStart < 0) return 1;
      let t = div(f32(now - this.blinkStart), 180);
      if (t > 1) t = 1;
      return sub(1, mul(f32(0.9), sin32(mul(f32(3.14159265), t))));
    }

    // Same steps as roundRect() in KedipEyes.h
    roundRect(g, x, y, w, h, r, c) {
      const wi = px(w);
      const hi = px(h);
      if (wi < 1 || hi < 1) return;
      let ri = px(r);
      const limit = Math.trunc(Math.min(wi, hi) / 2);
      if (ri > limit) ri = limit;
      if (ri < 0) ri = 0;
      g.fillRoundRect(px(x), px(y), wi, hi, ri, c);
    }

    draw(g, now, friendCount) {
      g.clear();
      const style = MOOD_TABLE[this.mood][0];
      if (style === Style.COUNT) {
        this.drawCount(g, friendCount);
        return;
      }
      const time = f32(now);
      for (let side = -1; side <= 1; side += 2) {
        const cx = add(EYE_CENTRE_X + side * EYE_SPACING, this.gazeX);
        let cy = add(EYE_CENTRE_Y, this.gazeY);
        if (style === Style.HEART) {
          this.drawHeart(g, cx, cy, add(34, mul(3, sin32(div(time, 160)))));
        } else if (style === Style.RING) {
          const a = mul(div(f32(now % 100000), 120), side); // same wrap as KedipEyes.h
          g.fillCircle(px(cx), px(cy), 18, 1);
          g.fillCircle(px(add(cx, mul(7, cos32(a)))), px(add(cy, mul(7, sin32(a)))), 9, 0);
        } else if (style === Style.STAR) {
          this.drawStar(g, cx, cy, add(16, mul(3, sin32(add(div(time, 140), side)))));
        } else if (style === Style.CAT) {
          const h = mul(36, this.blinkFactor(now));
          const top = sub(cy, div(h, 2));
          this.roundRect(g, sub(cx, 18), top, 36, h, 18, 1);
          if (h > 12) this.roundRect(g, add(sub(cx, 3), mul(this.gazeX, f32(0.4))), add(top, 5), 6, sub(h, 10), 3, 0);
        } else {
          if (this.mood === Mood.HAPPY) cy = add(cy, mul(2, sin32(div(time, 150))));
          if (this.mood === Mood.SLEEP) cy = add(cy, 6);
          this.drawRound(g, cx, cy, side, now);
        }
      }
      if (this.mood === Mood.SLEEP) this.drawZzz(g, now);
    }

    drawRound(g, cx, cy, side, now) {
      let h = mul(this.h, this.blinkFactor(now));
      if (side < 0) h = mul(h, this.leftH);
      if (h < 3) h = 3;
      const w = this.w;
      const x0 = sub(cx, div(w, 2));
      const y0 = sub(cy, div(h, 2));
      this.roundRect(g, x0, y0, w, h, this.r, 1);

      let lid = this.lidTop;
      if (this.mood === Mood.SLEEPY) lid = add(lid, mul(2, sin32(div(f32(now), 600))));
      if (lid > sub(h, 3)) lid = sub(h, 3);
      if (lid >= 1) g.fillRect(px(sub(x0, 1)), px(sub(y0, 1)), px(add(w, 2)), px(add(lid, 1)), 0);

      if (Math.abs(this.slant) >= 1 && h > 8) {
        const left = sub(x0, 1);
        const right = add(add(x0, w), 1);
        const outerX = side < 0 ? left : right;
        const innerX = side < 0 ? right : left;
        const top = sub(add(y0, lid > 0 ? lid : 0), 1);
        let drop = Math.abs(this.slant);
        if (drop > sub(h, 4)) drop = sub(h, 4);
        if (this.slant > 0) {
          g.fillTriangle(px(outerX), px(top), px(innerX), px(top), px(outerX), px(add(top, drop)), 0); // sad: outer corner droops
        } else {
          g.fillTriangle(px(outerX), px(top), px(innerX), px(top), px(innerX), px(add(top, drop)), 0); // cross: inner corner drops
        }
      }

      if (this.smile > f32(0.05) && h > 8) {
        const cheek = mul(w, f32(0.62));
        const cheekY = sub(add(add(y0, h), cheek), mul(mul(this.smile, h), f32(0.55)));
        g.fillCircle(px(cx), px(cheekY), px(cheek), 0);
      }
    }

    drawHeart(g, cx, cy, size) {
      const lobe = px(mul(size, f32(0.27)));
      const lobeY = px(sub(cy, mul(size, f32(0.15))));
      const half = mul(size, 0.5);
      const shoulderY = px(sub(cy, mul(size, f32(0.02))));
      g.fillCircle(px(sub(cx, mul(size, 0.25))), lobeY, lobe, 1);
      g.fillCircle(px(add(cx, mul(size, 0.25))), lobeY, lobe, 1);
      g.fillTriangle(px(sub(cx, half)), shoulderY, px(add(cx, half)), shoulderY, px(cx), px(add(cy, half)), 1);
    }

    drawStar(g, cx, cy, radius) {
      const waist = mul(radius, f32(0.4));
      const left = px(sub(cx, waist));
      const right = px(add(cx, waist));
      const up = px(sub(cy, waist));
      const down = px(add(cy, waist));
      g.fillTriangle(px(cx), px(sub(cy, radius)), left, px(cy), right, px(cy), 1);
      g.fillTriangle(px(cx), px(add(cy, radius)), left, px(cy), right, px(cy), 1);
      g.fillTriangle(px(sub(cx, radius)), px(cy), px(cx), up, px(cx), down, 1);
      g.fillTriangle(px(add(cx, radius)), px(cy), px(cx), up, px(cx), down, 1);
    }

    drawZzz(g, now) {
      const drift = Math.floor(now / 250) % 8;
      for (let i = 0; i < 3; i++) {
        const size = 4 + 2 * i;
        const x = 92 + 7 * i + drift;
        const y = 26 - 9 * i - drift;
        g.drawLine(x, y, x + size, y, 1);
        g.drawLine(x + size, y, x, y + size, 1);
        g.drawLine(x, y + size, x + size, y + size, 1);
      }
    }

    drawDigit(g, x, y, digit, scale) {
      const bits = DIGITS[digit];
      for (let row = 0; row < 5; row++) {
        for (let col = 0; col < 3; col++) {
          if (bits & (1 << (14 - (row * 3 + col)))) g.fillRect(x + col * scale, y + row * scale, scale, scale, 1);
        }
      }
    }

    drawCount(g, friendCount) {
      this.drawHeart(g, 38, 30, 30);
      const count = Math.min(99, friendCount);
      const scale = 6;
      if (count >= 10) {
        this.drawDigit(g, 62, 17, Math.floor(count / 10), scale);
        this.drawDigit(g, 86, 17, count % 10, scale);
      } else {
        this.drawDigit(g, 72, 17, count, scale);
      }
    }
  }

  // Deterministic random source so tests and demos repeat.
  function makeRandom(seed) {
    let state = seed >>> 0 || 1;
    return function () {
      state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  }

  const api = { SCREEN_W, SCREEN_H, Mood, MOOD_NAMES, Style, MOOD_TABLE, K, MILESTONES, Brain, Gfx, Eyes, makeRandom };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Kedip = api;
})(typeof window !== 'undefined' ? window : globalThis);
