"""Records the demo in a real browser. Serve a built site first (clone the site-tragedy-commons branch, or build it: see
the README), then: python3 -m http.server -d dist 8024 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("TC_URL", "http://127.0.0.1:8024/")
OUT = Path(__file__).resolve().parent / "frames"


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

        def train(kind, caption, done_caption, name):
            pg.evaluate("window.scrollTo(0, 0)")
            pg.select_option("#kind", kind)
            pg.get_by_role("button", name="Train 5 AI fishers").click()
            for i in range(8):
                if pg.evaluate("document.body.dataset.trained === '1'"):
                    break
                snap(caption, 1, f"{name}_train{i}", wait=180)
            pg.wait_for_selector("body[data-trained='1']", timeout=60_000)
            snap(done_caption, 4, f"{name}_trained", wait=300)

        def fish(caption, end_caption, name):
            to("#lake .card:nth-of-type(3)", "start")
            n = pg.evaluate("Number(document.body.dataset.fished || 0)")
            pg.get_by_role("button", name="Fish a new lake (50 seasons)").click()
            for i in range(40):
                if pg.evaluate(f"Number(document.body.dataset.fished || 0) > {n}"):
                    break
                snap(caption, 1, f"{name}_fish{i}", wait=260)
            pg.wait_for_function(f"Number(document.body.dataset.fished || 0) > {n}", timeout=60_000)
            snap(end_caption + " " + pg.locator("#lake-status").text_content(), 4, f"{name}_fished", wait=200)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=60_000)
        snap("Scala in your browser, matching the JVM bit for bit", 4, "start")
        train("open", "No rules: 5 Q-learning fishers practise on 4,000 lakes",
              "They learn: 3 boats each whenever the lake has 20+ tonnes", "open")
        fish("No rules: 15 boats on one lake", "No rules:", "open")
        to("#compare", "center")
        snap("One lake, three kinds of fishers: myopic ones empty it fast", 5, "open_compare")
        train("quota", "Now the rule finder's pick: a 20% catch quota",
              "Under the quota they learn to send 1 boat each", "quota")
        fish("A 20% quota: each fisher lands an equal share", "20% quota:", "quota")
        to("#compare", "center")
        snap("Same lake under the quota: no collapse, even for myopic fishers", 5, "quota_compare")
        pg.get_by_role("tab", name="You fish").click()
        pg.evaluate("window.scrollTo(0, 0)")
        snap("You fish: take the place of fisher 1", 3, "you0", wait=300)
        for k in range(4):
            pg.locator("button.boats[data-b='3']").click()
            snap("You send 3 boats: the quota caps your catch anyway", 2 if k == 3 else 1, f"you{k + 1}", wait=350)
        pg.get_by_role("tab", name="Results").click()
        pg.evaluate("window.scrollTo(0, 0)")
        snap("Held-out test: 200 lakes it never used", 8, "results")
        to("#res-val", "center")
        snap("Every rule the finder tried, on validation lakes", 6, "grid")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps), "frames, hold units", sum(s["hold"] for s in steps))


if __name__ == "__main__":
    main()
