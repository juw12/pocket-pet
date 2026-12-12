# Pocket Pet ("Clink", working name)

A design for a cat-shaped pocket pet, 45.6 x 48.3 x 19.5 mm, with animated eyes on a small screen. So far it is
simulated only: it has never run on hardware. As designed, you pat its head and it reacts. Shake two of them next
to each other and they become friends: hearts on both, the friend is saved, and new eye expressions unlock at
1, 3 and 5 friends. Open design: printable shell, firmware, browser simulator, build guide.

**Try it in the browser (one tap): https://juw12.github.io/pocket-pet/**

**Put it on a board from the browser (nobody has done this yet): https://juw12.github.io/pocket-pet/clink/flash/**

![Two pets meeting in the simulator, phone view](clink/docs/img/simulator_phone_met.png)

## Read this first: what is not proven

This is a design that has been checked on a computer. It is not a finished product.

- **Never run on hardware.** The firmware compiles and its logic matches the simulator, but no binary has been
  flashed to a board. Screen, touch, shake, radio pairing, sleep and wake-up are untested on a real pet.
- **Not printed.** The shell passes its geometry checks in CAD. Nobody has printed it or put parts in it.
- **Radio range is the main open risk.** "Close together" is decided from signal strength. Whether two pets can
  tell touching from one metre apart, inside closed shells, is unknown until two are built.
- **Battery life is an estimate** (3 to 10 days). No current has been measured.
- **Not for sale.** A radio product may not be sold in Indonesia without a radio certificate (SDPPI), and this
  one has none. Nothing here is an offer.
- "Clink" is a working name and will probably change before anything is sold. A search on 11 Dec 2026
  (through a search tool, not in the registers themselves) found the word registered in the United States for
  paddle-ball games ([class 28](https://www.trademarkelite.com/trademark/trademark-detail/98912822/CLINK)) and
  for money software ([class 9](https://www.trademarkia.com/clink-86885701)), an
  [EU application](https://www.trademarkelite.com/europe/trademark/trademark-detail/019422671/CLINK) in class 9,
  and an earbud brand in India ([Clink Audio](https://clinkaudio.com/)). No toy pet or desk robot under the name
  was found. Indonesia's register (PDKI) could not be read: its search page stayed empty in three tries.

## How this differs

Meeting another owner's pet is **not** new, and it is not expensive. An earlier version of this page said the
ones that react to each other cost US$140 and up. That was wrong, and a second round of reading on 10 Dec 2026
corrected it. Prices and features were read on 9 and 10 Dec 2026; the last column says how.

| Product | Price | What it is | Meets another one in person? | How this was read |
|---|---|---|---|---|
| [Tamagotchi Connection](https://tamagotchi.com/) (2024 re-release) | US$29.99-32.99 list; Rp 299,400-499,000 at [Kidz Station](https://www.kidzstation.co.id/id/products/tamagotchi-connection-flower-tgc2782970) in Indonesia | Virtual pet on a key chain | Yes: two units connect by infrared at about 10 cm, for games, gifts and visits | A search tool citing the maker's pages, and the shop's pages on 10 and 11 Dec 2026 (shown as out of stock on the 11th). The shop's page did not open from the author's network |
| [Michi](https://kodingyuk.id/produk/michi) (KodingYuk, Indonesia) | from Rp 599,000, pre-order, "Hadir 2027" | Desk robot cat with a screen face | Yes: "Kalau ada Michi lain di dekatnya, mereka saling sapa, tukar cerita, dan kasih oleh-oleh." | The maker's page, opened by the author. Not shipping yet. |
| [Pixel-Pets](https://github.com/marceld23/Pixel-Pets) | free, open source, for M5Stack boards | Pixel pet firmware | Yes: "two pets in range pair with a synchronised tap and exchange gifts" | Its README, opened by the author |
| [AIBI Pocket](https://living.ai/store/) | US$249 | Pocket robot with a screen face, voice and app | Yes. Its [voice-command page](https://living.ai/voice-commands-aibi-english/) says two AIBIs become friends "by placing two AIBIs back to back", and its manual ([a copy](https://device.report/manual/14726648)): "Just put AIBI back to back, AIBI will automatically add friends" | A search tool, on 10 and 11 Dec 2026; neither page opened from the author's network |
| [Eilik](https://www.eilikrobot.com/products/eilik/) | US$140-169 | Desk robot with arms | Yes, two Eiliks interact, on a desk | The maker's page |
| [Dasai Mochi 3](https://dasai.com.au/products/mochi-3) | A$85 | Screen face with a gyro, about 8 h battery | None found: not on the product page, and a search found no statement from the maker | The maker's page and a search tool |
| [QBIT](https://github.com/SeanChangX/QBIT) | free firmware, source open for non-commercial use (CC BY-NC-SA 4.0); runs on the same ESP32-C3, OLED and touch parts as the Mochi boards | Desk robot face with an online network | Not in person. Owners become friends and send short "poke" messages through its server, over Wi-Fi, with an account. The firmware has no code for two units to sense each other | Its source, read by the author at commit `86be48b` (10 Dec 2026) |
| [Mochi-style boards and clones](https://www.tokopedia.com/search?q=dasai%20mochi) | about Rp 96,000-350,000 | ESP32 and a screen face | None found in the listings read | A search tool reading marketplace listings |
| **This project** | parts about Rp 160,800 per pet (a parts cost, not a selling price) | Screen-eyed pet on a bag strap | **It is the main feature: shake two together and both remember** (simulated only, see above) | |

The difference in one line: what this adds is narrow. It is a Mochi-style moving-eye face that meets other
ones in person, with every file open, at a parts cost of about Rp 160,800, and its firmware is also built for the
ready-made Mochi boards people already own (see "Build two"; untested on a real board).

### Against the three closest

The three that already let two units meet for the least money, side by side. Read down the last column.

| | Tamagotchi Connection | Pixel-Pets | This project |
|---|---|---|---|
| Two meet in person | Yes, by infrared | Yes, by radio; both owners tap a button at the same time | Shake both. **Simulated only** |
| Works on real hardware today | Yes, sold in shops | Yes: photos and video of real units in its README | **No. Never run on a board** |
| Files open | No | Yes, MIT | Yes, MIT |
| What you buy | The toy, US$29.99-32.99 | An M5Stack board. Its cheapest pet runs on the Core2, [US$42.90](https://shop.m5stack.com/products/m5stack-core2-esp32-iot-development-kit-v1-3) at the maker's shop (read through a search tool, 10 Dec 2026) | Parts, about Rp 160,800. Or a Mochi-style board, one listed at Rp 100,000 |
| What a meeting leaves | Games, gifts, visits | Gifts, hearts, food, toys | A saved friend, and new eye faces at 1, 3 and 5 friends |
| Two pets meeting, tried in a browser before buying | None found | No. Its four page scripts were read (1,036 lines, commit `2825191`): each canvas draws one pet, and the page shows video of real units | Yes: [the simulator](https://juw12.github.io/pocket-pet/), one tap |

So the edge is three things, and none is proven on hardware: the lowest entry cost of the open ones that meet
in person, a meeting that needs no Wi-Fi, server or account on the Mochi boards already on sale, and a meeting
anyone can try in a browser first. On everything else, above all on being real, the other two are ahead.
QBIT is ahead too: it runs on those same boards today and its README counts 269 devices in 40 countries
(10 Nov 2026). Its friends are made online, not by two units meeting.

What owners of the expensive ones say, from [one owner forum thread](https://forums.living.ai/t/aibi-owners-list-your-personal-reviews-and-experience-here/12991)
and two written reviews, one of Eilik on mia-cat.com and one of AIBI on infoquu, both read through a search
tool with no page address kept (thin evidence, a handful of people): they get "boring quite quickly", the battery lasts
about 1 to 1.5 hours, and the favourite moment is watching two units interact.

Limits of this comparison: it is two rounds of web search on two days, in English and Indonesian, and one
reading of source code. An earlier version of this page counted three open Mochi firmwares and said none was
seen to pair two units. Reading them on 10 Dec 2026 corrected that:

- **QBIT** publishes its source. Its firmware folder (62 source files) has no ESP-NOW, no Bluetooth and no
  signal-strength code. It does have friends: a request arrives from its server and is confirmed by holding
  the touch pad. That is two owners linked online, from anywhere, not two units meeting.
- **[The Mochi by Huykhong](https://themochi.huykhong.com/)** publishes a flasher but no source. Its feature
  list and its changelog from version 1.0.0 name no feature between two units; its Bluetooth link is to an
  Android phone, for notifications and directions. A binary cannot be read, so this rests on its own page.
- **[Saibotaibai](https://saibotaibai.com/gundam-mochi.html)** is a build tutorial that uses The Mochi
  firmware, not a third firmware.
- One more open one, [Mochi by Rohit K. Shaw](https://github.com/shawrhit/Mochi), was read the same way: its
  Bluetooth code receives phone notifications, nothing between two units.

Buyer reviews of the Indonesian boards could not be read.
A clone seller could add the same feature quickly. The difference is a design choice, not a protected invention.

## What is proven, and how to re-run it

One command checks everything below: `python verify.py` (about 10 seconds; needs Python 3 and Node.js).
`python verify.py --full` also re-makes the reports instead of reading them (several minutes; it lists the
tools it needs, and reports a missing tool as SKIP, never as a pass).

| Claim | Evidence | Re-run on its own |
|---|---|---|
| The behaviour rules do what the guide says | 49 of 49 checks pass | `node clink/simulator/test_core.js` |
| The firmware's own C++ files give the same results as the simulator | 698,831 behaviour lines identical over 400 random scenarios; 3,652 of 3,652 screen frames identical to the pixel. The first run failed the pixel rule and is kept on file. | `clink/firmware/host_test/run_host_test.py`, report in `clink/firmware/host_test/out/host_test_report.json` |
| The same test gives the same answer elsewhere | identical on 5 compiler and machine setups, see "Second compiler" below | `.github/workflows/verify.yml` |
| The firmware fits the chip | compiles for the ESP32-C3 at 1,028,759 bytes, 78 % of the app partition; the Mochi-board build is 1,028,065 bytes, 78 % | `clink/firmware/build/compile_report.json` |
| The parts fit the shell | 12 of 12 scripted CAD checks: valid solids, zero interference with 15 part stand-ins, listed clearances at least 0.3 mm (the smallest gap in the model is 0.20 mm, from the lid to the SuperMini's parts) | `clink/cad/build_pet.py`, report in `clink/cad/out/check_report.json` |
| The simulator works on a phone | 103 of 103 browser checks pass: no sideways scroll from 320 to 1440 px, light and dark; on short phone screens (390 x 664, 360 x 640, 320 x 568) the big button, both pets and the line "No Wi-Fi network, no server, no account" are in view without scrolling; two pets meet within 6 s of one tap; five taps on the one big button unlock all three faces; at 150 cm apart both call, nobody answers and neither gains a friend | `clink/simulator/check_page.py`, report in `clink/simulator/out/page_report.json` |
| The settings typed over USB accept only valid values | 23,449 of 23,449 checks pass on a PC: every `meet` value from -200 to 100, every set of three pins from -1 to 22, and the brain's yes or no at every level. Never run on a board. | `clink/firmware/host_test/run_host_test.py console`, report in `clink/firmware/host_test/out/console_test_report.json` |
| The licence notices name what is in the ready-made firmware | 4 of 4 parts are listed at the versions in the compiler report, with the BSD and MIT texts; this checks the list, not the legal reading | `python verify.py`, file `THIRD_PARTY_LICENSES.md` |

None of these rows tests the real pet. They show the design is consistent with itself.

## Second compiler

A worry with a PC test is that the PC's maths library rounds differently from another one. So the same test
runs on GitHub's machines on every push (`.github/workflows/verify.yml`). Results of
[run 48451419876](https://github.com/juw12/pocket-pet/actions/runs/48451419876) on 10 Dec 2026, with the author's PC in the first row:

| Machine | Compiler | Behaviour lines identical to the simulator | Screen frames identical |
|---|---|---|---|
| Windows, x86_64 (author's PC) | zig, clang 22.1.8 | 698,831 of 698,831 | 3,652 of 3,652 |
| Linux, x86_64 | g++ 13.3.0 | 698,831 of 698,831 | 3,652 of 3,652 |
| Linux, x86_64 | clang 18.1.3 | 698,831 of 698,831 | 3,652 of 3,652 |
| Linux, arm64 | g++ 13.3.0 | 698,831 of 698,831 | 3,652 of 3,652 |
| macOS, arm64 | Apple clang 21.0.0 | 698,831 of 698,831 | 3,652 of 3,652 |

Limit: these are five PC-class setups with three maths libraries. The pet's chip (ESP32-C3) has no floating-point
hardware and uses its own software library, which none of these runs. Only a real board closes that gap.

## Build two

The guide is `clink/docs/BUILD.md`: parts with links, wiring, assembly, flashing, and a bench log of 27 checks
with a pass mark and a fallback for each (`clink/docs/bench_log.csv`).

- Parts: about Rp 160,800 per pet with your own printer (Rp 135,800 from linked listings, Rp 25,000 estimated).
  The feature needs a pair, about Rp 322,000. Shopping list: `clink/docs/prototype_kit_x2.csv`.
- Time: about 3 hours of bench work for two, estimated. That is with the shells already printed; printing them
  is about 2 to 3 more hours of printer time, also estimated.
- Tuning without a rebuild: how close two pets must be is set by typing `meet -55` into a serial console (the
  flasher page has one). On a Mochi board the screen and touch pins are set the same way (`pins 8 9 1`), and
  `watch` shows which pin the touch pad is on. These commands compile and their rules pass a PC test; they have
  never run on a board.
- Ready-made firmware: `clink/firmware/build/clink_pet_merged_0x0.bin`. Shell files: `clink/cad/out/clink_tub_print.stl`
  and `clink/cad/out/clink_lid_print.stl`.
- No soldering, no shell: the same pet is also built for the ready-made Mochi desk boards (an ESP32-C3 SuperMini
  with a 0.96 inch screen, sold already wired). Flash two from the browser at
  https://juw12.github.io/pocket-pet/clink/flash/. One marketplace listing showed such a board at Rp 100,000
  ([Tokopedia, shop Lutcyfus](https://www.tokopedia.com/lutcyfus/mesin-dasai-mochi-sudah-terpasang-kabel-layar-oled-tinggal-pasang-1737715513563383563),
  read through a search tool on 10 Dec 2026: ESP32-C3 and screen already wired, powered by USB-C; no touch pad
  and no battery are named), so about Rp 200,000 for a pair. The pin numbers (screen on GPIO20 and GPIO21,
  touch on GPIO1) are the defaults of two Mochi firmwares, read on 10 Dec 2026 in QBIT's source
  ([its settings file](https://github.com/SeanChangX/QBIT/blob/86be48beaea7805c1e44a38963184c371d2c65f2/firmware/src/settings.cpp)) and on The Mochi's wiring list, not from that listing; a board wired another way shows
  nothing until its pins are typed into the console. These boards have no shake switch: a double tap, or
  plugging both in together, starts the call. On a board with no touch pad, plugging both in is the only way.
  Binary:
  `clink/firmware/build/clink_pet_mochi_merged_0x0.bin`, built with `-DCLINK_BOARD_MOCHI=1`. Never run on a board.

If you build one, the filled-in bench log is the most useful thing you can send back, pass or fail.

![The shell from CAD](clink/cad/out/clink_front.png)

## Folders

| Folder | What is in it |
|---|---|
| `clink/simulator/` | The browser simulator and the rule checks. `clink/simulator/clink_core.js` holds the rules and the eye drawing. |
| `clink/firmware/clink_pet/` | The Arduino sketch for the ESP32-C3 SuperMini |
| `clink/firmware/host_test/` | The test that runs the firmware's files on a PC against the simulator |
| `clink/flash/` | The browser flasher page and its two manifests |
| `clink/cad/` | The script that builds the shell and checks every clearance, its output, `clink/cad/draw_assembly.py`, which draws the assembly picture in the build guide from the same numbers, and `clink/cad/draw_fit_card.py`, which draws a page to print (`clink/docs/fit_card.pdf`) for checking the screen, the board and the battery on paper when there are no calipers. `clink/cad/slice_check.py` slices both shell parts and writes the slicer's time and weight to `clink/cad/out/slice_report.json` |
| `clink/docs/` | Build guide, shopping list, bench log |
| `clink/design.md` | How the two web pages look and why: colours, type, what is not allowed |

## Licence and credits

MIT, see `LICENSE`, for the files in this repository. The eye engine and the behaviour are original code. The
simulator's drawing routines follow the algorithms of Adafruit_GFX (BSD licence).

The compiled firmware also contains other people's code, each under its own licence (read on 10 Dec 2026 in
each project's licence file): the [Arduino core for ESP32](https://github.com/espressif/arduino-esp32/blob/master/LICENSE.md)
(LGPL 2.1), [Adafruit SSD1306](https://github.com/adafruit/Adafruit_SSD1306/blob/master/license.txt) and
[Adafruit GFX](https://github.com/adafruit/Adafruit-GFX-Library/blob/master/license.txt) (BSD), and
[Adafruit BusIO](https://github.com/adafruit/Adafruit_BusIO/blob/master/LICENSE) (MIT). Their notices, which
must travel with the ready-made binaries, are copied in `THIRD_PARTY_LICENSES.md`. `python verify.py` checks
only that this file lists every part and version in the compiler report; it does not check the legal reading,
and nobody qualified has reviewed it. An earlier version of the build guide said "no GPL
libraries, so you may sell products with it"; that skipped the LGPL core and is withdrawn.

Built by Juwen Lie with an AI coding assistant. Not a product of any employer.
