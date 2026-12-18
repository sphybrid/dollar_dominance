#!/bin/sh
# Find archived SWIFT RMB Tracker reports behind numbered swift.com download links.
# swift.com blocks automated downloads, so this uses the Internet Archive (Wayback Machine):
# for each archived link swift-resource/<id>/download, read the original file name from the
# archived Content-Disposition header (3 requests in parallel, 1 s pause), then download
# every file whose name contains "rmb" or "tracker" into raw_pdfs/.
#
# $1 = the SWIFT data folder. Uses todo.txt there (lines: id timestamp url) and appends to
# res_names.txt (lines: timestamp url filename). Order: IDs >= 150000 (2018-2021) first.
S="$1"; export S
WB="https://web.archive.org/web"
{ awk '$1>=150000' "$S/todo.txt"; awk '$1>=25000 && $1<150000' "$S/todo.txt"; awk '$1<25000' "$S/todo.txt"; } > "$S/todo_ordered.txt"

# each line: id timestamp url  ->  $1 $2 $3 in the inner script
xargs -P 3 -L 1 sh -c '
  for try in 1 2 3; do
    h=$(curl -sI --max-time 60 "https://web.archive.org/web/${2}id_/${3}") && [ -n "$h" ] && break
    until curl -s -o /dev/null --max-time 20 "https://web.archive.org/"; do sleep 60; done
  done
  fn=$(printf "%s" "$h" | grep -i "^content-disposition" | sed -E "s/.*filename=\"?([^\";]*)\"?.*/\1/" | tr -d "\r")
  echo "$2 $3 $fn" >> "$S/res_names.txt"
  sleep 1' _ < "$S/todo_ordered.txt"
echo "scan done: $(date)"

# download all RMB trackers found (English slides/reports; skip Japanese/Chinese duplicates,
# press releases and unrelated papers)
grep -i "rmb\|tracker" "$S/res_names.txt" | awk 'NF>=3' \
  | grep -iv "_ja\.\|_sc\.\|_tc\.\|factsheet\|paper\|gpi\|chinese\|_pr_\|pr_en\|UniversalConfirmation" \
  | sort -k3,3 -u | while read ts url fn; do
  [ -s "$S/raw_pdfs/$fn" ] && continue
  for try in 1 2 3; do
    curl -sL --max-time 120 -o "$S/raw_pdfs/$fn" "$WB/${ts}id_/${url}"
    file -b "$S/raw_pdfs/$fn" | grep -q PDF && break
    rm -f "$S/raw_pdfs/$fn"; sleep 10
  done
  [ -s "$S/raw_pdfs/$fn" ] || echo "FAILED $fn"
  sleep 2
done
echo "downloads done: $(ls "$S/raw_pdfs" | wc -l) PDFs  $(date)"
