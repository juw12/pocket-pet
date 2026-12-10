"""Host test: the firmware headers (C++) against the simulator (JavaScript), same events in, same results out.

    python run_host_test.py build     compile brain_host.exe and eyes_host.exe (first run is slow)
    python run_host_test.py scripts   write the event scripts and the simulator's results (node make_scripts.js)
    python run_host_test.py run       run both C++ programs on the scripts
    python run_host_test.py compare   compare, write out/host_test_report.json and out/eyes_firmware_vs_simulator.png
    python run_host_test.py console   build and run the settings-console test, write out/console_test_report.json

Pass rules (fixed before the first comparison):
  brain  every trace line identical
  eyes   tween/gaze numbers within 0.01; each still mood overlaps >= 0.90; animation mean overlap >= 0.95,
         no frame below 0.70 (overlap = lit pixels in both / lit pixels in either)

Settings (environment variables):
  CLINK_CXX   another C++ compiler, for example g++ or clang++ (default: zig c++, path in CLINK_ZIG)
  CLINK_GFX   the src folder of Adafruit GFX Library 2.0.0 (default: Adafruit_GFX_Library/src next to this file;
              get it with: git clone --branch 2.0.0 https://github.com/adafruit/Adafruit-GFX-Library Adafruit_GFX_Library)
  CLINK_NODE  node executable
"""
import json
import os
import pathlib
import platform
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
ZIG = pathlib.Path(os.environ.get("CLINK_ZIG") or shutil.which("zig") or "zig")
CXX = os.environ.get("CLINK_CXX", "").split()
NODE = os.environ.get("CLINK_NODE") or shutil.which("node") or "node"
GFX = pathlib.Path(os.environ.get("CLINK_GFX") or HERE / "Adafruit_GFX_Library" / "src")
MOODS = ["NEUTRAL", "HAPPY", "SLEEPY", "DIZZY", "LOVE", "SURPRISED", "SAD", "SLEEP", "WINK", "STAR", "CAT", "COUNT"]
QUIET = 0x08000000 if os.name == "nt" else 0


def call(command):
    print(" ".join(str(part) for part in command), flush=True)
    env = dict(os.environ)
    if os.environ.get("CLINK_ZIG"):
        env["ZIG_GLOBAL_CACHE_DIR"] = str(ZIG.parent.parent / "cache")
        env["ZIG_LOCAL_CACHE_DIR"] = str(ZIG.parent.parent / "cache-local")
    done = subprocess.run([str(part) for part in command], cwd=HERE, env=env, capture_output=True, text=True,
                          creationflags=QUIET)
    print(done.stdout[-3000:], done.stderr[-3000:], flush=True)
    if done.returncode != 0:
        sys.exit(done.returncode)


def compiler():
    return CXX or [ZIG, "c++"]


def compiler_version():
    try:
        done = subprocess.run([str(part) for part in compiler()] + ["--version"], capture_output=True, text=True,
                              creationflags=QUIET, timeout=60)
        return (done.stdout or done.stderr).strip().splitlines()[0]
    except Exception as error:  # the report must still be written
        return "unknown (" + type(error).__name__ + ")"


def build():
    OUT.mkdir(exist_ok=True)
    # -ffp-contract=off: the ESP32-C3 has no FPU and never fuses a*b+c, so the PC build must not either
    flags = ["-std=c++17", "-O1", "-ffp-contract=off", "-Wno-everything"]
    call([*compiler(), *flags, "-o", OUT / "brain_host.exe", "brain_host.cpp"])
    call([*compiler(), *flags, "-DARDUINO=10819", "-I", "shim", "-I", GFX, "-o", OUT / "eyes_host.exe",
          "eyes_host.cpp", GFX / "Adafruit_GFX.cpp"])


def console():
    """The serial settings console (ClinkConsole.h): every meet value and pin set, and the brain's answer."""
    OUT.mkdir(exist_ok=True)
    call([*compiler(), "-std=c++17", "-O1", "-Wno-everything", "-o", OUT / "console_host.exe", "console_host.cpp"])
    done = subprocess.run([str(OUT / "console_host.exe")], capture_output=True, text=True, creationflags=QUIET)
    print(done.stdout[-3000:], done.stderr[-3000:], flush=True)
    lines = [line for line in done.stdout.splitlines() if line.startswith("{")]
    report = json.loads(lines[-1]) if lines else {"pass": False, "checks": 0, "failures": -1}
    report["compiler"] = compiler_version()
    report["system"] = platform.platform()
    (OUT / "console_test_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if done.returncode != 0 or not report["pass"]:
        sys.exit(1)


def scripts():
    call([NODE, "make_scripts.js", OUT, "400", "4"])


def run():
    call([OUT / "brain_host.exe", OUT / "brain_script.txt", OUT / "brain_trace_cpp.txt"])
    call([OUT / "eyes_host.exe", OUT / "eyes_script.txt", OUT / "eyes_frames_cpp.txt"])


def read_frames(path):
    states, pictures = [], []
    for line in path.read_text().splitlines():
        if line.startswith("S "):
            states.append([float(value) for value in line.split()[1:]])
        elif line.startswith("P "):
            pictures.append(int(line[2:], 16))
    return states, pictures


def bits(value):
    return bin(value).count("1")


def compare():
    report = {"compiler": compiler_version(), "system": platform.system() + " " + platform.machine(),
              "gfx_library": "Adafruit GFX Library 2.0.0"}
    coverage = json.loads((OUT / "coverage.json").read_text())

    # ---- brain
    js_lines = (OUT / "brain_trace_js.txt").read_text().splitlines()
    cpp_lines = (OUT / "brain_trace_cpp.txt").read_text().splitlines()
    mismatches = [i for i, (a, b) in enumerate(zip(js_lines, cpp_lines)) if a != b]
    brain = {
        "lines_simulator": len(js_lines),
        "lines_firmware": len(cpp_lines),
        "mismatching_lines": len(mismatches) + abs(len(js_lines) - len(cpp_lines)),
        "first_mismatch": None,
        "coverage": coverage["brain"],
    }
    if mismatches:
        first = mismatches[0]
        brain["first_mismatch"] = {"line": first + 1, "simulator": js_lines[first], "firmware": cpp_lines[first]}
    brain["pass"] = brain["mismatching_lines"] == 0 and len(js_lines) > 0
    report["brain"] = brain

    # ---- eyes
    js_states, js_pictures = read_frames(OUT / "eyes_frames_js.txt")
    cpp_states, cpp_pictures = read_frames(OUT / "eyes_frames_cpp.txt")
    stills = coverage["eyes"]["stillFrames"]
    worst_state = 0.0
    overlaps, differing = [], []
    for index in range(min(len(js_pictures), len(cpp_pictures))):
        worst_state = max(worst_state, max(abs(a - b) for a, b in zip(js_states[index], cpp_states[index])))
        both = bits(js_pictures[index] & cpp_pictures[index])
        either = bits(js_pictures[index] | cpp_pictures[index])
        overlaps.append(1.0 if either == 0 else both / either)
        differing.append(bits(js_pictures[index] ^ cpp_pictures[index]))
    still = {MOODS[i]: {"overlap": round(overlaps[i], 4), "differing_pixels": differing[i],
                        "lit_firmware": bits(cpp_pictures[i]), "lit_simulator": bits(js_pictures[i])}
             for i in range(stills)}
    moving = overlaps[stills:]
    moving_diff = differing[stills:]
    worst_index = min(range(len(moving)), key=lambda i: moving[i])
    eyes = {
        "frames_simulator": len(js_pictures),
        "frames_firmware": len(cpp_pictures),
        "largest_state_difference": round(worst_state, 5),
        "still": still,
        "animation": {
            "frames": len(moving),
            "identical_frames": sum(1 for value in moving_diff if value == 0),
            "mean_overlap": round(sum(moving) / len(moving), 4),
            "worst_overlap": round(moving[worst_index], 4),
            "worst_frame": worst_index,
            "mean_differing_pixels": round(sum(moving_diff) / len(moving_diff), 2),
            "max_differing_pixels": max(moving_diff),
        },
        "coverage": coverage["eyes"],
    }
    eyes["pass"] = (
        len(js_pictures) == len(cpp_pictures)
        and worst_state <= 0.01
        and all(entry["overlap"] >= 0.90 for entry in still.values())
        and eyes["animation"]["mean_overlap"] >= 0.95
        and eyes["animation"]["worst_overlap"] >= 0.70
    )
    report["eyes"] = eyes
    report["pass"] = brain["pass"] and eyes["pass"]
    (OUT / "host_test_report.json").write_text(json.dumps(report, indent=2))

    try:
        sheet(cpp_pictures[:stills], js_pictures[:stills], OUT / "eyes_firmware_vs_simulator.png")
        worst = stills + worst_index
        sheet([cpp_pictures[worst]], [js_pictures[worst]], OUT / "eyes_worst_frame.png", ["worst frame"])
    except ImportError:
        print("pictures skipped: the Pillow package is not installed (the comparison itself is complete)")
    summary = dict(report)
    summary["brain"] = {k: v for k, v in brain.items() if k != "coverage"}
    summary["eyes"] = {k: v for k, v in eyes.items() if k != "coverage"}
    print(json.dumps(summary, indent=2))
    sys.exit(0 if report["pass"] else 1)


def sheet(firmware, simulator, path, names=None):
    from PIL import Image, ImageDraw

    names = names or MOODS
    scale, gap, label = 3, 10, 78
    width = label + 3 * (128 * scale + gap)
    height = 22 + len(firmware) * (64 * scale + gap)
    image = Image.new("RGB", (width, height), (22, 22, 43))
    draw = ImageDraw.Draw(image)
    for column, title in enumerate(["firmware (C++, Adafruit_GFX)", "simulator (JavaScript)", "difference"]):
        draw.text((label + column * (128 * scale + gap), 5), title, fill=(255, 246, 229))
    for row, (a, b) in enumerate(zip(firmware, simulator)):
        top = 22 + row * (64 * scale + gap)
        draw.text((6, top + 90), names[row], fill=(255, 246, 229))
        for column, picture in enumerate([a, b, None]):
            tile = Image.new("RGB", (128, 64), (0, 0, 0))
            pixels = tile.load()
            for y in range(64):
                for x in range(128):
                    shift = 8191 - (y * 128 + x)
                    in_a = (a >> shift) & 1
                    in_b = (b >> shift) & 1
                    if picture is None:
                        if in_a and not in_b:
                            pixels[x, y] = (200, 53, 31)
                        elif in_b and not in_a:
                            pixels[x, y] = (125, 226, 195)
                        elif in_a:
                            pixels[x, y] = (60, 60, 60)
                    elif (picture >> shift) & 1:
                        pixels[x, y] = (255, 255, 255)
            image.paste(tile.resize((128 * scale, 64 * scale), Image.NEAREST),
                        (label + column * (128 * scale + gap), top))
    image.save(path)


if __name__ == "__main__":
    steps = {"build": build, "scripts": scripts, "run": run, "compare": compare, "console": console}
    for name in sys.argv[1:] or ["scripts", "run", "compare"]:
        steps[name]()
