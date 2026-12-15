"""Trim Quarto's bundled Reveal.js copies only in the generated Pages site."""

from hashlib import sha256
from pathlib import Path
import os
import re


def identical(a, b):
    return (a.is_file() and b.is_file() and not a.is_symlink() and not b.is_symlink()
            and sha256(a.read_bytes()).digest() == sha256(b.read_bytes()).digest())


def share_css(css, target):
    # Keep the original stylesheet URL working, even in previously cached HTML.
    size = css.stat().st_size
    css.write_text(f'@import url("{os.path.relpath(target, css.parent)}");\n')
    return size - css.stat().st_size


def compact_pages():
    site = Path('_site')
    root = site / 'teaching/2105603'
    shared = root / 'site_libs/revealjs'
    decks = sorted(root.glob('slides-2027/[ps][0-9][0-9]_files/libs/revealjs'))
    if not shared.is_dir() or not decks:
        return
    if site.is_symlink() or any(p.is_symlink() for p in site.rglob('*')):
        raise ValueError('Expected physical directories under _site')

    # Quarto loads line-highlight.js, not the optional highlight.js bundle.
    # If a page starts loading any optional bundle, leave that file in place.
    optional = ['dist/reveal.esm.js', 'plugin/highlight/highlight.js']
    optional += [str(p.relative_to(shared)) for p in shared.glob('plugin/*/*.esm.js')]
    # Match bundle URLs but ignore line-highlight.js and debugger annotations.
    names = [Path(n).name for n in optional]
    names.extend(['reveal.js.map', 'reveal.esm.js.map'])
    pattern = re.compile(r'''(?:[/"'`(])(''' + '|'.join(
        re.escape(n) for n in names) + r''')(?=["'`)?#])''')
    needed = set()
    direct_fonts = False
    for page in site.rglob('*'):
        if page.suffix.lower() not in {'.html', '.js', '.mjs', '.css', '.json', '.svg'}:
            continue
        text = page.read_text()
        if page.name == 'plugin.js' and 'highlight' in page.parts:
            # This bare npm import is not a relative browser URL.
            text = text.replace("from 'highlight.js'", "")
        needed.update(pattern.findall(text))
        if 'fonts' not in page.parts and re.search(r'(?:league-gothic|source-sans-pro)[\w-]*\.(?:ttf|woff|eot)', text):
            direct_fonts = True

    saved = 0
    for deck in decks:
        for name in optional:
            file = deck / name
            if file.name not in needed and identical(file, shared / name):
                saved += file.stat().st_size
                file.unlink()
        # These are optional debugger maps, already excluded for older decks.
        for name in ('reveal.js.map', 'reveal.esm.js.map'):
            file = deck / 'dist' / name
            if name not in needed and file.is_file():
                saved += file.stat().st_size
                file.unlink()

        if direct_fonts:
            continue
        theme = Path('dist/theme')
        for family in ('source-sans-pro', 'league-gothic'):
            folder = theme / 'fonts' / family
            css = folder / (family + '.css')
            fonts = [p.relative_to(deck) for p in (deck / folder).glob('*')
                     if p.suffix in {'.eot', '.ttf', '.woff'}]
            if not fonts or not all(identical(deck / f, shared / f) for f in [css, *fonts]):
                continue
            saved += share_css(deck / css, shared / css)
            for font in fonts:
                saved += (deck / font).stat().st_size
                (deck / font).unlink()
    print(f'Quarto asset savings: {saved} bytes')
