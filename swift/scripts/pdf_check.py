"""List risky PDF dictionary entries (scripts, auto-actions, attachments) in each file.

Looks at the raw bytes and at every FlateDecode stream (object streams can hide
dictionaries). Only reads bytes; nothing in the PDFs is executed.
Usage: python3 -I pdf_check.py <folder>
"""
import re
import sys
import zlib
from pathlib import Path

KEYS = rb"/(JavaScript|JS|OpenAction|AA|Launch|EmbeddedFile|EmbeddedFiles|RichMedia|XFA|SubmitForm|ImportData|GoToR|URI)(?![A-Za-z])"
STREAM = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.S)


def chunks(data: bytes):
    yield "raw", data
    for m in STREAM.finditer(data):
        try:
            yield "stream", zlib.decompress(m.group(1))
        except zlib.error:
            pass


def printable(b: bytes) -> str:
    return re.sub(r"[^\x20-\x7e]", ".", b.decode("latin-1"))


folder = Path(sys.argv[1])
summary = {}
for f in sorted(folder.iterdir()):
    hits = []
    for where, data in chunks(f.read_bytes()):
        for m in re.finditer(KEYS, data):
            ctx = data[max(0, m.start() - 40): m.end() + 80]
            if b"<<" in ctx or b"/S " in ctx or b"/Type" in ctx:
                hits.append((m.group(1).decode(), where, printable(ctx)))
    kinds = sorted({h[0] for h in hits})
    summary[f.name] = kinds
    if set(kinds) - {"URI"}:
        print(f"== {f.name}: {', '.join(kinds)}")
        seen = set()
        for k, where, ctx in hits:
            if k != "URI" and (k, ctx[:60]) not in seen:
                seen.add((k, ctx[:60]))
                print(f"   [{where}] {k}: {ctx}")

clean = [n for n, k in summary.items() if not set(k) - {"URI"}]
print(f"\n{len(summary)} files, {len(clean)} without scripts/actions/attachments "
      f"({sum('URI' in k for k in summary.values())} contain web links)")
