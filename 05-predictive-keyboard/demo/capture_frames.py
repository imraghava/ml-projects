"""Record UI frames for the video: serve web/ on :8000 (python -m http.server -d web 8000), then run from the project root."""
import asyncio
from playwright.async_api import async_playwright
SENTENCE = "you can declare the path parameter as a query parameter in the path operation function"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1100, "height": 900})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await pg.wait_for_function("window.__kb !== undefined")
        await pg.click("#text")
        taps = letters = 0
        card = pg.locator(".card").first
        frame = [0]
        async def snap():
            await card.screenshot(path=f"demo/frames/{frame[0]:03d}.png"); frame[0] += 1
        await snap()
        for word in SENTENCE.split():
            for j in range(len(word) + 1):
                chips = await pg.eval_on_selector_all(".chip", "els => els.map(e => e.textContent.slice(1))")
                if word in chips:
                    await pg.keyboard.press(str(chips.index(word) + 1)); taps += 1; await snap(); break
                if j == len(word):
                    await pg.keyboard.type(" "); letters += 1; await snap(); break
                await pg.keyboard.type(word[j]); letters += 1; await snap()
        await pg.keyboard.type("de")
        await pg.wait_for_timeout(200)
        print("text:", await pg.input_value("#text"))
        print("chips now:", await pg.eval_on_selector_all(".chip", "els => els.map(e => e.textContent)"))
        print("live:", await pg.inner_text(".live"), "| taps", taps, "letters", letters)
        await pg.screenshot(path="docs/web-keyboard.png", full_page=True)
        print("errors:", errs)
        await b.close()
asyncio.run(main())
