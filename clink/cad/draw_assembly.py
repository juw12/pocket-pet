"""Clink pocket pet - assembly drawing, made from the same layout numbers as the shell.

Run:  python draw_assembly.py            -> ../docs/img/assembly_steps.svg
      python draw_assembly.py --check    -> exit 1 when the saved drawing no longer matches the CAD

Panels 1 to 3 look into the open front shell from the back, the way it lies face-down on the table.
Seen that way the USB notch is on the right. Panel 4 is a cut through the middle, front face down.
Part outlines are the placeholder boxes of build_pet.py (real parts vary a little); 1 mm is 4.4 px.
"""
import sys
from pathlib import Path

import build_pet

OUT = Path(__file__).resolve().parent.parent / "docs" / "img" / "assembly_steps.svg"
PANEL_W = 240
HEIGHT = 452
SCALE = 4.4          # px per mm in panels 1 to 3
SECTION_SCALE = 4.8  # px per mm in panel 4
CENTRE_Y = 168       # where the body centre sits in a panel


def number(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


class Panel:
    """One back view: x is mirrored because the shell lies face-down and is seen from behind."""

    def __init__(self, index):
        self.cx = index * PANEL_W + PANEL_W / 2
        self.out = []

    def px(self, x):
        return self.cx - x * SCALE

    def py(self, y):
        return CENTRE_Y - y * SCALE

    def rect(self, x0, x1, y0, y1, css, radius=0.0, extra=""):
        left, right = sorted((self.px(x0), self.px(x1)))
        top, bottom = sorted((self.py(y0), self.py(y1)))
        self.out.append(
            f'<rect class="{css}" x="{number(left)}" y="{number(top)}" width="{number(right - left)}" '
            f'height="{number(bottom - top)}" rx="{number(radius * SCALE)}"{extra}/>')

    def polygon(self, points, css):
        text = " ".join(f"{number(self.px(x))},{number(self.py(y))}" for x, y in points)
        self.out.append(f'<polygon class="{css}" points="{text}"/>')

    def circle(self, x, y, diameter, css):
        self.out.append(f'<circle class="{css}" cx="{number(self.px(x))}" cy="{number(self.py(y))}" r="{number(diameter / 2 * SCALE)}"/>')

    def tag(self, x, y, label):
        """A numbered dot on a part."""
        cx, cy = self.px(x), self.py(y)
        self.out.append(f'<circle class="dot" cx="{number(cx)}" cy="{number(cy)}" r="9"/>')
        self.out.append(f'<text class="dotText" x="{number(cx)}" y="{number(cy + 4.5)}" text-anchor="middle">{label}</text>')

    def note(self, x, y, text, anchor="middle"):
        self.out.append(f'<text class="small" x="{number(self.px(x))}" y="{number(self.py(y))}" text-anchor="{anchor}">{text}</text>')


def shell(panel, d, layout):
    """Front shell seen from the back: wall, ears, feet, cavity, window, screw holes, the two notches."""
    half_w, half_h = d["outer_w"] / 2, d["outer_h"] / 2
    for side in (-1, 1):
        x = side * d["ear_x"]
        panel.polygon([(x - d["ear_half_base"], half_h - 1.3), (x + d["ear_half_base"], half_h - 1.3),
                       (x + side * d["ear_tip_out"], half_h + d["ear_height"])], "wall")
        panel.rect(x - d["foot_w"] / 2, x + d["foot_w"] / 2, -half_h - d["foot_h"], -half_h + 2.0, "wall", 1.0)
    panel.rect(-half_w, half_w, -half_h, half_h, "wall", d["outer_r"])
    panel.rect(-d["cavity_w"] / 2, d["cavity_w"] / 2, -d["cavity_h"] / 2, d["cavity_h"] / 2, "cavity", d["cavity_r"])
    usb = layout["usb_notch"]
    panel.rect(-half_w, usb["x1"], usb["y0"], usb["y1"], "cavity")
    switch = layout["switch_notch"]
    panel.rect(switch["x0"], switch["x1"], -half_h, switch["y1"], "cavity")
    for sx in (-1, 1):
        for sy in (-1, 1):
            panel.circle(sx * d["ear_x"], sy * d["screw_y"], d["pilot_d"], "hole")


def part(panel, layout, name, css):
    spec = layout["components"][name]
    if spec[0] == "box":
        _, x0, x1, y0, y1, _, _ = spec
        panel.rect(x0, x1, y0, y1, css, 0.4)
    else:  # a cylinder lying along x, seen from above: a rectangle
        _, x0, x1, cy, _, diameter = spec
        panel.rect(x0, x1, cy - diameter / 2, cy + diameter / 2, css, 0.8)


def centre(layout, name):
    spec = layout["components"][name]
    if spec[0] == "box":
        return (spec[1] + spec[2]) / 2, (spec[3] + spec[4]) / 2
    return (spec[1] + spec[2]) / 2, spec[3]


def legend(lines, index, top=302):
    out = []
    y = top
    for line in lines:
        css = "label" if line[:1].isdigit() and line[1:2] == " " else "small"
        out.append(f'<text class="{css}" x="{index * PANEL_W + 14}" y="{y}">{line}</text>')
        y += 17
    return out


def section(d, layout, index):
    """Cut through the middle (x = 0), front face down on the table. Across: bottom wall to top wall."""
    scale = SECTION_SCALE
    left = index * PANEL_W + 18
    floor = 236.0
    out = []

    def bar(y0, y1, z0, z1, css, radius=0.0):
        x = left + (y0 + d["outer_h"] / 2) * scale
        out.append(f'<rect class="{css}" x="{number(x)}" y="{number(floor - z1 * scale)}" width="{number((y1 - y0) * scale)}" '
                   f'height="{number((z1 - z0) * scale)}" rx="{number(radius)}"/>')

    half_h = d["outer_h"] / 2
    z_rim = d["tub_depth"]
    window = layout["window"]
    bar(-half_h, window["y0"], 0, d["front_t"], "wall")
    bar(window["y1"], half_h, 0, d["front_t"], "wall")
    bar(-half_h, -d["cavity_h"] / 2, 0, z_rim, "wall")
    bar(d["cavity_h"] / 2, half_h, 0, z_rim, "wall")
    bar(-half_h, half_h, z_rim, d["depth"], "lid")
    for name, css in (("oled_glass", "glass"), ("oled_pcb", "done"), ("battery_502030", "now"), ("touch_ttp223", "done"),
                      ("mcu_pcb", "done"), ("mcu_parts", "done"), ("slide_switch_body", "done")):
        _, _, _, y0, y1, z0, z1 = layout["components"][name]
        bar(y0, y1, z0, z1, css, 1.5)
    _, _, _, cy, cz, diameter = layout["components"]["shake_sw18010p"]
    out.append(f'<circle class="done" cx="{number(left + (cy + half_h) * scale)}" cy="{number(floor - cz * scale)}" r="{number(diameter / 2 * scale)}"/>')

    # depth arrow on the right, table line under the face
    right = left + d["outer_h"] * scale
    top = floor - d["depth"] * scale
    out.append(f'<line class="thin" x1="{number(left - 10)}" y1="{floor + 1}" x2="{number(right + 10)}" y2="{floor + 1}"/>')
    out.append(f'<line class="dim" x1="{number(right + 9)}" y1="{number(top)}" x2="{number(right + 9)}" y2="{floor}"/>')
    out.append(f'<text class="small" x="{number(right + 13)}" y="{number((top + floor) / 2 + 4)}">{number(d["depth"])}</text>')
    out.append(f'<text class="small" x="{number(left)}" y="{number(floor + 17)}">bottom</text>')
    out.append(f'<text class="small" x="{number(right)}" y="{number(floor + 17)}" text-anchor="end">top (ears)</text>')
    out.append(f'<text class="small" x="{number((left + right) / 2)}" y="{number(top - 8)}" text-anchor="middle">lid</text>')
    return out


def draw():
    d = build_pet.derived(build_pet.PARAMS)
    layout = build_pet.build_layout(d)
    parts_stack = d["oled_glass_t"] + d["oled_pcb_t"] + 1.0 + d["bat_t"] + d["usb_h"] + d["mcu_pcb_t"]
    cavity_depth = d["tub_depth"] - d["front_t"]
    width = PANEL_W * 4
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {HEIGHT}" width="{width}" height="{HEIGHT}" role="img"',
        '     aria-label="Where each part goes, in four pictures. The first three look into the open front shell from the back, '
        'lying face-down, so the USB notch is on the right. 1: the screen between four corner ribs, the touch board flat against '
        'the top wall. 2: battery over the screen, shake switch above it, coin motor on the wall away from the USB notch, slide '
        'switch through the bottom wall. 3: the two boards on top, USB mouth in the notch, then four screws. 4: a cut through '
        'the middle showing the order of the layers.">',
        "  <!-- Made by clink/cad/draw_assembly.py from the layout in build_pet.py. Change the CAD, then re-run it. -->",
        "  <style>",
        "    text { font-family: Arial, Helvetica, sans-serif; fill: #1f2330; }",
        "    .title { font-size: 16px; font-weight: 700; }",
        "    .label { font-size: 13px; }",
        "    .small { font-size: 12px; fill: #4a5060; }",
        "    .wall { fill: #c9cdd6; stroke: #1f2330; stroke-width: 1.5; stroke-linejoin: round; }",
        "    .lid { fill: #e4e6eb; stroke: #1f2330; stroke-width: 1.5; }",
        "    .cavity { fill: #ffffff; stroke: #1f2330; stroke-width: 1.2; }",
        "    .hole { fill: #ffffff; stroke: #1f2330; stroke-width: 1.2; }",
        "    .screw { fill: #1f2330; }",
        "    .window { fill: none; stroke: #4a5060; stroke-width: 1.2; stroke-dasharray: 4 3; }",
        "    .rib { fill: #8a909c; }",
        "    .ribLid { fill: none; stroke: #c2410c; stroke-width: 1.5; stroke-dasharray: 4 3; }",
        "    .now { fill: #d9b25c; stroke: #1f2330; stroke-width: 1.8; }",
        "    .done { fill: #f3f4f6; stroke: #6b7180; stroke-width: 1.2; }",
        "    .glass { fill: #2b2f3a; stroke: #1f2330; stroke-width: 1; }",
        "    .dot { fill: #1f2330; }",
        "    .dotText { font-size: 12px; font-weight: 700; fill: #ffffff; }",
        "    .thin { stroke: #1f2330; stroke-width: 1.5; fill: none; }",
        "    .dim { stroke: #4a5060; stroke-width: 1.2; fill: none; }",
        "  </style>",
        f'  <rect x="0" y="0" width="{width}" height="{HEIGHT}" fill="#ffffff"/>',
    ]
    for index in (1, 2, 3):
        out.append(f'  <line x1="{index * PANEL_W}" y1="16" x2="{index * PANEL_W}" y2="{HEIGHT - 16}" stroke="#d5d8de" stroke-width="1.5"/>')
    titles = ["Steps 1-2: screen, touch", "Steps 3-6: battery, motor", "Steps 7-8: boards, screws", "Cut through the middle"]
    for index, title in enumerate(titles):
        out.append(f'  <text class="title" x="{index * PANEL_W + 14}" y="34">{title}</text>')

    # panel 1: screen and touch board
    one = Panel(0)
    shell(one, d, layout)
    window = layout["window"]
    rib_t, rib_len = 1.2, 4.0
    px = d["oled_pcb_w"] / 2 + d["oled_clear"]
    py = d["oled_pcb_h"] / 2 + d["oled_clear"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            one.rect(sx * px, sx * (px + rib_t), sy * (py - rib_len), sy * (py + rib_t), "rib")
            one.rect(sx * (px - rib_len), sx * (px + rib_t), sy * py, sy * (py + rib_t), "rib")
    part(one, layout, "oled_pcb", "now")
    one.rect(window["x0"], window["x1"], window["y0"], window["y1"], "window")
    part(one, layout, "touch_ttp223", "now")
    one.tag(0, -8.5, 1)
    one.tag(11.5, 16.0, 2)
    one.note(0, layout["aa_center_y"] - 1, "window (under)")
    out += ["  " + line for line in one.out]
    out += ["  " + line for line in legend([
        "1 Screen: face down, between",
        "the four grey corner ribs.",
        "2 Touch board: flat against the",
        "top wall, pad towards the wall.",
        "Seen from the back, shell lying",
        "face-down. USB notch: right.",
    ], 0)]

    # panel 2: battery, shake switch, motor, slide switch
    two = Panel(1)
    shell(two, d, layout)
    part(two, layout, "oled_pcb", "done")
    part(two, layout, "touch_ttp223", "done")
    for name in ("battery_502030", "shake_sw18010p", "haptic_motor_1027", "slide_switch_body", "slide_switch_lever"):
        part(two, layout, name, "now")
    two.tag(*centre(layout, "battery_502030"), 3)
    two.tag(-10.5, centre(layout, "shake_sw18010p")[1], 4)
    two.tag(13.0, centre(layout, "haptic_motor_1027")[1], 5)
    two.tag(7.0, -14.2, 6)
    out += ["  " + line for line in two.out]
    out += ["  " + line for line in legend([
        "3 Battery: foam tape, on the",
        "back of the screen.",
        "4 Shake switch: above it, glue",
        "on the body, not the spring end.",
        "5 Coin motor: flat on the wall",
        "away from the USB notch.",
        "6 Slide switch: lever out",
        "through the bottom wall.",
    ], 1)]

    # panel 3: boards and screws
    three = Panel(2)
    shell(three, d, layout)
    part(three, layout, "battery_502030", "done")
    part(three, layout, "mcu_pcb", "now")
    part(three, layout, "mcu_usb_c", "glass")
    part(three, layout, "charger_pcb", "now")
    part(three, layout, "charger_usb_c_unused", "done")
    for rib in layout["lid_ribs"]:
        three.rect(rib["x0"], rib["x1"], rib["y0"], rib["y1"], "ribLid")
    for sx in (-1, 1):
        for sy in (-1, 1):
            three.circle(sx * d["ear_x"], sy * d["screw_y"], 2.6, "screw")
    mcu_x, mcu_y = centre(layout, "mcu_pcb")
    chg_x, chg_y = centre(layout, "charger_pcb")
    three.tag(mcu_x, mcu_y, 7)
    three.tag(chg_x, chg_y + 6, 7)
    three.tag(-d["ear_x"] - 6.5, d["screw_y"] + 2.5, 8)
    out += ["  " + line for line in three.out]
    out += ["  " + line for line in legend([
        "7 Boards on top, parts facing",
        "down. SuperMini (right): USB",
        "mouth in the notch. Charger",
        "(left): its own USB is not used.",
        "Orange dashes: where the lid",
        "ribs land around the SuperMini.",
        "8 Lid on, four M2 x 8 screws.",
    ], 2)]

    # panel 4: section
    out += ["  " + line for line in section(d, layout, 3)]
    out += ["  " + line for line in legend([
        "From the table up: front wall,",
        "screen glass and its board,",
        "battery (gold), SuperMini, lid.",
        "Touch board stands at the top",
        "wall, shake switch beside it.",
        f"Cavity {number(cavity_depth)} mm deep, parts",
        f"{number(parts_stack)} mm: {number(cavity_depth - parts_stack)} mm left for",
        "tape and wires.",
    ], 3)]
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    svg = draw()
    if "--check" in sys.argv:
        saved = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if saved != svg:
            print("assembly_steps.svg does not match the CAD layout: run draw_assembly.py")
            sys.exit(1)
        print("assembly_steps.svg matches the CAD layout")
    else:
        OUT.write_text(svg, encoding="utf-8", newline="\n")
        print(f"wrote {OUT}")
