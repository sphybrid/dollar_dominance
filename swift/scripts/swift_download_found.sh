#!/bin/sh
# Download every RMB Tracker found so far by swift_scan.sh (res_names.txt), one at a time.
# Unlike the download step at the end of swift_scan.sh, it handles file names with spaces
# (unique by full name) and skips files without a monthly currency ranking: Chinese/Japanese/
# Spanish editions, press releases, special reports and unrelated papers. Safe to run while the
# scan is still running and again later; files already in raw_pdfs/ are skipped.
# $1 = the SWIFT data folder.
S="$1"
WB="https://web.archive.org/web"
# lines: timestamp url filename (filename may contain spaces)
grep -i "rmb\|tracker" "$S/res_names.txt" | awk 'NF>=3' \
  | grep -iv "_ja\.\|_sc\.\|_tc\.\|zhsi\|_sp\.\|chinese\|press_release\|_pr\.\|_pr_\|pr_en\|special\|factsheet\|paper\|gpi\|cips\|UniversalConfirmation" \
  | awk '{fn=$3; for (i=4; i<=NF; i++) fn=fn " " $i; if (!(fn in seen)) {seen[fn]=1; print $1 "\t" $2 "\t" fn}}' \
  > "$S/found_to_download.tsv"
echo "$(wc -l < "$S/found_to_download.tsv") candidate files"
n_new=0
while IFS="$(printf '\t')" read -r ts url fn; do
  out="$S/raw_pdfs/$(printf '%s' "$fn" | tr ' ' '_')"
  [ -s "$out" ] && continue
  for try in 1 2 3; do
    curl -sL --max-time 120 -o "$out" "$WB/${ts}id_/${url}"
    file -b "$out" | grep -q PDF && break
    rm -f "$out"; sleep 15
  done
  if [ -s "$out" ]; then n_new=$((n_new+1)); echo "ok   $fn"; else echo "FAILED $fn"; fi
  sleep 3
done < "$S/found_to_download.tsv"
echo "new PDFs: $n_new; total: $(ls "$S/raw_pdfs" | wc -l)  $(date)"
