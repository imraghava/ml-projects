"""Opens the built site in a real browser (Playwright + Chromium): waits for PHP (php-wasm) to start, trains two shops
live, checks the outcome, runs the undercut test, plays five rounds against a trained shop and opens How it works.

    python3 -m http.server -d dist 8020 &
    python3 scripts/smoke_site.py http://localhost:8020/
"""

import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8020/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=180_000)
    print(page.locator("#status").text_content())
    assert "PHP 8.3" in page.locator("#status").text_content()
    page.select_option("#beta", "0.00002")
    page.get_by_role("button", name="Train two shops").click()
    page.wait_for_function("Number(document.body.dataset.trained || 0) >= 1", timeout=120_000)
    print(page.locator("#progress").text_content())
    out = page.locator("#outcome").inner_text()
    print(out.split("\n")[0:3])
    assert "profit gain" in out, out
    page.get_by_role("tab", name="Undercut test").click()
    page.get_by_role("button", name="Undercut!").click()
    page.wait_for_function("Number(document.body.dataset.cut || 0) >= 1", timeout=20_000)
    print(page.locator("#cut-text").inner_text()[:200])
    page.get_by_role("tab", name="Run a shop yourself").click()
    for i, k in enumerate([12, 12, 12, 4, 12]):
        page.locator(f"#price-buttons button[data-p='{k}']").click()
        page.wait_for_function(f"Number(document.body.dataset.played || 0) >= {i + 1}", timeout=20_000)
    print("played:", page.locator("#last-round").text_content(), "|", page.locator("#you-total").text_content(), "vs", page.locator("#ai-total").text_content())
    page.get_by_role("tab", name="How it works").click()
    page.get_by_text("Measured honestly").wait_for(timeout=5_000)
    assert page.locator("#how tr.best").count() == 1
    assert not errors, errors
    browser.close()
print("site works")
