"""Phone-sized captures for the Instagram reel and story (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("PANCHANG_URL", "http://127.0.0.1:8014/")
OUT = Path(__file__).resolve().parent / "frames_mobile"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=3, is_mobile=True,
                        has_touch=True, timezone_id="America/Chicago")

        def snap(caption, sec, selector=None, block="start"):
            if selector:
                pg.evaluate(f"document.querySelector('{selector}').scrollIntoView({{block: '{block}'}})")
            pg.wait_for_timeout(300)
            f = OUT / f"{len(steps):02d}.png"
            pg.screenshot(path=f)
            steps.append({"file": f.name, "caption": caption, "sec": sec})

        def go(q):
            pg.goto(URL + q)
            pg.wait_for_selector("#app:not([hidden])", timeout=60000)
            pg.wait_for_timeout(600)

        go("?city=chicago&date=2026-12-22")
        snap("Today in Chicago:\nShukla Chaturdashi", 4.5)
        snap("Each limb of the day,\nwith the time it ends", 4.5, ".limbs", "center")
        snap("A month at a glance:\nMoon phases and festivals", 4.5, ".month")
        go("?city=delhi&date=2026-11-08")
        snap("Diwali in New Delhi:\nNovember 8, 2026", 5)
        go("?city=delhi&date=2026-06-01")
        snap("An extra month in 2026:\nAdhika Jyeshtha", 4.5)
        go("?city=bayarea&date=2026-12-22")
        snap("Coming up: the next\nsix months of festivals", 5, ".upcoming")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
