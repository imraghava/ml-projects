"""Privacy scrub: takes out what could identify a real person before a story is stored or shown.

It removes email addresses, phone numbers, links, social handles, street addresses, money account numbers and
capitalised names, replacing each with a plain placeholder. It is deliberately cautious: a capitalised word that is
not a common English word or a calendar word is treated as a possible name. The teller sees the scrubbed text
before sending it, and a moderator reads every story before it goes live, so a missed name has two more chances to
be caught.
"""

import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
URL = re.compile(r"\b(?:https?://|www\.)\S+", re.I)
HANDLE = re.compile(r"(?<![\w@])@\w{2,}")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
LONGNUM = re.compile(r"\b\d{6,}\b")
STREET = re.compile(
    r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s+){1,3}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr|Boulevard|Blvd|Court|Ct|"
    r"Way|Place|Pl|Terrace|Close)\b\.?")

# Words that are often capitalised but are not names. Sentence starts are skipped separately.
KEEP = set("""
I I'm I've I'd I'll Mom Mum Dad Mother Father Sister Brother Grandma Grandpa Nana Aunt Uncle Ok OK Okay TV PS
Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August
September October November December Christmas Easter Thanksgiving Diwali Eid Hanukkah Ramadan New Year Year
English Spanish Hindi French Chinese Indian American British Canadian Mexican Uber WhatsApp Instagram Facebook
Netflix Google Amazon Venmo Zoom Covid COVID God Lord Mr Mrs Ms Dr AI
""".split())
WORD = re.compile(r"\b[A-Z][a-zA-Z'’-]+\b")


def _names(text: str) -> str:
    out, last = [], 0
    for m in WORD.finditer(text):
        w = m.group(0)
        before = text[:m.start()].rstrip()
        sentence_start = before == "" or before[-1] in ".!?\n\"“:" or before.endswith(("…",))
        if sentence_start or w in KEEP or w.rstrip("'’s") in KEEP or w.isupper() and len(w) <= 3:
            continue
        out.append(text[last:m.start()])
        out.append("[name]")
        last = m.end()
    out.append(text[last:])
    return "".join(out)


def scrub(text: str) -> tuple[str, list[str]]:
    """Returns the scrubbed text and the kinds of things that were taken out (for the teller to review)."""
    found = []
    t = text.replace("\r\n", "\n").strip()
    for rx, label, ph in [(EMAIL, "email address", "[email]"), (URL, "link", "[link]"), (HANDLE, "social handle", "[handle]"),
                          (STREET, "street address", "[address]"), (PHONE, "phone number", "[number]"),
                          (LONGNUM, "long number", "[number]")]:
        if rx.search(t):
            found.append(label)
            t = rx.sub(ph, t)
    named = _names(t)
    if named != t:
        found.append("possible names")
        t = named
    t = re.sub(r"(\[name\])(\s+\[name\])+", r"\1", t)
    return t, found
