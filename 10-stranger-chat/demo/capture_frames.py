"""Records the demo: two real browsers (Alice and Bob) chat through the running app.

After each step both screens are captured side by side, so the video shows exactly what
each person saw. Start the app first, then:

    pip install playwright && python -m playwright install chromium
    python demo/capture_frames.py            # writes demo/frames/*.jpg + steps.json
"""

import json
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("CHAT_URL", "http://127.0.0.1:5000")
OUT = Path(__file__).resolve().parent / "frames"
PHONE = {"width": 390, "height": 760}


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    steps, n = [], 0

    with sync_playwright() as p:
        browser = p.chromium.launch()
        alice = browser.new_context(viewport=PHONE, device_scale_factor=2).new_page()
        bob = browser.new_context(viewport=PHONE, device_scale_factor=2).new_page()

        def snap(caption: str, hold: int = 1) -> None:
            nonlocal n
            alice.wait_for_timeout(250)          # let SignalR deliver to the other screen
            for who, page in (("a", alice), ("b", bob)):
                page.screenshot(path=OUT / f"{n:03d}_{who}.jpg", type="jpeg", quality=92)
            steps.append({"frame": n, "caption": caption, "hold": hold})
            n += 1

        def type_and_send(page, text: str, caption: str, every: int = 4) -> None:
            box = page.locator("#text")
            for i in range(0, len(text), every):
                box.press_sequentially(text[i:i + every])
                snap(caption)
            page.locator("#send").click()
            snap(caption, hold=4)

        for page in (alice, bob):
            page.goto(URL)
            page.wait_for_selector("#online-welcome:has-text('online')")
        snap("Two people open the app: no sign-up, nothing saved", hold=6)

        alice.locator("#adult").check()
        alice.locator("#start").click()
        alice.wait_for_selector(".system")
        snap("Alice taps Start and waits in line", hold=5)

        bob.locator("#adult").check()
        bob.locator("#start").click()
        alice.wait_for_selector("#status.live")
        snap("Bob joins: the server pairs them instantly", hold=6)

        type_and_send(alice, "hi! where are you from? 👋", "Alice says hi. Bob sees 'typing…' live")
        type_and_send(bob, "hey! I'm from Toronto 🇨🇦 what about you?", "Messages arrive in real time over WebSockets (SignalR)")
        type_and_send(alice, "Chicago! what are you up to today?", "A normal, friendly chat")

        type_and_send(bob, "shut up you stupid idiot", "Bob turns rude: the ML.NET model blocks it. Alice never sees it")
        snap("The model scores every message before delivery", hold=8)

        type_and_send(bob, "Congrats! You won a $1000 gift card, click here to claim your prize",
                      "A scam message: blocked as spam", every=8)
        snap("Only the sender sees why it was blocked", hold=6)

        type_and_send(alice, "nice chatting! my email is alice.chi@example.com", "Emails, phone numbers and links are hidden by simple rules")

        bob.locator("#next").click()
        alice.wait_for_selector("text=The stranger has left the chat.")
        snap("Bob taps Next: Alice is told, and can start a new chat", hold=8)

        browser.close()

    (OUT / "steps.json").write_text(json.dumps(steps, indent=2, ensure_ascii=False))
    print(f"captured {n} steps into {OUT}")


if __name__ == "__main__":
    main()
