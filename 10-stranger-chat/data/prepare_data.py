"""Builds data/messages.csv, the training data for the message-safety model.

It combines three public, openly licensed datasets into one table of short messages,
each labelled Safe, Abusive or Spam:

    Wikipedia talk-page comments (Jigsaw Toxic Comments, CC0)   -> Safe / Abusive
    Tweets labelled for hate speech and offensive language (MIT) -> Safe / Abusive
    SMS Spam Collection (CC BY 4.0)                               -> Safe / Spam
    YouTube Spam Collection: comments like "subscribe to my channel" (CC BY 4.0) -> Safe / Spam
    Topical-Chat: real people chatting casually (CDLA-Sharing 1.0)  -> Safe

Only messages up to 200 characters are kept, so the data looks like chat.
Run it once with `python data/prepare_data.py` (GitHub Actions runs it automatically
when the file is missing). It needs only the Python standard library.
"""

import csv
import html
import io
import json
import random
import re
import sys
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "messages.csv"
MAX_LEN = 200
SEED = 42

URLS = {
    "wikipedia": "https://huggingface.co/datasets/OxAISH-AL-LLM/wiki_toxic/resolve/main/train.csv",
    "tweets": "https://raw.githubusercontent.com/t-davidson/hate-speech-and-offensive-language/master/data/labeled_data.csv",
    "sms": "https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv",
    "youtube": "https://archive.ics.uci.edu/static/public/380/youtube+spam+collection.zip",
    "chat": "https://raw.githubusercontent.com/alexa/Topical-Chat/master/conversations/train.json",
}
# Keep the sources in proportion, so no single writing style dominates a label.
CAPS = {("wikipedia", "Safe"): 15000, ("tweets", "Abusive"): 8000, ("chat", "Safe"): 10000}


def download_bytes(url: str) -> bytes:
    print(f"downloading {url}", file=sys.stderr)
    with urllib.request.urlopen(url, timeout=120) as resp:
        return resp.read()


def download(url: str) -> str:
    return download_bytes(url).decode("utf-8", errors="replace")


def clean(text: str) -> str:
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)                       # HTML tags in YouTube comments
    text = re.sub(r"\bRT\b", " ", text)                      # retweet marker
    text = re.sub(r"@\w+:?", " ", text)                       # @usernames
    text = re.sub(r"(https?://|www\.)\S+", " ", text)         # links are handled by rules, not the model
    text = text.replace('"', "'")                             # keeps the CSV trivially parseable
    return re.sub(r"\s+", " ", text).strip()


def load_wikipedia():
    csv.field_size_limit(10**8)
    for row in csv.DictReader(io.StringIO(download(URLS["wikipedia"]))):
        yield row["comment_text"], ("Abusive" if row["label"] == "1" else "Safe")


def load_tweets():
    # class: 0 = hate speech, 1 = offensive language, 2 = neither
    for row in csv.DictReader(io.StringIO(download(URLS["tweets"]))):
        yield row["tweet"], ("Safe" if row["class"] == "2" else "Abusive")


def load_sms():
    for line in download(URLS["sms"]).splitlines():
        label, _, text = line.partition("\t")
        if text:
            yield text, ("Spam" if label == "spam" else "Safe")


def load_youtube():
    # Five CSV files, one per music video; CLASS: 1 = spam, 0 = normal comment
    def csv_files(zf):
        for name in sorted(zf.namelist()):
            if name.endswith(".zip"):                     # the archive may hold another zip
                yield from csv_files(zipfile.ZipFile(io.BytesIO(zf.read(name))))
            elif name.endswith(".csv") and not name.startswith("__MACOSX"):
                yield zf.read(name).decode("utf-8", errors="replace")

    for text in csv_files(zipfile.ZipFile(io.BytesIO(download_bytes(URLS["youtube"])))):
        for row in csv.DictReader(io.StringIO(text)):
            yield row["CONTENT"], ("Spam" if row["CLASS"].strip() == "1" else "Safe")


def load_chat():
    # Conversations between crowd workers chatting about everyday topics: every message is friendly
    for conversation in json.loads(download(URLS["chat"])).values():
        for turn in conversation["content"]:
            yield turn["message"], "Safe"


def main() -> None:
    rng = random.Random(SEED)
    rows, seen, conflicts = [], {}, set()
    for source, loader in (("wikipedia", load_wikipedia), ("tweets", load_tweets), ("sms", load_sms), ("youtube", load_youtube), ("chat", load_chat)):
        batch = []
        for raw, label in loader():
            text = clean(raw)
            if 2 <= len(text) <= MAX_LEN:
                batch.append((text, label, source))
        rng.shuffle(batch)
        kept = Counter()
        for text, label, source_ in batch:
            cap = CAPS.get((source_, label))
            if cap is not None and kept[label] >= cap:
                continue
            key = text.lower()
            if key in seen:
                if seen[key] != label:
                    conflicts.add(key)   # the same text labelled two ways: drop it entirely
                continue
            seen[key] = label
            kept[label] += 1
            rows.append((text, label, source_))
        print(f"{source}: {dict(kept)}", file=sys.stderr)

    rows = [r for r in rows if r[0].lower() not in conflicts]
    rng.shuffle(rows)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(["Text", "Label", "Source"])
        writer.writerows(rows)
    print(f"wrote {len(rows):,} messages to {OUT} {dict(Counter(r[1] for r in rows))}", file=sys.stderr)


if __name__ == "__main__":
    main()
