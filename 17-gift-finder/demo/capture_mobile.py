"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("GIFT_URL", "http://127.0.0.1:8017/")
OUT = Path(__file__).resolve().parent / "frames_mobile"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=3, is_mobile=True, has_touch=True)

        def snap(caption, sec):
            pg.wait_for_timeout(700)
            f = OUT / f"{len(steps):02d}.png"
            pg.screenshot(path=f)
            steps.append({"file": f.name, "caption": caption, "sec": sec})

        def press(label):
            pg.get_by_role("button", name=label).first.click()
            pg.wait_for_timeout(350)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=90_000)
        pg.get_by_text("Who is the gift for?").wait_for()
        snap("Five quick questions:\nwho is it for?", 4)
        press("Partner")
        press("Coffee")
        press("Reading")
        snap("What do they love?", 4)
        press("Next")
        press("Homebody")
        press("Cozy")
        press("$25 to $50")
        pg.get_by_text("Top picks").wait_for()
        snap("Six picks,\nwith the reasons", 5)
        pg.mouse.move(195, 400)
        for _ in range(22):
            pg.mouse.wheel(0, 250)
            pg.wait_for_timeout(150)
        snap("Links it learned:\nreading fans like coffee", 5)
        press("Start over")
        press("Kid (under 12)")
        press("Games")
        press("Art & crafts")
        press("Next")
        press("Creative")
        press("Fun")
        press("$25 to $50")
        pg.get_by_text("Top picks").wait_for()
        snap("A creative kid?\nOnly gifts that suit kids", 5)
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
