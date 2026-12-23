"""Records the demo in a real browser. Serve a built site first (clone the site-interview-coach branch, or build it:
dotnet publish src/Coach.Web -c Release -o build/publish && python3 scripts/build_site.py), then:
python3 -m http.server -d dist 8016 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("COACH_URL", "http://127.0.0.1:8016/")
OUT = Path(__file__).resolve().parent / "frames"

MY_ANSWER = ("Last year our support team was drowning in tickets after a product launch. "
             "I was asked to bring the backlog down before the holidays. "
             "I sorted two weeks of tickets and found that most were about one confusing setting. "
             "I wrote a short guide and asked the product team to add a hint next to that setting. "
             "As a result, new tickets fell by 40 percent within a month.")


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None):
            pg.wait_for_timeout(350)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def scroll(sel, block="start"):
            pg.evaluate(f"document.querySelector({json.dumps(sel)}).scrollIntoView({{block: '{block}'}})")

        pg.goto(URL)
        pg.wait_for_selector(".ring-num", timeout=60_000)
        snap("A strong answer: every STAR part, a number in the result: 100/100", 5, "strong")
        scroll(".sentences")
        snap("Each sentence labelled by the C# model, with its reasons", 5, "sentences")
        pg.evaluate("window.scrollTo(0, 0)")
        pg.click("text=No result")
        scroll(".grid", "center")
        snap("No result: the coach notices and says what to add", 5, "noresult")
        pg.click("text=Too much")
        scroll(".grid", "center")
        snap("\"We\" in every action: say what YOU did", 5, "we")
        pg.click("text=Long background")
        scroll(".grid", "center")
        snap("Long background, short action: only part of it is about what you did", 5, "background")
        pg.evaluate("window.scrollTo(0, 0)")
        pg.click("text=Write my own")
        pg.click("#answer")
        sentences = MY_ANSWER.split(". ")
        typed = ""
        for i, s in enumerate(sentences):
            typed += s + ("." if not s.endswith(".") else "") + " "
            pg.fill("#answer", typed)
            pg.dispatch_event("#answer", "input")
            if i in (0, 2, 4):
                scroll(".input", "start")
                score = pg.text_content(".ring-num")
                snap(["Write your own: it scores as you type ({}/100)", "Add what you did: {}/100",
                      "...and a measured result: {}/100"][[0, 2, 4].index(i)].format(score), 4, f"type{i}")
        scroll(".how", "center")
        snap("Held-out test: 30 hand-written answers it never saw", 6, "results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
