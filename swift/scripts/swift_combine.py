"""Combine SWIFT rankings into one table: text layer for the 2023+ side-by-side reports,
OCR (swift_parse.py) for everything else; check duplicates; add the SWIFT method period.

Text layer (pdftotext -layout) of the newer reports has lines like
  ' 1 USD     47.94%      1 USD     59.59%'  under a header line 'July 2025   July 2025'
on the page with both "global payment('s) currency" and "Excluding payments within Eurozone".

Method periods (SWIFT changed what it counts; levels are not comparable across periods):
  A  until 2013: "world payments currency" (EUR clearly #1)
  B  2014 - Feb 2023: MT 103 / MT 202 (customer and institutional payments)
  T  Mar-Jun 2023: transition (ISO 20022 cross-border migration from 20 March 2023); shares
     jump erratically (excl. euro area: Apr at the new level, May-Jun back at the old one).
  C  from Jul 2023: MT 103 / MT 202 and ISO 20022 equivalent messages (global: USD 42% -> 46%,
     EUR 31% -> 24% between Jun and Jul 2023; excl. euro area: EUR ~37% -> ~13%).
Usage: python3 -I swift_combine.py <ocr_csv> <text_dir> <out_csv>
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

V2, TXT, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                      "august", "september", "october", "november", "december"], 1)}
ENTRY = re.compile(r"(\d{1,2})\s+([A-Z]{3})\s+(\d{1,2}\.\d{2})%")
# column/label mix-ups and misreads found in the checks: (file, side) or (month, kind, currency)
SKIP_TABLES = {("RMB_Tracker_October2013_slides", "R"), ("RMB_Tracker_October2013_slides", "L"),
               ("RMB_tracker_May2013", "R"), ("RMB_tracker_May2013", "L")}
SKIP_VALUES = {("2018-01", "global", "GBP")}
# single misread values (month, kind, currency, share) where other reports give the right one
SKIP_EXACT = {("2017-11", "global", "GBP", 1.42)}   # GBP ~7.4% in Nov 2017 (Dec 2019 report)
# month labels that are wrong in the report itself: (file, month on the slide) -> true month.
# The August 2014 report labels its ranking "Aug 2014", but its other slides and the one-month lag
# give July 2014 (the September 2014 report has the actual August 2014 values).
RELABEL = {("rmb_slides_august2014_sdc", "2014-08"): "2014-07"}

rows = []
# --- text layer: newer side-by-side format -------------------------------------------
for f in sorted(TXT.glob("*.txt")):
    if not (f.name.startswith("rmb-tracker") or f.name.startswith("global-currency")):
        continue
    for pageno, page in enumerate(f.read_text(errors="ignore").split("\f"), start=1):
        low = page.lower()
        if "trade finance" in low or "excluding payments within eurozone" not in low \
           or "global payment" not in low:
            continue
        month = None
        for ln in page.splitlines():
            ms = re.findall(r"(January|February|March|April|May|June|July|August|September|"
                            r"October|November|December) (20\d\d)", ln)
            if len(ms) == 2 and month is None:
                month = f"{ms[0][1]}-{MONTHS[ms[0][0].lower()]:02d}"
            e = ENTRY.findall(ln)
            if month and e:
                kinds = ["global", "excl_ez"] if len(e) == 2 else \
                        (["global"] if ln.find(e[0][1]) < len(ln) / 2 else ["excl_ez"])
                for (rk, cur, sh), kind in zip(e, kinds):
                    rows.append(dict(month=month, kind=kind, currency=cur, share=float(sh),
                                     rank=int(rk), source=f"{f.stem} p{pageno}"))

# --- OCR for everything not covered by the text layer ---------------------------------
covered = {(r["month"], r["kind"]) for r in rows}
with open(V2) as fh:
    for r in csv.DictReader(fh):
        if r["kind"] == "other" or not r["month"] or (r["file"], r["side"]) in SKIP_TABLES \
           or "special" in r["file"]:     # special editions hold other tables (e.g. Jan 2018 p9, Apr 2017 p8)
            continue
        r["month"] = RELABEL.get((r["file"], r["month"]), r["month"])
        if (r["month"], r["kind"]) in covered or r["currency"] == "?":
            continue
        rows.append(dict(month=r["month"], kind=r["kind"], currency=r["currency"],
                         share=float(r["share"]), rank=int(r["rank"]), source=f"{r['file']} p{r['page']}"))
rows = [r for r in rows if (r["month"], r["kind"], r["currency"]) not in SKIP_VALUES
        and (r["month"], r["kind"], r["currency"], r["share"]) not in SKIP_EXACT]

# --- duplicates: same month/kind/currency from several reports -------------------------
# A few reports were downloaded twice (file name with spaces and with "_"); count them once.
norm = lambda src: (lambda f, pg: f.replace(" ", "_") + (" p" + pg if pg else ""))(*src.rsplit(" p", 1)) if " p" in src else src.replace(" ", "_")
groups = defaultdict(list)
for r in rows:
    groups[(r["month"], r["kind"], r["currency"])].append(r)
final, conflicts = [], []
for key, rs in sorted(groups.items()):
    rs = list({norm(r["source"]): r for r in reversed(rs)}.values())[::-1]   # one row per report and page
    vals = [r["share"] for r in rs]
    if len(set(vals)) > 1:
        conflicts.append((key, sorted({(r["share"], norm(r["source"])) for r in rs})))
    best = max(set(vals), key=lambda v: (vals.count(v), -vals.index(v)))   # most frequent value
    r0 = next(r for r in rs if r["share"] == best)
    m, k = key[0], key[1]
    if m < "2014-01":
        method = "A: until 2013, world payments (not comparable with B)"
    elif m < "2023-03":
        method = "B: 2014-Feb 2023, MT 103/202"
    elif m < "2023-07":   # ISO 20022 cross-border migration from 20 March 2023; shares jump erratically
        method = "T: Mar-Jun 2023, transition to ISO 20022 (exclude from trend regressions)"
    else:
        method = "C: from Jul 2023, MT 103/202 and ISO 20022 equivalent"
    # every report (and page) behind the value; a deviating value is shown in brackets
    srcs = sorted((norm(r["source"]), r["share"]) for r in rs)
    sources = "; ".join(src + ("" if v == best else f" ({v})") for src, v in srcs)
    final.append(dict(r0, source=norm(r0["source"]), method=method, n_sources=len(srcs), sources=sources))

with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["month", "kind", "currency", "share", "rank", "method", "n_sources", "source",
                                       "sources"])
    w.writeheader()
    w.writerows(final)
print(f"{len(final)} rows, {len({(r['month'], r['kind']) for r in final})} month-rankings -> {OUT}")
print(f"{len(conflicts)} conflicting duplicates (main currencies shown):")
for key, v in conflicts:
    if key[2] in ("USD", "EUR", "CNY", "JPY", "GBP", "CHF"):
        print("  ", key, v)
