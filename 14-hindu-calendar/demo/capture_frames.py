"""Records the demo in a real browser. Serve a built site first (python scripts/build_site.py,
then python -m http.server -d dist 8014), then: python demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("PANCHANG_URL", "http://127.0.0.1:8014/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5,
                        timezone_id="America/Chicago")

        def snap(caption, hold=1, name=None):
            pg.wait_for_timeout(250)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def ready():
            pg.wait_for_selector("#app:not([hidden])", timeout=60000)
            pg.wait_for_timeout(600)

        pg.goto(URL + "?city=chicago&date=2026-12-22")
        ready()
        snap("Today in Chicago: Shukla Chaturdashi, the night before Purnima", 5, "today")
        snap("The five limbs of the day, each with the time it ends", 4)
        pg.select_option("#city", "delhi")
        pg.wait_for_timeout(800)
        snap("Switch to New Delhi: sunrise, tithi times and festivals follow the city", 5, "delhi")
        pg.click(".cell[data-d='20']")
        snap("Tap a day: Geeta Jayanti, Shukla Ekadashi", 4, "geeta")
        for _ in range(1):
            pg.click("#prev")
            pg.wait_for_timeout(300)
        snap("November 2026: the Diwali week, worked out from the Sun and Moon", 4)
        pg.click(".cell[data-d='8']")
        snap("Diwali: Amavasya in the evening, as the traditional rule asks", 5, "diwali")
        pg.goto(URL + "?city=delhi&date=2026-06-01")
        ready()
        snap("June 2026: an extra Adhika Jyeshtha month, which happens every 2-3 years", 5, "adhika")
        pg.goto(URL + "?city=bayarea&date=2026-12-22")
        ready()
        pg.locator(".upcoming").scroll_into_view_if_needed()
        snap("Coming up: festivals for the next six months, for your city", 5, "upcoming")
        pg.locator(".how").scroll_into_view_if_needed()
        snap("How it works: a Java engine, compiled to JavaScript, no server", 5, "how")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
