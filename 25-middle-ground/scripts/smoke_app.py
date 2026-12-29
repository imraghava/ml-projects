"""Clicks through the running app in Chromium: reads a story and leans, previews a story with a name and a phone
number (scrubbed), tries a crisis story (kept back with resources), sends a story, and (with MG_LOCAL_ADMIN=1 on a
local run) lets it go live.

    MG_LOCAL_ADMIN=1 MG_DATA=/tmp/mg python3 app.py &
    python3 scripts/smoke_app.py http://127.0.0.1:7860/ [screenshots-dir]
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7860/"
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
local_admin = "--admin" in sys.argv
STORY = ("Every Sunday my partner Alex wants to visit his parents, and I go along, but I also work Saturdays so "
         "Sunday is my only free day. I asked if we could go every other week and he said I was being cold. "
         "Text me on 312-555-0199 if you want details.")
OTHER = "He says his parents are getting older and that skipping a week feels like letting them down."

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1100, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))

    def snap(name):
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=str(shots / f"{name}.png"), full_page=True)

    pg.goto(url)
    pg.get_by_text("Story ", exact=False).first.wait_for(timeout=60_000)
    pg.get_by_role("button", name="I see both sides").click()
    pg.get_by_text("How readers leaned").wait_for(timeout=20_000)
    pg.get_by_text("The middle-ground read").wait_for()
    print("leaned:", pg.locator(".mg-bar").first.inner_text().replace("\n", " "))
    snap("1-read")
    pg.get_by_role("button", name="Next story →").click()
    pg.get_by_role("button", name="I lean toward the teller").wait_for(timeout=10_000)

    pg.get_by_role("tab", name="Share yours").click()
    pg.get_by_label("I'm 18 or older", exact=False).check()
    pg.get_by_label("A one-line title").fill("Sundays at his parents' house")
    pg.get_by_label("Your view").fill("Some days I want to die. " + STORY)
    pg.get_by_label("Their view, as fairly as you can put it").fill(OTHER)
    pg.get_by_role("button", name="Preview").click()
    pg.get_by_text("988", exact=False).wait_for(timeout=10_000)
    assert not pg.get_by_role("button", name="Send for a moderator to read").is_visible()
    print("crisis story kept back with resources")
    snap("2-care")
    pg.get_by_label("Your view").fill(STORY)
    pg.get_by_label("Your question for readers").fill("Is every other week fair?")
    pg.get_by_role("button", name="Preview").click()
    pg.get_by_text("We took out", exact=False).wait_for(timeout=10_000)
    body = pg.locator(".mg-card").last.inner_text()
    assert "Alex" not in body and "555" not in body, body
    print(pg.get_by_text("We took out", exact=False).inner_text())
    snap("3-preview")
    pg.get_by_role("button", name="Send for a moderator to read").click()
    pg.get_by_text("waiting for a moderator", exact=False).wait_for(timeout=10_000)
    print("sent")
    if local_admin:
        pg.get_by_role("tab", name="Moderate").click()
        pg.get_by_role("button", name="Show waiting stories").click()
        pg.get_by_text("1 waiting.").wait_for(timeout=10_000)
        snap("4-moderate")
        pg.get_by_label("Story").click()
        pg.get_by_role("option").first.click()
        pg.get_by_role("button", name="Let it go live").click()
        pg.get_by_text("0 waiting.").wait_for(timeout=10_000)
        print("moderated: live")
    pg.get_by_role("tab", name="Privacy and care").click()
    pg.get_by_text("What we keep.").wait_for()
    assert not errors, errors
    b.close()
print("app works")
