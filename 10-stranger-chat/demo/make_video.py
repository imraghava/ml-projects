"""Render demo.mp4 / demo.gif for project 10 from reports/metrics.json and the CI-recorded frames."""

import json
import os
import sys
import textwrap

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GREEN, MUTED, PANEL, RED, SKY, W, WHITE, appear, bars_scene, bullets_scene, chips_scene,
    flow_scene, footer, image, main, outro_scene, rrect, stats_scene, text, title_scene,
)

M = json.load(open(os.path.join(HERE, "..", "reports", "metrics.json")))
HELD, CHAT = M["held_out"], M["chat_probe"]
FRAMES = os.path.join(HERE, "frames")
STEPS = json.load(open(os.path.join(FRAMES, "steps.json")))
PHONE_H = 560
SMALL = os.path.join(HERE, "composed")


def phone_png(frame: int, who: str) -> str:
    """The recorded JPEG, resized once to its on-screen size and saved as PNG for cairo."""
    out = os.path.join(SMALL, f"{frame:03d}_{who}.png")
    if not os.path.exists(out):
        os.makedirs(SMALL, exist_ok=True)
        im = Image.open(os.path.join(FRAMES, f"{frame:03d}_{who}.jpg")).convert("RGB")
        im.resize((round(im.width * PHONE_H / im.height), PHONE_H), Image.LANCZOS).save(out)
    return out


TICK = 0.14                 # one typing step
HOLD = 5                    # ticks per unit of "hold" on a step worth reading
SEQ = [s for s in STEPS for _ in range(1 if s["hold"] == 1 else s["hold"] * HOLD)]


def chat_scene(c, t):
    a = appear(t, 0.1)
    text(c, "LIVE DEMO  ·  TWO REAL BROWSERS, RECORDED IN CI", 80, 44, 15, BLUE, a, "bold")
    step = SEQ[min(int(max(0.0, t - 0.5) / TICK), len(SEQ) - 1)]
    for who, x, label in (("a", 110, "Alice · Chicago"), ("b", W - 110 - 287, "Bob · Toronto")):
        path = phone_png(step["frame"], who)
        dw, _ = image(c, path, x, 100, h=PHONE_H, alpha=appear(t, 0.2, 0.4))
        text(c, label, x + dw / 2, 84, 16, SKY, a, "bold", "center")
    # The caption in the middle tells the story of each step.
    rrect(c, 445, 250, 390, 220, 16, PANEL, a)
    lines = textwrap.wrap(step["caption"], 26)
    y0 = 360 - (len(lines) - 1) * 17
    color = RED if any(k in step["caption"] for k in ("blocks", "blocked", "rude")) else WHITE
    for i, line in enumerate(lines):
        text(c, line, W / 2, y0 + i * 34, 23, color, a, "bold", "center")
    footer(c)


chat_duration = 0.5 + TICK * len(SEQ) + 1.0
cmp_rows = [(r["setting"].replace(", labels balanced", "").replace("regularisation", "reg."),
             r["balanced_recall_validation"], GREEN if r["setting"] == M["chosen_setting"] else MUTED)
            for r in M["setting_comparison"]]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 10  ·  C# + ML.NET", "Stranger Chat",
                             ["Two strangers chat in real time, from anywhere,",
                              "and an ML.NET model stops abuse and scams before delivery."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "Random chat attracts the worst messages", [
        ("Insults, harassment and scams reach people instantly", RED),
        ("No human team can read every message in real time", AMBER),
        ("Blocking friendly messages by mistake ruins the chat", AMBER),
        ("Strangers shouldn't swap phone numbers or links", BLUE),
    ], "So: an ML model checks every message, tuned to rarely block friendly ones."), 7),
    ("03_flow", flow_scene("HOW IT WORKS", "Every message, in under a millisecond", [
        ("Browser", "HTML + JavaScript\nSignalR client", WHITE),
        ("Chat hub", "ASP.NET Core SignalR\npairs two strangers", WHITE),
        ("Clean", "drop emoji, links,\ncontact details", WHITE),
        ("ML.NET model", f"Safe / Abusive / Spam\n{M['ms_per_message']} ms per message", AMBER),
        ("Deliver or block", "privacy rules hide\nemails and numbers", GREEN),
    ]), 8),
    ("04_chat", chat_scene, chat_duration),
    ("05_trainers", bars_scene("CHOOSING THE TRAINER", "Four ML.NET settings, compared on a validation set",
                               "Balanced recall: share caught, averaged over Safe, Abusive and Spam",
                               cmp_rows, lambda v: f"{v * 100:.1f}%", 1.0,
                               callout=(f"+{(cmp_rows[2][1] - cmp_rows[0][1]) * 100:.0f} pts",
                                        "L-BFGS vs SDCA,", f"trains in {M['train_seconds']:.0f} s")), 7),
    ("06_results", stats_scene("RESULTS", "Measured on messages it never trained on", [
        (f"{HELD['accuracy'] * 100:.1f}%", f"correct label on\n{HELD['messages']:,} held-out messages", GREEN),
        (f"{CHAT['per_label']['Abusive']['caught'] * 100:.0f}%", "of abusive chat\nmessages blocked", GREEN),
        (f"{round(CHAT['safe_wrongly_blocked'] * 50)} of 50", "friendly chat messages\nblocked by mistake", BLUE),
        (f"{M['ms_per_message']} ms", "to check one\nmessage", AMBER),
    ], f"Honest gap: only {CHAT['per_label']['Spam']['caught'] * 100:.0f}% of modern scams caught. The spam data is from 2011-15."), 8),
    ("07_lessons", bullets_scene("WHAT TESTING TAUGHT ME", "Three problems found and fixed", [
        ("First run caught 18% of abuse: compared 4 trainers, L-BFGS won", AMBER),
        ("The demo blocked 'hey! Toronto': emoji meant 'abuse' in the tweets", RED),
        ("Fix: one cleaning step, shared by training and the live chat", GREEN),
        ("'you' is in half of all insults: added 10,000 real chat messages", BLUE),
    ], f"Block threshold measured, not guessed: {M['block_threshold']:.2f} = at most 2% of friendly messages."), 9),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("C#", BLUE), (".NET 10", BLUE), ("ASP.NET Core", BLUE), ("SignalR", BLUE), ("ML.NET 6", AMBER),
        ("L-BFGS logistic regression", AMBER), ("xUnit · 32 tests", GREEN), ("GitHub Actions", GREEN),
        ("Playwright", GREEN),
    ], ["Built, trained, tested and demo-recorded in CI on every push",
        "No database, no accounts: nothing is stored"]), 7),
    ("09_outro", outro_scene(
        ["cd 10-stranger-chat", "dotnet run --project src/StrangerChat",
         "open http://localhost:5000 in two browser windows"],
        [("Share worldwide: cloudflared tunnel --url http://localhost:5000", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Stranger Chat")
