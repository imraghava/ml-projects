"""Opens the built site in a real browser (Playwright + Chromium): waits for the WebAssembly to load the Chicago
graph and checks the browser's answers match the native build (fingerprint), waits for the first race, races a
preset trip and a tapped trip, checks the stats, directions and the Results tab.

    python3 -m http.server -d dist 8026 &
    python3 scripts/smoke_site.py http://localhost:8026/
"""

import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8026/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=90_000)
    status = page.locator("#status").text_content()
    print(status)
    assert "WebAssembly" in status, status
    assert page.evaluate("document.body.dataset.parity") == "1", "the browser's answers differ from the native build"
    page.wait_for_selector("body[data-raced='1']", timeout=60_000)
    rows = page.locator("#stats tr")
    assert rows.count() == 5, rows.count()
    print(page.locator("#stats").inner_text())
    print(page.locator("#guess").text_content())
    assert page.locator("#dirs li").count() >= 2
    raced = lambda: int(page.evaluate("document.body.dataset.raced || 0"))  # noqa: E731
    r0 = raced()
    page.select_option("#from", label="Navy Pier")
    page.select_option("#to", label="O'Hare Airport")
    page.wait_for_function(f"Number(document.body.dataset.raced) > {r0}", timeout=60_000)
    assert "fastest" in page.locator("#stats").inner_text()
    cv = page.locator("canvas").nth(2)
    box = cv.bounding_box()
    page.wait_for_timeout(3000)
    r1 = raced()
    cv.click(position={"x": box["width"] * 0.3, "y": box["height"] * 0.3})
    cv.click(position={"x": box["width"] * 0.7, "y": box["height"] * 0.8})
    page.wait_for_function(f"Number(document.body.dataset.raced) > {r1}", timeout=60_000)
    print("tapped trip:", page.locator("#count0").text_content(), "|", page.locator("#count2").text_content())
    page.get_by_role("tab", name="Results").click()
    page.get_by_text("Measured honestly").wait_for(timeout=5_000)
    assert page.locator("#res-test tr").count() == 5
    assert page.locator("#res-val tr").count() == 34
    assert page.locator("#res-test tr.best").count() == 1
    assert not errors, errors
    browser.close()
print("site works")
