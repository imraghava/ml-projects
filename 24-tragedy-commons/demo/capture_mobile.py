"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("TC_URL", "http://127.0.0.1:8024/")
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

        def train(kind):
            pg.evaluate("window.scrollTo(0, 0)")
            pg.select_option("#kind", kind)
            pg.get_by_role("button", name="Train 5 AI fishers").click()
            pg.wait_for_selector("body[data-trained='1']", timeout=60_000)

        def fish():
            n = pg.evaluate("Number(document.body.dataset.fished || 0)")
            pg.get_by_role("button", name="Fish a new lake (50 seasons)").click()
            pg.wait_for_function(f"Number(document.body.dataset.fished || 0) > {n}", timeout=60_000)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=60_000)
        snap("Five AI fishers.\nOne shared lake.", 3, "start")
        train("open")
        to("#curve", "start")
        snap("No rules: they practise\non 4,000 lakes", 4, "curve")
        to("#policy", "start")
        snap("...and learn to send\n3 boats each", 4, "policy")
        fish()
        to("#compare", "center")
        snap("Myopic fishers empty\nthe lake in 4 seasons", 4, "compare")
        train("quota")
        fish()
        to("#water", "start")
        snap("A 20% catch quota:\nthe fish stay", 4, "quota")
        pg.get_by_role("tab", name="You fish").click()
        for bt in ["3", "3", "1"]:
            pg.locator(f"button.boats[data-b='{bt}']").click()
        to("#you-water", "start")
        snap("Your turn: how many\nboats do you send?", 4, "you")
        pg.get_by_role("tab", name="Results").click()
        to("#res-test", "center")
        snap("Tested on 200 lakes\nit never saw", 4, "results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
