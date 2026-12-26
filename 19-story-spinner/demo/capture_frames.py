"""Records the demo in a real browser. Serve a built site first (clone the site-story-spinner branch, or build it:
see the README), then: python3 -m http.server -d dist 8019 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("STORY_URL", "http://127.0.0.1:8019/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None, wait=600):
            pg.wait_for_timeout(wait)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(500)

        def spin(button, caption, hold, name):
            n = int(pg.evaluate("Number(document.body.dataset.spun || 0)"))
            pg.get_by_role("button", name=button).click()
            pg.wait_for_function(f"Number(document.body.dataset.spun || 0) > {n}", timeout=60_000)
            to("#story", "center")
            snap(caption, hold, name)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=180_000)
        snap("Ruby starts in your browser, with five trained style models", 5, "start")
        spin("Spin a story", "A fairy tale, written one word at a time", 7, "fairy")
        pg.locator("#story .w").nth(9).click()
        to("#why", "end")
        snap("Tap a word: the choices the model had", 7, "why")
        pg.fill("#temp", "1.4")
        pg.dispatch_event("#temp", "input")
        to("header")
        spin("Spin again", "More wildness: stranger choices", 5, "wild")
        pg.fill("#temp", "0.8")
        pg.dispatch_event("#temp", "input")
        pg.select_option("#style", "austen")
        to("header")
        snap("Pick an author: Jane Austen", 3, "austen_pick")
        spin("Spin a story", "In the style of Jane Austen", 7, "austen")
        pg.select_option("#style", "melville")
        pg.select_option("#blend", "carroll")
        to("header")
        snap("Blend two authors: Melville + Carroll", 3, "blend_pick")
        spin("Spin a story", "Moby Dick meets Wonderland", 7, "blend")
        pg.get_by_role("tab", name="Who wrote this?").click()
        for i, (k, cap) in enumerate([(3, "Who wrote this? A passage it never saw"), (8, "Another held-out passage")]):
            pg.locator("#samples button").nth(k).click()
            pg.wait_for_function(f"Number(document.body.dataset.who || 0) >= {i + 1}", timeout=20_000)
            snap(cap, 6, f"who{i}")
        pg.get_by_role("tab", name="How it works").click()
        snap("How it works: a 4-gram Kneser-Ney model", 5, "how")
        to("#how table:nth-of-type(2)", "start")
        snap("Held-out test: 156 perplexity vs 495 for word counts", 7, "how_results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
