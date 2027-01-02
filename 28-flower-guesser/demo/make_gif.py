"""Records demo.gif in a real browser (Playwright + Chromium) from the built site. Serve it first (clone the
site-flower-guesser branch, or npm run build), then:

    python3 -m http.server -d dist 8028 &
    python3 demo/make_gif.py
"""

import os
import shutil
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("FG_URL", "http://127.0.0.1:8028/")
HERE = Path(__file__).resolve().parent
FRAMES = HERE / "frames"

# Slider moves: from a small setosa, across versicolor, to a big virginica, then back to the tricky border.
PATH = [
    (5.0, 3.4, 1.4, 0.2), (5.4, 3.2, 2.2, 0.5), (5.7, 3.0, 3.2, 0.9), (5.9, 2.9, 4.0, 1.2), (6.1, 2.9, 4.5, 1.4),
    (6.4, 3.0, 5.2, 1.8), (6.8, 3.1, 5.8, 2.1), (7.2, 3.2, 6.2, 2.3), (6.5, 3.0, 5.2, 1.7), (6.2, 2.8, 4.9, 1.6),
]
FEATURES = ["sepal_length", "sepal_width", "petal_length", "petal_width"]


def main():
    shutil.rmtree(FRAMES, ignore_errors=True)
    FRAMES.mkdir(parents=True)
    n = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1120, "height": 800})
        pg.goto(URL)
        pg.wait_for_selector("body[data-ready]", timeout=60_000)

        def snap(times=1):
            nonlocal n
            pg.wait_for_timeout(120)
            path = FRAMES / f"{n:03d}.png"
            pg.screenshot(path=path, clip={"x": 0, "y": 0, "width": 1120, "height": 800})
            n += 1
            for _ in range(times - 1):
                shutil.copy(path, FRAMES / f"{n:03d}.png")
                n += 1

        snap(6)
        prev = PATH[0]
        for target in PATH[1:]:
            for s in range(1, 4):  # three in-between steps per move, so the sliders glide
                v = [a + (c - a) * s / 3 for a, c in zip(prev, target)]
                for f, x in zip(FEATURES, v):
                    pg.eval_on_selector(f"#{f}", "(e, v) => { e.value = v; e.dispatchEvent(new Event('input')); }",
                                        f"{x:.1f}")
                snap()
            snap(2)
            prev = target
        snap(4)
        for _ in range(3):
            pg.click("#held-out")
            snap(6)
        pg.evaluate("document.querySelector('#results').scrollIntoView({block: 'center'})")
        snap(10)
        b.close()

    out = HERE / "demo.gif"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", "4", "-i", str(FRAMES / "%03d.png"),
        "-vf", "scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
        "-loop", "0", str(out),
    ], check=True)
    print(f"{out} ({n} frames, {out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
