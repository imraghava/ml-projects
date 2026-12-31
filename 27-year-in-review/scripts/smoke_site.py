"""Opens the built site in a real browser (Playwright + Chromium): waits for DuckDB-WASM and Pyodide, checks the
dashboard's numbers match the committed data, re-groups the projects in Python, checks an idea, picks liked projects,
runs a SQL query of its own and checks the Results tab.

    python3 -m http.server -d dist 8027 &
    python3 scripts/smoke_site.py http://localhost:8027/
"""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8027/"
ROOT = Path(__file__).resolve().parents[1]
repo = json.loads((ROOT / "data" / "repo.json").read_text())
res = json.loads((ROOT / "reports" / "results.json").read_text())

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(url)
    page.wait_for_selector("body[data-ready]", timeout=180_000)
    print(page.locator("#st-sql").text_content(), "|", page.locator("#st-py").text_content())
    kpis = page.locator("#kpis").inner_text().replace("\n", " ")
    print(kpis)
    lines = sum(sum(x["loc"].values()) for x in repo["projects"])
    assert f"{len(repo['projects'])} projects built" in kpis, kpis
    assert f"{lines:,} lines of code" in kpis, kpis
    assert f"{repo['total_commits']} commits" in kpis, kpis
    assert page.locator(".proj").count() == len(repo["projects"])

    page.get_by_role("tab", name="Clusters").click()
    groups = page.locator(".cl")
    assert groups.count() == res["clustering"]["k_chosen"], groups.count()
    members = sorted(int(x) for c in res["clustering"]["clusters"] for x in c["members"])
    shown = sorted(int(b.get_attribute("data-num")) for b in page.locator(".pj").all())
    assert shown == members
    first = page.locator(".cl").first.locator(".terms span").all_inner_texts()
    assert first == res["clustering"]["clusters"][0]["terms"], (first, res["clustering"]["clusters"][0]["terms"])
    page.locator("#k").fill("5")
    page.wait_for_function("document.body.dataset.k === '5'")
    assert page.locator(".cl").count() == 5
    page.locator(".pj").first.click()
    assert page.locator("#sim tr").count() == 4

    page.get_by_role("tab", name="What next").click()
    assert page.evaluate("document.body.dataset.recs") == "31"
    page.fill("#idea", "Q-learning agents bid against each other in an auction game")
    page.click("#idea-go")
    assert page.evaluate("document.body.dataset.idea") == "agents", page.evaluate("document.body.dataset.idea")
    print(page.locator("#idea-out p").first.inner_text())
    top_gap = page.locator("#rec tr").nth(1).inner_text()
    assert res["test"]["most_novel"][0]["title"] in top_gap, top_gap
    for n in ["12", "20", "24"]:
        page.locator(f".like[data-num='{n}']").click()
    print("liked 12, 20, 24 ->", page.locator("#rec tr").nth(1).inner_text().split("\n")[0])

    page.get_by_role("tab", name="SQL").click()
    runs = int(page.evaluate("document.body.dataset.sqlRuns || 0"))
    page.fill("#sql-text", "SELECT count(*) AS n FROM commits WHERE folder = 'leetcode'")
    page.click("#sql-go")
    page.wait_for_function(f"Number(document.body.dataset.sqlRuns) > {runs}")
    want = sum(1 for c in repo["commits"] if c["folder"] == "leetcode")
    got = page.locator("#sql-out td").first.inner_text()
    assert got == str(want), (got, want)

    page.get_by_role("tab", name="Results").click()
    assert page.locator("#res-test tr").count() == 4
    assert page.locator("#res-rows tr").count() == res["test"]["ideas"] + 1
    assert not errors, errors
    browser.close()
print("site works")
