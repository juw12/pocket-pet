/* Writes the event scripts for the host test and runs them through the simulator side (kedip_core.js).
 *   node make_scripts.js <outFolder> [brainScenarios] [eyeRuns]
 * Output: brain_script.txt + brain_trace_js.txt, eyes_script.txt + eyes_frames_js.txt, coverage.json
 * The C++ programs (brain_host, eyes_host) read the same scripts; run_host_test.py compares the results.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const Kedip = require('../../simulator/kedip_core.js');
const { Mood, MOOD_NAMES, K, Brain, Gfx, Eyes, makeRandom, SCREEN_W, SCREEN_H } = Kedip;

const outFolder = process.argv[2] || path.join(__dirname, 'out');
const brainScenarios = Number(process.argv[3] || 400);
const eyeRuns = Number(process.argv[4] || 4);
fs.mkdirSync(outFolder, { recursive: true });

const rnd = makeRandom(20261209);
const u32 = () => Math.floor(rnd() * 4294967296) >>> 0;
const between = (low, high) => low + Math.floor(rnd() * (high - low + 1));
const pick = (list) => list[Math.floor(rnd() * list.length)];

// ------------------------------------------------------------------ brain

const script = [];
const trace = [];
const coverage = { scenarios: 0, events: 0, moodsSeen: {}, meets: 0, newFriends: 0, sleeps: 0, wakes: 0, tricks: 0 };
for (const name of MOOD_NAMES) coverage.moodsSeen[name] = 0;

function record(brain, result) {
  trace.push(
    [brain.mood, brain.calling ? 1 : 0, brain.wantsSleep ? 1 : 0, brain.friendCount, brain.hapticPulses, brain.dirty ? 1 : 0, result].join(' ')
  );
  coverage.events += 1;
  coverage.moodsSeen[MOOD_NAMES[brain.mood]] += 1;
  // the firmware glue plays the pulses and saves the friend book every loop, then clears both
  brain.hapticPulses = 0;
  brain.dirty = false;
}

// The firmware takes one 32-bit random number per tick and slices it; the simulator asks for
// 0..1 numbers one at a time. This hands the simulator the numbers that give the same choices.
function tickLikeFirmware(brain, now, value) {
  let calls = 0;
  brain.tick(now, () => {
    calls += 1;
    if (calls === 1) return ((value % K.TRICK_SPAN_MS) + 0.5) / K.TRICK_SPAN_MS;
    const unlocked = brain.unlockedMoods().length;
    return (((value >>> 8) % unlocked) + 0.5) / unlocked;
  });
}

for (let scenario = 0; scenario < brainScenarios; scenario++) {
  coverage.scenarios += 1;
  const selfId = u32();
  let brain = new Brain(selfId);
  script.push('R ' + selfId);
  const pool = [];
  for (let i = 0; i < pick([2, 4, 12]); i++) pool.push(u32());

  const preload = pick([0, 0, 0, 1, 2, 3, 4, 5, 10, 62, 63, 64]);
  for (let i = 0; i < preload; i++) {
    const id = i < pool.length && rnd() < 0.5 ? pool[i] : u32();
    if (brain.friends.indexOf(id) !== -1 || id === selfId) continue;
    brain.friends.push(id);
    script.push('F ' + id);
  }

  let now = rnd() < 0.3 ? 0 : between(0, 5000000);
  const peek = rnd() < 0.3;
  brain.begin(now, peek);
  script.push('B ' + now + ' ' + (peek ? 1 : 0));
  record(brain, 0);

  const frameMode = rnd() < 0.7;
  const busy = pick([0, 0.05, 0.3, 1, 3]); // how often the owner does something
  const crowd = pick([0, 0.3, 1]); // how many other pets are calling nearby
  const steps = between(300, 2500);
  for (let step = 0; step < steps; step++) {
    if (frameMode) now += 33;
    else now += rnd() < 0.6 ? between(1, 60) : rnd() < 0.75 ? between(60, 2000) : between(2000, 30000);

    const action = rnd();
    if (action < 0.012 * busy) {
      brain.touch(now);
      script.push('T ' + now);
      record(brain, 0);
    } else if (action < 0.016 * busy) {
      brain.hold(now);
      script.push('H ' + now);
      record(brain, 0);
    } else if (action < 0.03 * busy) {
      brain.shake(now);
      script.push('S ' + now);
      record(brain, 0);
    }

    const beacons = rnd() < (brain.calling ? 0.5 : 0.03) * crowd ? between(1, 3) : 0;
    for (let i = 0; i < beacons; i++) {
      const id = rnd() < 0.05 ? selfId : rnd() < 0.1 ? u32() : pick(pool);
      const flags = rnd() < 0.9 ? 1 : pick([0, 2, 3]);
      const rssi = rnd() < 0.75 ? between(-50, -25) : between(-90, -51);
      const before = brain.friendCount;
      const met = brain.beacon(id, flags, rssi, now);
      script.push(['N', id, flags, rssi, now].join(' '));
      if (met) coverage.meets += 1;
      if (brain.friendCount > before) coverage.newFriends += 1;
      record(brain, met ? 1 : 0);
    }

    const value = u32();
    const moodBefore = brain.mood;
    tickLikeFirmware(brain, now, value);
    script.push('K ' + now + ' ' + value);
    if (moodBefore === Mood.NEUTRAL && [Mood.WINK, Mood.STAR, Mood.CAT].indexOf(brain.mood) !== -1) coverage.tricks += 1;
    const asleep = brain.wantsSleep;
    record(brain, 0);

    if (asleep) {
      coverage.sleeps += 1;
      if (rnd() < 0.6) {
        now += between(100, 100000);
        const wakePeek = rnd() < 0.5;
        brain.begin(now, wakePeek);
        script.push('B ' + now + ' ' + (wakePeek ? 1 : 0));
        coverage.wakes += 1;
        record(brain, 0);
      }
    }
  }
  script.push('D');
  trace.push(['friends'].concat(brain.friends).join(' '));
}
fs.writeFileSync(path.join(outFolder, 'brain_script.txt'), script.join('\n') + '\n');
fs.writeFileSync(path.join(outFolder, 'brain_trace_js.txt'), trace.join('\n') + '\n');

// ------------------------------------------------------------------ eyes

const eyeScript = [];
const eyeFrames = [];
const eyeCoverage = { frames: 0, framesPerMood: {}, blinkFrames: 0 };
for (const name of MOOD_NAMES) eyeCoverage.framesPerMood[name] = 0;

function packed(gfx) {
  let hex = '';
  for (let i = 0; i < SCREEN_W * SCREEN_H; i += 8) {
    let value = 0;
    for (let bit = 0; bit < 8; bit++) value = (value << 1) | (gfx.buffer[i + bit] ? 1 : 0);
    hex += (value < 16 ? '0' : '') + value.toString(16);
  }
  return hex;
}

function drawBoth(eyes, gfx, now, friendCount) {
  eyes.draw(gfx, now, friendCount);
  eyeScript.push('D ' + now + ' ' + friendCount);
  const state = [eyes.w, eyes.h, eyes.r, eyes.lidTop, eyes.slant, eyes.smile, eyes.leftH, eyes.gazeX, eyes.gazeY];
  eyeFrames.push('S ' + state.map((v) => v.toFixed(4)).join(' ') + ' ' + (eyes.blinkStart >= 0 ? 1 : 0));
  eyeFrames.push('P ' + packed(gfx));
  eyeCoverage.frames += 1;
  eyeCoverage.framesPerMood[MOOD_NAMES[eyes.mood]] += 1;
  if (eyes.blinkStart >= 0) eyeCoverage.blinkFrames += 1;
}

// Same idea as tickLikeFirmware: feed the simulator the 0..1 numbers that match the firmware's bit slices.
function updateLikeFirmware(eyes, now, value) {
  const queue = [];
  const wanders = eyes.mood === Mood.NEUTRAL || eyes.mood === Mood.CAT;
  if (wanders && now >= eyes.nextGazeAt) {
    queue.push(((value % 3500) + 0.5) / 3500);
    queue.push((((value >>> 12) % 10) + 0.5) / 10);
    if ((value >>> 12) % 10 >= 6) {
      queue.push((((value >>> 16) % 17) + 0.5) / 17);
      queue.push((((value >>> 24) % 9) + 0.5) / 9);
    }
  }
  queue.push((((value >>> 4) % 3000) + 0.5) / 3000);
  eyes.update(now, () => queue.shift());
}

// part 1: one still frame per mood, same recipe as test_core.js (blink and gaze switched off)
for (const name of MOOD_NAMES) {
  const eyes = new Eyes();
  const gfx = new Gfx();
  eyeScript.push('N', 'X', 'M ' + Mood[name]);
  eyes.setMood(Mood[name]);
  eyes.nextBlinkAt = 1e9;
  eyes.nextGazeAt = 1e9;
  for (let now = 0; now <= 1000; now += 33) {
    eyes.update(now, () => 0);
    eyeScript.push('U ' + now + ' 0');
  }
  drawBoth(eyes, gfx, 1000, 7);
}
const stillFrames = eyeCoverage.frames;

// part 2: 30 s animations with mood changes, blinking and wandering gaze
for (let run = 0; run < eyeRuns; run++) {
  const eyes = new Eyes();
  const gfx = new Gfx();
  eyeScript.push('N');
  let changeAt = 0;
  let friendCount = 0;
  for (let now = 0; now < 30000; now += 33) {
    if (now >= changeAt) {
      const mood = rnd() < 0.35 ? pick([Mood.NEUTRAL, Mood.CAT, Mood.HAPPY]) : between(0, MOOD_NAMES.length - 1);
      eyes.setMood(mood);
      eyeScript.push('M ' + mood);
      changeAt = now + between(400, 5000);
      friendCount = pick([0, 1, 7, 9, 10, 42, 64, 99, 120]);
    }
    const value = u32();
    updateLikeFirmware(eyes, now, value);
    eyeScript.push('U ' + now + ' ' + value);
    drawBoth(eyes, gfx, now, friendCount);
  }
}
fs.writeFileSync(path.join(outFolder, 'eyes_script.txt'), eyeScript.join('\n') + '\n');
fs.writeFileSync(path.join(outFolder, 'eyes_frames_js.txt'), eyeFrames.join('\n') + '\n');

eyeCoverage.stillFrames = stillFrames;
fs.writeFileSync(path.join(outFolder, 'coverage.json'), JSON.stringify({ brain: coverage, eyes: eyeCoverage }, null, 2));
console.log(JSON.stringify({ brainEvents: coverage.events, eyeFrames: eyeCoverage.frames }));
