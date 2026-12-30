"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("RP_URL", "http://127.0.0.1:8026/")
OUT = Path(__file__).resolve().parent / "frames_mobile"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=3, is_mobile=True, has_touch=True)

        def snap(caption, sec, name, wait=500):
            pg.wait_for_timeout(wait)
            f = OUT / f"{len(steps):02d}.png"
            pg.screenshot(path=f)
            steps.append({"file": f.name, "caption": caption, "sec": sec, "name": name})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(400)

        def race(frm, dst):
            n = int(pg.evaluate("document.body.dataset.raced || 0"))
            pg.select_option("#from", label=frm)
            pg.select_option("#to", label=dst)
            return n

        pg.goto(URL)
        pg.wait_for_selector("body[data-raced='1']", timeout=90_000)
        snap("Chicago's real streets,\nin your browser", 3, "start")
        n = race("Wrigley Field", "Midway Airport")
        to("#maps", "start")
        snap("Four searches race\nthe same trip", 3, "racing", wait=700)
        pg.wait_for_function(f"Number(document.body.dataset.raced) > {n}", timeout=60_000)
        snap("Wrigley Field to Midway:\nsame route, very different work", 4, "wrigley")
        to("#stats", "start")
        snap("Dijkstra: 30,060 nodes.\nLandmarks: 4,217", 4, "stats")
        pg.evaluate("window.scrollTo(0, 0)")
        n = race("University of Chicago (Hyde Park)", "The Loop (Willis Tower)")
        pg.wait_for_function(f"Number(document.body.dataset.raced) > {n}", timeout=60_000)
        to("#maps", "start")
        snap("Hyde Park to the Loop", 3, "hyde")
        to("#stats", "start")
        snap("The learned guess: 961 nodes,\nbut a route 5.2% slower", 4, "hyde_stats")
        pg.get_by_role("tab", name="Results").click()
        to("#res-test", "start")
        snap("Tested on 1,000 trips\nit never saw", 4, "results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
