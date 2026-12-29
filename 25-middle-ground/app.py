"""Middle Ground: two sides, one calm look. People share a disagreement from both sides, readers say which way they
lean, and an AI writes a kind middle-ground read instead of a verdict. Every story is scrubbed of names and contact
details, screened for crisis and harm, and read by a moderator before it goes live. Runs as a Hugging Face Space."""

import html
import os
import re
import threading
import time
from pathlib import Path

import gradio as gr

from middle_ground.examples import EXAMPLES
from middle_ground.perspective import NOTE, generate
from middle_ground.redact import scrub
from middle_ground.safety import screen
from middle_ground.store import CATEGORIES, Store

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("MG_DATA", ROOT / "data"))
DATASET = os.environ.get("MG_DATASET", "")  # a private HF dataset that keeps the log between restarts
ADMINS = {a.strip().lower() for a in os.environ.get("MG_ADMINS", "imraghava").split(",") if a.strip()}
TOKEN = os.environ.get("HF_TOKEN", "").strip()
BLOG = "https://midwaythoughts.com"

scheduler = None
if DATASET and TOKEN:
    from huggingface_hub import CommitScheduler, snapshot_download
    try:
        snapshot_download(DATASET, repo_type="dataset", local_dir=DATA, token=TOKEN, allow_patterns=["*.jsonl"])
    except Exception as e:  # first run: the dataset is empty or new
        print("no earlier data:", e)
    scheduler = CommitScheduler(repo_id=DATASET, repo_type="dataset", folder_path=DATA, every=5, private=True,
                                token=TOKEN, allow_patterns=["*.jsonl"])
STORE = Store(DATA, scheduler)


def write_read(story):
    read, source = generate(story)
    STORE.set_read(story.id, read)
    print(f"read for story {story.number}: {source}")


if not STORE.stories:
    for ex in EXAMPLES:
        STORE.add(example=True, status="live", **ex)
threading.Thread(target=lambda: [write_read(s) for s in STORE.live() if not s.read], daemon=True).start()

# ---------------------------------------------------------------------------------------------------- rendering
CSS = """
.gradio-container{max-width:860px!important;margin:auto}
.mg-hero h1{font-size:30px;margin:6px 0 2px} .mg-hero p{color:#5b6475;margin:0 0 6px;font-size:16px}
.mg-card{border:1px solid #e3e6ee;border-radius:16px;padding:18px 20px;background:#fff}
.mg-tags{font-size:12px;color:#6b7280;letter-spacing:.04em;text-transform:uppercase;margin-bottom:6px}
.mg-tag{display:inline-block;background:#eef6f1;color:#1d6b45;border-radius:999px;padding:2px 10px;margin-right:6px;font-weight:700}
.mg-ex{background:#fff4e5;color:#8a5300}
.mg-card h2{font-size:22px;margin:4px 0 12px;line-height:1.3}
.mg-side{border-left:4px solid #2f7d5b;padding:4px 0 4px 12px;margin:10px 0}
.mg-side.other{border-color:#5867c2} .mg-side b{display:block;font-size:13px;color:#4b5563;margin-bottom:2px}
.mg-q{font-weight:700;margin-top:12px}
.mg-bar{display:flex;align-items:center;gap:10px;margin:6px 0;font-size:14px}
.mg-bar span:first-child{width:200px} .mg-bar div{height:14px;border-radius:7px}
.mg-read{background:#f6f8fb;border-radius:14px;padding:12px 16px;margin-top:12px}
.mg-note{font-size:12px;color:#6b7280}
.mg-care{background:#fff7ed;border:1px solid #f5c58a;border-radius:12px;padding:12px 14px}
"""
COLORS = {"teller": "#2f7d5b", "both": "#c08a1a", "other": "#5867c2"}
LABELS = {"teller": "I lean toward the teller", "both": "I see both sides", "other": "I lean toward the other person"}


def esc(t):
    return html.escape(t).replace("\n", "<br>")


def md_bold(t):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(t)).replace("_This is", "<i>This is").replace("advice._", "advice.</i>")


def card(s):
    if s is None:
        return "<div class='mg-card'>No stories yet. Be the first to share one.</div>"
    ex = "<span class='mg-tag mg-ex'>Example story</span>" if s.example else ""
    return (f"<div class='mg-card'><div class='mg-tags'><span class='mg-tag'>{esc(s.category)}</span>{ex}{f'Story {s.number}' if s.number else 'Preview'}</div>"
            f"<h2>{esc(s.title)}</h2>"
            f"<div class='mg-side'><b>The teller's view</b>{esc(s.teller)}</div>"
            f"<div class='mg-side other'><b>The other person's view, as the teller tells it</b>{esc(s.other)}</div>"
            f"<div class='mg-q'>{esc(s.question)}</div></div>")


def results(s):
    sh, n = s.shares(), s.total()
    bars = "".join(f"<div class='mg-bar'><span>{LABELS[k]}</span><div style='width:{max(sh[k], 1) * 3}px;background:{COLORS[k]}'></div>"
                   f"<b>{sh[k]}%</b></div>" for k in ("teller", "both", "other"))
    read = s.read or "The middle-ground read is being written. Check back in a minute."
    return (f"<div class='mg-card'><b>How readers leaned</b> <span class='mg-note'>({n} reader{'s' if n != 1 else ''})</span>{bars}"
            f"<div class='mg-read'><b>The middle-ground read</b><br>{md_bold(read)}<p class='mg-note'>{md_bold(NOTE)}</p></div></div>")


# ---------------------------------------------------------------------------------------------------- reading
def show(i, leaned):
    live = STORE.live()
    if not live:
        return card(None), "", 0, gr.update(visible=False)
    i %= len(live)
    s = live[i]
    done = s.id in (leaned or [])
    return card(s), results(s) if done else "", i, gr.update(visible=not done)


def lean(which, i, leaned):
    live = STORE.live()
    if not live:
        return card(None), "", i, gr.update(visible=False), leaned
    s = live[i % len(live)]
    leaned = list(leaned or [])
    if s.id not in leaned:
        STORE.lean(s.id, which)
        leaned.append(s.id)
    c, r, i, vis = show(i, leaned)
    return c, r, i, vis, leaned


# ---------------------------------------------------------------------------------------------------- sharing
SENT = {}  # ip -> times of recent sends


def preview(adult, category, title, teller, other, question):
    if not adult:
        return gr.update(value="Middle Ground is for adults: please confirm you're 18 or older.", visible=True), gr.update(visible=False)
    check = screen(teller or "", other or "")
    if not check.ok:
        box = f"<div class='mg-care'>{md_bold(check.message)}</div>"
        return gr.update(value=box, visible=True), gr.update(visible=False)
    t, f1 = scrub(title or "")
    a, f2 = scrub(teller)
    b, f3 = scrub(other)
    q, f4 = scrub(question or "Which way do you lean?")
    found = sorted(set(f1 + f2 + f3 + f4))
    note = (f"We took out: {', '.join(found)}. Check it still reads well." if found else "Nothing identifying was found, but please check.")
    from middle_ground.store import Story
    s = Story("preview", 0, category or "Other", t or "Untitled", a, b, q)
    return gr.update(value=f"<p class='mg-note'>{note} This is exactly what readers will see.</p>{card(s)}", visible=True), gr.update(visible=True)


def send(adult, category, title, teller, other, question, request: gr.Request):
    if not adult or not screen(teller or "", other or "").ok:
        return "Please use Preview first.", gr.update(visible=False)
    ip = getattr(getattr(request, "client", None), "host", "?") if request else "?"
    now = time.time()
    SENT[ip] = [t for t in SENT.get(ip, []) if now - t < 3600]
    if len(SENT[ip]) >= 3:
        return "You've shared three stories this hour. Please come back later.", gr.update(visible=False)
    SENT[ip].append(now)
    STORE.add(category or "Other", scrub(title or "Untitled")[0], scrub(teller)[0], scrub(other)[0],
              scrub(question or "Which way do you lean?")[0])
    return ("Thank you. Your story is waiting for a moderator, who reads every story before it goes live "
            "(usually within a day). It will appear without your name."), gr.update(visible=False)


# ---------------------------------------------------------------------------------------------------- moderating
ON_SPACE = bool(os.environ.get("SPACE_ID"))


def is_admin(profile):
    if not ON_SPACE and os.environ.get("MG_LOCAL_ADMIN"):  # local testing only; on the Space you must sign in
        return True
    return profile is not None and (profile.username or "").lower() in ADMINS


def queue(profile: gr.OAuthProfile | None):
    if not is_admin(profile):
        return "Sign in with Hugging Face as a moderator to see waiting stories.", gr.update(choices=[], value=None)
    w = STORE.waiting()
    rows = "".join(f"<hr>{card(s)}" for s in w) or "<p>No stories waiting.</p>"
    return f"<p>{len(w)} waiting.</p>{rows}", gr.update(choices=[(f"Story {s.number}: {s.title}", s.id) for s in w], value=None)


def decide(sid, action, profile: gr.OAuthProfile | None):
    if not is_admin(profile) or not sid or sid not in STORE.stories:
        return queue(profile)
    if action == "live":
        STORE.set_status(sid, "live")
        threading.Thread(target=write_read, args=(STORE.stories[sid],), daemon=True).start()
    else:
        STORE.set_status(sid, "kept_back")
    return queue(profile)


PRIVACY = f"""
### Privacy and care

**What we keep.** The story you write, its category, title and question, and the leans readers give. We don't ask
for or keep your name, email address or account. Before your story is stored, we automatically take out email
addresses, phone numbers, links, social handles, street addresses, long numbers and anything that looks like a
person's name, and you see the result before you send it.

**Who reads it.** A moderator reads every story before it goes live and can edit out anything identifying or keep a
story back. Live stories are public. Your IP address is used only in memory, for an hourly limit on sharing, and is
not stored.

**The middle-ground read** is written by an open AI model (Qwen2.5-7B-Instruct, run through Hugging Face). It is a
reflection to help people see both sides, not therapy, counselling, legal or medical advice. It is checked so it
never names a "winner" or labels anyone.

**When a vote is the wrong tool.** Stories about someone being hurt, threatened or controlled, or about self-harm,
are not published. If that's you, please reach out: in the US call or text **988** (Suicide & Crisis Lifeline) or
call the National Domestic Violence Hotline at **1-800-799-7233**; elsewhere, **findahelpline.com** lists free local
services. In immediate danger, call your local emergency number.

**Ground rules.** Adults only (18+). Write about your own situation. Leave out names, places and details that
could identify anyone. No slurs. Be as fair to the other person as you'd want them to be to you.

**Removal.** If you see your own story and want it taken down, contact us through [{BLOG}]({BLOG}).
"""

with gr.Blocks(title="Middle Ground: two sides, one calm look") as demo:
    gr.HTML("<div class='mg-hero'><h1>⚖️ Middle Ground</h1><p>Two sides. One calm look. Read a disagreement told "
            "from both sides, say which way you lean, then read a kind middle-ground take.</p></div>")
    leaned = gr.BrowserState([], storage_key="mg_leaned")
    idx = gr.State(0)
    with gr.Tab("Read a story"):
        story_html = gr.HTML()
        with gr.Row(visible=True) as lean_row:
            b1 = gr.Button(LABELS["teller"], variant="primary")
            b2 = gr.Button(LABELS["both"])
            b3 = gr.Button(LABELS["other"], variant="primary")
        result_html = gr.HTML()
        with gr.Row():
            prev_b = gr.Button("← Previous story", size="sm")
            next_b = gr.Button("Next story →", size="sm")
    with gr.Tab("Share yours"):
        gr.Markdown("Tell your side **and the other person's side, as fairly as you can**. Writing their view "
                    "honestly is often where the clarity starts. No names, please.")
        adult = gr.Checkbox(label="I'm 18 or older, this is my own situation, and I've left out names and places")
        category = gr.Dropdown(CATEGORIES, value="Family", label="What is it about?")
        title = gr.Textbox(label="A one-line title", max_length=120, placeholder="My sister keeps borrowing my car")
        teller = gr.Textbox(label="Your view", lines=6, max_length=2500)
        other = gr.Textbox(label="Their view, as fairly as you can put it", lines=4, max_length=1500)
        question = gr.Textbox(label="Your question for readers", max_length=160, placeholder="Was I fair to say no?")
        preview_b = gr.Button("Preview", variant="primary")
        preview_html = gr.HTML(visible=False)
        send_b = gr.Button("Send for a moderator to read", variant="primary", visible=False)
        sent_md = gr.Markdown()
    with gr.Tab("Moderate"):
        if ON_SPACE:
            gr.LoginButton()
        refresh = gr.Button("Show waiting stories")
        queue_html = gr.HTML()
        pick = gr.Dropdown(label="Story", choices=[])
        with gr.Row():
            ok_b = gr.Button("Let it go live", variant="primary")
            no_b = gr.Button("Keep it back", variant="stop")
    with gr.Tab("Privacy and care"):
        gr.Markdown(PRIVACY)
    gr.HTML(f"<p class='mg-note'>Part of <a href='{BLOG}' target='_blank'>MidwayThoughts</a>. Stories are shared "
            "anonymously; example stories are written by the editors.</p>")

    outs = [story_html, result_html, idx, lean_row]
    demo.load(show, [idx, leaned], outs)
    for btn, which in [(b1, "teller"), (b2, "both"), (b3, "other")]:
        btn.click(lambda i, l, w=which: lean(w, i, l), [idx, leaned], outs + [leaned])
    next_b.click(lambda i, l: show(i + 1, l), [idx, leaned], outs)
    prev_b.click(lambda i, l: show(i - 1, l), [idx, leaned], outs)
    form = [adult, category, title, teller, other, question]
    preview_b.click(preview, form, [preview_html, send_b])
    send_b.click(send, form, [sent_md, send_b])
    refresh.click(queue, None, [queue_html, pick])

    def _ok(sid, profile: gr.OAuthProfile | None):
        return decide(sid, "live", profile)

    def _no(sid, profile: gr.OAuthProfile | None):
        return decide(sid, "kept_back", profile)

    ok_b.click(_ok, [pick], [queue_html, pick])
    no_b.click(_no, [pick], [queue_html, pick])

if __name__ == "__main__":
    demo.launch(css=CSS, theme=gr.themes.Soft(primary_hue="emerald"))
