"""Records the demo in a real browser. Serve a built site first (clone the site-route-planner branch, or build it: see
the README), then: python3 -m http.server -d dist 8026 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("RP_URL", "http://127.0.0.1:8026/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None, wait=300):
            pg.wait_for_timeout(wait)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def raced():
            return int(pg.evaluate("document.body.dataset.raced || 0"))

        def race(action, caption, done_caption, name):
            pg.evaluate("window.scrollTo(0, 210)")
            n = raced()
            action()
            for i in range(30):
                if raced() > n:
                    break
                snap(caption, 1, f"{name}_run{i}", wait=60)
            pg.wait_for_function(f"Number(document.body.dataset.raced) > {n}", timeout=60_000)
            snap(done_caption, 4, f"{name}_done", wait=200)

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(300)

        pg.goto(URL)
        pg.wait_for_selector("body[data-raced='1']", timeout=90_000)
        snap("Chicago's real streets: 35,172 intersections, C++ in your browser", 4, "start")
        race(lambda: pg.get_by_role("button", name="Race all four").click(),
             "Wrigley Field to Midway: four searches, same speed",
             "Same fastest route; landmarks looked at 14% of what Dijkstra did", "wrigley")
        to("#stats", "center")
        snap("The race, measured: nodes, milliseconds, drive time", 5, "wrigley_stats")
        race(lambda: (pg.select_option("#from", label="University of Chicago (Hyde Park)"),
                      pg.select_option("#to", label="The Loop (Willis Tower)")),
             "Hyde Park to the Loop", "The learned guess looked at 961 nodes, but its route is 5.2% slower", "hyde")
        to("#stats", "center")
        snap("The trade-off: a guess that is sometimes too high", 5, "hyde_stats")
        to("#dirs", "center")
        snap("Turn by turn: the streets of the fastest route", 4, "dirs")
        pg.get_by_role("tab", name="Results").click()
        pg.evaluate("window.scrollTo(0, 0)")
        snap("1,000 held-out trips, run once", 8, "results")
        to("#res-len", "start")
        snap("By trip length, and how good each guess is", 5, "fit")
        to("#res-val", "start")
        snap("What was tried on validation trips", 5, "grid")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps), "frames, hold units", sum(s["hold"] for s in steps))


if __name__ == "__main__":
    main()
