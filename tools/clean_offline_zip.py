#!/usr/bin/env python3
"""Rebuild thermodynamics-offline.zip without the week03-05 worked solutions.

Usage: clean_offline_zip.py SRC.zip DST.zip
Drops the three solutions PDFs, turns their links into "(released later)" labels,
adjusts the README/home wording, and refreshes MANIFEST.json hashes.
Entry order, timestamps, permissions and compression are preserved.
"""
import sys, re, json, hashlib, zipfile
src, dst = sys.argv[1], sys.argv[2]
TOP = 'thermodynamics-offline/'
DROP = re.compile(r'teaching/2105603/files/week0\d-solutions\.pdf$')
A = re.compile(r'<a href="([^"]*week0\d-solutions\.pdf)">([^<]*)</a>')
SUFFIX = " (released later)"
README = [
 ("Student-facing worked solutions are included; attempt the worksheet first.",
  "Worked solutions are not included in this package; they will be released later."),
 ("six-page worksheet,\nfour-page worked solutions, four-page Lab guide and optional background PDF are\nincluded locally.",
  "six-page worksheet,\nfour-page Lab guide and optional background PDF are\nincluded locally."),
 ("six-page worksheet, four-page Lab guide,\nfour-page worked solutions and optional background reading are included.",
  "six-page worksheet, four-page Lab guide\nand optional background reading are included."),
 ("the 32-slide deck, two-page Lab guide and five-page worked solutions are included.",
  "the 32-slide deck and two-page Lab guide are included."),
 ("Attempt calculations before opening worked solutions. ", "Worked solutions will be released later. "),
]
INDEX = [
 ("six-page worksheet, four-page worked solutions, four-page Lab guide and optional background PDF are included locally",
  "six-page worksheet, four-page Lab guide and optional background PDF are included locally"),
 ("four-page guide, four-page worked solutions and optional background are included locally",
  "four-page guide and optional background are included locally"),
 ("The 32-slide deck, two-page Lab guide and five-page worked solutions are included. Attempt each calculation before opening the solutions.",
  "The 32-slide deck and two-page Lab guide are included. Worked solutions will be released later."),
]
def apply(text, pairs, name):
    for old, new in pairs:
        if text.count(old) != 1:
            sys.exit(f"expected exactly one match in {name}: {old[:50]!r} (found {text.count(old)})")
        text = text.replace(old, new)
    return text
zin = zipfile.ZipFile(src)
out = {}   # name -> bytes
dropped, changed = [], []
for info in zin.infolist():
    name = info.filename
    data = zin.read(name)
    rel = name[len(TOP):] if name.startswith(TOP) else name
    if DROP.search(rel):
        dropped.append(rel); continue
    if rel == 'README.txt':
        new = apply(data.decode('utf-8'), README, rel).encode('utf-8')
    elif rel == 'index.html':
        new = apply(data.decode('utf-8'), INDEX, rel).encode('utf-8')
    elif rel.endswith('.html'):
        t = data.decode('utf-8')
        n = A.sub(lambda m: f'<span class="solutions-pending" data-solutions-href="{m[1]}">{m[2]}{SUFFIX}</span>', t)
        new = n.encode('utf-8')
    else:
        new = data
    if new != data: changed.append(rel)
    out[name] = new
if len(dropped) != 3: sys.exit(f"expected 3 solutions PDFs, found {dropped}")
mname = TOP + 'MANIFEST.json'
manifest = json.loads(out[mname].decode('utf-8'))
for rel in dropped: del manifest[rel]
for rel in changed:
    if rel in manifest: manifest[rel] = hashlib.sha256(out[TOP + rel]).hexdigest()
raw = zin.read(mname).decode('utf-8')
indent = 2 if raw.startswith('{\n  "') else None
out[mname] = (json.dumps(manifest, indent=indent, ensure_ascii=False) + ('\n' if raw.endswith('\n') else '')).encode('utf-8')
with zipfile.ZipFile(dst, 'w') as zout:
    for info in zin.infolist():
        if info.filename not in out: continue
        ni = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        ni.compress_type = info.compress_type
        ni.external_attr = info.external_attr
        ni.create_system = info.create_system
        zout.writestr(ni, out[info.filename], compresslevel=9 if info.compress_type == zipfile.ZIP_DEFLATED else None)
print("dropped:", dropped)
print("changed:", changed)
