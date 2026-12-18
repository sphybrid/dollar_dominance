"""SWIFT payment-currency rankings from report pages (OCR with word positions).

For each candidate page (ranking-like text in the 200 dpi OCR pass): render at 300 dpi in
grey, OCR the image and its inverse (white text on dark boxes), collect percentages and
currency codes with positions. Each percentage is matched to the currency code in the same
column (left/right half of the page) whose vertical centre is closest (within 0.7 row
heights); its rank is its position in the column. Month labels ("April 2020") and the page
title decide the month and the kind of ranking (global / excl_ez / other).
Rows whose code is missing in both passes are kept with currency "?".

Usage: <venv python> -I swift_parse.py <pdf_dir> <work_dir> <out_csv>
"""
import csv
import re
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageOps

PDF, WORK, OUT = map(Path, sys.argv[1:4])
OCR, P300 = WORK / "ocr", WORK / "p300"
P300.mkdir(parents=True, exist_ok=True)
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
STOP = {"RMB", "SWIFT", "MT", "ISO", "BI", "THE", "AND", "FOR", "ALL", "NEW", "TOP", "PDF"}
PCT = re.compile(r"^(\d{1,2})[.,](\d{2})%?$")
HIT = re.compile(r"\b[A-Z]{3}\b.{0,40}?\d{1,2}[.,]\d{2}\s?%")


def candidate_pages():
    for f in sorted(OCR.glob("*.txt")):
        t = f.read_text(errors="ignore")
        if len(HIT.findall(t)) >= 6 or len(re.findall(r"\d{1,2}[.,]\d{2}\s?%", t)) >= 15:
            stem, page = f.stem.rsplit("-", 1)
            yield stem, int(page)


def ocr_words(png: Path):
    out = []
    tsv = png.with_suffix(".tsv")
    if not tsv.exists():
        subprocess.run(["tesseract", str(png), str(tsv.with_suffix("")), "--psm", "11",
                        "-l", "eng", "tsv"], capture_output=True)
    with open(tsv, newline="", encoding="utf-8", errors="ignore") as fh:
        for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
            t = (r.get("text") or "").strip()
            if t:
                out.append(dict(t=t, x=int(r["left"]), y=int(r["top"]) + int(r["height"]) / 2,
                                w=int(r["width"]), h=int(r["height"])))
    return out


def page_words(stem: str, page: int):
    pdf = next(p for p in PDF.iterdir() if p.stem == stem)
    base = P300 / f"{stem}-{page}"
    png = base.parent / (base.name + ".png")     # not with_suffix: stems can contain dots (x.pptx)
    if not png.exists():
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-singlefile", "-f", str(page),
                        "-l", str(page), str(pdf), str(base)], capture_output=True)
    inv = P300 / f"{stem}-{page}-inv.png"
    if not inv.exists():
        ImageOps.invert(Image.open(png).convert("L")).save(inv)
    width, height = Image.open(png).size
    return ocr_words(png), ocr_words(inv), width, height


def parse(stem, page):
    w1, w2, width, height = page_words(stem, page)
    words = w1 + w2
    title = " ".join(w["t"] for w in w1 if w["y"] < 0.28 * height).lower()
    if any(k in title for k in ("trade finance", "between", "corridor", "split", "evolution")):
        kinds = ("other", "other")
    elif "excluding" in title and ("global payment" in title or "world" in title):
        kinds = ("global", "excl_ez")
    elif "excluding" in title or "eurozone" in title:
        kinds = ("excl_ez", "excl_ez")
    elif "payment" in title:
        kinds = ("global", "global")
    else:
        kinds = ("other", "other")
    mid = width / 2
    side = lambda w: 0 if w["x"] < mid else 1

    pcts = []
    for w in words:
        m = PCT.match(w["t"].replace("O", "0").replace("o", "0"))
        if m and not any(abs(p["x"] - w["x"]) < 15 and abs(p["y"] - w["y"]) < 10 for p in pcts):
            pcts.append(dict(w, share=float(f"{m.group(1)}.{m.group(2)}")))
    codes = [w for w in words if re.fullmatch(r"[A-Z]{3}", w["t"]) and w["t"] not in STOP]
    labels = []
    for ws in (w1, w2):
        for i, w in enumerate(ws[:-1]):
            mo = MONTHS.get(w["t"][:3].lower())
            nx = ws[i + 1]
            if mo and w["t"][:1].isupper() and re.match(r"^20\d\d", nx["t"]) and abs(nx["y"] - w["y"]) < 20:
                labels.append(dict(side=side(w), y=w["y"], ym=f"{nx['t'][:4]}-{mo:02d}"))

    rows = []
    for s in (0, 1):
        col = sorted([p for p in pcts if side(p) == s], key=lambda p: p["y"])
        if len(col) < 5:
            continue
        rowh = sorted(p["h"] for p in col)[len(col) // 2]
        for k, p in enumerate(col, start=1):
            cand = [c for c in codes if side(c) == s and c["x"] < p["x"]
                    and abs(c["y"] - p["y"]) < 0.7 * max(rowh, 20)]
            code = min(cand, key=lambda c: abs(c["y"] - p["y"]))["t"] if cand else "?"
            lab = [l["ym"] for l in sorted(labels, key=lambda l: l["y"]) if l["side"] == s and l["y"] < p["y"]]
            if not lab:
                lab = [l["ym"] for l in sorted(labels, key=lambda l: l["y"]) if l["y"] < p["y"]]
            rows.append(dict(file=stem, page=page, side="LR"[s], month=lab[-1] if lab else "",
                             kind=kinds[s], rank=k, currency=code, share=p["share"]))
    return rows


out = []
for stem, page in candidate_pages():
    out += parse(stem, page)
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["file", "page", "side", "month", "kind", "rank", "currency", "share"])
    w.writeheader()
    w.writerows(out)
print(f"{len(out)} rows -> {OUT}")
