"""Opens the running app in Chromium: the evidence image, a file scan and the results tab.

    python3 scripts/smoke_site.py http://127.0.0.1:5000/
"""
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000/"
sample = Path(tempfile.mkdtemp()) / "notes.txt"
sample.write_text("Chain of custody notes. Evidence item 4, laptop hard drive, imaged with a write blocker.\n" * 120)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_selector("body[data-ready]", timeout=120_000)
    pg.wait_for_function("Number(document.body.dataset.evidence || -1) >= 0", timeout=60_000)
    print("evidence:", pg.locator("#ev-score").text_content())
    pg.get_by_role("tab", name="Scan your own file").click()
    pg.set_input_files("#file", str(sample))
    pg.wait_for_function("Number(document.body.dataset.scanned || 0) > 0", timeout=60_000)
    print("scan:", pg.locator("#scan-summary h3").text_content())
    pg.get_by_role("tab", name="Results").click()
    pg.wait_for_function("document.body.dataset.results === '1'", timeout=20_000)
    print("results:", pg.locator("#results .bars").inner_text().replace("\n", " ")[:200])
    assert not errors, errors
    b.close()
print("site works")
