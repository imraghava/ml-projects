"""Opens the built site in a real browser (Playwright + Chromium): waits for R (webR) to start, draws names for the
sample group, reveals one person's match, shows the picture, runs the fairness check and opens How it works.

    python3 -m http.server -d dist 8018 &
    python3 scripts/smoke_site.py http://localhost:8018/
"""

import re
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8018/"
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=120_000)
    print(page.locator("#status").text_content())
    page.get_by_role("button", name="Use the sample").click()
    page.get_by_role("button", name="Draw names").click()
    page.get_by_text("possible fair draws (counted exactly)").wait_for(timeout=20_000)
    count = page.locator(".stat b").first.text_content()
    print("valid draws for the sample group:", count)
    assert count.replace(",", "").isdigit() and int(count.replace(",", "")) > 0, count
    page.locator("#reveal .name", has_text="Asha").click()
    who = page.locator(".secret .who").text_content()
    print("Asha buys for:", who)
    assert not re.search(r"\b(Asha|Ben)\b", who), "Asha may not draw herself or Ben"
    page.get_by_role("button", name="Hide it").click()
    page.get_by_role("button", name="Show the whole draw (organiser)").click()
    assert page.locator("#graph svg circle").count() == 8
    # impossible rules give a clear reason
    page.fill("#people", "Asha\nBen\nCara")
    page.fill("#rules", "Asha -> Ben\nAsha -> Cara")
    page.get_by_role("button", name="Draw names").click()
    page.get_by_text("No draw possible").wait_for(timeout=10_000)
    print("impossible:", page.locator(".error p").first.text_content())
    page.get_by_role("button", name="Use the sample").click()
    page.get_by_role("tab", name="Is the hat fair?").click()
    page.get_by_role("button", name="Run 2,000 draws each").click()
    page.get_by_text("Paper hat (2,000 draws)").wait_for(timeout=90_000)
    print("fairness:", page.locator("#fair-out .stat").first.text_content())
    page.get_by_role("tab", name="How it works").click()
    page.get_by_text("Learned model").first.wait_for(timeout=5_000)
    assert not errors, errors
    browser.close()
print("site works")
