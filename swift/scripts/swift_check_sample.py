"""Checklists for checking the extracted SWIFT values by hand against the reports.

Population: the global USD share in the months used in 10_trend.py (method periods B and C).
For each month: the extracted value, the report and page it is taken from, where the table is
on the page, and the direct Internet Archive link (sources.csv). Writes a CSV (with empty
columns for the value found, the result and the checker) and an HTML page with clickable links.

Usage (from any folder; all arguments optional):
  uv run swift/scripts/swift_check_sample.py sample [--n 20] [--seed S] [--out NAME]
      new random sample: one month per calendar year, plus random further months up to n.
      Without --seed a new seed is drawn and printed (it is part of the file name, so the
      sample can be reproduced); --seed 2026 reproduces the sample in manual_check.csv.
      Refuses to overwrite an existing checklist unless --force is given.
  uv run swift/scripts/swift_check_sample.py all [--out manual_check_all]
      every month; checks already entered in any swift/manual_check*.csv are carried over
      (also from the output file itself, so it can be rerun at any time).
  uv run swift/scripts/swift_check_sample.py render [NAME]
      rebuild the HTML page from the filled-in CSV (default: manual_check_all).
Files are read from and written to swift/; the series is ../inputs/swift_rankings.csv.
"""
import csv
import html
import argparse
import random
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[1]          # swift/
RANKINGS = D.parent / "inputs" / "swift_rankings.csv"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
CHECK = ["USD share found (%)", "match (y/n)", "checked by", "note"]


def checklist_rows(rows):
    """One checklist row per extracted value."""
    src = {r["file"]: r for r in csv.DictReader(open(D / "sources.csv", encoding="utf-8"))}
    side = {}   # (file, page, month) -> L/R from the OCR parse (slides show two months side by side)
    ocr = D / "work" / "rankings_ocr.csv"
    if ocr.exists():
        for r in csv.DictReader(open(ocr)):
            if r["kind"] == "global" and r["currency"] == "USD":
                side[(r["file"].replace(" ", "_"), r["page"], r["month"])] = r["side"]
    out = []
    for r in sorted(rows, key=lambda r: r["month"]):
        f, _, page = r["source"].rpartition(" p")
        s = src.get(f) or next((v for k, v in src.items() if k.replace(" ", "_") == f), None)
        lr = side.get((f, page, r["month"]))
        y, m = r["month"].split("-")
        out.append({"month": r["month"], "label on the page": f"{MONTHS[int(m) - 1]} {y}",
                    "method": r["method"][0], "USD share extracted (%)": r["share"],
                    "report": s["file_name"] if s else f, "page": page,
                    "where on the page": ("left table" if lr == "L" else "right table") if lr
                    else "left column (global ranking)",
                    "other reports": "; ".join(x for x in r["sources"].split("; ") if x != r["source"]),
                    "archive link": s["archive_url"] if s else "", "sample": "", **{c: "" for c in CHECK}})
    return out


def population(rank_csv):
    return [r for r in csv.DictReader(open(rank_csv, encoding="utf-8"))
            if r["kind"] == "global" and r["currency"] == "USD" and r["method"][0] in "BC"]


def read(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


ap = argparse.ArgumentParser(description="SWIFT manual-check lists (see the module docstring).")
sub = ap.add_subparsers(dest="mode", required=True)
p1 = sub.add_parser("sample")
p1.add_argument("--n", type=int, default=20)
p1.add_argument("--seed", type=int)
p1.add_argument("--out")
p1.add_argument("--force", action="store_true")
p2 = sub.add_parser("all")
p2.add_argument("--out", default="manual_check_all")
p3 = sub.add_parser("render")
p3.add_argument("name", nargs="?", default="manual_check_all")
a = ap.parse_args()
path = lambda name: (D / name).with_suffix("")      # NAME -> swift/NAME (.csv / .html added below)
filled = lambda rows: [r for r in rows if r.get("match (y/n)", "").strip()]

if a.mode == "sample":
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1000, 10000)
    OUT = path(a.out or f"manual_check_seed{seed}")
    if OUT.with_suffix(".csv").exists() and not a.force:
        sys.exit(f"{OUT.with_suffix('.csv').name} exists"
                 + (f" and has {len(filled(read(OUT.with_suffix('.csv'))))} completed checks" if filled(read(OUT.with_suffix('.csv'))) else "")
                 + "; choose another --out or add --force.")
    rows = population(RANKINGS)
    rng = random.Random(seed)
    by_year = {}
    for r in rows:
        by_year.setdefault(r["month"][:4], []).append(r)
    pick = [rng.choice(v) for _, v in sorted(by_year.items())]
    pick += rng.sample([r for r in rows if r not in pick], a.n - len(pick))
    out = checklist_rows(pick)
    for o in out:
        o["sample"] = f"seed {seed}"
    TITLE = f"manual check of {len(out)} randomly drawn months (seed {seed})"
elif a.mode == "all":
    OUT = path(a.out)
    out = checklist_rows(population(RANKINGS))
    done = {}
    for f in sorted(D.glob("manual_check*.csv")):
        for r in filled(read(f)):
            # manual_check.csv (first check, before the column "sample" existed) = seed 2026
            r["sample"] = r.get("sample") or ("seed 2026" if f.name == "manual_check.csv" else "")
            done.setdefault(r["month"], r)
    for o in out:
        if o["month"] in done:
            r = done[o["month"]]
            if r["USD share extracted (%)"] != o["USD share extracted (%)"]:
                sys.exit(f"{o['month']}: extracted value changed since the check "
                         f"({r['USD share extracted (%)']} -> {o['USD share extracted (%)']}); check it again.")
            o.update({c: r.get(c, "") for c in CHECK + ["sample"]})
            o["note"] = o["note"].replace("random sample (seed 2026)", "").strip("; ")
    TITLE = f"manual check of all {len(out)} months"
else:
    OUT = path(a.name)
    out = read(OUT.with_suffix(".csv"))
    TITLE = f"manual check of {len(out)} months"

M = {o["month"]: MONTHS[int(o["month"][5:]) - 1] + " " + o["month"][:4] for o in out}
for o in out:   # Excel turns "January 2014" into "Jan-14"; restore it from the month
    o["label on the page"] = M[o["month"]]
with open(OUT.with_suffix(".csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)

checked = [o for o in out if o.get("match (y/n)", "").strip()]
ok = sum(o["match (y/n)"].strip().lower() == "y" for o in checked)
summary = f"<b>Checked:</b> {len(checked)} of {len(out)} months; {ok} of {len(checked)} match." if checked \
    else "Not checked yet."
cols = ["month", "label on the page", "method", "USD share extracted (%)", "report", "page", "where on the page"]
trs = "\n".join(
    f"<tr class='{'done' if o.get('match (y/n)', '').strip() else ''}'>"
    + "".join(f"<td>{html.escape(str(o[c]))}</td>" for c in cols)
    + f"<td><a href='{html.escape(o['archive link'])}' target='_blank'>open PDF</a></td>"
    + "".join(f"<td>{html.escape(o.get(c, ''))}</td>" for c in CHECK + ["sample"]) + "</tr>"
    for o in out)
OUT.with_suffix(".html").write_text(f"""<!doctype html><html><head><meta charset="utf-8"><title>SWIFT manual check</title>
<style>body{{font-family:sans-serif;font-size:13px;margin:24px}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ccc;padding:4px 8px;text-align:left}}th{{background:#f2f1ee}}tr.done td{{background:#eef6ee}}</style></head><body>
<h2>SWIFT RMB Tracker: {TITLE}</h2>
<p>Open each report, go to the page, and read the USD share in the ranking "RMB's share as a global payments
currency" (by value; <b>not</b> the one excluding payments within the euro area) under the month label given.
Each report shows the previous month; 2016–2023 slides show two months side by side. Enter the value found and
whether it matches in <code>{OUT.with_suffix('.csv').name}</code>; checked rows are shaded green.</p>
<p>{summary}</p>
<table><tr>{''.join(f'<th>{c}</th>' for c in cols)}<th>link</th>{''.join(f'<th>{c}</th>' for c in CHECK)}<th>sample</th></tr>
{trs}</table></body></html>""", encoding="utf-8")
shown = lambda f: f"swift/{f.name}" if f.parent == D else str(f)
print(f"{len(out)} months, {len(checked)} checked -> {shown(OUT.with_suffix('.csv'))}, {shown(OUT.with_suffix('.html'))}")
