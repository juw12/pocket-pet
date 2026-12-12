# Clink pocket pet - build guide (MVP v0)

Clink is a 45.6 x 48.3 x 19.5 mm cat-shaped pocket pet with animated OLED eyes.
Pat its head and it reacts. Shake two of them close together and they become friends:
hearts on both, the friend is saved, and new eye expressions unlock at 1, 3 and 5 friends.

> **Quick start, the short version**
>
> 1. Buy the parts for two pets: `prototype_kit_x2.csv`, about Rp 322,000 with your own printer.
> 2. Print `clink/cad/out/clink_tub_print.stl` and `clink/cad/out/clink_lid_print.stl`, twice (section 2).
> 3. Change the charger resistor to 10 k **before** a battery goes near it (section 3, four pictured steps).
> 4. Wire and assemble (sections 4 and 5), then flash `clink/firmware/build/clink_pet_merged_0x0.bin` (section 6).
> 5. Work down the bench log, 27 checks, and write every result in `bench_log.csv`.
>
> Nobody has built one yet, so you would be the first. The sections below hold the detail.
>
> **Shortcut with no soldering:** two ready-made Mochi desk boards (an ESP32-C3 SuperMini with a 0.96 inch screen,
> sold already wired) can run the same pet without the shell. See "Mochi boards" in section 6.

Status of this design, honestly:

| Item | Status |
|---|---|
| Shell CAD (2 printed parts) | Geometry checked in CAD: valid solids, zero interference with 15 component stand-ins, listed clearances >= 0.3 mm (the smallest gap in the model is 0.20 mm, from the lid to the SuperMini's parts). **Not printed yet.** |
| Behaviour rules | 49 automated checks pass on the simulator copy of the rules (`clink/simulator/test_core.js`). |
| Firmware | Compiles for the ESP32-C3 (see "Compile status" at the end of this file). **Never run on hardware.** |
| Firmware against simulator | The firmware's own C++ files, run on a PC, give the same results as the simulator: 698,831 behaviour lines and 3,652 screen frames identical (see "Firmware against simulator" near the end). A PC run, not the pet. |
| Electronics | Paper design from datasheet behaviour. **Bench-check the power path before closing the shell.** |
| Battery life | Estimates only. Measure with a multimeter. |

Check everything in this repository that can be checked without hardware: `python verify.py` (see `README.md`).

## Time plan (estimates, nothing here was timed)

| Step | Time | Basis |
|---|---|---|
| Wait for parts | days | marketplace delivery |
| Print two shells (4 parts) | about 3 h 20 min of printer time, by the slicer | PrusaSlicer 2.9.0 with the settings in section 2 and its built-in defaults for the rest: 1 h 41 min and 14.3 g per pet (`clink/cad/out/slice_report.json`). Your printer's own profile will give another number. **Nothing was printed** |
| Arrival checks and charger change (A1-B2) | 30 min for two | *est.* |
| Solder and assemble | 40 min per pet | *est.*; check F1 in the bench log records the real time |
| Flash and first tests (D1-D7) | 20 min for two | *est.* |
| Pair calibration (E1-E6) | 30 min | *est.* |

So "one evening" means about 3 hours of bench work for two pets, with the shells already printed and the parts
on the table. The first build will be slower.

## 1. Parts (one pet)

Prices are Indonesian retail, seen 9 Dec 2026. Lines marked *est.* had no checkable listing and are my estimate.

| # | Part | Qty | Rp | Source |
|---|---|---|---|---|
| 1 | ESP32-C3 SuperMini | 1 | 43,000 | https://cncstorebandung.com/product/esp32-c3-super-mini-wifi-wireless-bluetooth-ble-5-0-esp32-c3/ |
| 2 | OLED 0.96" SSD1306 I2C 128x64, 4 pin | 1 | 33,300 | https://store.easyware.id/produk/oled-0-96-inch-128x64-ssd1306 |
| 3 | TTP223 touch module | 1 | 1,500 | https://cncstorebandung.com/product/ttp223-touch-sensor-sentuh-capacitive-self-locking-switch/ |
| 4 | TP4056 Type-C charger module **with protection** (6 pads: IN+ IN- B+ B- OUT+ OUT-) | 1 | 6,000 | https://www.jogjarobotika.com/produk/6095/tp4056-type-c-usb-to-lithium-battery-charging-module-with-battery-protection |
| 5 | LiPo 502030, 3.7 V 250 mAh, with protection board | 1 | 52,000 | https://www.tokopedia.com/arenabattery/baterai-lithium-polymer-250mah-3-7volt-0-925wh-tebal-0-5cm-1730809964449138065 (a Rp 23,000 listing exists at https://www.tokopedia.com/oam3/baterai-drone-502030-ukuran-20mm-x-30mm-kabel-2-dan-model-soket-battery-universal-eletronik-kabel-2-e4b44 - quality unknown, test capacity first) |
| 6 | SW-18010P spring vibration switch | 1 | 3,000 | *est.* |
| 7 | Coin vibration motor 1027 (10 x 2.7 mm, 3 V) - optional | 1 | 6,000 | *est.* |
| 8 | Slide switch SS12D00 | 1 | 1,000 | *est.* |
| 9 | S8050 NPN, 1N5817 Schottky x2, resistors 1 k, 10 k, 10 k | 1 set | 3,000 | *est.* |
| 10 | M2 x 8 countersunk self-tapping screws | 4 | 2,000 | *est.* |
| 11 | 30 AWG silicone wire, 1 mm foam tape, solder | - | 3,000 | *est.* |
| 12 | PLA for the shell, about 16 g | - | 4,000 | *est.* at Rp 250,000 per kg on your own printer. The slicer's figure is 14.3 g (section 2); 16 g stays as the budget. A print service at Rp 1,500-3,000 per gram (*est.*) makes this Rp 24,000-48,000. |
| 13 | Lanyard or bag strap | 1 | 3,000 | *est.* |
| | **Total, own printer** | | **160,800** | 135,800 linked + 25,000 estimated |

Note on the total: lines 1-5 are linked (Rp 135,800), the rest are estimates (Rp 25,000). Build two - the main feature needs a pair (about Rp 322,000).

Shopping list for the pair, one line per part with quantities and links: `clink/docs/prototype_kit_x2.csv`
(Rp 321,600; Rp 263,600 with the cheaper untested cell).
The same list as a page to order from, with a shop search link and a "check before paying" note per part:
`clink/docs/order_x2.md`.

**Pins.** The shell has 1.0 mm of room behind the screen board, then the battery. A screen that comes with its
pin strip soldered on does not fit as it is: buy one with loose pins, or cut the pins flush on the back and
solder the wires to the stubs. No pin strips on the SuperMini or the touch board either.

Tools: soldering iron with a fine tip, flux, tweezers, multimeter, calipers (or the paper fit card, see the bench log), 3D printer or print service, USB-C data cable.

### Telling the small parts apart (line 9)

| Part | How to know it | Check with the multimeter |
|---|---|---|
| 1 k resistor | 4 bands: brown, black, red, gold. 5 bands: brown, black, black, brown, brown. | Reads 0.95 to 1.05 k on the ohms range |
| 10 k resistor | 4 bands: brown, black, orange, gold. 5 bands: brown, black, black, red, brown. | Reads 9.5 to 10.5 k |
| 10 k for the charger (section 3) | Surface-mount, size 0603 or 0805, marked `103`. A leaded 10 k soldered across the two pads also works. | Reads 9.5 to 10.5 k |
| 1N5817 diode | Black body, name printed on it. The stripe is the cathode: current leaves on the stripe side. | Diode range: 0.15 to 0.45 V one way, open the other way. A reading near 0.6 V means it is not a Schottky diode; do not use it here. |
| S8050 transistor | Flat face towards you, legs down, left to right: **emitter, base, collector** (Unisonic S8050 datasheet: https://www.unisonic.com.tw/uploadfiles/836/part_no_pdf/S8050.pdf). | Diode range, red probe on the middle leg: about 0.6 to 0.7 V to each outer leg. If the middle leg does not behave as the base, your make has another leg order: follow its datasheet. |

![The S8050 leg order and the charger resistor to change](img/small_parts.svg)

The right half of the picture is a circuit view, not the board layout: modules differ, so find the resistor by
following the track from pin 2 of the chip.

If the motor never buzzes but everything else works, the S8050 leg order is the first thing to check. The motor is optional: the pet works without lines 7 and 9's transistor.

### Soldering, if this is your first time

Numbers from the Adafruit soldering guide (https://learn.adafruit.com/adafruit-guide-excellent-soldering) and the Weller guide (https://www.mouser.com/pdfdocs/WellerSoldering.pdf):

| What | How | Looks right when |
|---|---|---|
| Iron heat | About 340 to 370 C for leaded solder, about 400 C for lead-free. An iron with no dial has one fixed heat: just wait for it | Solder melts the moment it touches the tip |
| Clean tip | Melt a little solder on the tip, wipe it on a damp sponge or brass wool. Repeat whenever the tip turns dull | The tip is silver and shiny |
| Wire | Strip 2 mm, twist the strands, melt a little solder into them | The strands are one silver piece |
| Joint | Touch the tip to the pad and the wire together, count one, feed solder into the joint (not onto the tip), take the solder away, then the iron. Keep still until it sets | Done in 1.5 to 3 seconds. Smooth and shiny, shaped like a small tent, not a ball |
| Bad joint | Dull, lumpy or a ball sitting on the pad: add a dab of flux and heat it again | The solder flows flat onto the pad |
| Test | Tug the wire gently. Multimeter on the beep range: one probe on each end of the wire | It holds, and it beeps |

Three rules for this build:

- Before any power: the beep test between 3V3 and GND, and between 5V and GND, must stay **silent**. A beep is
  a short circuit. Find it before a battery or USB goes on.
- Solder the battery wires last, one at a time, and never cut both battery wires with one snip: the cutter
  shorts the cell.
- Practise first. Join two scraps of wire and solder a spare resistor to them before touching the modules.

## 2. Print the shell

Files: `clink/cad/out/clink_tub_print.stl` (front, already face-down) and `clink/cad/out/clink_lid_print.stl` (back, already flat).

- PLA or PETG, 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15-20 % infill, no supports.
- No sliced file is included: a sliced file fits one printer and one filament. Both STL files already lie the
  right way up: load them, pick the settings above, slice.
- Both files were sliced once as a check (`clink/cad/slice_check.py`: PrusaSlicer 2.9.0, the settings above, its
  built-in defaults for the rest, no printer profile). Both slice without an error and with supports off:
  front 10.74 g in 1 h 15 min over 88 layers, back 3.60 g in 26 min over 26 layers. The slicer bridges a few spans
  (about 3 % of the front's filament, 6 % of the back's). Whether those bridges come out clean is for the first real print.
- Turn on "elephant foot compensation" (about 0.15 mm) so the screen window stays crisp.
- **Before printing, measure your OLED module.** The window position assumes the lit area sits 2.0 mm above the PCB centre. Modules differ by about +/-1.5 mm. If yours differs, change `oled_aa_offset_y` in `clink/cad/build_pet.py` and re-run it (it re-checks every clearance and rewrites the STL files).
- Also check `usb_overhang` (assumed 1.0 mm): how far the USB-C mouth sticks out past the SuperMini PCB edge.

### A resin printer instead

The shell is drawn for filament. One resin job was set up as a check and sent to a printer on 11 Dec 2026
(PreForm 3.66, Form 3+, Rigid 10K V1 resin, 0.1 mm layers, four parts for two pets). No part has come back yet.
The read-out is in `clink/cad/out/resin_job.json`.

- Turn both parts over so the inside faces the build platform, then tilt them 35 degrees (X = 145 in PreForm).
  Loaded as the files come, open side up, PreForm warns that each part is a suction cup. Turned over, that check passes.
- Automatic supports with the resin's defaults (0.5 mm touch points), then "layout all". All four of PreForm's
  checks pass: supports, minima, cups, overlap.
- The job reads 3 h 17 min and 48.86 mL with supports and rafts. The four parts alone are 26.10 mL.
- **Screws.** The M2 screws cut their own thread. That suits PLA. Rigid 10K breaks at about 1 % stretch
  ([Formlabs data sheet](https://formlabs-media.formlabs.com/datasheets/1901266-TDS-ENUS-0.pdf)), so a screw may
  crack an ear or a foot. This is not tested. *est.*: tape the lid on for the fit check, and open the four pilot
  holes from 1.7 to 1.8 mm with a hand drill before you drive a screw. A tougher resin suits the screws better.

## 3. Modify the charger first (do not skip)

The TP4056 module ships set to 1 A charging. That is four times too much for a 250 mAh cell.

The chip takes its charge current from one resistor between its pin 2 (PROG) and ground. The module comes with
1.2 k, marked `122` and often labelled R3, which gives 1 A. The chip maker's datasheet lists 10 k for 130 mA
(https://www.toppwr.com/uploadfile/file/20241228/676f612b9f2dd.pdf). That is about 0.5 C for this cell, full in about 2.5 h.

![Four steps: find the resistor marked 122, take it off, fit the one marked 103, measure 10 k](img/charger_resistor_steps.svg)

Do it with **no battery and no USB connected**. The part is about 1.6 x 0.8 mm (size 0603) or 2.0 x 1.25 mm
(0805). Tape the module to the table first.

**First time with an iron?** Do steps 1 and 2, skip step 3 and fit an ordinary leaded 10 k instead: the "Easier way"
under the table. It is the same circuit with nothing tiny to place.

| Step | Do | You should see | If not |
|---|---|---|---|
| 1. Find it | Multimeter on ohms: one probe on pin 2 of the chip (the dot marks pin 1), the other on each end of the resistor marked `122` | About 0 ohms to one end. Across the resistor: 1.1 to 1.3 k | No `122` on the board: test every small resistor near the chip the same way. The one that reads about 0 to pin 2 is it |
| 2. Take it off | A dab of flux. Feed solder onto the part until one blob covers both ends. Lay the side of the tip across the blob. When the whole blob shines, push the part sideways with tweezers. Wipe the tip, then touch each pad once to leave it flat | The part comes away on the tip or the tweezers. Two flat, shiny pads | Part will not move: more solder and more flux, not more force. Forcing it tears the pad off the board |
| 3. Fit the 10 k | Melt a little solder onto **one** pad. Hold the new part (marked `103`) in tweezers, melt that pad again and slide the part into it. Take the iron away, hold still for 2 seconds. Then solder the other end | The part lies flat, and both ends have a small shiny slope of solder | Part stands up on one end: melt the soldered end again and press it down with the tweezers |
| 4. Measure | Ohms across the new part | **Pass: 9.5 to 10.5 k** | Under 2 k: the old part is still there, or solder bridges the two pads. No reading: one end is not soldered |

**Easier way, with no tiny part to place:** do steps 1 and 2, then use an ordinary leaded 10 k instead of the
`103` part. Bend its legs flat, cut them to about 3 mm, and solder one leg to each bare pad. Put tape over it so
the legs cannot touch anything else. Step 4 is the same. A pad came off? Solder the resistor leg straight to
pin 2 of the chip on one side and to the `IN-` pad on the other.

4.7 k (about 255 mA, 1 C) is the fastest you should go, and only if the cell's datasheet allows 1 C.

This is check B1 in the bench log. Check B2 follows once a battery is connected: with USB power on IN+, the
current into the battery reads about 0.13 A.

The steps are the usual way to change a small part with one plain iron. The author has not done them on this
module: nobody has built this pet yet.

## 4. Wiring

![Wiring of the pocket shell build: screen, touch pad, shake switch and motor stage on the left of the board, charger, switch, diode and battery on the right](img/wiring.svg)

The same circuit as text, for a terminal or a printout:

```
                         ESP32-C3 SuperMini
                        +-------------------+
  OLED VCC -------------| 3V3           5V  |----+----------------- TP4056 IN+
  OLED GND -------------| GND           GND |----|--+-------------- TP4056 IN-
  OLED SDA -------------| GPIO6             |    |  |
  OLED SCL -------------| GPIO7             |    |  |
  TTP223 OUT -----------| GPIO3             |    |  |
  SW-18010P leg A ------| GPIO4             |    |  |
  1 k -> S8050 base ----| GPIO10            |    |  |
                        +-------------------+    |  |
                                                 |  |
  TP4056 B+  ---- battery red                    |  |
  TP4056 B-  ---- battery black                  |  |
  TP4056 OUT+ ---- slide switch ---- 1N5817 >|---+  |   (diode stripe towards the 5V pin)
  TP4056 OUT- --------------------------------------+

  TTP223 VCC -> 3V3, TTP223 GND -> GND
  SW-18010P leg B -> GND
  Motor: 3V3 -> motor(+);  motor(-) -> S8050 collector;  S8050 emitter -> GND
         1N5817 across the motor, stripe to 3V3;  10 k from S8050 base to GND
```

How the power path works: one USB-C port (the SuperMini's) does both charging and flashing.
USB plugged in: the 5V pin carries about 5 V, the charger fills the battery, and the diode blocks the battery from fighting USB.
USB unplugged and switch on: the battery feeds the 5V pin through the diode, and the board's regulator makes 3.3 V.
The diode costs some voltage on the way: at most 0.45 V at 1 A for a 1N5817 by its datasheet
(https://www.vishay.com/docs/88525/1n5817.pdf), less at this pet's current. Check C1 measures what is left.

**Bench-check before closing the shell** (this path is a paper design). The four power checks, C1 to C4 in the
bench log below, come first:

1. C1 - switch on, no USB: the 3V3 pin reads at least 3.0 V with the battery near 3.7 V.
2. C2 - USB plugged in: the charger LED shows charging and the pet keeps running.
3. C3 - switch off, no USB: 0 V on the 5V pin.
4. C4 - pet asleep: battery current under 1 mA. Write the number down, it decides the battery life.

## 5. Assembly order

![Where each part goes, in four pictures: screen and touch board; battery, shake switch, motor and slide switch; the two boards and the screws; a cut through the middle](img/assembly_steps.svg)

The first three pictures look into the open front shell from the back, lying face-down on the table. Seen that
way the USB notch is on your right. The picture is drawn by `clink/cad/draw_assembly.py` from the same numbers
as the shell, so sizes and places are to scale (1 mm is 4.4 px); the part outlines are the simple boxes the
clearance check uses, and real parts differ a little. Nobody has assembled one yet.

| Step | Do | You should see | If not |
|---|---|---|---|
| 1. Screen | OLED: screen down into the front shell, between the four corner ribs. Fix with two small pieces of foam tape on the PCB corners. No glue on the glass. | The board drops in without force and has a little play (0.25 mm per side). From the front, the whole lit picture shows in the window. | Will not go in: look for print strings on the ribs and trim them. Picture cut off at an edge: that is check A1, set the offset and reprint. |
| 2. Touch board | TTP223: flat against the inside of the top wall (between the ears), pad facing the wall. This is the "pat the head" spot. Hold it with tape over its back or a dot of glue at its edges. Nothing thick between pad and wall: foam tape there leaves a gap. | From the side, no gap between the board and the wall. | It rocks: a wire or a solder blob is on the pad side. Move it to the other side. |
| 3. Battery | Battery: on foam tape behind the OLED. Keep the soldering iron away from it; solder the battery wires last. | The cell lies flat and does not rock. No wire runs under it. | It rocks: a wire or a solder joint is under it. Re-route the wire or trim the joint. Do not press the cell down. |
| 4. Shake switch | SW-18010P: lying above the battery, fixed with a dot of hot glue on its body (not the spring end). | Multimeter on continuity across its two legs: silent at rest, beeps when you shake the shell. | Always silent: glue reached the spring end, fit a new switch. Always beeping: the legs touch each other or another part. |
| 5. Motor | Coin motor: its own adhesive pad on the side wall away from the USB notch (on your left in the picture). | It sits flat on the wall. Its two thin wires have slack. | Does not stick: wipe the wall clean, or add a dot of hot glue at the edge. The wires tear easily: never pull the motor by them. |
| 6. Slide switch | Slide switch: lever through the slot in the bottom wall between the feet, dot of glue on the body. | The lever moves from end to end without rubbing, and the body stays put when you slide it. | Lever rubs: glue is in the slot, or the body sits skew. Warm the glue and set it again. |
| 7. The two boards | SuperMini and TP4056: on the lid side. The lid ribs locate the SuperMini and take the push when you plug in USB. The USB-C mouth lines up with the notch in the side wall (on your right in the picture; on the left when you look at the pet's face). | Hold the lid in place: the USB mouth sits level with the outside of the wall, and a cable plugs in all the way. | Mouth sits too deep or sticks out: that is check A2, set the overhang and reprint. Cable stops short: trim the notch with a knife. |
| 8. Close | Close the lid with four M2 x 8 screws into the ears and feet. Do not over-tighten; they cut their own thread in the plastic. | The lid sits down all round **before** any screw goes in. After closing, the pet still wakes on a tap. | A gap before the screws: a wire lies on a rib or under a board. Open and re-route; never pull the lid down with the screws. No wake on a tap: check E6. |

The "You should see" column is what the CAD model and the parts' usual behaviour predict. Nobody has seen it on a real pet yet.

Depth check from CAD: the cavity is 15.9 mm deep, the parts stack is 13.26 mm, leaving 2.64 mm for tape and wires. Keep wires short.

## 6. Flash the firmware

1. Arduino IDE 2 -> Boards Manager -> install "esp32 by Espressif Systems" version 3.x.
2. Library Manager -> install "Adafruit SSD1306" (accept "Adafruit GFX Library" and "Adafruit BusIO").
3. Open `clink/firmware/clink_pet/clink_pet.ino`.
4. Tools -> Board: "ESP32C3 Dev Module". Tools -> USB CDC On Boot: "Enabled".
5. Plug in the SuperMini, pick its port, Upload. If upload fails, hold BOOT, tap RESET, release BOOT, upload again.
6. Eyes upside down? Set `FLIP_DISPLAY = true` at the top of the sketch. Blank screen and blinking blue LED? The OLED was not found: check SDA/SCL, or try `OLED_ADDRESS = 0x3D`.

### From the browser, without the Arduino IDE

Open https://juw12.github.io/pocket-pet/clink/flash/ in Chrome or Edge on a computer, plug in the board with a USB
data cable and press the install button for your wiring. The page is `clink/flash/index.html`; it writes the same
binaries that are listed under "Compile status". It uses ESP Web Tools, loaded from unpkg.com. Nobody has
flashed a board with it yet.

### Mochi boards

The ready-made desk boards sold as "Mochi" are the same chip and screen on other pins, with no shake switch
and no motor. The sketch has a second wiring for them, chosen at build time:

| | Pocket shell (default) | Mochi board (`-DCLINK_BOARD_MOCHI=1`) |
|---|---|---|
| Screen | SDA GPIO6, SCL GPIO7 | SDA GPIO20, SCL GPIO21; if no screen answers, the two are swapped and tried again. Changeable with `pins` |
| Touch | GPIO3 | GPIO1. Changeable with `pins`; `watch` finds it |
| Shake | switch on GPIO4 | none: a double tap (two taps within 0.45 s) calls for friends, and the board calls once when it is plugged in |
| Motor | GPIO10 | none, the pin is never driven |
| Wake from sleep | touch or shake | touch only; without a touch pad, unplug and plug in again |

In the Arduino IDE, set `CLINK_BOARD_MOCHI` to 1 near the top of `clink/firmware/clink_pet/clink_pet.ino`.
With arduino-cli, add `--build-property compiler.cpp.extra_flags=-DCLINK_BOARD_MOCHI=1`.

Where the pin numbers come from: they are the defaults of two Mochi firmwares, read on 10 Dec 2026. QBIT sets
touch 1, SDA 20, SCL 21 in [its settings file](https://github.com/SeanChangX/QBIT/blob/86be48beaea7805c1e44a38963184c371d2c65f2/firmware/src/settings.cpp); the wiring list on the page of The Mochi by Huykhong
gives the same three, and the Saibotaibai tutorial, which uses The Mochi firmware, repeats them.
They were **not** measured on a board, and a seller may wire a board differently. If the
screen stays dark and the on-board light blinks fast, your board uses other pins. You do not need to rebuild:
open the console ("Logs & Console" on the flasher page, or any serial monitor at 115200). The board repeats
`no screen answered on SDA 20 / SCL 21` every 3 seconds and takes these commands:

| Type, then Enter | What it does |
|---|---|
| `?` | Shows the current pins and meet level |
| `pins 8 9 1` | Screen SDA, screen SCL, touch pin. Kept in flash, then the board restarts. Screen pins: 0-10, 20, 21. Touch pin: 0-5 (only those can wake the chip) |
| `pins default` | Back to 20, 21, 1 |
| `watch` | For 15 seconds prints every change on GPIO0-5: touch the pad and see which pin follows your finger |
| `meet -55` | The "close enough" level, see section 7 |

The pin numbers to try come from the seller's listing or from the labels on the board; the firmware does not
search for the screen by itself. The behaviour rules and the eyes are the same files in both builds, so the PC
tests cover both. The command rules (which numbers are accepted) pass a PC test; the pin, double-tap and
console code in `clink_pet.ino` is covered by no test and has never run on a board.

To make two Mochi boards meet: put them a hand's width apart and plug both in within a few seconds of each
other. Each calls for 8 seconds. If they miss, double tap both. "Close enough" is the same `meet` setting
as in section 7, and it has never been tried on these boards.

## 7. First test and calibration

Open the Serial Monitor at 115200.

| Test | Expect |
|---|---|
| Power on | Surprised eyes, then neutral, blinking and looking around |
| Tap the head | Happy eyes, one buzz |
| Hold the head 1.2 s | Heart and friend count |
| Shake | Dizzy eyes, radio on for 8 s, then sad if nobody answered |
| Type `+` in the monitor | A fake friend is added: hearts, count, and unlocks at 1, 3, 5 friends |
| Type `r` | Friend book cleared |
| Leave it 45 s | Sleepy at 20 s, asleep at about 46 s. Tap to wake. |
| Two pets, shake both, touching | Hearts on both, friend count +1 on both |

Calibrating "close enough": while two pets call each other the monitor prints
`beacon <id> rssi <n> (close enough, meet at -50)` or `(too far, ...)`. Note the numbers when the pets touch
and at 1 m apart, then type `meet <n>` with a number between the two, for example `meet -55`, and press Enter.
It takes effect at once, is kept after power off, and needs no rebuild or re-flash. Do it on both pets, with
the shells closed; plastic and your hand change the signal. Type `?` to see the current value. The pet only
answers while it is awake: tap it first. The browser flasher has the same console under "Logs & Console".
This command is new: its rules pass a PC test (see "Settings console" below) and it compiles, but it has
never run on a board.

Touch not working through the wall? Sellers' notes and tutorials say these modules sense a finger through
about 2 to 5 mm of plastic when the pad lies flat against it with no air gap. The pages behind that figure
were not kept, so it is hearsay: it is not in the chip's datasheet and was not measured here. The wall at the
pad is 1.8 mm. If yours does not react: press the module flat against the wall, then
thin the wall locally. Then look at the module's two empty capacitor pads. The chip's datasheet says it is
most sensitive with no capacitor there, and a capacitor of up to 50 pF makes it **less** sensitive
(https://www.tontek.com.tw/uploads/product/245/TTP223-HA6_V1.1_EN.pdf). So remove a capacitor if one is fitted; add one only if the pad fires by itself.
An earlier version of this guide said to add a capacitor for more sensitivity. That was the wrong way round.

Shake too sensitive or too deaf? Change `SHAKE_PULSES` (default 4 switch closures in 0.6 s).

## Bench log: 27 checks, each with a pass mark and a fallback

Print or open `clink/docs/bench_log.csv` and fill in one column per pet. It holds the same 27 rows as this table.
Do them in this order; do not go on past a failed check in groups B and C (they protect the battery).

No calipers? Print `clink/docs/fit_card.pdf` on A4 at 100 % and lay a bank card on its test box first.
It puts checks A1 to A3 on paper: an outline for each part and lines to read against. Paper reads to about
0.5 mm, so calipers are still better, and the card has not been tried on a real part either.
It is drawn by `clink/cad/draw_fit_card.py` from the same numbers as the shell.

| # | Check | How | Pass mark | If it fails |
|---|---|---|---|---|
| | **On arrival** | | | |
| A1 | OLED lit-area offset | Calipers or the fit card: lit-area centre above the board centre, mm | Write the number. 2.0 mm is what the shell assumes | Set oled_aa_offset_y in clink/cad/build_pet.py to your number, re-run it, print the new files |
| A2 | USB-C overhang | Calipers or the fit card: USB-C mouth past the SuperMini board edge, mm | Write the number. 1.0 mm is what the shell assumes | Set usb_overhang in clink/cad/build_pet.py, re-run it, print the new files |
| A3 | Battery size and voltage | Calipers or the fit card, and a multimeter | At most 5.3 x 20.5 x 32 mm with its protection board; 3.6 to 4.2 V; not swollen | Bigger: set bat_t, bat_h, bat_w in build_pet.py and re-run (it re-checks every clearance). Under 3.0 V or swollen: do not use the cell |
| | **Before wiring** | | | |
| B1 | Charger resistor changed | Replace the resistor marked 122 with 10 k, the four pictured steps in section 3 | Ohms across the new part: 9.5 to 10.5 k (4.7 k at most, only if the cell allows 1 C) | Cannot find it: it is the resistor between pin 2 of the TP4056 chip and ground. Do not connect the battery until it is changed |
| B2 | Charge current | Multimeter in series with the battery, USB power on IN+ | About 0.13 A (0.10 to 0.16 A) | Above 0.16 A: unplug, the resistor is not 10 k. Below 0.10 A: the cell may be nearly full (current falls above 4.1 V); retest on a cell near 3.7 V |
| | **Wired, shell open** | | | |
| C1 | 3V3 on battery | Switch on, no USB, battery near 3.7 V: measure the 3V3 pin | At least 3.0 V | Check the diodes are 1N5817 (not 1N4007 or 1N4148). Still low: with the pet on, measure B+ and the 5V pin. More than 0.45 V apart (the 1N5817's datasheet maximum, and that is at 1 A): the loss is in a joint, the switch or the diode. Re-solder, then fit another diode. Less than that and still under 3.0 V: the board's regulator needs more than this design leaves it. Stop, write the three voltages down and report them |
| C2 | Charging while running | Plug in USB with the pet on | Charger LED shows charging and the pet keeps running | No charging: check the wire from the 5V pin to IN+. Pet resets: check the diode stripe points to the 5V pin |
| C3 | Off means off | Switch off, no USB: measure the 5V pin | 0 V | The switch must sit between OUT+ and the diode, not on the battery wires |
| C4 | Sleep current | Multimeter in series with the battery, pet asleep (after about 46 s) | Under 1 mA. Write the number: it decides the battery life | Check the 10 k from the S8050 base to ground. If the board has an always-on power LED, removing it lowers the number. Still high: write it down and redo the sum in section 8 |
| C5 | Awake current | Same meter, pet awake and blinking | Write the number (the estimate is 35 mA) | Not a pass or fail: redo the sum in section 8 with your number |
| C6 | Calling current | Same meter, during the 8 s after a shake | Write the number (the estimate is 90 mA) | Not a pass or fail: redo the sum in section 8 with your number |
| | **Flashed** | | | |
| D1 | Power on | Switch on | Surprised eyes, then neutral, blinking and looking around | Blank screen and blinking blue LED: check SDA and SCL, or set OLED_ADDRESS = 0x3D. Upside down: FLIP_DISPLAY = true |
| D2 | Tap the head | One tap | Happy eyes, one buzz | No reaction: TTP223 OUT must go to GPIO3 and its VCC to 3V3. Eyes react but no buzz: check the S8050 leg order (section 1) |
| D3 | Hold the head | Hold 1.2 s | Heart and friend count | Same as D2 |
| D4 | Shake alone | Shake | Dizzy eyes, radio on for 8 s, then sad | No reaction: the switch legs go to GPIO4 and GND. Too deaf or too jumpy: change SHAKE_PULSES |
| D5 | Fake friend | Type + in the Serial Monitor (115200) | Hearts, count goes up, unlocks at 1, 3 and 5 friends | Nothing happens: set the monitor to 115200 and Tools -> USB CDC On Boot to Enabled, then upload again |
| D6 | Clear the friend book | Type r | Friend book cleared | Same as D5 |
| D7 | Sleep and wake | Leave it 45 s, then tap | Sleepy at 20 s, asleep at about 46 s, wakes on a tap | Does not wake: touch must be on GPIO3 and shake on GPIO4 (this chip only wakes on GPIO0 to GPIO5) |
| | **Both pets, shells closed** | | | |
| E1 | Signal touching | Shake both, touching: read 'beacon &lt;id&gt; rssi &lt;n&gt;' | Write the number | No beacon line: shake both within the same 8 s, and check both pets run the same firmware |
| E2 | Signal at 1 m | Same, 1 m apart | Write the number; must be clearly lower than E1 | Numbers overlap: the pets cannot tell near from far. Repeat 5 times held in the hand and write all readings down. This is the main open risk of the idea |
| E3 | Meet level set | In the serial console of each pet type `meet <n>`, n between E1 and E2 (no re-flash) | Value written down (default -50) | Not a pass or fail |
| E4 | They meet | Shake both, touching | Hearts on both, friend count +1 on both | Lower the meet level by 5 (type `meet -55` on both), try again |
| E5 | They do not meet at 1 m | Shake both, 1 m apart, 5 tries | 0 of 5 become friends | Raise the meet level by 5 (type `meet -45` on both), then repeat E4 |
| E6 | Touch through the wall | Tap the head with the shell closed, 10 taps | 10 of 10 react | Work down this list, testing after each. 1: open the lid and tap the pad itself. No reaction: it is wiring, see D2. 2: press the module to the wall with a finger and tap outside. Works now: it had a gap, fix it again with nothing between pad and wall. 3: remove the capacitor on the module's sensitivity pads if one is fitted (section 7). 4: scrape the wall thinner at the pad from the inside, a little at a time |
| | **Build** | | | |
| F1 | Assembly time | Stopwatch from first solder joint to closed shell, minutes | Write the number (the time plan assumes 40 min) | Not a pass or fail |
| F2 | Shell fit | Close the lid with 4 screws | No gap, no pinched wire, switch and USB reachable | Open it again: shorten or re-route wires. The spare depth is 2.64 mm |
| | **One week of real use** | | | |
| F3 | Days on one charge | Carry it on a bag, count days until it stops | Write the number (the estimate is 3 to 10 days; under 3 breaks the 'days, not hours' claim) | Measure C4 again with the shell closed, then redo the sum in section 8 |

Nobody has run these checks yet. The pass marks come from the design and from datasheet behaviour, so a
failed check may mean the design is wrong, not your build. Report it either way.

The pass marks are not equally sure. Least certain first:

- **E2 and E5** (near versus 1 m). The meet rule only works if the signal drops clearly within 1 m.
  No reading exists; the meet level of -50 is a default, not a measurement.
- **C4** (sleep under 1 mA). The 0.3 mA in section 8 is assumed for this board. An always-on LED can push it past the mark.
- **E6** (touch through the 1.8 mm wall). It rests on sellers' notes, not on the chip's datasheet (section 7).
- **F3** (3 to 10 days). A sum of three assumed currents, so it moves with C4, C5 and C6.
- **A1 and A2**. The 2.0 mm and 1.0 mm are assumed for unbranded boards, and sellers ship more than one layout.

Firmest: B1 and B2, which follow the charger chip's datasheet, and D1 to D7, whose rules pass the PC test of the firmware (the wiring is still yours to get right).

## 8. Battery life (estimates - measure yours)

Assumed currents: awake about 35 mA, calling about 90 mA, asleep about 0.3 mA (the SuperMini's regulator and LED dominate).

Typical day: 20 pats-and-plays of 50 s, 10 shakes, asleep the rest:
20 x 50 s x 35 mA + 10 x 8 s x 90 mA + 24 h x 0.3 mA = about 9.7 + 2.0 + 7.2 = about 19 mAh per day.
With about 200 mAh usable from the 250 mAh cell, that is roughly 10 days. If your measured sleep current is 1 mA, it drops to about 5 days.

In a moving bag the pet wakes on a bump, calls for 10 s, then ignores shakes for 5 minutes. Worst case that is
about 2-3 mA average, roughly 3-4 days.

## 9. Safety

- LiPo cells burn if shorted, punctured or overcharged. Use a cell with a protection board, do the 10 k charger change, never charge unattended during testing, and never close the screws onto a pinched wire.
- This MVP is a hand-built prototype for you and friends. Selling it is a different thing: radio products need SDPPI certification in Indonesia, and toys for under-14s need SNI. Neither has been applied for.

## 10. Known limits of v0

- Friendship beacons are not signed, and for this open version that is a decision, not an oversight.
  Someone with an ESP32 can fake a friend. A fake friend unlocks an eye expression on your own pet and nothing
  else: there is no account, no money and no personal data behind it. A shared secret key would not help,
  because the firmware is public and the key would be too. Stopping fakes needs a different key in every pet,
  written at the factory and kept out of the public code. That belongs to a product that is sold, and it is
  not built or tested here.
- No battery gauge. The cell's protection board cuts off when empty.
- The friend book holds 64 friends.
- Licences: the eye engine and behaviour are original code under this repository's MIT licence. The compiled
  firmware also contains the Arduino core for ESP32 (LGPL 2.1) and the Adafruit SSD1306, GFX (BSD) and BusIO
  (MIT) libraries. Nobody has checked what those ask of a product that is sold; read them first. The README's
  "Licence and credits" section links each one.
  The simulator's drawing routines follow the algorithms of Adafruit_GFX (BSD licence); keep the credit
  line that sits above `class Gfx` in `clink/simulator/clink_core.js`.

## Firmware against simulator

The behaviour rules exist twice: C++ in the firmware, JavaScript in the simulator. This test runs the firmware's
own files (`ClinkBrain.h`, `ClinkEyes.h`, with the real Adafruit_GFX library) on a PC and feeds both sides the
same events. Folder: `clink/firmware/host_test/`.

| What | Result on 9 Dec 2026 |
|---|---|
| Behaviour (moods, calling, friends, sleep, buzzes) | 698,831 result lines, all identical. 400 random scenarios, 698,431 events, all 12 moods, 7,418 meets, 498 new friends. |
| Eye numbers (size, lid, gaze, blink) | same to 0.0001 (the printing step) on all 3,652 frames |
| Screen pixels, one still frame per mood | 12 of 12 identical |
| Screen pixels, 4 x 30 s of animation with mood changes, blinking and wandering gaze | 3,640 of 3,640 frames identical |

The pass rules were fixed before the first comparison and were not moved. The first run **failed** the pixel rule:
the numbers matched, but the simulator used its own circle and triangle routines, so edges differed by one
pixel (mean overlap 0.9374 against a bar of 0.95, worst frame 0.6942 against 0.70, no frame identical). The fix
was in the simulator only: its drawing now follows the library's algorithms and its arithmetic uses 32-bit
floats like the chip. The firmware was not touched and the compiled binaries are the same ones. First-run
files are kept as `clink/firmware/host_test/out/host_test_report_run1.json` and
`clink/firmware/host_test/out/eyes_firmware_vs_simulator_run1.png`.

Run it again after any change to the rules or the eyes:

```
cd clink/firmware/host_test
python run_host_test.py build      (once; see the settings below)
python run_host_test.py scripts run compare
```

Or from the top folder, together with every other check: `python verify.py --full`.

Settings, as environment variables: `CLINK_CXX` is the C++ compiler (for example `g++` or `clang++`; without it the
script uses zig, whose path is `CLINK_ZIG`), `CLINK_GFX` is the `src` folder of Adafruit GFX Library 2.0.0, and
`CLINK_NODE` is node if it is not on the path.

Report: `clink/firmware/host_test/out/host_test_report.json`. Picture:
`clink/firmware/host_test/out/eyes_firmware_vs_simulator.png`. The compare step takes a few minutes.

The same test was repeated on four of GitHub's machines on 10 Dec 2026 (g++ 13.3.0 and clang 18.1.3 on Linux
x86_64, g++ 13.3.0 on Linux arm64, Apple clang 21.0.0 on macOS arm64): all 698,831 lines and all 3,652 frames
identical on each. The table is in `README.md`.

What this does not cover: it draws on the library's memory canvas, not through the SSD1306 screen driver; the
chip has no floating-point hardware and uses its own software maths library, which no PC run exercises; and the
glue in `clink_pet.ino` (pins, radio, sleep, saving) is not part of it. Only a real board tests those.

## Settings console

The `meet`, `pins` and `watch` commands are read by `clink/firmware/clink_pet/ClinkConsole.h`, a file with no
hardware calls. A PC test, `clink/firmware/host_test/console_host.cpp`, runs that same file: every `meet` value
from -200 to 100 (accepted only from -95 to -20), every set of three pins from -1 to 22 (792 accepted: screen
pins 0-10, 20 or 21, touch pin 0-5, all different), and for every meet level the real brain's answer at each
signal strength. Result: 23,449 of 23,449 checks pass (`clink/firmware/host_test/out/console_test_report.json`).
With two rules broken on purpose the same test reports 3,073 failures, so it does notice.

How the level is applied: the tested brain file still compares against its built-in -50. The sketch moves each
reading by the difference between -50 and your level, which gives the same yes or no, and leaves the file that
the simulator comparison covers unchanged.

Not covered: reading the keys from USB, saving to flash, the restart after `pins`, and `watch`. That code is
in `clink_pet.ino`, compiles, and has never run on a board.

## Compile status

The sketch compiles in both wirings. Checked on 10 Dec 2026 with arduino-cli 1.6.0 (the tool's output is kept in
`clink/firmware/build/compile_report.json`, with the size and SHA-256 of each binary):

| Item | Value |
|---|---|
| Board | `esp32:esp32:esp32c3`, USB CDC On Boot enabled |
| ESP32 core | 3.3.13 |
| Libraries | Adafruit SSD1306 2.5.18, Adafruit GFX Library 2.0.0, Adafruit BusIO 1.17.4 |
| Program size | 1,028,759 bytes, 78 % of the 1,310,720-byte default app partition |
| Global variables | 38,468 bytes, 11 % of RAM |
| Program size, Mochi wiring | 1,028,065 bytes, 78 % |
| Global variables, Mochi wiring | 38,188 bytes, 11 % of RAM |
| Compiler errors | none |

Ready-made binaries from that build:

- `clink/firmware/build/clink_pet_merged_0x0.bin` - bootloader, partition table and app in one 4 MB image; flash at address 0x0.
- `clink/firmware/build/clink_pet_app.bin` - the app only.
- `clink/firmware/build/clink_pet_mochi_merged_0x0.bin` and `clink/firmware/build/clink_pet_mochi_app.bin` - the
  same two files for the Mochi wiring.

The binaries were rebuilt on 10 Dec 2026 after the settings console was added to the sketch, so the four
files here already answer `?`, `meet`, `pins` and `watch`. The console added 2,460 bytes to the default build
and 3,980 bytes to the Mochi build. Treat them as new, equally untested files.

What this does and does not prove: the code is valid for this board and fits in flash with room to spare.
It does **not** prove the pet works. No binary has been flashed to a real board, so the screen, touch, shake,
radio pairing, deep sleep and wake-up are all untested on hardware. Section 7 is that test.

If you install a different core or library version and the build fails, install the versions in the table.
