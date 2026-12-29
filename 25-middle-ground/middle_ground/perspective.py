"""The middle-ground read: a calm, kind look at both views, written by an open language model.

It never says who is right. It names what each person may be feeling and needing, where they already agree, and one
small step either could take. It is checked before it is shown: a read that hands out a verdict, a diagnosis or a
label ("narcissist", "toxic") is thrown away and replaced by a plain, honest template. A read is written once per
story, when a moderator lets the story go live, and then stored.
"""

import os
import re

MODEL = os.environ.get("MG_MODEL", "Qwen/Qwen2.5-7B-Instruct")
NOTE = "_This is a reflection written by an AI, not therapy or professional advice._"

SYSTEM = """You are a calm, warm mediator writing for a blog called Middle Ground. Two people disagree. You will read
the teller's view and the teller's best account of the other person's view. Write a short "middle-ground read" in
plain, kind English, under 170 words, with exactly these four headings in bold:

**What the teller may be feeling**
**What the other person may be feeling**
**Where they already agree**
**One small step**

Rules: never say who is right or wrong, never take a side, never score or rank them. Never diagnose or label anyone
(no "narcissist", "toxic", "gaslighting", "manipulative", "abusive", no mental-health terms). Do not invent facts
beyond the story. Speak about needs and feelings with "may" and "might". The small step must be concrete, gentle and
something either person could do this week. No greeting, no sign-off."""

BANNED = [r"\bnarcissis", r"\btoxic\b", r"\bgaslight", r"\bmanipulat", r"\babus", r"\bsociopath", r"\bpsychopath",
          r"\bbipolar\b", r"\bborderline\b", r"\byou(?:'re| are) (?:right|wrong)\b", r"\bthe teller is (?:right|wrong)\b",
          r"\bthe other person is (?:right|wrong)\b", r"\bin the wrong\b", r"\bat fault\b", r"\bwins?\b"]
HEADINGS = ["What the teller may be feeling", "What the other person may be feeling", "Where they already agree",
            "One small step"]


def acceptable(read: str) -> bool:
    if not read or len(read.split()) < 40 or len(read.split()) > 260:
        return False
    if any(re.search(p, read, re.I) for p in BANNED):
        return False
    return all(h.lower() in read.lower() for h in HEADINGS)


def fallback(story) -> str:
    return (
        "**What the teller may be feeling**\nPossibly stretched, unseen, or unsure whether it's fair to ask for more.\n\n"
        "**What the other person may be feeling**\nPossibly that their own needs or reasons aren't being heard, or "
        "that the request came as a surprise.\n\n"
        "**Where they already agree**\nBoth care enough about this relationship to be upset about it.\n\n"
        "**One small step**\nEach could finish this sentence for the other, out loud, before anything else is "
        "decided: \"What I think matters most to you here is…\"")


def generate(story, client=None) -> tuple[str, str]:
    """Returns (read, source). source is the model name, or "template" when the model is unavailable or its read
    failed the checks."""
    user = (f"Category: {story.category}\nTitle: {story.title}\n\nThe teller's view:\n{story.teller}\n\n"
            f"The other person's view (as the teller tells it):\n{story.other}\n\nThe teller asks: {story.question}")
    if client is None:
        token = os.environ.get("HF_TOKEN", "").strip()
        if not token:
            return fallback(story), "template"
        try:
            from huggingface_hub import InferenceClient
            client = InferenceClient(model=MODEL, token=token, timeout=60)
        except Exception:
            return fallback(story), "template"
    try:
        out = client.chat_completion(messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                                     max_tokens=420, temperature=0.3)
        read = out.choices[0].message.content.strip()
    except Exception:
        return fallback(story), "template"
    return (read, MODEL) if acceptable(read) else (fallback(story), "template")
