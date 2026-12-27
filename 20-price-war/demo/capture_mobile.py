"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("PRICE_URL", "http://127.0.0.1:8020/")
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

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=180_000)
        snap("Two AI shops.\nNobody tells them to team up.", 4)
        pg.get_by_role("button", name="Train two shops").click()
        pg.wait_for_function("Number(document.body.dataset.trained || 0) >= 1", timeout=60_000)
        to("#learn-chart", "center")
        snap("They learn prices\nby trial and error", 5)
        to("#outcome", "start")
        snap("...and end far above\nthe competitive price", 5)
        pg.get_by_role("tab", name="Undercut test").click()
        pg.get_by_role("button", name="Undercut!").click()
        pg.wait_for_function("Number(document.body.dataset.cut || 0) >= 1", timeout=20_000)
        to("#cut-chart", "center")
        snap("Undercut one shop,\nthe other punishes it", 6)
        pg.get_by_role("tab", name="Run a shop yourself").click()
        for i, k in enumerate([9, 9, 6, 9]):
            pg.locator(f"#price-buttons button[data-p='{k}']").click()
            pg.wait_for_function(f"Number(document.body.dataset.played || 0) >= {i + 1}", timeout=20_000)
        to("#price-buttons", "start")
        snap("Run a shop yourself\nagainst the AI", 5)
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
