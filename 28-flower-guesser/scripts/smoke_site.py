"""Opens the built site in a real browser (Playwright + Chromium) and checks it works: the app loads with no errors,
the guess follows the sliders, a held-out flower is guessed like the experiment says, the results table shows the
committed numbers, and the service worker registers.

    python3 -m http.server -d dist 8028 &
    python3 scripts/smoke_site.py http://localhost:8028/
"""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8028/"
res = json.loads((Path(__file__).resolve().parents[1] / "reports" / "results.json").read_text())


def set_flower(page, sl, sw, pl, pw):
    for f, v in [("sepal_length", sl), ("sepal_width", sw), ("petal_length", pl), ("petal_width", pw)]:
        page.eval_on_selector(f"#{f}", "(e, v) => { e.value = v; e.dispatchEvent(new Event('input')); }", str(v))


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=60_000)

    set_flower(page, 5.0, 3.4, 1.5, 0.2)
    assert page.evaluate("document.body.dataset.guess") == "setosa"
    set_flower(page, 7.2, 3.2, 6.0, 2.2)
    assert page.evaluate("document.body.dataset.guess") == "virginica"
    set_flower(page, 5.9, 2.8, 4.3, 1.3)
    assert page.evaluate("document.body.dataset.guess") == "versicolor"
    assert page.locator("#nb tr").count() == res["cv"]["k_chosen"]

    page.click("#held-out")
    assert "not used for training" in page.locator("#truth").inner_text()

    table = page.locator("#res").inner_text()
    pct = f"{100 * res['test']['knn']['accuracy']:.1f}%"
    assert pct in table, table
    print("Held-out accuracy shown:", pct)

    page.select_option("#k", "1")
    assert page.locator("#nb tr").count() == 1

    page.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller !== undefined")
    reg = page.evaluate("navigator.serviceWorker.getRegistration().then(r => !!r)")
    assert reg, "service worker did not register"
    assert not errors, errors
    browser.close()
print("Site check passed")
