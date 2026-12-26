"""Opens the built site in a real browser (Playwright + Chromium): waits for Ruby (ruby.wasm) and the models, spins a
story in two styles and a blend, opens the "why this word" panel, checks "Who wrote this?" on held-out passages and
opens How it works.

    python3 -m http.server -d dist 8019 &
    python3 scripts/smoke_site.py http://localhost:8019/
"""

import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8019/"


def spun(page, n):
    page.wait_for_function(f"Number(document.body.dataset.spun || 0) >= {n}", timeout=60_000)


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=180_000)
    print(page.locator("#status").text_content())
    assert page.locator("#style option").count() == 5
    page.get_by_role("button", name="Spin a story").click()
    spun(page, 1)
    text = page.locator("#story").inner_text()
    print("fairy tale:", text[:160].replace("\n", " "), "...")
    assert text.startswith("Once upon a time") and len(text.split()) > 40, text
    print(page.locator("#spin-stats").text_content())
    page.locator("#story .w").nth(5).click()
    assert page.locator("#why").is_visible() and page.locator("#why .bar").count() >= 1
    page.select_option("#style", "melville")
    assert page.input_value("#prompt") == "Call me"
    page.select_option("#blend", "carroll")
    page.get_by_role("button", name="Spin again").click()
    spun(page, 2)
    print("melville + carroll:", page.locator("#story").inner_text()[:160].replace("\n", " "), "...")
    page.get_by_role("tab", name="Who wrote this?").click()
    right = 0
    n = page.locator("#samples button").count()
    for i in range(n):
        page.locator("#samples button").nth(i).click()
        page.wait_for_function(f"Number(document.body.dataset.who || 0) >= {i + 1}", timeout=20_000)
        right += page.locator("#who-out .right").count()
    print(f"who wrote: {right} of {n} held-out sample passages right")
    assert right >= n - 3, right
    page.get_by_role("tab", name="How it works").click()
    page.get_by_text("Kneser-Ney smoothing").wait_for(timeout=5_000)
    assert not errors, errors
    browser.close()
print("site works")
