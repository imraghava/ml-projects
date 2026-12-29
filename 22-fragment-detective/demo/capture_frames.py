"""Records the demo frames in a real browser from the running app (CI runs this; the app needs .NET).

    python3 demo/capture_frames.py http://127.0.0.1:5000/
"""
import io
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000/"
OUT = Path(__file__).resolve().parent / "frames"
ROOT = Path(__file__).resolve().parents[1]


def sample_docx() -> Path:
    """A small Word-style document (a ZIP of XML parts), the kind of file a mixed result is interesting for."""
    p = Path(tempfile.mkdtemp()) / "case-notes.docx"
    text = (ROOT / "README.md").read_text() if (ROOT / "README.md").exists() else "case notes " * 4000
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<?xml version=\"1.0\"?><Types/>")
        z.writestr("word/document.xml", "<?xml version=\"1.0\"?><w:document><w:body>" + "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in text.splitlines()) + "</w:body></w:document>")
        z.writestr("word/media/photo.bmp", bytes(range(256)) * 400)
    return p


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)

        def snap(caption, hold=1, name=None, wait=450):
            pg.wait_for_timeout(wait)
            pg.screenshot(path=OUT / f"{len(steps):03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": len(steps), "caption": caption, "hold": hold, "name": name})

        def to(sel, block="start"):
            pg.evaluate("([s, b]) => document.querySelector(s).scrollIntoView({block: b})", [sel, block])
            pg.wait_for_timeout(350)

        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=120_000)
        pg.wait_for_function("Number(document.body.dataset.evidence || -1) >= 0", timeout=60_000)
        snap("Blocks left on a disk after files are deleted", 4, "start")
        to("#ev-run", "start")
        snap("Top: what each block really is. Bottom: the model's guess", 5, "evidence")
        right = pg.evaluate("Number(document.body.dataset.evidence)")
        pairs = pg.locator("#ev-map .pair")
        wrong_idx = pg.evaluate("[...document.querySelectorAll('#ev-map .pair')].findIndex(p => p.querySelector('.wrong'))")
        pairs.nth(3).click()
        to("#ev-map", "start")
        snap("Tap a block: the model's top three guesses", 5, "detail_right")
        if wrong_idx >= 0:
            pairs.nth(wrong_idx).click()
            snap("Its mistakes are honest ones: look-alike formats", 5, "detail_wrong")
        to("#ev-score", "center")
        snap("The model vs a magic-number check, on unseen blocks", 5, "score")
        pg.get_by_role("tab", name="Scan your own file").click()
        pg.evaluate("window.scrollTo(0, 0)")
        snap("Or scan your own file, block by block", 3, "scan0", wait=300)
        pg.set_input_files("#file", str(sample_docx()))
        pg.wait_for_function("Number(document.body.dataset.scanned || 0) > 0", timeout=60_000)
        to("#scan-summary", "start")
        snap("A Word file is a ZIP holding XML and an image", 6, "scan")
        pg.locator("#scan-map .blk").nth(2).click()
        to("#scan-map", "start")
        snap("Every block identified on its own, no header needed", 5, "scan_detail")
        pg.get_by_role("tab", name="Results").click()
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_function("document.body.dataset.results === '1'", timeout=20_000)
        snap("Measured on files the model never saw", 7, "results")
        to("#results .card:nth-child(2)", "start")
        snap("Per file type: what it gets right and confuses", 6, "per_type")
        to("#results .cm", "start")
        snap("Compressed formats are the hard ones", 6, "confusion")
        b.close()
    (OUT / "steps.json").write_text(json.dumps({"evidence_right": right, "steps": steps}, indent=2))
    print("captured", len(steps))


if __name__ == "__main__":
    main()
