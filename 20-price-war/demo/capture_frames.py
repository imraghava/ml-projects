"""Records the demo in a real browser. Serve a built site first (clone the site-price-war branch, or build it: see the
README), then: python3 -m http.server -d dist 8020 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("PRICE_URL", "http://127.0.0.1:8020/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None, wait=500):
            pg.wait_for_timeout(wait)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(400)

        def tab(name):
            pg.get_by_role("tab", name=name).click()
            pg.evaluate("window.scrollTo(0, 0)")

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=180_000)
        to("#learn-chart", "center")
        snap("PHP starts in your browser: a pair trained earlier", 5, "start")
        to("header")
        pg.get_by_role("button", name="Train two shops").click()
        # Frames while the two shops learn (the chart grows every 100,000 rounds).
        pg.evaluate("window.scrollTo(0, 230)")
        for k in range(40):
            if pg.evaluate("Number(document.body.dataset.trained || 0) >= 1"):
                break
            snap("Two shops learn by trial and error", 1, f"learn{k}", wait=180)
        pg.wait_for_function("Number(document.body.dataset.trained || 0) >= 1", timeout=60_000)
        snap("A million rounds, in seconds", 3, "learned", wait=300)
        to("#outcome", "center")
        snap("Prices end far above the competitive price", 7, "outcome")
        tab("Undercut test")
        snap("The undercut test: Shop A cuts its price once", 4, "cut_before", wait=300)
        pg.get_by_role("button", name="Undercut!").click()
        for k in range(12):
            snap("Shop A cuts its price once...", 1, f"cut{k}", wait=230)
        pg.wait_for_function("Number(document.body.dataset.cut || 0) >= 1", timeout=20_000)
        to("#cut-chart", "start")
        snap("...and Shop B punishes it, then both go back up", 8, "cut_done")
        tab("Run a shop yourself")
        snap("Now you run Shop B against a trained AI", 4, "play0", wait=300)
        # After the cut, play what the AI's own trained rival would play (its greedy rule): that is the price war and the
        # way back the pair learned together. (Holding your price after a cut, the AI keeps punishing.)
        for i, (k, cap, hold) in enumerate([(9, "Match the AI's price", 2), (9, "Match the AI's price", 2),
                                            (9, "It stays there: both do well", 3), (6, "Undercut it once...", 3),
                                            (3, "...and it fights back: a price war", 3),
                                            (5, "Now play the way its trained rival would", 3), (1, "The price war lasts one more round", 2),
                                            (9, "Both climb back", 2), (9, "Back to $1.78 each", 4)]):
            pg.locator(f"#price-buttons button[data-p='{k}']").click()
            pg.wait_for_function(f"Number(document.body.dataset.played || 0) >= {i + 1}", timeout=20_000)
            to("#price-buttons", "start")
            snap(cap, hold, f"play{i + 1}", wait=250)
        tab("How it works")
        snap("How it works: Q-learning, written in PHP", 5, "how")
        to("#how table", "center")
        snap("Held-out test: 100 fresh pairs of shops", 8, "how_results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
