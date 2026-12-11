"""Clink pocket pet - slice both shell parts with PrusaSlicer and write down what the slicer says.

Run:  set CLINK_PRUSASLICER=C:\\path\\to\\prusa-slicer-console.exe
      python slice_check.py            -> out/slice_report.json

It slices out/clink_tub_print.stl and out/clink_lid_print.stl as they lie, with the settings from the build guide
and PrusaSlicer's built-in defaults for everything else (no printer profile). The numbers are a slicer's estimate
for a generic printer, not a print: nobody has printed this shell. The G-code is thrown away, because a G-code file
fits one printer and one filament.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
PARTS = ("clink_tub_print", "clink_lid_print")
SETTINGS = {
    "nozzle-diameter": "0.4",
    "layer-height": "0.2",
    "first-layer-height": "0.2",
    "perimeters": "3",
    "fill-density": "15%",
    "filament-diameter": "1.75",
    "filament-density": "1.24",
    "temperature": "210",
    "first-layer-temperature": "215",
    "bed-temperature": "60",
    "first-layer-bed-temperature": "60",
    "elefant-foot-compensation": "0.15",
}


def seconds(clock):
    total = 0
    for amount, unit in re.findall(r"(\d+)([dhms])", clock):
        total += int(amount) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[unit]
    return total


def slice_part(console, part, folder):
    gcode = Path(folder) / (part + ".gcode")
    command = [console, "--export-gcode", str(OUT / (part + ".stl")), "--output", str(gcode)]
    for key, value in SETTINGS.items():
        command += ["--" + key, value]
    run = subprocess.run(command, capture_output=True, text=True)
    if run.returncode or not gcode.exists():
        sys.exit(f"{part}: the slicer failed\n{run.stdout[-400:]}\n{run.stderr[-400:]}")
    body = gcode.read_text(encoding="utf-8", errors="replace")
    clock = re.search(r"; estimated printing time \(normal mode\) = (.+)", body).group(1).strip()
    lengths = {}
    kind = None
    last_e = 0.0
    for row in body.splitlines():
        if row.startswith(";TYPE:"):
            kind = row[6:].strip()
        elif row.startswith("G1 ") and kind and " E" in row and " X" in row:
            found = re.search(r" E(-?[\d.]+)", row)
            if found and float(found.group(1)) > 0:
                lengths[kind] = lengths.get(kind, 0.0) + float(found.group(1))
    total = sum(lengths.values()) or 1.0
    return {
        "filament_g": float(re.search(r"; filament used \[g\] = ([\d.]+)", body).group(1)),
        "print_time": clock,
        "print_time_s": seconds(clock),
        "layers": len(re.findall(r"^;LAYER_CHANGE", body, flags=re.M)),
        "supports": int(re.search(r"; support_material = (\d)", body).group(1)),
        "share_of_filament_by_kind_percent": {name: round(100 * amount / total, 1) for name, amount in sorted(lengths.items())},
    }


def main():
    console = os.environ.get("CLINK_PRUSASLICER")
    if not console or not Path(console).exists():
        sys.exit("set CLINK_PRUSASLICER to prusa-slicer-console.exe")
    version = subprocess.run([console, "--help"], capture_output=True, text=True).stdout.splitlines()[0].strip()
    with tempfile.TemporaryDirectory() as folder:
        parts = {part: slice_part(console, part, folder) for part in PARTS}
    report = {
        "slicer": version,
        "settings": SETTINGS,
        "everything_else": "PrusaSlicer built-in defaults, no printer profile",
        "parts": parts,
        "one_pet": {
            "filament_g": round(sum(item["filament_g"] for item in parts.values()), 2),
            "print_time_s": sum(item["print_time_s"] for item in parts.values()),
        },
        "limits": "a slicer estimate for a generic printer; nothing was printed; the G-code is not kept",
    }
    (OUT / "slice_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
