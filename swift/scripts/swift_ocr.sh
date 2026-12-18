#!/bin/sh
# Text layer and OCR of every SWIFT PDF (used to find the ranking pages).
# $1 = folder with PDFs, $2 = work folder. Creates text/ (pdftotext -layout, one file per
# PDF) and ocr/ (tesseract, 200 dpi, one file per page). Skips what is already done.
IN="$1"; OUT="$2"
mkdir -p "$OUT/text" "$OUT/png200" "$OUT/ocr"
for f in "$IN"/*; do
  b=$(basename "$f"); b="${b%.*}"
  [ -s "$OUT/text/$b.txt" ] || pdftotext -layout "$f" "$OUT/text/$b.txt" 2>/dev/null
  ls "$OUT/png200/$b"-*.png >/dev/null 2>&1 || pdftoppm -r 200 -png "$f" "$OUT/png200/$b" 2>/dev/null
  for p in "$OUT/png200/$b"-*.png; do
    o="$OUT/ocr/$(basename "${p%.png}")"
    [ -s "$o.txt" ] || tesseract "$p" "$o" --psm 4 -l eng >/dev/null 2>&1
  done
done
echo "OCR done: $(ls "$OUT/ocr" | wc -l) pages  $(date)"
