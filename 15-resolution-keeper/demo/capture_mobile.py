"""Phone-sized captures for the Instagram reel and story (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("RESOLUTION_URL", "http://127.0.0.1:8015/")
OUT = Path(__file__).resolve().parent / "frames_mobile"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=3, is_mobile=True, has_touch=True)

        def snap(caption, sec, selector=None, block="start"):
            if selector:
                pg.evaluate(f"document.querySelector('{selector}').scrollIntoView({{block: '{block}'}})")
            pg.wait_for_timeout(400)
            f = OUT / f"{len(steps):02d}.png"
            pg.screenshot(path=f)
            steps.append({"file": f.name, "caption": caption, "sec": sec})

        pg.goto(URL + "?today=2027-01-21")
        pg.wait_for_selector("body[data-ready]")
        snap("Tick off your habits\nevery day", 4.5)
        snap("After a week: the chance\nit lasts to week 10", 4.5, ".habit:nth-child(2)", "center")
        snap("Missed yesterday?\nNever miss twice", 4.5, ".habit:nth-child(3)", "center")
        pg.goto(URL + "?today=2027-01-21&tab=game")
        pg.wait_for_selector("body[data-ready]")
        snap("Today-you vs future-you:\nthe habit fades", 4.5, ".sliders", "start")
        pg.fill("#stake", "0.25")
        pg.dispatch_event("#stake", "input")
        pg.wait_for_timeout(600)
        snap("Add a commitment:\nthe same person sticks", 5, ".sliders", "start")
        snap("300 people: a stake helps\nat every level of bias", 4.5, "#cohortChart", "center")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
