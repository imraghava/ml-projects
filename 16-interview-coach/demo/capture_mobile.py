"""Phone-sized captures for the Instagram reel, poster and story (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("COACH_URL", "http://127.0.0.1:8016/")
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

        pg.goto(URL)
        pg.wait_for_selector(".ring-num", timeout=60_000)
        snap("Paste your interview\nanswer", 4.5)
        snap("Get a STAR score\nand tips", 4.5, ".score", "start")
        snap("Every sentence labelled:\nSituation, Task, Action, Result", 5, ".sentences", "start")
        pg.click("text=No result")
        snap("Forgot the result?\nIt tells you", 4.5, ".score", "start")
        pg.click("text=Too much")
        snap("Too much \"we\"?\nSay what YOU did", 4.5, ".tips", "start")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
