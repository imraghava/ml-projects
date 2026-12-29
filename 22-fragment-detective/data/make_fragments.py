"""Builds the fragment dataset for Fragment Detective.

A forensic examiner who recovers deleted data often finds pieces of files with no file system left to say what
they were (file carving). The question this project's model answers: given one 512-byte block taken from the
middle of a file, what type of file did it come from?

This script makes real files with real encoders (Pillow for JPEG/PNG/GIF/BMP, reportlab for PDF, zlib/zipfile/gzip,
the wave module, plain text, HTML, JSON, CSV and XML written from text found on this machine) and copies real
executables (ELF) from /usr/bin and /usr/lib. It then cuts 512-byte, sector-aligned blocks from the MIDDLE of each
file: never the first 1,024 bytes, so file headers and "magic numbers" are not there to give the answer away.

Files are split into train / validation / test BEFORE cutting, so no file has blocks in two splits, and text
sources and executables are split by source file too. Written once and committed (data/fragments.bin and
data/fragments.csv), so training is reproducible on any machine.

    python3 data/make_fragments.py
"""

import csv
import gzip
import hashlib
import io
import json
import math
import random
import re
import struct
import wave
import zipfile
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
BLOCK = 512
TYPES = ["jpg", "png", "gif", "bmp", "pdf", "zip", "gz", "wav", "elf", "txt", "html", "json", "csv", "xml"]
FILES = {"train": 120, "val": 40, "test": 50}  # files per type and split
PER_FILE = 3                                   # blocks cut from each file
SEED_BASE = {"train": 1_000, "val": 500_000, "test": 900_000}


def split_of(key: str) -> str:
    """Deterministic 60/20/20 split of a source (a text file or an executable) by the hash of its path."""
    h = int(hashlib.sha256(key.encode()).hexdigest(), 16) % 100
    return "train" if h < 60 else ("val" if h < 80 else "test")


# ---------- text sources (English text from licence files and Python docstrings on this machine) ----------
def text_pools():
    pools = {"train": [], "val": [], "test": []}
    seen = set()
    roots = [Path("/usr/share/common-licenses"), Path("/usr/share/doc"), Path("/usr/local/lib")]
    for root in roots:
        for p in sorted(root.rglob("*")):
            name = p.name.lower()
            if not p.is_file() or p.suffix in {".gz", ".py", ".pyc", ".so", ".html"}:
                continue
            if not (name.startswith(("license", "copying", "readme", "changelog", "notice", "authors")) or root.name == "common-licenses"):
                continue
            try:
                t = p.read_text("utf-8")
            except Exception:
                continue
            paras = [re.sub(r"\s+", " ", x).strip() for x in re.split(r"\n\s*\n", t)]
            paras = [x for x in paras if len(x) > 80 and sum(c.isalpha() for c in x) > 0.6 * len(x)]
            digest = hashlib.sha1(" ".join(paras[:3]).encode()).hexdigest()
            if not paras or digest in seen:
                continue
            seen.add(digest)
            pools[split_of(str(p))].extend(paras)
    return pools


def words_from(paras):
    w = sorted({x.lower() for p in paras for x in re.findall(r"[A-Za-z]{3,12}", p)})
    return w


def text_doc(rng, paras, n_bytes):
    out, size = [], 0
    while size < n_bytes:
        p = paras[rng.randrange(len(paras))]
        out.append(p)
        size += len(p) + 2
    return "\n\n".join(out)


# ---------- images ----------
def scene(rng, w=None, h=None):
    w = w or rng.randint(240, 640)
    h = h or rng.randint(200, 520)
    nr = np.random.default_rng(rng.randrange(1 << 30))
    y, x = np.mgrid[0:h, 0:w]
    base = np.zeros((h, w, 3))
    for c in range(3):
        a, b, d = nr.uniform(-1, 1, 3)
        base[..., c] = 128 + 90 * np.sin(a * x / 40 + b * y / 50 + d * 3)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    for _ in range(rng.randint(3, 25)):
        x0, y0 = rng.randrange(w), rng.randrange(h)
        x1, y1 = x0 + rng.randint(10, w // 2), y0 + rng.randint(10, h // 2)
        col = tuple(rng.randrange(256) for _ in range(3))
        if rng.random() < 0.5:
            dr.ellipse([x0, y0, x1, y1], fill=col)
        else:
            dr.rectangle([x0, y0, x1, y1], fill=col)
    if rng.random() < 0.6:
        img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.5, 4)))
    noise = nr.normal(0, rng.uniform(0, 18), (h, w, 3))
    arr = np.clip(np.asarray(img, dtype=float) + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def make_jpg(rng, _):
    b = io.BytesIO()
    scene(rng).save(b, "JPEG", quality=rng.randint(45, 95), optimize=rng.random() < 0.5, progressive=rng.random() < 0.3)
    return b.getvalue()


def make_png(rng, _):
    b = io.BytesIO()
    im = scene(rng)
    if rng.random() < 0.3:
        im = im.convert("L")
    im.save(b, "PNG", compress_level=rng.randint(1, 9))
    return b.getvalue()


def make_gif(rng, _):
    b = io.BytesIO()
    scene(rng).convert("P", palette=Image.Palette.ADAPTIVE, colors=rng.choice([16, 64, 128, 256])).save(b, "GIF")
    return b.getvalue()


def make_bmp(rng, _):
    b = io.BytesIO()
    im = scene(rng)
    if rng.random() < 0.25:
        im = im.convert("L")
    im.save(b, "BMP")
    return b.getvalue()


# ---------- audio ----------
def make_wav(rng, _):
    rate = rng.choice([8000, 16000, 22050, 44100])
    secs = rng.uniform(1.0, 3.0)
    n = int(rate * secs)
    t = np.arange(n) / rate
    nr = np.random.default_rng(rng.randrange(1 << 30))
    sig = np.zeros(n)
    for _ in range(rng.randint(1, 5)):
        f = rng.uniform(80, 3000)
        sig += rng.uniform(0.1, 0.5) * np.sin(2 * np.pi * (f + rng.uniform(-200, 200) * t) * t) * (1 + np.sin(2 * np.pi * rng.uniform(0.5, 6) * t)) / 2
    sig += nr.normal(0, rng.uniform(0.001, 0.08), n)
    sig /= max(1e-9, np.abs(sig).max()) / rng.uniform(0.3, 0.95)
    width = rng.choice([1, 2, 2, 2])
    ch = rng.choice([1, 1, 2])
    if ch == 2:
        sig = np.stack([sig, np.roll(sig, rng.randint(1, 50)) * 0.8], 1).reshape(-1)
    data = ((sig + 1) * 127.5).astype(np.uint8).tobytes() if width == 1 else (sig * 32767).astype("<i2").tobytes()
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(data)
    return b.getvalue()


# ---------- text formats ----------
def make_txt(rng, ctx):
    return text_doc(rng, ctx["paras"], rng.randint(6_000, 30_000)).encode()


def make_html(rng, ctx):
    paras, words = ctx["paras"], ctx["words"]
    out = ["<!DOCTYPE html>", "<html lang=\"en\">", "<head>", f"<meta charset=\"utf-8\"><title>{' '.join(rng.sample(words, 3)).title()}</title>",
           f"<style>body{{font-family:{rng.choice(['Arial','Georgia','Verdana'])};margin:{rng.randint(4,40)}px}} .note{{color:#{rng.randrange(1<<24):06x}}}</style>", "</head>", "<body>"]
    size = 0
    while size < rng.randint(8_000, 30_000):
        k = rng.random()
        if k < 0.15:
            s = f"<h{rng.randint(1,3)}>{' '.join(rng.sample(words, rng.randint(2,6))).capitalize()}</h{rng.randint(1,3)}>"
        elif k < 0.3:
            items = "".join(f"<li><a href=\"/{rng.choice(words)}/{rng.choice(words)}.html\">{rng.choice(words)}</a></li>" for _ in range(rng.randint(2, 6)))
            s = f"<ul class=\"{rng.choice(words)}\">{items}</ul>"
        elif k < 0.4:
            s = f"<div class=\"note\" id=\"{rng.choice(words)}{rng.randint(1,99)}\"><span>{paras[rng.randrange(len(paras))][:200]}</span></div>"
        else:
            s = f"<p>{paras[rng.randrange(len(paras))]}</p>"
        out.append(("  " * rng.randint(0, 3)) + s)
        size += len(s)
    out += ["</body>", "</html>"]
    return "\n".join(out).encode()


def record(rng, words, i):
    return {"id": i, "name": f"{rng.choice(words).title()} {rng.choice(words).title()}", "email": f"{rng.choice(words)}@{rng.choice(words)}.com",
            "age": rng.randint(18, 90), "score": round(rng.uniform(0, 100), rng.randint(0, 4)), "active": rng.random() < 0.5,
            "tags": rng.sample(words, rng.randint(0, 4)), "city": rng.choice(words).title(), "joined": f"20{rng.randint(10,26)}-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}"}


def make_json(rng, ctx):
    words = ctx["words"]
    recs = [record(rng, words, i) for i in range(rng.randint(60, 300))]
    if rng.random() < 0.3:
        for r in recs:
            r["address"] = {"street": f"{rng.randint(1,9999)} {rng.choice(words).title()} St", "zip": f"{rng.randint(10000,99999)}"}
    doc = {"version": rng.randint(1, 9), "items": recs} if rng.random() < 0.5 else recs
    return json.dumps(doc, indent=rng.choice([None, 2, 4]), separators=None if rng.random() < 0.7 else (",", ":")).encode()


def make_csv(rng, ctx):
    words = ctx["words"]
    b = io.StringIO()
    wr = csv.writer(b, delimiter=rng.choice([",", ",", ";", "\t"]))
    cols = rng.sample(["id", "name", "email", "age", "score", "active", "city", "joined", "amount", "qty"], rng.randint(4, 9))
    wr.writerow(cols)
    for i in range(rng.randint(150, 900)):
        r = record(rng, words, i)
        r["amount"], r["qty"] = f"{rng.uniform(1, 9999):.2f}", rng.randint(1, 500)
        wr.writerow([r[c] for c in cols])
    return b.getvalue().encode()


def make_xml(rng, ctx):
    words = ctx["words"]
    tag = rng.choice(words)
    out = ["<?xml version=\"1.0\" encoding=\"UTF-8\"?>", f"<{tag}s>"]
    ind = rng.choice(["", "  ", "    ", "\t"])
    for i in range(rng.randint(60, 300)):
        r = record(rng, words, i)
        if rng.random() < 0.5:
            out.append(f"{ind}<{tag} id=\"{i}\" active=\"{str(r['active']).lower()}\">")
            for k in ["name", "email", "age", "score", "city"]:
                out.append(f"{ind}{ind}<{k}>{r[k]}</{k}>")
            out.append(f"{ind}</{tag}>")
        else:
            out.append(f"{ind}<{tag} id=\"{i}\" name=\"{r['name']}\" age=\"{r['age']}\" city=\"{r['city']}\"/>")
    out.append(f"</{tag}s>")
    return "\n".join(out).encode()


# ---------- containers ----------
def member(rng, ctx):
    kind = rng.choice(["txt", "csv", "json", "xml", "html", "bmp", "wav"])
    return f"{rng.choice(ctx['words'])}.{kind}", GEN[kind](rng, ctx)


def make_zip(rng, ctx):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=rng.randint(1, 9)) as z:
        for _ in range(rng.randint(1, 5)):
            name, data = member(rng, ctx)
            z.writestr(name, data)
    return b.getvalue()


def make_gz(rng, ctx):
    _, data = member(rng, ctx)
    return gzip.compress(data, compresslevel=rng.randint(1, 9), mtime=0)


def make_pdf(rng, ctx):
    b = io.BytesIO()
    c = canvas.Canvas(b, pagesize=letter, pageCompression=1 if rng.random() < 0.8 else 0, invariant=1)
    for _ in range(rng.randint(1, 4)):
        y = 740
        c.setFont(rng.choice(["Helvetica", "Times-Roman", "Courier"]), rng.choice([9, 10, 11, 12]))
        for line in re.findall(r".{1,90}(?:\s|$)", text_doc(rng, ctx["paras"], rng.randint(1_500, 4_000))):
            c.drawString(60, y, line.strip())
            y -= 14
            if y < 60:
                break
        if rng.random() < 0.6:
            im = scene(rng, rng.randint(120, 320), rng.randint(100, 240))
            c.drawImage(ImageReader(im), rng.randint(40, 200), rng.randint(60, 400), width=im.width * 0.8, height=im.height * 0.8)
        c.showPage()
    c.save()
    return b.getvalue()


GEN = {"jpg": make_jpg, "png": make_png, "gif": make_gif, "bmp": make_bmp, "pdf": make_pdf, "zip": make_zip, "gz": make_gz,
       "wav": make_wav, "txt": make_txt, "html": make_html, "json": make_json, "csv": make_csv, "xml": make_xml}


def elf_pools():
    pools = {"train": [], "val": [], "test": []}
    seen = set()
    for root in [Path("/usr/bin"), Path("/usr/lib/x86_64-linux-gnu"), Path("/usr/sbin")]:
        for p in sorted(root.glob("*")):
            try:
                if not p.is_file() or p.is_symlink() or p.stat().st_size < 12_000:
                    continue
                head = p.open("rb").read(4)
            except Exception:
                continue
            if head != b"\x7fELF":
                continue
            data = p.read_bytes()
            d = hashlib.sha1(data).hexdigest()
            if d in seen:
                continue
            seen.add(d)
            pools[split_of(p.name)].append(str(p))
    return pools


def cut(rng, data):
    """PER_FILE distinct sector-aligned blocks from the middle of the file (never the first 1,024 bytes)."""
    first, last = 2, len(data) // BLOCK - 1
    if last - first < PER_FILE:
        return None
    picks = rng.sample(range(first, last), PER_FILE)
    return [(k * BLOCK, data[k * BLOCK:(k + 1) * BLOCK]) for k in sorted(picks)]


def main():
    tp = text_pools()
    ep = elf_pools()
    print("text paragraphs per split:", {k: len(v) for k, v in tp.items()}, " executables per split:", {k: len(v) for k, v in ep.items()})
    rows, blob = [], bytearray()
    for split, nfiles in FILES.items():
        ctx = {"paras": tp[split], "words": words_from(tp[split])}
        for t in TYPES:
            made, attempt = 0, 0
            elfs = sorted(ep[split])
            random.Random(f"elf-{split}").shuffle(elfs)
            while made < nfiles:
                rng = random.Random(SEED_BASE[split] + 10_000 * TYPES.index(t) + attempt)
                attempt += 1
                if t == "elf":
                    if attempt > len(elfs):
                        raise SystemExit(f"not enough executables for {split}")
                    src = elfs[attempt - 1]
                    data = Path(src).read_bytes()
                else:
                    src = f"generated:{t}:{split}:{attempt - 1}"
                    data = GEN[t](rng, ctx)
                blocks = cut(rng, data)
                if not blocks:
                    continue
                for off, blk in blocks:
                    rows.append({"index": len(rows), "split": split, "type": t, "source": src if t == "elf" else f"{t}-{split}-{made:03d}",
                                 "file_size": len(data), "offset": off})
                    blob += blk
                made += 1
        print(f"{split}: {sum(1 for r in rows if r['split'] == split)} blocks")
    (HERE / "fragments.bin").write_bytes(bytes(blob))
    with open(HERE / "fragments.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["index", "split", "type", "source", "file_size", "offset"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} blocks of {BLOCK} bytes ({len(blob) / 1e6:.1f} MB); sha256 {hashlib.sha256(blob).hexdigest()[:16]}")


if __name__ == "__main__":
    main()
