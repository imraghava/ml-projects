"""Phone-sized captures for the Instagram reel, story and images (390 px wide at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("C4_URL", "http://127.0.0.1:8021/")
OUT = Path(__file__).resolve().parent / "frames_mobile"
HUMAN = [4, 3, 5, 3, 2, 6, 5, 1, 7, 2, 6, 1, 7, 4]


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

        def move(col):
            n = pg.evaluate("Number(document.body.dataset.aimoves || 0)")
            pg.locator(f"#board .col[data-col='{col}']").click()
            pg.wait_for_function(f"Number(document.body.dataset.aimoves || 0) > {n} || document.body.dataset.result", timeout=60_000)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=60_000)
        snap("Connect Four\nagainst an AI", 3, "start")
        for col in HUMAN[:3]:
            move(col)
        to("#turn", "start")
        snap("It looks 4 moves ahead\nbefore every move", 4, "board")
        to(".side .card:nth-child(2)", "start")
        snap("...and scores\nevery column", 4, "cols")
        for col in HUMAN[3:]:
            if pg.evaluate("document.body.dataset.result || ''"):
                break
            if pg.locator(f"#board .col[data-col='{col}'] .disc").count() < 6:
                move(col)
        to("#turn", "start")
        snap("Four in a row.\nThe AI wins.", 4, "won")
        pg.get_by_role("tab", name="AI vs AI").click()
        pg.get_by_role("button", name="Play a game").click()
        pg.wait_for_function("Number(document.body.dataset.duels || 0) >= 1", timeout=120_000)
        to("#duel-turn", "start")
        snap("Learned model vs\nhand-written score", 5, "duel")
        pg.get_by_role("tab", name="How it works").click()
        pg.get_by_role("button", name="Race the three searches").click()
        pg.wait_for_function("document.body.dataset.race === '1'", timeout=60_000)
        to("#race", "start")
        snap("Alpha-beta: same answer,\nfar less work", 5, "race")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
