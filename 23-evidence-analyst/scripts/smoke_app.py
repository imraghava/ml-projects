"""Opens the running Gradio app in Chromium, asks one answerable and one unanswerable question, checks the verifier
table and the audit chain.     python3 scripts/smoke_app.py http://127.0.0.1:7860/ [--load-only]"""
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7860/"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto(url, timeout=180_000)
    pg.wait_for_selector("#question textarea", timeout=180_000)
    print(pg.title())
    if "--load-only" not in sys.argv:
        for i, question in enumerate(["What is the serial number of the USB drive used on WS-ENG-114?",
                                      "What password did Dana Okafor use to log on to WS-ENG-114?"]):
            pg.fill("#question textarea", question)
            pg.click("#ask")
            pg.wait_for_function(f"document.querySelectorAll('#audit tbody tr').length >= {i + 1} && document.querySelector('#answer').innerText.length > 0", timeout=300_000)
            print("Q:", question, "->", pg.inner_text("#answer")[:160].replace("\n", " "))
        pg.get_by_role("tab", name="Audit log").click()
        pg.click("#verify")
        pg.wait_for_function("document.querySelector('#chain').innerText.includes('verified')", timeout=30_000)
        print(pg.inner_text("#chain"))
    b.close()
print("app works")
