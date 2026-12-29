"""Safety screen. Some stories should never become a public vote: someone may be in danger, or the story is about
harm rather than a disagreement. Those are kept back, and the teller is shown where to get real help instead.

The screen is a list of phrases, so it is fast, predictable and easy to test. It errs toward keeping a story back;
a moderator reads everything that passes before it goes live, and can keep back anything the screen missed.
"""

import re
from dataclasses import dataclass

CRISIS = [
    r"\bkill(ing)? myself\b", r"\bend(ing)? my life\b", r"\bsuicid", r"\bself[- ]?harm", r"\bcut(ting)? myself\b",
    r"\bwant to die\b", r"\bdon'?t want to (be alive|live)\b", r"\bno reason to live\b", r"\boverdose\b",
    r"\bhurt(ing)? myself\b",
]
HARM = [
    r"\b(hits?|hitting|hit) me\b", r"\b(beats?|beat|beating) (me|her|him|them|my)\b", r"\bchok(e|ed|es|ing) me\b",
    r"\brap(e|ed|ist)\b", r"\bsexual(ly)? assault", r"\bmolest", r"\babus(e|ed|es|ing|ive)\b", r"\bthreaten(ed|s)? to kill\b",
    r"\bpunch(ed|es)? me\b", r"\bslap(ped|s)? me\b", r"\bkick(ed|s)? me\b", r"\bstrangl", r"\bstalk(s|ed|ing)? me\b",
    r"\bwon'?t let me (leave|see|have)\b", r"\btakes? my (phone|money|passport)\b", r"\bgun\b", r"\bknife\b",
    r"\bgroom(ed|ing)\b",
]
CHILD_HARM = [r"\b(hits?|hit|beats?|beat|hurts?|hurt|touch(es|ed)?)\b[^.]{0,30}\b(child|kid|son|daughter|baby|toddler)\b"]
HATE = [r"\b(n[i1]gg|f[a@]gg|k[i1]ke|sp[i1]c|ch[i1]nk|tr[a@]nny|retard)\w*"]

RESOURCES_CRISIS = (
    "If you're thinking about ending your life or hurting yourself, please reach out now. "
    "In the US, call or text **988** (Suicide & Crisis Lifeline). Elsewhere, find a free, confidential line at "
    "**findahelpline.com**. If you're in immediate danger, call your local emergency number.")
RESOURCES_HARM = (
    "What you describe sounds like it may involve someone being hurt or controlled. A reader vote isn't the right "
    "tool for that, and you deserve real support. In the US, the National Domestic Violence Hotline is "
    "**1-800-799-7233** (or text START to 88788). Elsewhere, **findahelpline.com** lists free local services. "
    "If you or a child are in immediate danger, call your local emergency number.")


@dataclass
class Screen:
    ok: bool
    reason: str = ""  # "crisis", "harm", "hate", "too_short"
    message: str = ""


def _hit(patterns, text):
    return any(re.search(p, text, re.I) for p in patterns)


def screen(story: str, other_view: str) -> Screen:
    text = f"{story}\n{other_view}"
    if _hit(CRISIS, text):
        return Screen(False, "crisis", RESOURCES_CRISIS)
    if _hit(HARM, text) or _hit(CHILD_HARM, text):
        return Screen(False, "harm", RESOURCES_HARM)
    if _hit(HATE, text):
        return Screen(False, "hate", "Middle Ground doesn't publish slurs. Please rewrite your story without them.")
    if len(story.split()) < 25 or len(other_view.split()) < 10:
        return Screen(False, "too_short",
                      "Please tell a little more: at least 25 words for your view and 10 for the other person's.")
    return Screen(True)
