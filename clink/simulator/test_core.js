/* Node checks for the Clink behaviour core.  Run:  node clink/simulator/test_core.js
 * Exits non-zero on the first failed check. Optional: pass a folder to dump one frame per mood as JSON.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const Clink = require('./clink_core.js');
const { Mood, MOOD_NAMES, K, Brain, Gfx, Eyes, makeRandom, SCREEN_W, SCREEN_H } = Clink;

let passed = 0;
function check(name, condition, detail) {
  if (!condition) {
    console.error('FAIL  ' + name + (detail !== undefined ? '  -> ' + JSON.stringify(detail) : ''));
    process.exit(1);
  }
  passed += 1;
  console.log('ok    ' + name);
}

// Run two or more brains against one clock, delivering each caller's beacons to the others.
function runTogether(brains, fromMs, toMs, rssi, rnd) {
  for (let now = fromMs; now <= toMs; now += 33) {
    if (now % K.BEACON_MS < 33) {
      for (const sender of brains) {
        if (!sender.calling) continue;
        for (const receiver of brains) {
          if (receiver !== sender) receiver.beacon(sender.selfId, K.FLAG_CALLING, rssi, now);
        }
      }
    }
    for (const brain of brains) brain.tick(now, rnd);
  }
}

// ---- 1. every mood draws something sensible
const frames = {};
for (const name of MOOD_NAMES) {
  const eyes = new Eyes();
  const gfx = new Gfx();
  const rnd = makeRandom(7);
  eyes.setMood(Mood[name]);
  eyes.nextBlinkAt = 1e9; // keep the sample frame un-blinked
  eyes.nextGazeAt = 1e9;
  for (let now = 0; now <= 1000; now += 33) eyes.update(now, rnd);
  eyes.draw(gfx, 1000, 7);
  const lit = gfx.litCount(0, SCREEN_W);
  check('mood ' + name + ' draws pixels', lit > 40 && lit < SCREEN_W * SCREEN_H * 0.5, lit);
  const edge = gfx.litCount(0, 2) + gfx.litCount(SCREEN_W - 2, SCREEN_W);
  check('mood ' + name + ' stays off the screen edges', edge === 0, edge);
  frames[name] = Array.from(gfx.buffer);
}
{
  const eyes = new Eyes();
  const gfx = new Gfx();
  eyes.nextBlinkAt = 1e9;
  eyes.nextGazeAt = 1e9;
  eyes.draw(gfx, 0, 0);
  const left = gfx.litCount(0, 64);
  const right = gfx.litCount(64, 128);
  check('neutral eyes are the same size', Math.abs(left - right) <= 40, [left, right]);
}

// ---- 2. two pets shaken together become friends, both sides, exactly once
{
  const rnd = makeRandom(1);
  const a = new Brain(0xa1);
  const b = new Brain(0xb2);
  a.begin(0, false);
  b.begin(0, false);
  a.shake(1000);
  b.shake(1100);
  runTogether([a, b], 1100, 3000, -40, rnd);
  check('both pets add each other', a.friendCount === 1 && b.friendCount === 1, [a.friends, b.friends]);
  check('new friend shows LOVE', a.mood === Mood.LOVE && b.mood === Mood.LOVE, [a.mood, b.mood]);
  check('new friend gives two haptic pulses and needs saving', a.hapticPulses === 2 && a.dirty === true);
  runTogether([a, b], 3000, 6200, -40, rnd);
  check('then the friend count screen', a.mood === Mood.COUNT, MOOD_NAMES[a.mood]);
  runTogether([a, b], 6200, 8500, -40, rnd);
  check('first friend unlocks WINK', a.mood === Mood.WINK && a.unlockedMoods().includes(Mood.WINK), MOOD_NAMES[a.mood]);
  runTogether([a, b], 8500, 9600, -40, rnd);
  check('calling stops when the call window ends', a.calling === false && b.calling === false);
  check('one pet is met once per call', a.friendCount === 1 && a.hapticPulses === 2, a.hapticPulses);

  a.shake(20000);
  b.shake(20000);
  runTogether([a, b], 20000, 23000, -40, rnd);
  check('meeting the same pet again does not add a duplicate', a.friendCount === 1 && b.friendCount === 1);
  check('old friend gets a HAPPY hello', a.mood === Mood.HAPPY, MOOD_NAMES[a.mood]);
}

// ---- 3. no meet without consent or closeness
{
  const rnd = makeRandom(2);
  const a = new Brain(1);
  const b = new Brain(2);
  a.begin(0, false);
  b.begin(0, false);
  a.shake(1000);
  runTogether([a, b], 1000, 9500, -40, rnd);
  check('only one pet shaken: no meet', a.friendCount === 0 && b.friendCount === 0);
  check('nobody answered: caller looks SAD', a.mood === Mood.SAD, MOOD_NAMES[a.mood]);

  a.shake(12000);
  b.shake(12000);
  runTogether([a, b], 12000, 21000, -70, rnd);
  check('too far apart (-70 dBm): no meet', a.friendCount === 0 && b.friendCount === 0);

  a.shake(30000);
  for (let now = 30000; now < 32000; now += 200) a.beacon(1, K.FLAG_CALLING, -30, now);
  check('own beacon is ignored', a.friendCount === 0);
  a.beacon(9, K.FLAG_CALLING, -30, 33000);
  a.beacon(9, K.FLAG_CALLING, -30, 36000);
  check('two hits too far apart in time do not count', a.friendCount === 0);
}

// ---- 4. three pets in one shake: everyone meets everyone, and every friendship is mutual
{
  const rnd = makeRandom(3);
  const pets = [new Brain(11), new Brain(12), new Brain(13)];
  pets.forEach((p) => p.begin(0, false));
  for (let round = 0; round < 1; round++) {
    const start = 1000 + round * 15000;
    pets.forEach((p) => p.shake(start));
    runTogether(pets, start, start + 12000, -42, rnd);
  }
  check('three pets shaken once all know each other', pets.every((p) => p.friendCount === 2), pets.map((p) => p.friends));
}

// ---- 5. milestones and the friend cap
{
  const pet = new Brain(500);
  pet.begin(0, false);
  let now = 1000;
  const seen = [];
  for (let id = 1; id <= K.MAX_FRIENDS + 3; id++) {
    pet.shake(now);
    pet.beacon(id, K.FLAG_CALLING, -35, now + 100);
    pet.beacon(id, K.FLAG_CALLING, -35, now + 300);
    seen.push(pet.unlockedMoods().length);
    now += 20000;
    pet.tick(now, makeRandom(4));
  }
  check('unlocks arrive at 1, 3 and 5 friends', seen[0] === 1 && seen[1] === 1 && seen[2] === 2 && seen[4] === 3, seen.slice(0, 6));
  check('friend book stops at MAX_FRIENDS', pet.friendCount === K.MAX_FRIENDS, pet.friendCount);
}

// ---- 6. sleep policy
{
  const rnd = makeRandom(5);
  const pet = new Brain(77);
  pet.begin(0, false);
  let sleepyAt = -1;
  let sleepAt = -1;
  for (let now = 0; now < 60000 && sleepAt < 0; now += 33) {
    pet.tick(now, rnd);
    if (sleepyAt < 0 && pet.mood === Mood.SLEEPY) sleepyAt = now;
    if (pet.wantsSleep) sleepAt = now;
  }
  check('untouched pet gets sleepy near 20 s', sleepyAt >= 20000 && sleepyAt < 20100, sleepyAt);
  check('untouched pet sleeps near 46.5 s', sleepAt >= 46400 && sleepAt < 46700, sleepAt);

  const peek = new Brain(78);
  peek.begin(0, true);
  let peekSleep = -1;
  for (let now = 0; now < 30000 && peekSleep < 0; now += 33) {
    peek.tick(now, rnd);
    if (peek.wantsSleep) peekSleep = now;
  }
  check('shake-wake peek calls for friends', peek.friendCount === 0 && peekSleep > K.CALL_MS, peekSleep);
  check('shake-wake peek is back asleep within 12 s', peekSleep < 12000, peekSleep);

  const patted = new Brain(79);
  patted.begin(0, true);
  patted.touch(5000);
  let pattedSleep = -1;
  for (let now = 5000; now < 70000 && pattedSleep < 0; now += 33) {
    patted.tick(now, rnd);
    if (patted.wantsSleep) pattedSleep = now;
  }
  check('a pat turns a peek into a full session', pattedSleep > 5000 + K.IDLE_SLEEP_MS, pattedSleep);

  const drowsy = new Brain(80);
  drowsy.begin(0, false);
  for (let now = 0; now < 25000; now += 33) drowsy.tick(now, rnd);
  drowsy.touch(25000);
  check('patting a sleepy pet startles it first', drowsy.mood === Mood.SURPRISED, MOOD_NAMES[drowsy.mood]);
  drowsy.hold(26000);
  check('holding shows the friend count', drowsy.mood === Mood.COUNT, MOOD_NAMES[drowsy.mood]);
}

const dumpFolder = process.argv[2];
if (dumpFolder) {
  fs.mkdirSync(dumpFolder, { recursive: true });
  fs.writeFileSync(path.join(dumpFolder, 'mood_frames.json'), JSON.stringify(frames));
}
console.log('\nALL ' + passed + ' CHECKS PASSED');
