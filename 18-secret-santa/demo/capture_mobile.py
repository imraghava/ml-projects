"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("SANTA_URL", "http://127.0.0.1:8018/")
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

        def press(label):
            pg.get_by_role("button", name=label).first.click()
            pg.wait_for_timeout(400)

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(500)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=120_000)
        snap("Your people,\nyour rules", 4)
        press("Draw names")
        pg.get_by_text("possible fair draws").wait_for()
        to(".stats")
        snap("Every valid draw\nequally likely", 5)
        pg.locator("#reveal .name", has_text="Grace").click()
        to("#secret", "center")
        snap("Pass the phone:\nonly you see yours", 4)
        press("Hide it")
        press("Show the whole draw (organiser)")
        to("#graph")
        snap("Who gives to whom,\nas loops", 5)
        pg.get_by_role("tab", name="Is the hat fair?").click()
        press("Run 2,000 draws each")
        pg.get_by_text("Paper hat (2,000 draws)").wait_for(timeout=90_000)
        to("#fair-out .stats")
        snap("The paper hat\nisn't fair", 5)
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
