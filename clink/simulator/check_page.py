"""Opens the simulator in a real browser and checks what the README says about it.

    python clink/simulator/check_page.py            writes clink/simulator/out/page_report.json
    python clink/simulator/check_page.py shots/     also saves screenshots into that folder

Needs the Python package "playwright" and Chrome, Edge or Playwright's own Chromium.
Exit code 0 = every check passed, 1 = a check failed, 2 = could not run (no browser tool): never a pass.

Checked at 320, 390, 768, 1024 and 1440 px wide, in the light and the dark theme (10 page loads):
  no sideways scroll, no script error, both pet screens lit within 3 s, theme background right,
  text contrast at least 4.5 to 1.
Checked at 390 px light and 1440 px dark, tapping only the big button:
  tap 1: both pets have 1 friend within 6 s, the wink badge lights and a "New: wink" label shows
  taps 2-3: 3 friends, star badge.  taps 4-5: 5 friends, cat badge.  The button then reads "Shake both" again.
  the "build your own" box is hidden before the first meeting and shown after it, with three links
  at least 44 px tall; "Start over" clears friends, badges and the box.
  then the "Try 150 cm apart" button: both pets call, the hint says too far, then "Nobody answered", and
  both still have 0 friends; "Back to 10 cm" and one tap on the big button: they meet again.
  each face badge carries its name: wink, star, cat.
Checked on three short phone screens (390 x 664, 360 x 640, 320 x 568), without scrolling:
  the big button and both drawn pets are fully in view, and so is the line "No Wi-Fi network, no server,
  no account."; one tap, and two links (parts cost, flasher) show in view, each at least 44 px tall; the
  pets do not move when the links appear.
"""
import datetime
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
PAGE = (HERE / "index.html").as_uri()
OUT = HERE / "out"
WIDTHS = [320, 390, 768, 1024, 1440]
TAP_RUNS = [("light", 390), ("dark", 1440)]
# what a phone shows under its address bar: iPhone 12 to 15, a common Android size, iPhone SE (1st)
SHORT_SCREENS = [(390, 664), (360, 640), (320, 568)]

FOLD = """
() => {
  const box = (el) => { const r = el.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, height: r.height }; };
  const links = [...document.querySelectorAll('.quick a')];
  return {
    innerHeight: window.innerHeight, innerWidth: window.innerWidth, scrollY: window.scrollY,
    scrollWidth: document.documentElement.scrollWidth,
    button: box(document.getElementById('shakeBoth')),
    drawings: [...document.querySelectorAll('canvas.body')].map(box),
    petTop: box(document.querySelector('.pet')).top,
    promise: box(document.getElementById('promise')),
    promiseText: document.getElementById('promise').textContent,
    links: links.map(box),
    linksShown: links.length === 2 && links.every((a) => getComputedStyle(a).visibility === 'visible'),
    friends: [...document.querySelectorAll('.pet .status')].map(
      (status) => Number((status.textContent.match(/friends\\s*(\\d+)/) || [0, -1])[1])),
  };
}
"""

STATE = """
() => {
  const lum = (rgb) => {
    const c = rgb.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  };
  const parse = (s) => { const m = s.match(/[\\d.]+/g).map(Number); return { rgb: m.slice(0, 3), a: m.length > 3 ? m[3] : 1 }; };
  const backgroundOf = (el) => {
    for (let node = el; node; node = node.parentElement) {
      const bg = parse(getComputedStyle(node).backgroundColor);
      if (bg.a > 0.9) return bg.rgb;
    }
    return [255, 255, 255];
  };
  const contrast = (el) => {
    const a = lum(parse(getComputedStyle(el).color).rgb), b = lum(backgroundOf(el));
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  };
  const lit = [...document.querySelectorAll('canvas.zoom')].map((c) => {
    const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let count = 0;
    for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] > 300) count++;
    return count;
  });
  const pets = [...document.querySelectorAll('.pet')].map((pet) => {
    const label = pet.querySelector('.newface');
    return {
      friends: Number((pet.querySelector('.status').textContent.match(/friends\\s*(\\d+)/) || [0, -1])[1]),
      mood: (pet.querySelector('.status b') || { textContent: '' }).textContent,
      names: [...pet.querySelectorAll('.face em')].map((caption) => caption.textContent),
      label: label && !label.hidden ? label.textContent : '',
      labels: (window.__labels || [])[[...document.querySelectorAll('.pet')].indexOf(pet)] || [],
      badges: [...pet.querySelectorAll('.face')].map((face) => face.classList.contains('got')),
    };
  });
  const want = document.getElementById('want');
  const button = document.getElementById('shakeBoth');
  return {
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    lit, pets,
    pageLuminance: lum(backgroundOf(document.body)),
    bodyContrast: contrast(document.body),
    mutedContrast: contrast(document.querySelector('.status') || document.body),
    wantVisible: !!want && !want.hidden,
    wantLinkHeights: want ? [...want.querySelectorAll('a')].map((a) => a.getBoundingClientRect().height) : [],
    buttonText: button.textContent.replace(/\\s+/g, ' ').trim(),
    buttonHeight: button.getBoundingClientRect().height,
    hint: document.getElementById('hint').textContent,
    hints: window.__hints || [],
    distance: Number(document.getElementById('distance').value),
    farText: document.getElementById('farTry').textContent,
    farHeight: document.getElementById('farTry').getBoundingClientRect().height,
  };
}
"""


WATCH = """() => {
  // keeps every "New: ..." label each pet shows, so a slow PC that polls late still sees it
  window.__labels = [...document.querySelectorAll('.pet .newface')].map((label) => {
    const seen = [];
    const note = () => { if (!label.hidden && label.textContent && !seen.includes(label.textContent)) seen.push(label.textContent); };
    new MutationObserver(note).observe(label, { attributes: true, childList: true, characterData: true, subtree: true });
    note();
    return seen;
  });
  const hint = document.getElementById('hint');
  window.__hints = [];
  const keep = () => { if (hint.textContent && !window.__hints.includes(hint.textContent)) window.__hints.push(hint.textContent); };
  new MutationObserver(keep).observe(hint, { childList: true, characterData: true, subtree: true });
}"""


def open_browser(playwright):
    for channel in ("chrome", "msedge", None):
        try:
            if channel:
                return playwright.chromium.launch(channel=channel, headless=True), channel
            return playwright.chromium.launch(headless=True), "chromium"
        except Exception:
            continue
    return None, None


def wait_for(page, test, seconds):
    """Polls every 100 ms. Returns the seconds waited when test(state) became true, or None."""
    for step in range(int(seconds * 10)):
        page.wait_for_timeout(100)
        if test(page.evaluate(STATE)):
            return round((step + 1) * 0.1, 1)
    return None


def main():
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        os.environ.pop(name, None)  # the page is a local file; a proxy setting only gets in the way
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("cannot run: the Python package 'playwright' is not installed")
        return 2
    shots = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    report = {"date": datetime.date.today().isoformat(), "loads": [], "taps": [], "short": []}
    with sync_playwright() as playwright:
        browser, channel = open_browser(playwright)
        if browser is None:
            print("cannot run: no Chrome, Edge or Playwright Chromium found")
            return 2
        report["browser"] = f"{channel} {browser.version}"
        for scheme in ("dark", "light"):
            for width in WIDTHS:
                phone = width < 700
                context = browser.new_context(viewport={"width": width, "height": 844 if phone else 900},
                                              color_scheme=scheme, device_scale_factor=2 if phone else 1)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                page.goto(PAGE, timeout=120000)  # a local file; the long limit is for a busy PC
                lit_after = wait_for(page, lambda s: len(s["lit"]) >= 2 and all(count > 0 for count in s["lit"]), 3)
                state = page.evaluate(STATE)
                load = {
                    "theme": scheme, "width": width, "screens_lit_after_s": lit_after,
                    "checks": {
                        "no sideways scroll": state["scrollWidth"] <= state["innerWidth"],
                        "both screens lit within 3 s": lit_after is not None,
                        "theme background": state["pageLuminance"] < 0.2 if scheme == "dark" else state["pageLuminance"] > 0.5,
                        "text contrast at least 4.5": min(state["bodyContrast"], state["mutedContrast"]) >= 4.5,
                    },
                }
                if (scheme, width) in TAP_RUNS:
                    tap = {"theme": scheme, "width": width, "button_texts": [], "checks": {}}
                    page.evaluate(WATCH)
                    tap["checks"]["box hidden before the first meeting"] = not state["wantVisible"]
                    tap["checks"]["big button at least 48 px tall"] = state["buttonHeight"] >= 48
                    tap["checks"]["face badges named wink, star, cat"] = all(
                        pet["names"] == ["wink", "star", "cat"] for pet in state["pets"])
                    scroll_ok = True
                    targets = {1: [True, False, False], 3: [True, True, False], 5: [True, True, True]}
                    names = {1: "wink", 3: "star", 5: "cat"}
                    for number in range(1, 6):
                        page.click("#shakeBoth")
                        waited = wait_for(page, lambda s: all(pet["friends"] == number for pet in s["pets"]), 6)
                        if number == 1:
                            tap["met_after_s"] = waited
                            tap["checks"]["one tap: both have 1 friend within 6 s"] = waited is not None
                        if number in targets:
                            shown = wait_for(page, lambda s: all(
                                pet["badges"] == targets[number] and any(names[number] in text for text in pet["labels"])
                                for pet in s["pets"]), 4)
                            tap["checks"][f"{number} friends: {names[number]} badge lit and label shown"] = (
                                waited is not None and shown is not None)
                            if shots:
                                page.screenshot(path=str(shots / f"{scheme}_{width}_tap{number}.png"))
                        after = page.evaluate(STATE)
                        if number == 1:
                            tap["checks"]["box shown after the first meeting"] = after["wantVisible"]
                            tap["checks"]["three links, each at least 44 px tall"] = (
                                len(after["wantLinkHeights"]) == 3 and min(after["wantLinkHeights"]) >= 44)
                        tap["button_texts"].append(after["buttonText"])
                        scroll_ok = scroll_ok and after["scrollWidth"] <= after["innerWidth"]
                        # wait for the hearts, the count and the new face to finish before the next tap
                        page.wait_for_timeout(9000 if number in targets else 6000)
                    tap["checks"]["button reads Shake both again after 5 friends"] = tap["button_texts"][-1] == "Shake both"
                    tap["checks"]["no sideways scroll at any stage"] = scroll_ok
                    page.click("#resetBoth")
                    page.wait_for_timeout(400)
                    cleared = page.evaluate(STATE)
                    tap["checks"]["start over clears friends, badges and the box"] = (
                        all(pet["friends"] == 0 and not any(pet["badges"]) for pet in cleared["pets"])
                        and not cleared["wantVisible"])
                    # the other half of the rule: far apart they call and nobody answers
                    page.evaluate("() => { window.__hints.length = 0; }")
                    page.click("#farTry")
                    said = wait_for(page, lambda s: s["distance"] == 150 and any("too far" in text for text in s["hints"]), 2)
                    # the sad face lasts 1.5 s and a busy PC can miss it, so the check reads the hints the page showed
                    unanswered = wait_for(page, lambda s: any("Nobody answered" in text for text in s["hints"]), 20)
                    far = page.evaluate(STATE)
                    tap["unanswered_after_s"] = unanswered
                    tap["checks"]["150 cm: hint says too far"] = said is not None and far["farHeight"] >= 40
                    tap["checks"]["150 cm: both called, nobody answered, 0 friends"] = (
                        unanswered is not None and all(pet["friends"] == 0 for pet in far["pets"]))
                    if shots:
                        page.screenshot(path=str(shots / f"{scheme}_{width}_far.png"))
                    scroll_far = far["scrollWidth"] <= far["innerWidth"]
                    page.click("#farTry")
                    page.wait_for_timeout(300)
                    near = page.evaluate(STATE)
                    page.click("#shakeBoth")
                    again = wait_for(page, lambda s: all(pet["friends"] == 1 for pet in s["pets"]), 6)
                    tap["checks"]["back to 10 cm: one tap and they meet"] = (
                        near["distance"] == 10 and again is not None and scroll_far)
                    tap["checks"]["no script error"] = not errors
                    report["taps"].append(tap)
                load["checks"]["no script error"] = not errors
                load["errors"] = errors[:5]
                report["loads"].append(load)
                context.close()
        for width, height in SHORT_SCREENS:
            context = browser.new_context(viewport={"width": width, "height": height}, color_scheme="light",
                                          device_scale_factor=2)
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(PAGE, timeout=120000)
            wait_for(page, lambda s: len(s["lit"]) >= 2 and all(count > 0 for count in s["lit"]), 3)
            before = page.evaluate(FOLD)
            in_view = lambda box, s: box["top"] >= 0 and box["bottom"] <= s["innerHeight"]
            fold = {"theme": "light", "width": f"{width}x{height}", "button_bottom": round(before["button"]["bottom"]),
                    "pets_bottom": round(max(box["bottom"] for box in before["drawings"])), "checks": {
                "big button fully in view without scrolling": before["scrollY"] == 0 and in_view(before["button"], before),
                "both drawn pets fully in view": len(before["drawings"]) == 2 and all(
                    in_view(box, before) for box in before["drawings"]),
                "the first view says: no Wi-Fi network, no server, no account": (
                    in_view(before["promise"], before) and before["promise"]["height"] > 0
                    and before["promiseText"] == "No Wi-Fi network, no server, no account."),
            }}
            page.click("#shakeBoth")
            met = None
            for step in range(60):
                page.wait_for_timeout(100)
                after = page.evaluate(FOLD)
                if all(count == 1 for count in after["friends"]) and after["linksShown"]:
                    met = round((step + 1) * 0.1, 1)
                    break
            page.wait_for_timeout(500)
            after = page.evaluate(FOLD)
            if shots:
                page.screenshot(path=str(shots / f"short_{width}x{height}_met.png"))
            fold["met_after_s"] = met
            fold["links_bottom"] = round(max([box["bottom"] for box in after["links"]] or [0]))
            fold["checks"]["after the meeting: two links in view, each at least 44 px tall"] = (
                met is not None and after["scrollY"] == 0 and len(after["links"]) == 2
                and all(in_view(box, after) and box["height"] >= 44 for box in after["links"]))
            fold["checks"]["the pets did not move when the links appeared"] = abs(after["petTop"] - before["petTop"]) <= 1
            fold["checks"]["no sideways scroll"] = (before["scrollWidth"] <= before["innerWidth"]
                                                    and after["scrollWidth"] <= after["innerWidth"])
            fold["checks"]["no script error"] = not errors
            report["short"].append(fold)
            context.close()
        browser.close()

    entries = report["loads"] + report["taps"] + report["short"]
    failed = [f'{entry["theme"]} {entry["width"]}: {name}'
              for entry in entries for name, good in entry["checks"].items() if not good]
    report["checks"] = sum(len(entry["checks"]) for entry in entries)
    report["failed"] = failed
    report["pass"] = not failed
    OUT.mkdir(exist_ok=True)
    (OUT / "page_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    slowest = max((tap.get("met_after_s") or 99) for tap in report["taps"])
    print(f'{report["checks"]} checks, {len(failed)} failed; {len(report["loads"]) + len(report["short"])} page loads; '
          f'slowest first meeting {slowest} s; browser {report["browser"]}')
    for line in failed:
        print("FAIL", line)
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)
