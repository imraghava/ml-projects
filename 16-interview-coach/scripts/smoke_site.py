"""Opens the built site in a real browser (Playwright + Chromium) and checks that the C# coach runs.

    python3 -m http.server -d dist 8016 &
    python3 scripts/smoke_site.py http://localhost:8016/
"""

import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8016/"
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector(".ring-num", timeout=60_000)
    first = page.text_content(".ring-num")
    tags = page.locator(".sent .tag").all_inner_texts()
    print(f"example answer: score {first}, parts {tags}")
    assert tags[:2] == ["Situation", "Situation"] and "Result" in tags, tags
    page.click("text=No result")
    page.wait_for_timeout(300)
    tips = page.inner_text(".tips")
    print("tips for 'No result':", tips.split("\n")[1])
    assert "result" in tips.lower()
    page.fill("#answer", "I fixed the bug. Errors dropped by 40 percent.")
    page.wait_for_timeout(300)
    print("typed answer: score", page.text_content(".ring-num"))
    page.wait_for_selector(".results tr.best", timeout=10_000)
    assert not errors, errors
    browser.close()
print("site works")
