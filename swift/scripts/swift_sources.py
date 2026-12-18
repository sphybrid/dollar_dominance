"""List of all downloaded SWIFT reports with their archived source (one row per PDF).

Sources: res_names.txt (numbered swift-resource links with original file names; written by
swift_scan.sh) and dl.txt / en.txt (older direct file links, 2012-2015). Archive links point
to the Internet Archive's raw copy (".../web/<timestamp>id_/<url>"), which serves the PDF as
it was archived.

Usage: python3 -I swift_sources.py <swift_dir> <out_csv>
"""
import csv
import sys
from pathlib import Path
from urllib.parse import unquote

D, OUT = Path(sys.argv[1]), Path(sys.argv[2])
key = lambda name: name.lower().replace(" ", "_")   # downloads saved spaces as "_" or kept them
links = {}   # normalised file name -> (timestamp, url); first entry kept
for ln in (D / "res_names.txt").read_text(errors="ignore").splitlines():
    p = ln.split()
    if len(p) >= 3:
        links.setdefault(key(" ".join(p[2:])), (p[0], p[1]))
for f in ("dl.txt", "en.txt"):
    if (D / f).exists():
        for ln in (D / f).read_text(errors="ignore").splitlines():
            p = ln.split()
            if len(p) == 2:
                links.setdefault(key(unquote(p[1].rsplit("/", 1)[-1])), (p[0], p[1]))

rows, missing, first = [], [], {}
for pdf in sorted((D / "raw_pdfs").iterdir(), key=lambda x: x.name.lower()):
    hit = links.get(key(pdf.name))
    if hit is None:
        missing.append(pdf.name)
        continue
    ts, url = hit
    # the same report saved twice (name with spaces and with "_"): mark the second copy
    dup = first.setdefault(url, pdf.name)
    rows.append(dict(file=pdf.stem, file_name=pdf.name, archived=ts, original_url=url,
                     archive_url=f"https://web.archive.org/web/{ts}id_/{url}",
                     duplicate_of="" if dup == pdf.name else dup))
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["file", "file_name", "archived", "original_url", "archive_url", "duplicate_of"])
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows)} reports -> {OUT}; without a recorded link: {len(missing)} {missing}")
