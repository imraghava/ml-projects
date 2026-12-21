"""Phone-sized captures for the Instagram reel and story (390x844 at 3x)."""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("NEGOTIATE_URL", "http://127.0.0.1:8013/")
OUT = Path(__file__).resolve().parent / "frames_mobile"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=3, is_mobile=True, has_touch=True)

        def snap(name, caption, sec, selector=None, block="start"):
            if selector:
                pg.evaluate(f"document.querySelector('{selector}').scrollIntoView({{block: '{block}'}})")
            pg.wait_for_timeout(200)
            f = OUT / f"{len(steps):02d}.png"
            pg.screenshot(path=f)
            steps.append({"file": f.name, "name": name, "caption": caption, "sec": sec})

        def slide(v):
            pg.evaluate(f"() => {{ const r = document.getElementById('ask-range'); r.value = '{v}'; "
                        "r.dispatchEvent(new Event('input')); }")

        pg.goto(URL + "?scenario=swe-offer&seed=1")
        pg.wait_for_selector("#tab-play:not([hidden])", timeout=60000)
        snap("offer", "The AI boss offers $104,000.\nIts limit is hidden.", 4)
        slide(130000)
        risk = pg.inner_text("#preview").split("walk:")[1].split()[0]
        snap("risk", f"Ask $130,000?\n{risk} chance they walk away", 4, "#controls", "end")
        snap("coach", "The Bayesian coach reads the boss\nand suggests $116,000", 4.5, "#coach-card")
        pg.click("#use-tip")
        pg.click("#btn-ask")
        snap("above", "\"That's above our budget\":\nthe words are evidence too", 4.5, "#controls", "end")
        snap("narrow", "Bayes' rule narrows the range\nafter every move", 4, "#coach-card")
        while pg.is_visible("#use-tip"):
            pg.click("#use-tip")
            pg.click("#btn-ask")
            pg.wait_for_timeout(150)
            if pg.is_visible("#reveal"):
                break
        snap("deal", "Deal at $114,000:\n99% of the hidden limit", 5, "#reveal")
        pg.evaluate("window.scrollTo(0,0)")
        pg.click("text=🧪 Strategy lab")
        pg.click("#btn-lab")
        pg.wait_for_selector("text=400 negotiations", timeout=120000)
        snap("lab", "5 strategies vs the same AI bosses,\nall in Python, in your browser", 5, "#lab-chart", "center")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
