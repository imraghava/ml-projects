"""Records the demo in a real browser. Serve a built site first (clone the site-secret-santa branch, or build it:
see the README), then: python3 -m http.server -d dist 8018 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("SANTA_URL", "http://127.0.0.1:8018/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None):
            pg.wait_for_timeout(600)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def press(label):
            pg.get_by_role("button", name=label).first.click()
            pg.wait_for_timeout(400)

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(600)

        def scroll(dy):
            pg.mouse.move(800, 500)
            pg.mouse.wheel(0, dy)
            pg.wait_for_timeout(600)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=120_000)
        snap("R starts in your browser: 8 people and their rules", 5, "start")
        press("Draw names")
        pg.get_by_text("possible fair draws").wait_for()
        snap("One draw, picked fairly from every valid one", 6, "drawn")
        pg.locator("#reveal .name", has_text="Grace").click()
        snap("Pass the phone: each person sees only their own match", 5, "reveal")
        press("Hide it")
        press("Show the whole draw (organiser)")
        to(".organiser")
        snap("The organiser view: loops of givers", 6, "graph")
        press("Draw again")
        press("Show the whole draw (organiser)")
        to(".organiser")
        snap("Draw again: a different fair draw", 4, "again")
        to("header")
        pg.fill("#rules", pg.input_value("#rules") + "\nAsha -> Cara\nAsha -> Dev\nAsha -> Ella\nAsha -> Farid\nAsha -> Grace\nAsha -> Hiro")
        press("Draw names")
        pg.get_by_text("No draw possible").wait_for()
        snap("Impossible rules? It says exactly who is stuck", 5, "impossible")
        press("Use the sample")
        pg.get_by_role("tab", name="Is the hat fair?").click()
        pg.wait_for_timeout(300)
        snap("Is a paper hat fair?", 3, "fair_intro")
        press("Run 2,000 draws each")
        pg.get_by_text("Paper hat (2,000 draws)").wait_for(timeout=90_000)
        snap("2,000 hat draws vs 2,000 app draws", 6, "fair")
        scroll(400)
        snap("Red: comes up too often. The app matches the fair chances", 6, "heat")
        pg.get_by_role("tab", name="How it works").click()
        pg.wait_for_timeout(400)
        snap("How it works: exact counting, and a learned estimate", 5, "how")
        scroll(450)
        snap("Held-out tests: the learned model vs two rules of thumb", 6, "how_results")
        pg.get_by_role("tab", name="Draw").click()
        pg.fill("#people", "\n".join(f"Guest {i}" for i in range(1, 41)))
        pg.fill("#rules", "Guest 1 & Guest 2\nGuest 3 & Guest 4\nGuest 5 & Guest 6\nGuest 7 & Guest 8")
        press("Draw names")
        pg.get_by_text("possible fair draws").wait_for()
        snap("A 40-person office party: the learned model estimates the count", 6, "big")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
