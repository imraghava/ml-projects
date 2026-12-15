"""Records the demo in a real browser. Build and serve the site first:
    npm run build && npx vite preview --port 4173
    python demo/capture_frames.py
"""
import json, os, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = os.environ.get("ARENA_URL", "http://127.0.0.1:4173/")
OUT = Path(__file__).resolve().parent / "frames"

def main():
    shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)
    steps, n = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)
        def snap(caption, hold=1):
            nonlocal n
            pg.wait_for_timeout(150)
            pg.screenshot(path=OUT / f"{n:03d}.jpg", type="jpeg", quality=90)
            steps.append({"frame": n, "caption": caption, "hold": hold}); n += 1
        def scroll_to(sel):
            pg.locator(sel).first.scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0, 120)")

        pg.goto(URL + "?seed=7"); pg.wait_for_selector("text=Round 1 of 10")
        snap("Trust or betray? 10 rounds against a mystery opponent", 6)
        scroll_to("button.trust")
        for i, mv in enumerate("CCDCCCCCCC"):
            pg.click("button.trust" if mv == "C" else "button.betray")
            snap(["You choose each round: trust or betray", "You choose each round: trust or betray", "You betray once and grab 5 points…",
                  "…and the opponent pays you back next round", "Trust again, and trust returns"][min(i, 4)])
        scroll_to(".reveal")
        snap("The reveal: who you were playing against", 6)
        scroll_to("text=The AI's read on you")
        snap("Bayesian AI: which classic strategy do you play like?", 7)

        pg.click("text=🏆 Tournament"); pg.click("text=▶ Run tournament"); pg.wait_for_selector("text=Winner:")
        pg.evaluate("window.scrollTo(0, 260)")
        snap("Axelrod's tournament: nice, retaliating strategies win", 7)
        pg.evaluate("() => { const s = document.getElementById('t-noise'); s.value = '5'; s.dispatchEvent(new Event('input')); }")
        pg.click("text=▶ Run tournament"); pg.wait_for_selector("text=of moves flipped by mistake")
        pg.evaluate("window.scrollTo(0, 260)")
        snap("Add 5% mistakes: scores bunch up, and the betrayer edges ahead", 7)

        pg.click("text=🧬 Evolution"); pg.click("text=▶ Evolve"); pg.wait_for_selector("text=After 200 generations")
        pg.evaluate("window.scrollTo(0, 260)")
        snap("But over 200 generations, forgiveness wins", 8)

        pg.click("text=🤖 AI learns"); pg.select_option("#learn-opponent", "allc"); pg.click("text=▶ Train the AI")
        pg.evaluate("window.scrollTo(0, 230)")
        for _ in range(4):
            pg.wait_for_timeout(110); snap("An AI learns by trial and error...")
        pg.wait_for_timeout(800); pg.evaluate("window.scrollTo(0, 230)")
        snap("...to exploit someone who always trusts", 6)
        pg.select_option("#learn-opponent", "grudger"); pg.click("text=▶ Train the AI")
        pg.wait_for_timeout(900); pg.evaluate("window.scrollTo(0, 230)")
        snap("...and never to betray someone who holds grudges", 7)
        pg.evaluate("window.scrollTo(0, 520)")
        snap("Same AI, different opponent: it learns when trust pays", 7)
        b.close()
    (OUT / "steps.json").write_text(json.dumps(steps, indent=2))
    print("captured", n)

if __name__ == "__main__":
    main()
