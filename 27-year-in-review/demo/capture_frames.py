"""Records the demo in a real browser. Serve a built site first (clone the site-year-in-review branch, or build it: see
the README), then: python3 -m http.server -d dist 8027 and python3 demo/capture_frames.py"""
import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("YR_URL", "http://127.0.0.1:8027/")
OUT = Path(__file__).resolve().parent / "frames"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None, wait=300):
            pg.wait_for_timeout(wait)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(300)

        def tab(name):
            pg.get_by_role("tab", name=name).click()
            pg.evaluate("window.scrollTo(0, 0)")

        pg.goto(URL)
        pg.wait_for_selector("body[data-sql]", timeout=120_000)
        snap("SQL in DuckDB, in your browser: the totals", 3, "loading")
        pg.wait_for_selector("body[data-ready]", timeout=180_000)
        snap("24 projects, 12 languages, counted from git", 4, "dash")
        to("#q-langs", "start")
        snap("Each chart is a SQL query you can read", 4, "langs")
        to("#projects", "start")
        snap("Every project, with its headline result", 4, "projects")
        tab("Clusters")
        snap("Python groups the projects by their READMEs", 5, "clusters")
        pg.locator(".pj[data-num='26']").click()
        to("#sim", "center")
        snap("Closest to the route planner", 4, "similar")
        pg.evaluate("window.scrollTo(0, 0)")
        pg.locator("#k").fill("5")
        pg.wait_for_function("document.body.dataset.k === '5'")
        snap("Five groups instead of three: re-run live", 4, "k5")
        tab("What next")
        pg.fill("#idea", "")
        pg.locator("#idea").type("Q-learning agents bid against each other in an auction", delay=25)
        pg.click("#idea-go")
        snap("Type an idea: family, closest project, novelty", 5, "idea")
        to("#rec", "start")
        snap("31 planned ideas, biggest gaps first", 5, "gaps")
        for n in ["12", "20", "24"]:
            pg.locator(f".like[data-num='{n}']").click()
        to("#likes", "start")
        snap("Liked three game-theory projects? More like those", 5, "liked")
        tab("SQL")
        pg.fill("#sql-text", "")
        pg.locator("#sql-text").type("SELECT language, sum(lines) AS lines\nFROM loc\nWHERE language NOT IN ('Python', 'YAML')\nGROUP BY language\nORDER BY lines DESC\nLIMIT 6", delay=12)
        n = int(pg.evaluate("document.body.dataset.sqlRuns || 0"))
        pg.click("#sql-go")
        pg.wait_for_function(f"Number(document.body.dataset.sqlRuns) > {n}")
        snap("Ask your own question in SQL", 5, "sql")
        tab("Results")
        snap("Tested on 31 ideas it never saw", 6, "results")
        to("#res-cl", "start")
        snap("Groups vs language vs random", 5, "res_cl")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps), "frames, hold units", sum(s["hold"] for s in steps))


if __name__ == "__main__":
    main()
