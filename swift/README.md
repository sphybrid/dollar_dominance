# SWIFT RMB Tracker: download and extraction

Monthly SWIFT RMB Tracker / Global Currency Tracker reports (2011-2026), payment-currency
rankings by value. swift.com blocks automated downloads; the PDFs come from the Internet
Archive (Wayback Machine).

Run from the `swift/` folder of the code repository (paths relative to it):

```
sh   scripts/swift_scan.sh  "$PWD"                         # find + download reports (slow, ~2 h)
python3 -I scripts/pdf_check.py raw_pdfs                   # security check (scripts, auto-actions)
sh   scripts/swift_ocr.sh   raw_pdfs work                  # text layer + 200 dpi OCR
../.venv/bin/python -I scripts/swift_parse.py raw_pdfs work work/rankings_ocr.csv   # needs Pillow
python3 -I scripts/swift_combine.py work/rankings_ocr.csv work/text swift_rankings.csv
cp swift_rankings.csv ../inputs/swift_rankings.csv               # the series used by 10_trend.py
python3 -I scripts/swift_sources.py . sources.csv                # source list (one row per report)
```

Files
- `raw_pdfs/`         downloaded reports (untrusted input; only read, never executed) - not in git
- `sources.csv`       every downloaded report (296) with its archived link: file name, archive
                      timestamp, original swift.com link and a direct Internet Archive link
                      (`https://web.archive.org/web/<timestamp>id_/<link>`); `duplicate_of` marks
                      the 5 reports that were saved twice under different names
- `res_names.txt`     archived swift-resource links with their original file names (scan output)
- `todo.txt`          links still to check (id, timestamp, url)
- `work/`             text layer, OCR, 300 dpi page images (can be deleted and rebuilt) - not in git
- `swift_rankings.csv` result: month, kind (global / excl_ez), currency, share (%), rank,
  SWIFT method period (A/B/C, not comparable across periods), number of reports, source
  (the report the value is taken from) and `sources` (every report and page that gives this
  month; a deviating value is shown in brackets)

Notes
- Each report shows the previous month's data (the "August 2025" report has July 2025);
  months come from the label above each table, not from the report title.
- 2012-2023 slide decks compare the current month with an earlier one, so most reports give
  two months. Duplicates across reports are checked; the most frequent value is kept.
- Ranks from OCR can be off by one when a row was missed; shares are not affected.
- 2014 reports are Chinese editions (currency names in Chinese); not extracted.

In git: the scripts, this README, `STATUS.md` (state, method periods, corrections and decisions),
`sources.csv` and `res_names.txt` (the archived links). Not in git: the reports, OCR output and scan state
(`todo*.txt`, `.done*`); the result is `../inputs/swift_rankings.csv`.

Tools: `curl`, `pdftotext` / `pdftoppm` (poppler), `tesseract` (English), Python 3 with Pillow.

## Checking a value by hand

1. Find the row in `../inputs/swift_rankings.csv`; `sources` lists every report and page
   (e.g. `swift_rmb_tracker_april_2019_slides p3; swift_rmb_tracker_april_2021_slides p3`).
2. Look up the report in `sources.csv` (column `file`) and open its `archive_url`.
3. On that page, read the ranking "RMB's share as a global payments currency" (by value; not the
   one excluding payments within the euro area) and the month label above the table. Each
   report shows the previous month; 2016-2023 slides also show the same month two years earlier.

## Manual check (21 Nov 2026)

20 months drawn at random (`scripts/swift_check_sample.py`, seed 2026; one per year 2014-2026 plus
7 more; 16 in method period B, 4 in C) were checked by hand against the archived reports
(`manual_check.csv`, `manual_check.html`): all 20 extracted USD shares match, including 2016-08
(42.50 in the first release).

## Full check (17 Dec 2026)

All 147 months used in `10_trend.py` (method periods B and C; 109 in B, 38 in C) were checked
by hand against the archived reports (`manual_check_all.csv`, `manual_check_all.html`; the 20
months of the first check carried over, column `sample`): all 147 extracted USD shares match.
Not checked, because not used in the estimation: 2012-2013 (method A) and the transition
Mar-Jun 2023 (T).

Checklists (`scripts/swift_check_sample.py`, runs from any folder):
- `uv run swift/scripts/swift_check_sample.py sample` - new random sample of 20 months; the seed
  is drawn, printed and part of the file name (`--seed 2026` reproduces the first check).
  Does not overwrite an existing checklist without `--force`.
- `uv run swift/scripts/swift_check_sample.py all` - all 147 months (`manual_check_all`), with every
  check already entered in a `manual_check*.csv` carried over (column `sample` = which sample).
- `uv run swift/scripts/swift_check_sample.py render [NAME]` - rebuild the HTML page from the CSV.
