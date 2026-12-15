"""Records the demo: a real browser uses JobPilot while the real app and ML.NET model run.

After each step the screen is captured, so the video shows exactly what a user sees.
Start the app first (dotnet run --project src/JobPilot.Web), then:

    pip install playwright && python -m playwright install chromium
    python demo/capture_frames.py            # writes demo/frames/*.jpg + steps.json
"""

import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("JOBPILOT_URL", "http://127.0.0.1:5000")
OUT = Path(__file__).resolve().parent / "frames"

POSTING = ("We're hiring a licensed Electrician to install and repair wiring, panels and lighting in commercial buildings. "
           "Read blueprints and follow the National Electrical Code. Journeyman electrician license required. "
           "3+ years of experience. $38-$45/hour, full-time, on-site in Denver, CO.")
RESUME = ("Electrician with 4 years of commercial experience. Journeyman license. Install wiring, panels and lighting; "
          "read blueprints. OSHA 10. Comfortable with power tools and Microsoft Excel. Bilingual: English and Spanish.")


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps, n = [], 0

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def snap(caption: str, hold: int = 1) -> None:
            nonlocal n
            page.wait_for_timeout(200)
            page.screenshot(path=OUT / f"{n:03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": n, "caption": caption, "hold": hold})
            n += 1

        page.goto(URL)
        page.wait_for_selector("text=Try 3 example jobs")
        snap("A new user: nothing saved yet, no sign-up", hold=5)

        page.click("text=Try 3 example jobs")
        page.wait_for_selector(".card >> nth=2")
        snap("Three example jobs, each analyzed by the ML.NET model", hold=6)

        page.click("#add-btn")
        page.wait_for_selector("#job-dialog[open]")
        title = page.locator("input[name=title]")
        for chunk in ["Elec", "trici", "an"]:
            title.press_sequentially(chunk)
            snap("Add a job: type the title…")
        page.fill("input[name=company]", "Summit Electric")
        page.fill("textarea[name=posting]", POSTING)
        snap("…and paste the posting", hold=4)

        page.click("#analyze-btn")
        page.wait_for_selector("#analysis-panel .facet")
        snap("ML.NET finds the job family; O*NET gives the exact occupation", hold=9)
        page.locator("#analysis-panel .facts").scroll_into_view_if_needed()
        snap("Pay, work mode, job type, experience and skills, read from the text", hold=7)

        page.click("#job-form button[type=submit]")
        page.wait_for_selector(".card:has-text('Electrician')")
        snap("Saved to the board, in this browser only", hold=4)

        page.click("#resume-btn")
        page.fill("#resume-form textarea", RESUME)
        snap("Paste a resume once…", hold=4)
        page.click("text=Save and update matches")
        page.wait_for_selector(".card:has-text('Electrician') >> text=Resume match")
        page.wait_for_timeout(400)
        snap("…and every job shows how well it matches, plus skills to add next", hold=8)

        page.drag_and_drop(".card:has-text('Electrician')", ".column[data-stage='Applied']")
        page.wait_for_selector(".column[data-stage='Applied'] .card:has-text('Electrician')")
        snap("Drag a card when you apply: the stats update", hold=6)

        page.drag_and_drop(".card:has-text('Senior Software Engineer')", ".column[data-stage='Offer']")
        page.wait_for_selector(".column[data-stage='Offer'] .card")
        snap("An offer! The nurse application shows 'Follow up' after 7 quiet days", hold=8)

        page.click(".card:has-text('Electrician')")
        page.wait_for_selector("#job-dialog[open]")
        snap("Open any job to see its full analysis again", hold=6)

        browser.close()
        if errors:
            raise SystemExit(f"page errors: {errors}")

    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print(f"captured {n} steps into {OUT}")


if __name__ == "__main__":
    main()
