"""Records the demo in a real browser. Serve a built site first (scripts/build.sh, or clone the
site-resolution-keeper branch), then: python -m http.server -d dist 8015 and python demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("RESOLUTION_URL", "http://127.0.0.1:8015/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None):
            pg.wait_for_timeout(300)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def scroll(sel, block="start"):
            pg.evaluate(f"document.querySelector({json.dumps(sel)}).scrollIntoView({{block: '{block}'}})")

        pg.goto(URL + "?today=2027-01-21")
        pg.wait_for_selector("body[data-ready]")
        snap("Three weeks into January: three sample habits", 5, "habits")
        snap("Morning run: 18 of 21 days and a commitment, so a 64% chance", 5, "run")
        scroll(".habit:nth-child(2)", "center")
        snap("Read 20 pages: slipping since week 1, 37%", 5, "read")
        pg.click(".habit:nth-child(2) .today-btn")
        snap("Day 21 ticked: the day-21 model sees the slide since week 1 and says 20%", 5, "read_today")
        scroll(".habit:nth-child(3)", "center")
        snap("Missed yesterday? The advice: never miss twice", 4, "phone")
        pg.click(".tab[data-tab=game]")
        pg.wait_for_timeout(500)
        pg.evaluate("window.scrollTo(0, 0)")
        snap("The game: today-you counts only 60% of future-you's benefit", 5, "game")
        pg.fill("#stake", "0.25")
        pg.dispatch_event("#stake", "input")
        pg.wait_for_timeout(700)
        snap("Same person, same days, plus a commitment stake: it sticks", 5, "stake")
        scroll("#cohortChart", "center")
        snap("300 simulated people: a stake helps at every level of present bias", 5, "cohort")
        pg.click(".tab[data-tab=how]")
        pg.wait_for_timeout(800)
        pg.evaluate("window.scrollTo(0, 0)")
        scroll("#resultsTable", "center")
        snap("Held-out test: the model vs simply counting days done", 6, "results")
        scroll("#calTable", "center")
        snap("Calibrated: habits given 60-80% stuck 70% of the time", 5, "cal")
        scroll("#retrain", "center")
        pg.click("#retrain")
        pg.wait_for_function("document.querySelector('#retrainOut').textContent.includes('AUC')")
        snap("Re-train from scratch, in the browser, in a fraction of a second", 5, "retrain")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
