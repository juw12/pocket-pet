"""Clink pocket pet - a paper fit card for the three "on arrival" checks (A1, A2, A3), for a builder with no calipers.

Run:  python draw_fit_card.py            -> ../docs/img/fit_card.svg  (A4, 1 unit = 1 mm)
      python draw_fit_card.py --check    -> exit 1 when the saved card no longer matches the CAD numbers
      python draw_fit_card.py --pdf      -> also ../docs/fit_card.pdf (needs Playwright and Chrome or Edge)

Every size comes from PARAMS in build_pet.py. Print at 100 % and test the print with a bank card first.
Paper is good to about half a millimetre. Calipers are better.
"""
import sys
from pathlib import Path

import build_pet

DOCS = Path(__file__).resolve().parent.parent / "docs"
OUT = DOCS / "img" / "fit_card.svg"
PDF = DOCS / "fit_card.pdf"
PAGE_W, PAGE_H = 210, 297
CARD_W, CARD_H = 85.6, 54.0  # ISO/IEC 7810 ID-1: bank cards, ID cards


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def line(x0, y0, x1, y1, css="thin"):
    return f'<line class="{css}" x1="{number(x0)}" y1="{number(y0)}" x2="{number(x1)}" y2="{number(y1)}"/>'


def rect(x, y, w, h, css, radius=0.0):
    return (f'<rect class="{css}" x="{number(x)}" y="{number(y)}" width="{number(w)}" height="{number(h)}" '
            f'rx="{number(radius)}"/>')


def text(x, y, words, css="body", anchor="start"):
    return f'<text class="{css}" x="{number(x)}" y="{number(y)}" text-anchor="{anchor}">{words}</text>'


def paragraph(x, y, lines, css="body", step=4.2):
    return [text(x, y + index * step, words, css) for index, words in enumerate(lines)]


def corner_marks(x, y, w, h, reach=4.0):
    """Short lines that carry each side of an outline past its corners, so they show beside the part."""
    out = []
    for cx, sx in ((x, -1), (x + w, 1)):
        for cy, sy in ((y, -1), (y + h, 1)):
            out.append(line(cx, cy, cx + sx * reach, cy, "mark"))
            out.append(line(cx, cy, cx, cy + sy * reach, "mark"))
    return out


def draw():
    p = build_pet.PARAMS
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PAGE_W} {PAGE_H}" width="{PAGE_W}mm" height="{PAGE_H}mm" '
        'role="img"',
        '     aria-label="A page to print at full size. A box the size of a bank card tests the print. Then three outlines: '
        'the screen board with the range the lit area must stay in, the SuperMini board with a scale for how far the USB '
        'socket sticks out, and the largest battery that fits.">',
        "  <style>",
        "    text { font-family: Arial, Helvetica, sans-serif; fill: #1b1f2a; }",
        "    .title { font-size: 6px; font-weight: 700; }",
        "    .head { font-size: 4.4px; font-weight: 700; }",
        "    .body { font-size: 3.3px; }",
        "    .tiny { font-size: 2.4px; }",
        "    .outline { fill: none; stroke: #1b1f2a; stroke-width: 0.25; }",
        "    .mark { stroke: #1b1f2a; stroke-width: 0.25; }",
        "    .thin { stroke: #1b1f2a; stroke-width: 0.15; }",
        "    .pass { stroke: #c8242b; stroke-width: 0.5; }",
        "    .band { fill: #c8242b; fill-opacity: 0.14; stroke: none; }",
        "    .dash { fill: none; stroke: #1b1f2a; stroke-width: 0.15; stroke-dasharray: 1 0.8; }",
        "  </style>",
        f'  <rect x="0" y="0" width="{PAGE_W}" height="{PAGE_H}" fill="#ffffff"/>',
    ]
    left = 15.0
    out.append("  " + text(left, 17, "Clink fit card: three checks on paper, for a builder with no calipers", "title"))
    out += ["  " + item for item in paragraph(left, 24, [
        "Print on A4 at 100 % (&quot;actual size&quot;, not &quot;fit to page&quot;). Do the print check first.",
        "Paper is good to about half a millimetre. Nobody has built this pet yet, so this card is untested too.",
    ])]

    # print check: a bank card and a ruler
    top = 36.0
    out.append("  " + text(left, top, "Print check", "head"))
    out.append("  " + rect(left, top + 4, CARD_W, CARD_H, "outline", 3.0))
    out += ["  " + item for item in paragraph(left + 6, top + 22, [
        "Lay a bank card or ID card on this box.",
        "It must cover the box edge to edge:",
        f"{number(CARD_W)} x {number(CARD_H)} mm. If it does not,",
        "the print is not at 100 %. Print again.",
    ])]
    ruler_x, ruler_y = left + CARD_W + 12, top + 4
    out.append("  " + text(ruler_x, top, "Or measure this with any ruler: 80 mm", "body"))
    out.append("  " + line(ruler_x, ruler_y + 8, ruler_x + 80, ruler_y + 8, "mark"))
    for tick in range(0, 81):
        long_tick = tick % 10 == 0
        height = 5.0 if long_tick else (3.5 if tick % 5 == 0 else 2.0)
        out.append("  " + line(ruler_x + tick, ruler_y + 8, ruler_x + tick, ruler_y + 8 - height, "thin"))
        if long_tick:
            out.append("  " + text(ruler_x + tick, ruler_y + 13, str(tick), "tiny", "middle"))

    # A1: screen board, lit area against the window
    top = 108.0
    board_w, board_h = p["oled_pcb_w"], p["oled_pcb_h"]
    lit_w, lit_h, offset = p["oled_aa_w"], p["oled_aa_h"], p["oled_aa_offset_y"]
    margin_x, margin_y = p["window_margin_x"], p["window_margin_y"]
    board_x, board_y = left + 6, top + 12
    centre_x, centre_y = board_x + board_w / 2, board_y + board_h / 2
    lit_centre_y = centre_y - offset
    out.append("  " + text(left, top, "A1  Screen: is the lit area where the window is?", "head"))
    out.append("  " + rect(board_x, board_y, board_w, board_h, "outline"))
    out += ["  " + item for item in corner_marks(board_x, board_y, board_w, board_h)]
    out.append("  " + text(centre_x, board_y + board_h / 2 + 1, "screen board here,", "tiny", "middle"))
    out.append("  " + text(centre_x, board_y + board_h / 2 + 4, "picture upright", "tiny", "middle"))
    # scale on the right: 0 at the board centre, plus is up
    scale_x = board_x + board_w + 5
    window_top, window_bottom = lit_centre_y - lit_h / 2 - margin_y, lit_centre_y + lit_h / 2 + margin_y
    out.append("  " + rect(scale_x, window_top, 7, window_bottom - window_top, "band"))
    out.append("  " + line(scale_x, window_top, scale_x + 11, window_top, "pass"))
    out.append("  " + line(scale_x, window_bottom, scale_x + 11, window_bottom, "pass"))
    for step in range(-13, 14):
        y = centre_y - step
        out.append("  " + line(scale_x, y, scale_x + (4.0 if step % 5 == 0 else 2.2), y, "thin"))
        if step % 5 == 0:
            out.append("  " + text(scale_x + 12.5, y + 0.9, f"{step:+d}" if step else "0", "tiny"))
    out.append("  " + line(scale_x - 3, lit_centre_y - lit_h / 2, scale_x, lit_centre_y - lit_h / 2, "dash"))
    out.append("  " + line(scale_x - 3, lit_centre_y + lit_h / 2, scale_x, lit_centre_y + lit_h / 2, "dash"))
    # scale below: the window width
    below_y = board_y + board_h + 5
    window_left, window_right = centre_x - lit_w / 2 - margin_x, centre_x + lit_w / 2 + margin_x
    out.append("  " + rect(window_left, below_y, window_right - window_left, 4, "band"))
    out.append("  " + line(window_left, below_y, window_left, below_y + 7, "pass"))
    out.append("  " + line(window_right, below_y, window_right, below_y + 7, "pass"))
    text_x = scale_x + 22
    out += ["  " + item for item in paragraph(text_x, top + 10, [
        "Power the screen so it shows a picture. Lay the board on the outline,",
        "picture upright. The outline lines should run out from under each side.",
        "Hold a card edge across the screen as a ruler.",
        "<tspan font-weight=\"700\">Fits as drawn:</tspan> the lit area starts and ends between the two red lines,",
        "up and down (right scale) and left and right (scale below).",
        f"The red lines are the shell window: {number(lit_w + 2 * margin_x)} x {number(lit_h + 2 * margin_y)} mm.",
        "For the log: read the top and the bottom of the lit area on the right",
        f"scale. Halfway between them is the offset. The shell assumes {offset:+.1f} mm",
        "(the dashed ticks show where the lit area is expected).",
    ])]

    # A2: SuperMini, USB overhang
    top = 172.0
    mcu_l, mcu_w, usb_w, overhang = p["mcu_l"], p["mcu_w"], p["usb_w"], p["usb_overhang"]
    board_x, board_y = left + 6, top + 17
    edge_x = board_x + mcu_l
    out.append("  " + text(left, top, "A2  SuperMini: how far does the USB socket stick out?", "head"))
    out.append("  " + rect(board_x, board_y, mcu_l, mcu_w, "outline"))
    out += ["  " + item for item in corner_marks(board_x, board_y, mcu_l, mcu_w, 3.0)]
    out.append("  " + text(board_x + mcu_l / 2, board_y + mcu_w / 2 - 0.5, "board here,", "tiny", "middle"))
    out.append("  " + text(board_x + mcu_l / 2, board_y + mcu_w / 2 + 2.5, "USB to the right", "tiny", "middle"))
    for half_step in range(0, 7):
        distance = half_step * 0.5
        x = edge_x + distance
        whole = half_step % 2 == 0
        css = "pass" if abs(distance - overhang) < 1e-9 else "thin"
        reach = 9.0 if whole else 6.0
        out.append("  " + line(x, board_y - reach, x, board_y - 1.0, css))
        out.append("  " + line(x, board_y + mcu_w + 1.0, x, board_y + mcu_w + reach, css))
        if whole and half_step % 4 == 0:
            out.append("  " + text(x, board_y - reach - 1.2, number(distance), "tiny", "middle"))
        elif whole:
            out.append("  " + text(x, board_y + mcu_w + reach + 3.0, number(distance), "tiny", "middle"))
    out.append("  " + rect(edge_x, board_y + (mcu_w - usb_w) / 2, overhang, usb_w, "dash"))
    out += ["  " + item for item in paragraph(text_x, top + 10, [
        "Lay the board on the outline, parts up, USB socket to the right,",
        "the board edge on the line marked 0.",
        "Look straight down. Read where the metal mouth of the socket ends,",
        "on the lines above and below it. Lines are 0.5 mm apart: 0 and 2 are",
        "numbered above, 1 and 3 below.",
        f"<tspan font-weight=\"700\">Write the number.</tspan> The shell assumes {number(overhang)} mm (red line).",
        "On a different line: set usb_overhang in build_pet.py to your number,",
        "run it again and print the new shell.",
    ])]

    # A3: battery
    top = 230.0
    bat_w, bat_h, bat_t = p["bat_w"], p["bat_h"], p["bat_t"]
    box_x, box_y = left + 6, top + 12
    out.append("  " + text(left, top, "A3  Battery: is it small enough?", "head"))
    out.append("  " + rect(box_x, box_y, bat_w, bat_h, "outline"))
    out += ["  " + item for item in corner_marks(box_x, box_y, bat_w, bat_h, 3.0)]
    out.append("  " + text(box_x + bat_w / 2, box_y + bat_h / 2 + 1, f"{number(bat_w)} x {number(bat_h)} mm", "tiny", "middle"))
    slot_y = box_y + bat_h + 9
    out.append("  " + line(box_x - 3, slot_y, box_x + bat_w + 3, slot_y, "mark"))
    out.append("  " + line(box_x - 3, slot_y + bat_t, box_x + bat_w + 3, slot_y + bat_t, "mark"))
    out.append("  " + text(box_x + bat_w + 5, slot_y + bat_t / 2 + 1, f"{number(bat_t)} mm", "tiny"))
    out += ["  " + item for item in paragraph(text_x, top + 10, [
        "Lay the cell flat in the box, with its protection board and tape.",
        "<tspan font-weight=\"700\">Pass:</tspan> you can still see the line all the way round.",
        "Then stand it on its long edge between the two lines below the box.",
        "<tspan font-weight=\"700\">Pass:</tspan> both lines still show. Do not squeeze the cell.",
        "The voltage part of A3 still needs the multimeter: 3.6 to 4.2 V.",
        "A swollen cell is a fail whatever its size.",
    ])]
    out.append("  " + text(left, 287, "Made by clink/cad/draw_fit_card.py from the numbers in build_pet.py. "
                                    "Design, not a product: never built, not for sale.", "tiny"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def write_pdf():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = None
        for channel in ("chrome", "msedge"):
            try:
                browser = p.chromium.launch(channel=channel, headless=True)
                break
            except Exception:
                continue
        if browser is None:
            sys.exit("no Chrome or Edge found for the PDF")
        page = browser.new_page()
        page.set_content(
            "<style>@page{size:210mm 297mm;margin:0}html,body{margin:0}svg{display:block}</style>"
            + OUT.read_text(encoding="utf-8"))
        page.pdf(path=str(PDF), width="210mm", height="297mm", print_background=True, prefer_css_page_size=True)
        browser.close()
    print(f"wrote {PDF}")


if __name__ == "__main__":
    svg = draw()
    if "--check" in sys.argv:
        saved = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if saved != svg:
            print("fit_card.svg does not match the CAD numbers: run draw_fit_card.py")
            sys.exit(1)
        print("fit_card.svg matches the CAD numbers")
    else:
        OUT.write_text(svg, encoding="utf-8", newline="\n")
        print(f"wrote {OUT}")
        if "--pdf" in sys.argv:
            write_pdf()
