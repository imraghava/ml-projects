"""Opens the built site in a real browser (Playwright + Chromium): waits for Lua (Fengari) to start, plays a game
against the AI on Medium until it ends, asks for a hint, plays one AI-vs-AI game, races the three searches, and
checks the results tables.

    python3 -m http.server -d dist 8021 &
    python3 scripts/smoke_site.py http://localhost:8021/
"""

import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8021/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=60_000)
    status = page.locator("#status").text_content()
    print(status)
    assert "Lua 5.3" in status, status
    page.get_by_role("button", name="Hint").click()
    page.wait_for_function("document.querySelector('#turn').textContent.startsWith('Hint')", timeout=60_000)
    print(page.locator("#turn").text_content())
    # play the left-most open column every turn until the game ends (the AI should win quickly)
    for i in range(21):
        if page.evaluate("document.body.dataset.result || ''"):
            break
        moves = page.evaluate("Number(document.body.dataset.aimoves || 0)")
        col = next(c for c in range(1, 8) if page.locator(f"#board .col[data-col='{c}'] .disc").count() < 6)
        page.locator(f"#board .col[data-col='{col}']").click()
        page.wait_for_function(f"Number(document.body.dataset.aimoves || 0) > {moves} || document.body.dataset.result", timeout=60_000)
    result = page.evaluate("document.body.dataset.result")
    print("game over:", result, "|", page.locator("#turn").text_content(), "|", page.locator("#ai-summary").text_content()[:160])
    assert result == "ai", result
    assert page.locator("#board .disc.win").count() >= 4
    page.get_by_role("tab", name="AI vs AI").click()
    page.select_option("#duel-depth", "2")
    page.get_by_role("button", name="Play a game").click()
    page.wait_for_function("Number(document.body.dataset.duels || 0) >= 1", timeout=120_000)
    print(page.locator("#duel-turn").text_content(), "|", page.locator("#duel-tally").text_content())
    page.get_by_role("tab", name="How it works").click()
    page.select_option("#race-depth", "4")
    page.get_by_role("button", name="Race the three searches").click()
    page.wait_for_function("document.body.dataset.race === '1'", timeout=60_000)
    print(page.locator("#race-out").inner_text().replace("\n", " ")[:220])
    page.get_by_text("Measured honestly").wait_for(timeout=5_000)
    assert page.locator("#how-results tr.best").count() == 1
    assert not errors, errors
    browser.close()
print("site works")
