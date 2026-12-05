#!/usr/bin/env python3
"""Hide or release links to course 2105603 worked-solutions PDFs.

hide:    <a href="...weekNN-solutions.pdf">TEXT</a>
      -> <span class="solutions-pending" data-solutions-href="...">TEXT (released later)</span>
release: the reverse.
Usage: toggle_solutions.py hide|release FILE...
"""
import re, sys
SUFFIX = " (released later)"
A = re.compile(r'<a href="([^"]*week0\d-solutions\.pdf)">([^<]*)</a>')
S = re.compile(r'<span class="solutions-pending" data-solutions-href="([^"]*)">([^<]*?)' + re.escape(SUFFIX) + r'</span>')
mode, files = sys.argv[1], sys.argv[2:]
for f in files:
    t = open(f, encoding="utf-8").read()
    if mode == "hide":
        n = A.sub(lambda m: f'<span class="solutions-pending" data-solutions-href="{m[1]}">{m[2]}{SUFFIX}</span>', t)
    else:
        n = S.sub(lambda m: f'<a href="{m[1]}">{m[2]}</a>', t)
    if n != t:
        open(f, "w", encoding="utf-8").write(n)
        print("updated", f)
