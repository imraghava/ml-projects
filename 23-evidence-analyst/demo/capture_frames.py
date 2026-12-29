"""Records the demo frames from the running Gradio app (CI runs this with the real model).

    python3 demo/capture_frames.py http://127.0.0.1:7860/
"""
import json
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7860/"
OUT = Path(__file__).resolve().parent / "frames"
QUESTIONS = [
    ("Which three files were copied to the USB drive?", "Ask about the case: the answer cites its evidence"),
    ("Give the sequence of Dana Okafor's actions between 23:03 and 23:41 on April 15.", "A timeline, every step cited"),
    ("In which country is the IP address 185.220.101.47 located?", "Not in the evidence? It says so"),
]


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None, wait=500):
            pg.wait_for_timeout(wait)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        pg.goto(URL, timeout=180_000)
        pg.wait_for_selector("#question textarea", timeout=180_000)
        snap("A forensic case file, and an LLM that must cite it", 4, "start")
        for i, (question, caption) in enumerate(QUESTIONS):
            pg.fill("#question textarea", question)
            snap(caption, 2, f"q{i}", wait=300)
            pg.click("#ask")
            pg.wait_for_function(f"document.querySelectorAll('#audit tbody tr').length >= {i + 1}", timeout=300_000)
            pg.evaluate("window.scrollTo(0, 0)")
            snap(caption, 4, f"a{i}")
            pg.locator("#report").scroll_into_view_if_needed()
            snap("The verifier checks every detail against the cited evidence", 5, f"r{i}")
        pg.get_by_role("tab", name="Audit log").click()
        pg.click("#verify")
        pg.wait_for_function("document.querySelector('#chain').innerText.length > 0", timeout=30_000)
        snap("Every answer goes into a hash-chained audit log", 6, "audit")
        pg.get_by_role("tab", name="Case file").click()
        snap("The full case file: 77 evidence items, each with a SHA-256", 4, "case")
        pg.get_by_role("tab", name="Results").click()
        snap("Measured on 45 held-out questions", 7, "results")
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
