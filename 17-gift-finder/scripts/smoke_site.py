"""Opens the built site in a real browser (Playwright + Chromium), answers the five questions and checks the gifts.
Flutter draws on a canvas; the app turns on its accessibility tree, so the browser can find and press the buttons.

    python3 -m http.server -d dist 8017 &
    python3 scripts/smoke_site.py http://localhost:8017/
"""

import re
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8017/"
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1100, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=90_000)
    page.get_by_text("Who is the gift for?").wait_for(timeout=30_000)
    for label in ["Partner", "Coffee", "Reading"]:
        page.get_by_role("button", name=label).click()
        page.wait_for_timeout(250)
    page.get_by_text("2 of 3 picked").wait_for(timeout=5_000)
    page.get_by_role("button", name="Next").click()
    for label in ["Homebody", "Cozy", "$25 to $50"]:
        page.get_by_role("button", name=label).first.wait_for(timeout=5_000)
        page.get_by_role("button", name=label).first.click()
        page.wait_for_timeout(300)
    page.get_by_text("Top picks").wait_for(timeout=10_000)
    first = page.get_by_text(re.compile(r"^1\. ")).first.text_content()
    print("top pick for a cozy coffee-and-books partner:", first)
    assert "coffee" in first.lower() or "read" in first.lower() or "book" in first.lower(), first
    nav = page.get_by_role("tab", name=re.compile("How it works"))
    if nav.count() == 0:
        nav = page.get_by_text("How it works")
    print("navigation:", nav.count(), "match(es)")
    nav.first.click()
    page.get_by_text("All 150 gifts").wait_for(timeout=10_000)
    assert not errors, errors
    browser.close()
print("site works")
