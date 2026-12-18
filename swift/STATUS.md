# SWIFT RMB Tracker – status and decisions

(Moved from `Data/SWIFT/` into the code repository as `swift/` on 21 Nov 2026.)

Last updated: 21 November 2026, night. How-to for the scripts: `README.md`.

## Goal
Monthly SWIFT payment-currency shares (USD, EUR, CNY, JPY, GBP, CHF; global ranking and
ranking excluding payments within the euro area) for the R2 trend analysis (`10_trend.py`),
in particular the question whether the dollar's trend changed after 2022 ("months" question).

## Where things are
- `raw_pdfs/` – downloaded reports (Internet Archive; swift.com blocks automated downloads).
- `swift_rankings.csv` – extracted series (month, kind, currency, share, rank, method, n_sources,
  source). Current version is from the first 117 reports; `work/swift_rankings_prev.csv` = older.
- `work/` – text layer, OCR (200 dpi), 300 dpi page images, `rankings_ocr.csv`.
- `res_names.txt` – archived `swift-resource/<id>/download` links with original file names.
- `todo.txt` / `todo_ordered.txt` – links still to check (id timestamp url).

## State on 21 Nov 2026, 15:30
- 117 PDFs downloaded and security-checked (no JavaScript, launch actions, embedded files or
  forms; 3 PDFs from 2012 only open at page 1 = harmless OpenAction).
- 15:37: 66 more reports downloaded (183 PDFs in total), security check clean; OCR of the new
  reports started (step 2 below). These were found by the scan (`scripts/swift_download_found.sh`):
  Jul 2016–Apr 2017, Apr 2021–Dec 2022 (almost monthly), most of 2023–2024, Nov 2025,
  Feb–Oct 2026. These fill the 2016–2021 gap.
- Scan of numbered links: 2,128 of 2,842 IDs checked. The rest (~710, IDs < 25000 = oldest
  uploads, mostly 2015) is slow (~4 links/min). If the background scan stopped, resume with:
  ```
  S="$PWD"   # in Code/swift
  awk 'NF>=2{print $2}' res_names.txt | sed -E 's|.*swift-resource/([0-9]+).*|\1|' | sort -u > .done_ids
  awk '{id=$2; sub(/.*swift-resource\//,"",id); sub(/[^0-9].*/,"",id); print id, $1, $2}' res_pdf.txt \
    | sort -k1,1n -k2,2r | awk '!seen[$1]++' | grep -v -w -F -f .done_ids > todo.txt
  sh scripts/swift_scan.sh "$S"          # then: sh scripts/swift_download_found.sh "$S"
  ```
  (`swift_scan.sh`'s own download step dedupes by the first word of the file name only; use
  `swift_download_found.sh` for the downloads.)

## State after the second extraction (21 Nov 2026, evening)
- 183 PDFs; OCR and extraction done; `swift_rankings.csv` = 271 month-rankings
  (global 145 months, excl. euro area 126 months). Global: every month 2016-2024.
- USD months by method period: global A 9, B 92 (2014-01 to 2023-02), T 4, C 38 (2023-07 to
  2026-09); excl. euro area B 84 (2016-01 to 2023-02), T 4, C 38.
- Method periods revised with monthly 2023 data: **T = Mar-Jun 2023** transition (ISO 20022
  migration from 20 Mar 2023; exclude from trend regressions); **C from Jul 2023**.
- No systematic revisions: for 48 of 49 months the value two years later equals the first
  release. Exception: 2016-08 global (USD 42.50 first release vs 40.72 later) - unresolved.
- Remaining 37 conflicting duplicates are mostly small OCR differences (< 0.5 pp); the most
  frequent value is kept. Fixed: 2017-11 GBP misread (1.42), special editions excluded.
- Scan of numbered links still running (~700 IDs left, mostly 2015); new finds can be added
  with `swift_download_found.sh` + steps 2-3.

## State after the third extraction (21 Nov 2026, night)
- Scan of numbered links finished (all ~2,840 IDs); 296 PDFs in total (113 new, mostly 2013-2016,
  incl. Chinese/Japanese/Spanish editions). Security check clean (only the three known 2012
  OpenAction files). OCR, parse, combine done; previous result in
  `work/swift_rankings_before_2015scan.csv`.
- `swift_rankings.csv` = 288 month-rankings; global USD: A 11, B 109 (2014-01 to 2023-02, only
  2014-11 missing), T 4, C 38. Copied to `../inputs/swift_rankings.csv`; 10_trend.py rerun
  (only the 2014-2015 trend changed: +2.0 instead of +2.5 pp p.a.; N 130 -> 147).
- Fixes in swift_combine.py: the August 2014 report labels its ranking "Aug 2014" but shows July
  2014 (relabelled); all special editions excluded (Apr 2017 special had a different table).
- No new values for months that were already covered; still unresolved: 2016-08 (42.50 first
  release vs 40.72 two years later).

## Next steps (done for the first and second extraction; kept as how-to)
1. `python3 -I scripts/pdf_check.py raw_pdfs` on the new PDFs.
2. `sh scripts/swift_ocr.sh raw_pdfs work` (only new pages are processed).
3. `../.venv/bin/python -I scripts/swift_parse.py raw_pdfs work work/rankings_ocr.csv`
   (needs Pillow from the code repo's venv), then
   `python3 -I scripts/swift_combine.py work/rankings_ocr.csv work/text swift_rankings.csv`.
4. Resolve conflicting duplicates (see below), show coverage by method period.
5. Then decide with Paul how to add SWIFT to `10_trend.py` (proposal below).

## Known issues and decisions
- **One-month lag**: each report shows the previous month; the month comes from the label above
  each table, not from the report title.
- **Report formats**: 2024+ text layer (clean, side-by-side global / excl. euro area);
  2016–2023 slide decks (OCR; two months per page: current and two years earlier);
  2012–2015 images (OCR; two months: January 2012/2014 and current). 2014 reports are Chinese
  editions (currency names in Chinese) – not extracted (method period A anyway).
- **Method breaks** (column `method`):
  A until 2013 ("world payments", EUR #1, not comparable with B);
  B 2014 – Feb 2023 (MT 103/202);
  C from 2023 (MT 103/202 + ISO 20022 equivalent): excl. euro area changes in Apr 2023
  (EUR 31% → 11%), global by Sep 2023 (EUR 36% → 24%, USD 41–43% → 47%). Global Apr 2023 is
  flagged as uncertain.
- **Main series**: global ranking (more consistent across the 2023 break than excl. euro area).
- **Excluded tables**: trade-finance ranking (USD ~80%), country-pair rankings, press releases.
- **Removed / to fix**: 2013-09 (copy of 2012-01, label mix-up), 2018-01 global GBP (1.42, misread).
  Conflicts after the second run: 2017-11 global GBP (1.42 vs 7.42 → 7.42), 2017-12 values from
  `swift_rmb_tracker_special_edition_january2018 p9` (different table, EUR 29% vs 35.7%) →
  exclude that special edition. Ranks from OCR can be off by one; shares are fine.
- **Proposal for R2** (not yet decided): monthly trend for period C (Sep 2023–latest, single
  method) for the post-2022 question; period B as a second segment with a level break in 2023
  (method change, not a trend change); global ranking as main series.
