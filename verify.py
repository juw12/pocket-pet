"""One command that re-runs the checks behind the claims in README.md.

    python verify.py           quick, about 10 s: simulator rules, stored reports, documents
    python verify.py --full    also rebuilds and re-runs the firmware-against-simulator test (several minutes),
                               the CAD checks and the firmware compile, where the tools are installed

A step whose tool is missing is reported as SKIP with the reason. A skip is never counted as a pass.
Nothing here can test the real pet: no hardware has been built. See "What is not proven" in README.md.

Tools for --full (each one optional, set by environment variable or found on the path):
    CLINK_CXX          C++ compiler for the host test, e.g. g++ or clang++ (or zig via CLINK_ZIG)
    CLINK_GFX          src folder of Adafruit GFX Library 2.0.0
    CLINK_ARDUINO_CLI  arduino-cli with the esp32 core 3.x and "Adafruit SSD1306" installed
    simulator page     the Python package playwright, and Chrome, Edge or Playwright's Chromium
    CAD checks         the Python package cadquery-ocp (import OCP)
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
FULL = "--full" in sys.argv[1:]
QUIET = 0x08000000 if os.name == "nt" else 0
NODE = os.environ.get("CLINK_NODE") or shutil.which("node") or "node"
HOST = ROOT / "clink" / "firmware" / "host_test"
DOCS = [ROOT / "README.md", ROOT / "clink" / "docs" / "BUILD.md"]
FILE_ENDINGS = (".md", ".py", ".csv", ".json", ".js", ".ino", ".h", ".cpp", ".html", ".stl", ".step", ".bin", ".png")
results = []
facts = {}


def record(name, status, detail):
    results.append((name, status, detail))
    print(f"{status:4}  {name}: {detail}", flush=True)


def run(command, cwd=ROOT, timeout=1800, env=None):
    done = subprocess.run([str(part) for part in command], cwd=cwd, capture_output=True, text=True,
                          creationflags=QUIET, timeout=timeout, env=env)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_rules():
    name = "behaviour rules (simulator copy)"
    try:
        code, output = run([NODE, ROOT / "clink" / "simulator" / "test_core.js"], timeout=300)
    except FileNotFoundError:
        return record(name, "SKIP", "node is not installed (set CLINK_NODE)")
    passed = len(re.findall(r"^ok\s", output, re.M))
    total = passed + len(re.findall(r"^(not ok|FAIL)", output, re.M))
    facts["rule_checks"] = passed
    good = code == 0 and passed == total and passed > 0
    record(name, "PASS" if good else "FAIL", f"{passed} of {total} checks")


def check_cross_check():
    name = "firmware files against simulator"
    if FULL:
        have_compiler = bool(os.environ.get("CLINK_CXX") or os.environ.get("CLINK_ZIG") or shutil.which("zig"))
        gfx = pathlib.Path(os.environ.get("CLINK_GFX") or HOST / "Adafruit_GFX_Library" / "src")
        if not have_compiler:
            record(name + " (re-run)", "SKIP", "no compiler: set CLINK_CXX to g++ or clang++")
        elif not (gfx / "Adafruit_GFX.cpp").exists():
            record(name + " (re-run)", "SKIP", "Adafruit GFX Library 2.0.0 not found: set CLINK_GFX")
        else:
            code, output = run([sys.executable, HOST / "run_host_test.py", "build", "scripts", "run", "compare"],
                               cwd=HOST, timeout=3600)
            record(name + " (re-run)", "PASS" if code == 0 else "FAIL",
                   "rebuilt and compared just now" if code == 0 else output[-400:])
    report_path = HOST / "out" / "host_test_report.json"
    if not report_path.exists():
        return record(name, "FAIL", "no report: run python verify.py --full")
    report = load(report_path)
    brain, eyes = report["brain"], report["eyes"]
    facts["behaviour_lines"] = brain["lines_firmware"]
    facts["frames"] = eyes["frames_firmware"]
    stills_same = all(entry["differing_pixels"] == 0 for entry in eyes["still"].values())
    moving_same = eyes["animation"]["identical_frames"] == eyes["animation"]["frames"]
    good = (report["pass"] and brain["mismatching_lines"] == 0
            and brain["lines_firmware"] == brain["lines_simulator"]
            and eyes["frames_firmware"] == eyes["frames_simulator"] and stills_same and moving_same)
    record(name, "PASS" if good else "FAIL",
           f"{brain['lines_firmware']:,} behaviour lines, {brain['mismatching_lines']} differ; "
           f"{eyes['frames_firmware']:,} frames, "
           f"{len(eyes['still']) + eyes['animation']['identical_frames']:,} pixel-identical; "
           f"compiler: {report.get('compiler', report.get('zig', 'not recorded'))}")


def check_console():
    name = "settings console rules (meet, pins)"
    if FULL:
        if not (os.environ.get("CLINK_CXX") or os.environ.get("CLINK_ZIG") or shutil.which("zig")):
            record(name + " (re-run)", "SKIP", "no compiler: set CLINK_CXX to g++ or clang++")
        else:
            code, output = run([sys.executable, HOST / "run_host_test.py", "console"], cwd=HOST, timeout=900)
            record(name + " (re-run)", "PASS" if code == 0 else "FAIL",
                   "rebuilt and run just now" if code == 0 else output[-400:])
    report_path = HOST / "out" / "console_test_report.json"
    if not report_path.exists():
        return record(name, "FAIL", "no report: run python verify.py --full")
    report = load(report_path)
    facts["console_checks"] = report["checks"]
    good = report["pass"] and report["failures"] == 0 and report["checks"] > 0
    record(name, "PASS" if good else "FAIL",
           f"{report['checks']:,} checks, {report['failures']} failed; compiler: {report.get('compiler', 'not recorded')}")


def check_simulator_page():
    name = "simulator page in a browser"
    script = ROOT / "clink" / "simulator" / "check_page.py"
    if FULL:
        code, output = run([sys.executable, script], timeout=900)
        if code == 2:
            record(name + " (re-run)", "SKIP", output.strip().splitlines()[-1][-200:] if output.strip() else "no browser tool")
        else:
            record(name + " (re-run)", "PASS" if code == 0 else "FAIL", output.strip()[-300:])
    report_path = ROOT / "clink" / "simulator" / "out" / "page_report.json"
    if not report_path.exists():
        return record(name, "FAIL", "no report: run python clink/simulator/check_page.py")
    report = load(report_path)
    facts["page_checks"] = report["checks"]
    good = (report["pass"] and not report["failed"] and len(report["loads"]) == 10
            and len(report["taps"]) == 2 and len(report.get("short", [])) == 3)
    record(name, "PASS" if good else "FAIL",
           f"{report['checks']} checks, {len(report['failed'])} failed, {len(report['loads'])} page loads, "
           f"{len(report.get('short', []))} short phone screens, "
           f"browser: {report.get('browser', 'not recorded')}")


def check_cad():
    name = "shell CAD checks"
    if FULL:
        probe = "import sys; sys.path.insert(0, 'clink/cad'); import build_pet, json; " \
                "r = build_pet.build(export=False)[5]; " \
                "print('CADJSON' + json.dumps([r['pass'], sum(c['ok'] for c in r['checks']), len(r['checks'])]))"
        code, output = run([sys.executable, "-c", probe], timeout=1800)
        found = re.search(r"CADJSON(\[.*\])", output)
        if "No module named" in output and "OCP" in output:
            record(name + " (re-run)", "SKIP", "Python package cadquery-ocp is not installed")
        elif found:
            passed, good_count, total = json.loads(found.group(1))
            record(name + " (re-run)", "PASS" if passed else "FAIL", f"{good_count} of {total}, rebuilt from the script just now")
        else:
            record(name + " (re-run)", "FAIL", output[-400:])
    report = load(ROOT / "clink" / "cad" / "out" / "check_report.json")
    good_count = sum(1 for item in report["checks"] if item["ok"])
    facts["cad_checks"] = good_count
    record(name, "PASS" if report["pass"] and good_count == len(report["checks"]) else "FAIL",
           f"{good_count} of {len(report['checks'])} in the stored report; size {report['info']['overall_mm']} mm")


def check_compile():
    name = "firmware compiles for the ESP32-C3"
    report = load(ROOT / "clink" / "firmware" / "build" / "compile_report.json")
    facts["program_bytes"] = report["program_bytes"]
    if FULL:
        cli = os.environ.get("CLINK_ARDUINO_CLI") or shutil.which("arduino-cli")
        if not cli:
            record(name + " (re-run)", "SKIP", "arduino-cli not found: set CLINK_ARDUINO_CLI")
        else:
            with tempfile.TemporaryDirectory() as scratch:
                build_dir = os.environ.get("CLINK_BUILD_PATH") or scratch
                code, output = run([cli, "compile", "--fqbn", "esp32:esp32:esp32c3:CDCOnBoot=cdc",
                                    "--build-path", build_dir, ROOT / "clink" / "firmware" / "clink_pet"], timeout=3600)
            found = re.search(r"Sketch uses (\d+) bytes", output)
            if code == 0 and found:
                size = int(found.group(1))
                same = size == report["program_bytes"]
                record(name + " (re-run)", "PASS" if same else "FAIL",
                       f"{size:,} bytes now, {report['program_bytes']:,} in the stored report"
                       + ("" if same else " (different core or library version?)"))
            else:
                record(name + " (re-run)", "FAIL", output[-400:])
    binary = ROOT / "clink" / "firmware" / "build" / "clink_pet_app.bin"
    mochi = report.get("mochi", {})
    good = (report["program_bytes"] < report["partition_bytes"] and binary.exists()
            and 0 < mochi.get("program_bytes", 0) < report["partition_bytes"])
    record(name, "PASS" if good else "FAIL",
           f"{report['program_bytes']:,} bytes, {report['program_percent']} % of the app partition; "
           f"Mochi wiring {mochi.get('program_bytes', 0):,} bytes (stored compiler output); never run on hardware")


def check_flasher():
    name = "flasher page points at the stored binaries"
    build = ROOT / "clink" / "firmware" / "build"
    flash = ROOT / "clink" / "flash"
    stored = load(build / "compile_report.json").get("binaries", {})
    problems = []
    for file_name, facts_of_file in stored.items():
        path = build / file_name
        if not path.exists():
            problems.append(f"{file_name} is missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != facts_of_file["sha256"]:
            problems.append(f"{file_name} is not the file the report describes")
    manifests = sorted(flash.glob("manifest_*.json"))
    page = (flash / "index.html").read_text(encoding="utf-8") if (flash / "index.html").exists() else ""
    for manifest_path in manifests:
        if f'manifest="{manifest_path.name}"' not in page:
            problems.append(f"index.html has no button for {manifest_path.name}")
        for part in [part for item in load(manifest_path)["builds"] for part in item["parts"]]:
            target = (flash / part["path"]).resolve()
            if target.name not in stored or not target.exists():
                problems.append(f"{manifest_path.name} points at {part['path']}, which is not a stored binary")
            elif part["offset"] != 0 or target.stat().st_size != 4 * 1024 * 1024:
                problems.append(f"{manifest_path.name}: expected one 4 MB image at offset 0")
    if len(manifests) < 2:
        problems.append("expected two manifests in clink/flash")
    record(name, "FAIL" if problems else "PASS", "; ".join(problems)
           or f"{len(stored)} binaries match their SHA-256, {len(manifests)} manifests resolve; never flashed to a board")


def named_paths(text):
    paths = set()
    for token in re.findall(r"`([^`\n]+)`", text):
        token = token.strip()
        if " " in token or "://" in token or "\\" in token or ":" in token or "<" in token:
            continue
        if "/" in token or token.lower().endswith(FILE_ENDINGS):
            paths.add(token.rstrip("/"))
    return paths


def check_documents():
    name = "documents match the reports"
    every_file = [path for path in ROOT.rglob("*") if ".git" not in path.parts]
    problems = []
    for document in DOCS:
        if not document.exists():
            problems.append(f"{document.name} is missing")
            continue
        text = document.read_text(encoding="utf-8")
        for token in sorted(named_paths(text)):
            if "/" in token:
                found = (ROOT / token).exists()
            else:
                found = any(path.name == token for path in every_file)
            if not found:
                problems.append(f"{document.name} names `{token}`, which does not exist")
        for key in ("behaviour_lines", "frames", "program_bytes"):
            if key in facts and f"{facts[key]:,}" not in text:
                problems.append(f"{document.name} does not state {facts[key]:,} ({key})")
        if "rule_checks" in facts and not re.search(rf"\b{facts['rule_checks']}\b", text):
            problems.append(f"{document.name} does not state {facts['rule_checks']} rule checks")
    record(name, "FAIL" if problems else "PASS", "; ".join(problems) or "every named file exists, every number matches")


def check_front_door():
    name = "front door says what is not proven"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    top = "\n".join(readme.splitlines()[:45]).lower()
    wanted = ["never run on hardware", "not printed", "not for sale", "radio certificate"]
    missing = [phrase for phrase in wanted if phrase not in top]
    record(name, "FAIL" if missing else "PASS", ("missing near the top: " + ", ".join(missing)) if missing
           else "hardware, print, sale and certificate limits are in the first 45 lines")


def check_licence_notices():
    name = "licence notices list what the compiler report names"
    notices_path = ROOT / "THIRD_PARTY_LICENSES.md"
    if not notices_path.exists():
        record(name, "FAIL", "THIRD_PARTY_LICENSES.md is missing")
        return
    notices = notices_path.read_text(encoding="utf-8")
    report = load(ROOT / "clink" / "firmware" / "build" / "compile_report.json")
    wanted = {"Arduino core for ESP32": report["esp32_core"]}
    wanted.update(report["libraries"])
    rows = [line for line in notices.splitlines() if line.startswith("|")]
    problems = [f"{part} {version} has no row" for part, version in wanted.items()
                if not any(part in row and f"| {version} |" in row for row in rows)]
    for phrase, licence in (("Redistribution and use in source and binary forms", "BSD"),
                            ("Permission is hereby granted, free of charge", "MIT")):
        if phrase not in notices:
            problems.append(f"the {licence} notice text is not in the file")
    record(name, "FAIL" if problems else "PASS", "; ".join(problems)
           or f"{len(wanted)} of {len(wanted)} parts at the compiled versions, BSD and MIT texts present; "
              "this checks the list, not the legal reading")


def check_public_tree():
    name = "no business files in this tree"
    bad = [str(path.relative_to(ROOT)) for path in ROOT.rglob("*")
           if ".git" not in path.parts and ("founder" in path.parts or path.name.lower().startswith("quote"))]
    record(name, "FAIL" if bad else "PASS", ", ".join(bad[:5]) or "none found")


if __name__ == "__main__":
    for step in (check_rules, check_cross_check, check_console, check_simulator_page, check_cad, check_compile,
                 check_flasher, check_licence_notices, check_documents, check_front_door,
                 check_public_tree):
        try:
            step()
        except Exception as error:  # one broken step must not hide the others
            record(step.__name__, "FAIL", f"{type(error).__name__}: {error}")
    counts = {status: sum(1 for _, s, _ in results if s == status) for status in ("PASS", "FAIL", "SKIP")}
    print(f"\n{counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped"
          + ("" if FULL else "  (quick mode: stored reports were read, not re-made; use --full to re-make them)"))
    print("Not covered by any of this: the real pet. No hardware has been built or run.")
    sys.exit(1 if counts["FAIL"] else 0)
