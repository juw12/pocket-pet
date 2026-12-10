# Pocket Pet ("Kedip", working name)

A cat-shaped pocket pet, 45.6 x 48.3 x 19.5 mm, with animated eyes on a small screen. Pat its head and it reacts.
Shake two of them next to each other and they become friends: hearts on both, the friend is saved, and new eye
expressions unlock at 1, 3 and 5 friends. Open design: printable shell, firmware, browser simulator, build guide.

**Try it in the browser (one tap): https://juw12.github.io/pocket-pet/**

**Put it on a board from the browser (nobody has done this yet): https://juw12.github.io/pocket-pet/kedip/flash/**

![Two pets meeting in the simulator, phone view](kedip/docs/img/simulator_phone_met.png)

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
- "Kedip" is a working name and is already used by another business, so it will change.

## How this differs

Meeting another owner's pet is **not** new, and it is not expensive. An earlier version of this page said the
ones that react to each other cost US$140 and up. That was wrong, and a second round of reading on 10 Dec 2026
corrected it. Prices and features were read on 9 and 10 Dec 2026; the last column says how.

| Product | Price | What it is | Meets another one in person? | How this was read |
|---|---|---|---|---|
| [Tamagotchi Connection](https://tamagotchi.com/) (2024 re-release) | US$29.99-32.99 list | Virtual pet on a key chain | Yes: two units connect by infrared at about 10 cm, for games, gifts and visits | A search tool citing the maker's pages |
| [Michi](https://kodingyuk.id/produk/michi) (KodingYuk, Indonesia) | from Rp 599,000, pre-order, "Hadir 2027" | Desk robot cat with a screen face | Yes: "Kalau ada Michi lain di dekatnya, mereka saling sapa, tukar cerita, dan kasih oleh-oleh." | The maker's page, opened by the author. Not shipping yet. |
| [Pixel-Pets](https://github.com/marceld23/Pixel-Pets) | free, open source, for M5Stack boards | Pixel pet firmware | Yes: "two pets in range pair with a synchronised tap and exchange gifts" | Its README, opened by the author |
| [AIBI Pocket](https://living.ai/store/) | US$249 | Pocket robot with a screen face, voice and app | Yes. Its [voice-command page](https://living.ai/voice-commands-aibi-english/) says two AIBIs become friends "by placing two AIBIs back to back" | A search tool; the maker's pages did not open from the author's network |
| [Eilik](https://www.eilikrobot.com/products/eilik/) | US$140-169 | Desk robot with arms | Yes, two Eiliks interact, on a desk | The maker's page |
| [Dasai Mochi 3](https://dasai.com.au/products/mochi-3) | A$85 | Screen face with a gyro, about 8 h battery | None found: not on the product page, and a search found no statement from the maker | The maker's page and a search tool |
| [Mochi-style boards and clones](https://www.tokopedia.com/search?q=dasai%20mochi) | about Rp 96,000-350,000 | ESP32 and a screen face | None found in the listings read | A search tool reading marketplace listings |
| **This project** | parts about Rp 160,800 per pet (a parts cost, not a selling price) | Screen-eyed pet on a bag strap | **It is the main feature: shake two together and both remember** (simulated only, see above) | |

The difference in one line: what this adds is narrow. It is a Mochi-style moving-eye face that meets other
ones, with every file open, at a parts cost of about Rp 160,800, and its firmware is also built for the
ready-made Mochi boards people already own (see "Build two"; untested on a real board).

What owners of the expensive ones say, from [one owner forum thread](https://forums.living.ai/t/aibi-owners-list-your-personal-reviews-and-experience-here/12991)
and two written reviews (thin evidence, a handful of people): they get "boring quite quickly", the battery lasts
about 1 to 1.5 hours, and the favourite moment is watching two units interact.

Limits of this comparison: it is two rounds of web search on two days, in English and Indonesian. Three open
Mochi firmwares with browser flashers were found (QBIT, The Mochi by Huykhong, Saibotaibai); none was seen to
pair two units, but they were not read line by line. Buyer reviews of the Indonesian boards could not be read.
A clone seller could add the same feature quickly. The difference is a design choice, not a protected invention.

## What is proven, and how to re-run it

One command checks everything below: `python verify.py` (about 10 seconds; needs Python 3 and Node.js).
`python verify.py --full` also re-makes the reports instead of reading them (several minutes; it lists the
tools it needs, and reports a missing tool as SKIP, never as a pass).

| Claim | Evidence | Re-run on its own |
|---|---|---|
| The behaviour rules do what the guide says | 49 of 49 checks pass | `node kedip/simulator/test_core.js` |
| The firmware's own C++ files give the same results as the simulator | 698,831 behaviour lines identical over 400 random scenarios; 3,652 of 3,652 screen frames identical to the pixel. The first run failed the pixel rule and is kept on file. | `kedip/firmware/host_test/run_host_test.py`, report in `kedip/firmware/host_test/out/host_test_report.json` |
| The same test gives the same answer elsewhere | identical on 5 compiler and machine setups, see "Second compiler" below | `.github/workflows/verify.yml` |
| The firmware fits the chip | compiles for the ESP32-C3 at 1,028,759 bytes, 78 % of the app partition; the Mochi-board build is 1,028,065 bytes, 78 % | `kedip/firmware/build/compile_report.json` |
| The parts fit the shell | 12 of 12 scripted CAD checks: valid solids, zero interference with 15 part stand-ins, clearances at least 0.5 mm | `kedip/cad/build_pet.py`, report in `kedip/cad/out/check_report.json` |
| The simulator works on a phone | 74 of 74 browser checks pass: no sideways scroll from 320 to 1440 px, light and dark; two pets meet within 6 s of one tap; five taps on the one big button unlock all three faces | `kedip/simulator/check_page.py`, report in `kedip/simulator/out/page_report.json` |
| The settings typed over USB accept only valid values | 23,449 of 23,449 checks pass on a PC: every `meet` value from -200 to 100, every set of three pins from -1 to 22, and the brain's yes or no at every level. Never run on a board. | `kedip/firmware/host_test/run_host_test.py console`, report in `kedip/firmware/host_test/out/console_test_report.json` |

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

The guide is `kedip/docs/BUILD.md`: parts with links, wiring, assembly, flashing, and a bench log of 27 checks
with a pass mark and a fallback for each (`kedip/docs/bench_log.csv`).

- Parts: about Rp 160,800 per pet with your own printer (Rp 135,800 from linked listings, Rp 25,000 estimated).
  The feature needs a pair, about Rp 322,000. Shopping list: `kedip/docs/prototype_kit_x2.csv`.
- Time: about 3 hours of bench work for two, estimated. That is with the shells already printed; printing them
  is about 2 to 3 more hours of printer time, also estimated.
- Tuning without a rebuild: how close two pets must be is set by typing `meet -55` into a serial console (the
  flasher page has one). On a Mochi board the screen and touch pins are set the same way (`pins 8 9 1`), and
  `watch` shows which pin the touch pad is on. These commands compile and their rules pass a PC test; they have
  never run on a board.
- Ready-made firmware: `kedip/firmware/build/kedip_pet_merged_0x0.bin`. Shell files: `kedip/cad/out/kedip_tub_print.stl`
  and `kedip/cad/out/kedip_lid_print.stl`.
- No soldering, no shell: the same pet is also built for the ready-made Mochi desk boards (an ESP32-C3 SuperMini
  with a 0.96 inch screen, sold already wired). Flash two from the browser at
  https://juw12.github.io/pocket-pet/kedip/flash/. One marketplace listing showed such a board at Rp 100,000, so
  about Rp 200,000 for a pair. The pin numbers (screen on GPIO20 and GPIO21, touch on GPIO1) come from three
  open Mochi projects, not from that listing; a board wired another way shows nothing until its pins are typed
  into the console. These boards have no
  shake switch: a double tap, or plugging both in together, starts the call. Binary:
  `kedip/firmware/build/kedip_pet_mochi_merged_0x0.bin`, built with `-DKEDIP_BOARD_MOCHI=1`. Never run on a board.

If you build one, the filled-in bench log is the most useful thing you can send back, pass or fail.

![The shell from CAD](kedip/cad/out/kedip_front.png)

## Folders

| Folder | What is in it |
|---|---|
| `kedip/simulator/` | The browser simulator and the rule checks. `kedip/simulator/kedip_core.js` holds the rules and the eye drawing. |
| `kedip/firmware/kedip_pet/` | The Arduino sketch for the ESP32-C3 SuperMini |
| `kedip/firmware/host_test/` | The test that runs the firmware's files on a PC against the simulator |
| `kedip/flash/` | The browser flasher page and its two manifests |
| `kedip/cad/` | The script that builds the shell and checks every clearance, and its output |
| `kedip/docs/` | Build guide, shopping list, bench log |

## Licence and credits

MIT, see `LICENSE`. The eye engine and the behaviour are original code. The simulator's drawing routines follow
the algorithms of Adafruit_GFX (BSD licence), and the firmware uses the Adafruit SSD1306 and GFX libraries.

Built by Juwen Lie with an AI coding assistant. Not a product of any employer.
