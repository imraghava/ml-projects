"""Records the demo in a real browser. Build and serve the site first:
    python scripts/build_site.py && python -m http.server -d dist 8013
    python demo/capture_frames.py
"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("NEGOTIATE_URL", "http://127.0.0.1:8013/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps, n = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None):
            nonlocal n
            pg.wait_for_timeout(200)
            pg.screenshot(path=OUT / f"{n:03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": n, "caption": caption, "hold": hold, "name": name})
            n += 1

        def slide(v):
            pg.evaluate(f"() => {{ const r = document.getElementById('ask-range'); r.value = '{v}'; "
                        "r.dispatchEvent(new Event('input')); }")

        def top():
            pg.evaluate("window.scrollTo(0, 0)")

        # 1. A job offer, with the coach
        pg.goto(URL + "?scenario=swe-offer&seed=1")
        pg.wait_for_selector("#tab-play:not([hidden])", timeout=60000)
        snap("An AI hiring manager offers $104,000. Its limit is hidden.", 5, "start")
        for v in (118000, 124000, 130000):
            slide(v)
            snap("Drag your ask: the coach shows the chance they can pay it, and the risk they walk")
        risk = pg.inner_text("#preview").split("walk:")[1].split()[0]
        snap(f"Ask $130,000? A {risk} chance they just walk away", 4, "risk")
        pg.click("#use-tip")
        snap("The coach's tip: the ask with the best average outcome", 4, "tip")
        pg.click("#btn-ask")
        snap("\"That's more than we have\": the words are evidence too", 5, "above")
        snap("Bayes' rule: the coach's range shrinks after every move", 4)
        pg.click("#use-tip")
        pg.click("#btn-ask")
        snap("\"Let me see what I can do\": the limit is above $113,000", 4)
        while pg.is_visible("#use-tip"):
            pg.click("#use-tip")
            pg.click("#btn-ask")
            pg.wait_for_timeout(150)
            if pg.is_visible("#reveal"):
                break
            snap("Hold the ask while the boss keeps moving up")
        pg.locator("#reveal").scroll_into_view_if_needed()
        snap("Deal at $114,000: 99% of the hidden limit of $115,000", 7, "deal")

        # 2. A raise, without the coach, using the usual tip
        pg.goto(URL + "?scenario=analyst-raise&seed=1&coach=0")
        pg.wait_for_selector("#tab-play:not([hidden])", timeout=60000)
        snap("Now a raise, coach off. Mark offers $75,000.", 4, "raise")
        slide(83000)
        snap("The usual tip: ask for 10% more, $83,000", 4)
        pg.click("#btn-ask")
        pg.locator("#reveal").scroll_into_view_if_needed()
        snap("He walks away: his limit was only $78,000", 7, "walked")

        # 3. The strategy lab
        top()
        pg.click("text=🧪 Strategy lab")
        snap("Strategy lab: five styles face the same AI bosses", 3)
        pg.click("#btn-lab")
        pg.wait_for_selector("text=400 negotiations", timeout=120000)
        snap("400 negotiations in Python, right in the browser", 7, "lab")

        # 4. How it works
        pg.click("text=❓ How it works")
        snap("How it works: the boss's rules and the coach's maths", 5, "how")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", n)


if __name__ == "__main__":
    main()
