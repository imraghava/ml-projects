"""Records the demo in a real browser. Serve a built site first (clone the site-connect-four branch, or build it: see
the README), then: python3 -m http.server -d dist 8021 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("C4_URL", "http://127.0.0.1:8021/")
OUT = Path(__file__).resolve().parent / "frames"
# The human's columns, in order of preference: centre-ish play that loses to the Medium AI in a readable way.
HUMAN = [4, 3, 5, 3, 2, 6, 5, 1, 7, 2, 6, 1, 7, 4]


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None, wait=450):
            pg.wait_for_timeout(wait)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(350)

        def tab(name):
            pg.get_by_role("tab", name=name).click()
            pg.evaluate("window.scrollTo(0, 0)")

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=60_000)
        snap("Lua starts in your browser in a blink", 4, "start")
        pg.evaluate("window.scrollTo(0, 150)")
        captions = ["You play red: tap a column", "The AI looks 4 moves ahead", "It scores every column",
                    "The meter: who the model thinks is winning"]
        k = 0
        for col in HUMAN:
            if pg.evaluate("document.body.dataset.result || ''"):
                break
            if pg.locator(f"#board .col[data-col='{col}'] .disc").count() >= 6:
                continue
            n = pg.evaluate("Number(document.body.dataset.aimoves || 0)")
            pg.locator(f"#board .col[data-col='{col}']").click()
            pg.wait_for_function(f"Number(document.body.dataset.aimoves || 0) > {n} || document.body.dataset.result", timeout=60_000)
            cap = captions[k] if k < len(captions) else "Every reply, 4 moves deep, every turn"
            snap(cap, 2 if k < len(captions) else 1, f"move{k}")
            k += 1
            if k == 5:
                pg.get_by_role("button", name="Hint").click()
                pg.wait_for_function("document.querySelector('#turn').textContent.startsWith('Hint')", timeout=60_000)
                snap("Stuck? Hint looks 6 moves ahead for you", 4, "hint")
        snap("The AI connects four", 6, "won")
        tab("AI vs AI")
        snap("AI vs AI: learned model vs hand-written score", 3, "duel0", wait=300)
        pg.get_by_role("button", name="Play a game").click()
        for i in range(60):
            if pg.evaluate("Number(document.body.dataset.duels || 0) >= 1"):
                break
            snap("Same search, same depth: only the judgement differs", 1, f"duel{i + 1}", wait=550)
        pg.wait_for_function("Number(document.body.dataset.duels || 0) >= 1", timeout=60_000)
        snap(pg.locator("#duel-turn").text_content(), 5, "duel_done")
        tab("How it works")
        snap("How it works: minimax, pruning, a learned model", 4, "how", wait=300)
        pg.get_by_role("button", name="Race the three searches").click()
        pg.wait_for_function("document.body.dataset.race === '1'", timeout=60_000)
        to("#race", "center")
        snap("Same answer, a fraction of the work", 7, "race")
        to("#how-results", "start")
        snap("Held-out test: 100 openings, both colours", 8, "results")
        to("#how-results table:nth-of-type(3)", "start")
        snap("Pruning: 88,775 positions down to 2,312", 6, "prune")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps), "frames, hold units", sum(s["hold"] for s in steps))


if __name__ == "__main__":
    main()
