"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("STORY_URL", "http://127.0.0.1:8019/")
OUT = Path(__file__).resolve().parent / "frames_mobile"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=3, is_mobile=True, has_touch=True)

        def snap(caption, sec):
            pg.wait_for_timeout(600)
            f = OUT / f"{len(steps):02d}.png"
            pg.screenshot(path=f)
            steps.append({"file": f.name, "caption": caption, "sec": sec})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(500)

        def spin(button):
            n = int(pg.evaluate("Number(document.body.dataset.spun || 0)"))
            pg.get_by_role("button", name=button).click()
            pg.wait_for_function(f"Number(document.body.dataset.spun || 0) > {n}", timeout=60_000)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=180_000)
        snap("Pick an author,\ntype the first words", 4)
        spin("Spin a story")
        to("#story")
        snap("It writes the rest,\none word at a time", 5)
        pg.locator("#story .w").nth(9).click()
        to("#why", "center")
        snap("Tap a word: see the\nchoices it had", 5)
        pg.select_option("#style", "austen")
        spin("Spin a story")
        to("#story")
        snap("Or write like\nJane Austen", 5)
        pg.get_by_role("tab", name="Who wrote this?").click()
        pg.locator("#samples button").nth(4).click()
        pg.wait_for_function("Number(document.body.dataset.who || 0) >= 1", timeout=20_000)
        to("#who-out", "center")
        snap("Who wrote this?\nIt can tell", 5)
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
