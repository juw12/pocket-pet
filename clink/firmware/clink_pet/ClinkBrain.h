// Clink pocket pet - behaviour ("brain"). Pure C++, no hardware calls, so the same rules
// run in the browser simulator: clink/simulator/clink_core.js (class Brain) mirrors this file.
// Change a constant here, change it there.
#pragma once
#include <stdint.h>

namespace clink {

enum Mood : uint8_t {
  NEUTRAL = 0,
  HAPPY,
  SLEEPY,
  DIZZY,
  LOVE,
  SURPRISED,
  SAD,
  SLEEP,
  WINK,
  STAR,
  CAT,
  COUNT,
  MOOD_TOTAL
};

// Timing in milliseconds.
const uint32_t IDLE_SLEEPY_MS = 20000;  // no touch for this long: eyes droop
const uint32_t IDLE_SLEEP_MS = 45000;   // no touch for this long: go to deep sleep
const uint32_t PEEK_MS = 10000;         // session length when a shake (not a pat) woke the pet
const uint32_t SLEEP_SHOW_MS = 1500;    // closed eyes shown before the power-down
const uint32_t CALL_MS = 8000;          // radio stays on this long after a shake
const uint32_t CALL_LINGER_MS = 1500;   // keep calling after a meet so the other pet completes too
const uint32_t BEACON_MS = 200;         // beacon interval while calling
const int8_t MEET_RSSI = -50;           // dBm; stronger than this = "touching distance". CALIBRATE on real units.
const uint8_t MEET_HITS = 2;            // beacons needed inside MEET_WINDOW_MS
const uint32_t MEET_WINDOW_MS = 1500;
const uint8_t MAX_FRIENDS = 64;
const uint8_t CANDIDATES = 4;
const uint8_t MEETS_PER_CALL = 8;
const uint8_t FLAG_CALLING = 0x01;
const uint32_t TRICK_MIN_MS = 6000;
const uint32_t TRICK_SPAN_MS = 6000;

struct Milestone {
  uint8_t friendsNeeded;
  Mood unlocks;
};
const Milestone MILESTONES[] = {{1, WINK}, {3, STAR}, {5, CAT}};
const uint8_t MILESTONE_TOTAL = sizeof(MILESTONES) / sizeof(MILESTONES[0]);

struct Step {
  Mood mood;
  uint16_t durationMs;
};

class Brain {
 public:
  uint32_t selfId = 0;
  uint32_t friends[MAX_FRIENDS];
  uint8_t friendCount = 0;
  Mood mood = NEUTRAL;
  bool calling = false;
  bool wantsSleep = false;  // glue code powers down when this turns true
  bool dirty = false;       // friend book changed and must be saved
  uint8_t hapticPulses = 0; // glue code plays and clears these

  void begin(uint32_t now, bool peek) {
    lastInteraction = now;
    sessionLimit = peek ? PEEK_MS : IDLE_SLEEP_MS;
    nextTrickAt = now + TRICK_MIN_MS;
    wantsSleep = false;
    if (peek) {
      shake(now);
    } else {
      const Step steps[] = {{SURPRISED, 700}};
      play(now, steps, 1);
    }
  }

  bool isFriend(uint32_t id) const {
    for (uint8_t i = 0; i < friendCount; i++) {
      if (friends[i] == id) return true;
    }
    return false;
  }

  void touch(uint32_t now) {
    if (wantsSleep) return;
    const bool wasDrowsy = mood == SLEEPY || mood == SLEEP;
    lastInteraction = now;
    sessionLimit = IDLE_SLEEP_MS;
    hapticPulses += 1;
    if (wasDrowsy) {
      const Step steps[] = {{SURPRISED, 900}, {HAPPY, 1800}};
      play(now, steps, 2);
    } else {
      const Step steps[] = {{HAPPY, 2500}};
      play(now, steps, 1);
    }
  }

  void hold(uint32_t now) {
    if (wantsSleep) return;
    lastInteraction = now;
    sessionLimit = IDLE_SLEEP_MS;
    const Step steps[] = {{COUNT, 3000}};
    play(now, steps, 1);
  }

  void shake(uint32_t now) {
    if (wantsSleep) return;
    lastInteraction = now;
    calling = true;
    callUntil = now + CALL_MS;
    metTotal = 0;
    candidateTotal = 0;
    const Step steps[] = {{DIZZY, 3000}};
    play(now, steps, 1);
  }

  // A beacon from another pet. Returns true when this beacon completes a meet.
  bool beacon(uint32_t id, uint8_t flags, int rssi, uint32_t now) {
    if (!calling || metTotal >= MEETS_PER_CALL) return false;
    if (!(flags & FLAG_CALLING) || id == selfId || rssi < MEET_RSSI) return false;
    for (uint8_t i = 0; i < metTotal; i++) {
      if (metIds[i] == id) return false;
    }

    Candidate *slot = nullptr;
    for (uint8_t i = 0; i < candidateTotal; i++) {
      if (candidates[i].id == id) slot = &candidates[i];
    }
    if (slot && now - slot->first > MEET_WINDOW_MS) {
      slot->hits = 0;
      slot->first = now;
    }
    if (!slot) {
      if (candidateTotal >= CANDIDATES) {
        for (uint8_t i = 1; i < CANDIDATES; i++) candidates[i - 1] = candidates[i];
        candidateTotal = CANDIDATES - 1;
      }
      slot = &candidates[candidateTotal++];
      slot->id = id;
      slot->hits = 0;
      slot->first = now;
    }
    slot->hits += 1;
    if (slot->hits < MEET_HITS) return false;
    meet(id, now);
    return true;
  }

  void tick(uint32_t now, uint32_t randomValue) {
    if (calling && (int32_t)(now - callUntil) >= 0) {
      calling = false;
      if (metTotal == 0) {
        const Step steps[] = {{SAD, 1500}};
        play(now, steps, 1);
      }
    }

    if (stepTotal && (int32_t)(now - stepEnd) >= 0) {
      stepIndex += 1;
      if (stepIndex < stepTotal) {
        mood = steps_[stepIndex].mood;
        stepEnd = now + steps_[stepIndex].durationMs;
      } else {
        stepTotal = 0;
      }
    }
    if (stepTotal) return;

    const uint32_t idle = now - lastInteraction;
    if (idle >= sessionLimit && !calling) {
      if (mood != SLEEP) {
        mood = SLEEP;
        sleepAt = now + SLEEP_SHOW_MS;
      } else if ((int32_t)(now - sleepAt) >= 0) {
        wantsSleep = true;
      }
      return;
    }
    if (sessionLimit > PEEK_MS && idle >= IDLE_SLEEPY_MS) {
      mood = SLEEPY;
      return;
    }
    mood = NEUTRAL;
    if ((int32_t)(now - nextTrickAt) >= 0) {
      nextTrickAt = now + TRICK_MIN_MS + (randomValue % TRICK_SPAN_MS);
      uint8_t unlocked = 0;
      for (uint8_t i = 0; i < MILESTONE_TOTAL; i++) {
        if (friendCount >= MILESTONES[i].friendsNeeded) unlocked++;
      }
      if (unlocked) {
        const Step steps[] = {{MILESTONES[(randomValue >> 8) % unlocked].unlocks, 1800}};
        play(now, steps, 1);
      }
    }
  }

 private:
  struct Candidate {
    uint32_t id;
    uint8_t hits;
    uint32_t first;
  };

  Step steps_[3];
  uint8_t stepTotal = 0;
  uint8_t stepIndex = 0;
  uint32_t stepEnd = 0;
  uint32_t lastInteraction = 0;
  uint32_t sessionLimit = IDLE_SLEEP_MS;
  uint32_t callUntil = 0;
  uint32_t sleepAt = 0;
  uint32_t nextTrickAt = 0;
  uint32_t metIds[MEETS_PER_CALL];
  uint8_t metTotal = 0;
  Candidate candidates[CANDIDATES];
  uint8_t candidateTotal = 0;

  void play(uint32_t now, const Step *steps, uint8_t total) {
    for (uint8_t i = 0; i < total; i++) steps_[i] = steps[i];
    stepTotal = total;
    stepIndex = 0;
    stepEnd = now + steps[0].durationMs;
    mood = steps[0].mood;
  }

  void meet(uint32_t id, uint32_t now) {
    const bool firstMeetOfCall = metTotal == 0;
    metIds[metTotal++] = id;
    // keep calling a little longer so the other pet completes too (friendship must be mutual)
    if ((int32_t)(now + CALL_LINGER_MS - callUntil) > 0) callUntil = now + CALL_LINGER_MS;
    lastInteraction = now;
    sessionLimit = IDLE_SLEEP_MS;
    if (isFriend(id) || friendCount >= MAX_FRIENDS) {
      hapticPulses += 1;
      // an old friend never interrupts the celebration for a new one
      if (firstMeetOfCall) {
        const Step steps[] = {{HAPPY, 3000}};
        play(now, steps, 1);
      }
      return;
    }
    friends[friendCount++] = id;
    dirty = true;
    hapticPulses += 2;
    Step steps[3] = {{LOVE, 3500}, {COUNT, 2000}, {NEUTRAL, 0}};
    uint8_t total = 2;
    for (uint8_t i = 0; i < MILESTONE_TOTAL; i++) {
      if (MILESTONES[i].friendsNeeded == friendCount) {
        steps[2] = {MILESTONES[i].unlocks, 3000};
        total = 3;
      }
    }
    play(now, steps, total);
  }
};

}  // namespace clink
