"""Records the demo in a real browser. Serve a built site first (clone the site-gift-finder branch, or build it:
see the README), then: python3 -m http.server -d dist 8017 and python3 demo/capture_frames.py

Flutter draws on a canvas, so the script presses buttons through the app's accessibility tree (get_by_role)."""
import json
import re
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("GIFT_URL", "http://127.0.0.1:8017/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None):
            pg.wait_for_timeout(700)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def press(label):
            pg.get_by_role("button", name=label).first.click()
            pg.wait_for_timeout(350)

        def scroll(dy):
            pg.mouse.move(640, 450)
            pg.mouse.wheel(0, dy)
            pg.wait_for_timeout(600)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=90_000)
        pg.get_by_text("Who is the gift for?").wait_for()
        snap("Question 1: who is the gift for?", 4, "who")
        press("Partner")
        press("Coffee")
        press("Reading")
        snap("What do they love? Pick up to three", 4, "loves")
        press("Next")
        snap("Their vibe", 3, "vibe")
        press("Homebody")
        snap("The kind of gift", 3, "style")
        press("Cozy")
        snap("And your budget", 3, "budget")
        press("$25 to $50")
        pg.get_by_text("Top picks").wait_for()
        snap("Six picks, each with the reasons behind it", 6, "results")
        scroll(500)
        snap("\"Reading fans often like coffee gifts\": a link the model learned", 6, "learned")
        press("Change budget")
        press("$100 or more")
        pg.get_by_text("Top picks").wait_for()
        snap("Raise the budget: the picks change", 5, "bigbudget")
        press("Start over")
        press("Kid (under 12)")
        press("Games")
        press("Art & crafts")
        press("Next")
        press("Creative")
        press("Fun")
        press("$25 to $50")
        pg.get_by_text("Top picks").wait_for()
        snap("For a creative kid: only gifts that suit kids", 5, "kid")
        nav = pg.get_by_role("tab", name=re.compile("How it works"))
        (nav if nav.count() else pg.get_by_text("How it works")).first.click()
        pg.get_by_text("All 150 gifts").wait_for()
        snap("How it works: 345 answer-by-gift features", 5, "how")
        scroll(450)
        snap("Held-out test: learned model vs hand-written rules", 6, "results_table")
        scroll(450)
        snap("Gifts it never saw in training, and what it learned", 6, "new_gifts")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
