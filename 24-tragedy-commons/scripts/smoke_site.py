"""Opens the built site in a real browser (Playwright + Chromium): waits for the Scala.js code to start and checks the
JVM/browser fingerprint, trains five fishers under open access and fishes a lake, trains them under the rule finder's
pick, plays three seasons as fisher 1, and checks the results tables.

    python3 -m http.server -d dist 8024 &
    python3 scripts/smoke_site.py http://localhost:8024/
"""

import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8024/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=60_000)
    status = page.locator("#status").text_content()
    print(status)
    assert "Scala.js" in status, status
    assert page.evaluate("document.body.dataset.parity") == "1", "the browser's training differs from the JVM's"
    page.select_option("#kind", "open")
    page.get_by_role("button", name="Train 5 AI fishers").click()
    page.wait_for_selector("body[data-trained='1']", timeout=120_000)
    print(page.locator("#train-out").text_content())
    assert page.locator("#policy td.b3, #policy td.b2, #policy td.b1").count() > 0
    page.get_by_role("button", name="Fish a new lake (50 seasons)").click()
    page.wait_for_function("Number(document.body.dataset.fished || 0) >= 1", timeout=60_000)
    print(page.locator("#lake-status").text_content())
    print(page.locator("#compare-out").text_content())
    page.select_option("#kind", "quota")
    page.get_by_role("button", name="Train 5 AI fishers").click()
    page.wait_for_selector("body[data-trained='1']", timeout=120_000)
    page.get_by_role("tab", name="You fish").click()
    for b in ["2", "1", "3"]:
        page.locator(f"button.boats[data-b='{b}']").click()
    assert page.evaluate("document.body.dataset.youSeason") == "3"
    print(page.locator("#you-log").text_content())
    page.get_by_role("tab", name="Results").click()
    page.get_by_text("Measured honestly").wait_for(timeout=5_000)
    assert page.locator("#res-test tr.best").count() == 1
    assert page.locator("#res-val tr").count() == 24
    assert not errors, errors
    browser.close()
print("site works")
