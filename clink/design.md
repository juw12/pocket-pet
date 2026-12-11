# Clink: how the pages look, and why

This file is the brief for the two web pages: `clink/simulator/index.html` and `clink/flash/index.html`.
Change the look here first, then in the pages.

"Clink" is a working name. Two web searches found no virtual pet or desk robot with that name. A look at public trademark records on 11 Dec 2026 did find a US registration for "Clink" in the toy class (a paddle-ball toy) and filings in other classes; the Indonesian register was not readable. The list is in the README. This was a look, not a clearance.

## The idea

The page is the card a small toy hangs on in a shop: a red band on top with a punched slot, the name in tall
capital letters, and the toy shown as a cut-out below. It is a toy, so it should look like toy packaging,
not like a software dashboard.

## Signature parts (keep these)

1. **Hang-tag header.** Red band, rounded top corners, a punched slot (56 x 18 px, page colour showing through).
2. **Cut-out pet cards.** Dashed 2 px outline, like the "cut here" line on a blister card.
3. **Spec strip.** One line of real facts in small caps under the tagline: size from the CAD, parts cost from the price list, sale status.
   Every number on it comes from a file in this repo. No slogans there.
4. **One sticker.** The oval, tilted "New: wink" label, shown only when a pet has just learned a face.

## Colour

| Name | Light | Dark | Used for |
|---|---|---|---|
| page | `#e9dfc8` | `#161b27` | background, the punched slot |
| panel | `#fffdf6` | `#202738` | the card body |
| ink | `#1d2a44` | `#f3ecd9` | text, button and rule lines |
| muted | `#4c556b` | `#b9b6ab` | secondary text, dashed outlines |
| accent | `#c9252c` | `#ff7a70` | the one main button, earned-face outline, sticker |
| band | `#c9252c` | `#a81e25` | header band |
| press | `#8a161b` | `#b8443c` | hard shadow under the main button |
| pet A | `#8fd3c7` / tab `#63b3a5` | same | mint shell |
| pet B | `#f4b4a0` / tab `#d88e77` | same | salmon shell |

One accent only. The pet screens stay black with the firmware's own cyan pixels; nothing else on the page is cyan.

Contrast, computed with the WCAG formula (4.5 to 1 is the floor for text):

| Theme | Pair | Colours | Ratio |
|---|---|---|---|
| light | text on panel | `#1d2a44` on `#fffdf6` | 14.1 to 1 |
| light | text on page | `#1d2a44` on `#e9dfc8` | 10.8 to 1 |
| light | muted on panel | `#4c556b` on `#fffdf6` | 7.3 to 1 |
| light | muted on page | `#4c556b` on `#e9dfc8` | 5.6 to 1 |
| light | header text on red band | `#fffdf6` on `#c9252c` | 5.5 to 1 |
| light | button text on red | `#fffdf6` on `#c9252c` | 5.5 to 1 |
| dark | text on panel | `#f3ecd9` on `#202738` | 12.6 to 1 |
| dark | text on page | `#f3ecd9` on `#161b27` | 14.6 to 1 |
| dark | muted on panel | `#b9b6ab` on `#202738` | 7.3 to 1 |
| dark | muted on page | `#b9b6ab` on `#161b27` | 8.5 to 1 |
| dark | header text on red band | `#fffdf6` on `#a81e25` | 7.2 to 1 |
| dark | button text on salmon | `#202738` on `#ff7a70` | 5.9 to 1 |

`check_page.py` measures body and muted text contrast in a real browser on every run.

## Type

- Display (name, headings, buttons, spec strip): `Bahnschrift, "Arial Narrow", "Roboto Condensed", "Avenir Next Condensed", "Helvetica Neue", sans-serif`,
  condensed, capitals, letter spacing 0.05em (0.08em on the 13 px strip). Name is 56 px on a phone, 96 px from 900 px wide.
- Body: `Georgia, "Iowan Old Style", "Times New Roman", serif`, 15 px, line height 1.55. Small text 13.5 px.
- System fonts only, so nothing is downloaded and the page works offline. The cost: the condensed face is Bahnschrift on Windows
  and a fallback elsewhere, so the header looks a little different per device.

## Shape, space, motion

- Radius: 14 px on the tag's outer corners, 12 px on the dashed cut-outs, 4 px on buttons, boxes and screens. Nothing else is rounded.
- Lines: 2 px solid ink for buttons and section rules, 2 px dashed muted for cut-outs.
- Shadow: one, on the main button: a hard 5 px offset in the press colour, no blur. The button moves down 5 px when pressed.
  The tag itself has a 2 px hard edge. No soft shadows.
- Space steps: 4, 6, 8, 12, 14, 16, 24, 28 px.
- Motion: only the earned-face pop (0.9 s) and the pets' own animation. Both respect `prefers-reduced-motion`.
- Touch: main button at least 56 px tall, links in the "want" box at least 44 px.

## Words

- Short sentences, plain words, second person. Say what a thing does.
- Numbers with units, taken from the repo. If something was not tested on hardware, the page says so.
- Not used: marketing adjectives ("revolutionary", "seamless", "smart", "magical", "powerful"), "AI-powered", exclamation marks, emoji.

## Not allowed (defaults that make a page look machine-made)

- purple or blue gradients, gradient text, glowing blobs
- glass blur panels, soft drop shadows on every box
- one rounded-corner size on everything, pill buttons
- a centred hero with a slogan and two buttons
- three equal feature cards with an icon on top
- emoji as icons
- made-up numbers, fake reviews, logo walls

`slop_check.py` (the design tool used for this project) reports 0 blockers and 0 warnings on both pages. That tool checks for the
patterns above; it does not prove the page looks good.

## Where the look came from

- Toy hang tags and blister cards, and Teenage Engineering Pocket Operator hang cards: from memory, not fetched.
- The Playdate site (flat yellow, heavy black type) and the 1996 Tamagotchi instruction leaflet (grid, pictogram steps): read through a web search, not opened directly.

## How it was picked

Four looks were built on the same working simulator: A instruction leaflet, B bare circuit board, C yellow handheld, D hang tag.
Three model judges compared screenshots in pairs (390 px and 1440 px):

| Round | Pair | Votes | Winner |
|---|---|---|---|
| 1 | A vs B | 1 for A, 0 for B, 2 ties (tie-break) | A |
| 1 | C vs D | 0 for C, 2 for D, 1 tie | D |
| final | A vs D | 0 for A, 2 for D, 1 tie | D |

After that the spec strip and the pressed-button shadow were added by hand. The finished page was then compared with the look it replaced
(plain system sans, teal button, white rounded cards): 3 votes for the new look, 0 for the old, 0 ties, each judge asked twice with the order swapped. Model judges are not people: nobody outside the project has looked at these pages yet.
