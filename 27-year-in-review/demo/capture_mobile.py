"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("YR_URL", "http://127.0.0.1:8027/")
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

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=180_000)
        snap("A year of projects,\ncounted with SQL", 3, "dash")
        to("#q-lines", "start")
        snap("43,442 lines\nin 12 languages", 3, "lines")
        pg.get_by_role("tab", name="Clusters").click()
        to("#cl-list", "start")
        snap("Python groups them\nby their READMEs", 4, "clusters")
        pg.get_by_role("tab", name="What next").click()
        pg.fill("#idea", "An app that recognises handwritten digits")
        pg.click("#idea-go")
        pg.evaluate("window.scrollTo(0, 0)")
        to("#idea", "start")
        snap("Type an idea:\nhow new is it?", 4, "idea")
        to("#rec", "start")
        snap("What to build next,\nbiggest gaps first", 4, "gaps")
        pg.get_by_role("tab", name="Results").click()
        to("#res-test", "start")
        snap("Tested on 31 ideas\nit never saw", 4, "results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
