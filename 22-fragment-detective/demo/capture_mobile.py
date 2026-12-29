"""Phone-sized captures for the reel, story and images (390 px wide at 3x)."""
import json
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000/"
OUT = Path(__file__).resolve().parent / "frames_mobile"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=3, is_mobile=True, has_touch=True)

        def snap(caption, sec, name):
            pg.wait_for_timeout(600)
            f = OUT / f"{len(steps):02d}.png"
            pg.screenshot(path=f)
            steps.append({"file": f.name, "caption": caption, "sec": sec, "name": name})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(500)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=120_000)
        pg.wait_for_function("Number(document.body.dataset.evidence || -1) >= 0", timeout=60_000)
        snap("Deleted files leave\nblocks behind", 3, "start")
        to("#ev-run", "start")
        snap("What file was\neach block from?", 5, "evidence")
        pg.locator("#ev-map .pair").nth(3).click()
        to("#ev-detail", "start")
        snap("The model's top\nthree guesses", 4, "detail")
        pg.get_by_role("tab", name="Results").click()
        pg.wait_for_function("document.body.dataset.results === '1'", timeout=20_000)
        to("#results", "start")
        snap("Tested on files\nit never saw", 5, "results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
