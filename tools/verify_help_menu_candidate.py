"""Read-only verification of the documentation-only delivery."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_help_menu_candidate import ROOT, BASE, EXPECTED_BASE, OUT, SPECS, Blocks, markdown_to_html


def main():
    audit = json.loads((OUT / 'verification.json').read_text('utf8'))
    package = OUT / 'awqati-8.2.3.nvda-addon'
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == EXPECTED_BASE
    assert hashlib.sha256(package.read_bytes()).hexdigest() == audit['sha256']
    assert (OUT / (package.name + '.sha256')).read_text('utf8') == audit['sha256'] + '  ' + package.name + '\n'
    with zipfile.ZipFile(BASE) as old, zipfile.ZipFile(package) as new:
        assert new.testzip() is None
        assert new.namelist() == old.namelist()
        assert [n for n in new.namelist() if new.read(n) != old.read(n)] == audit['changedEntries']
        for lang, filename, anchor, insertion, direction, title in SPECS:
            md = (ROOT / 'docs' / filename).read_text('utf8')
            assert md.count(insertion) == 1
            assert insertion + anchor in md
            assert md.replace(insertion, '', 1).encode('utf8') == old.read(f'doc/{lang}/readme.md')
            assert md.encode('utf8') == new.read(f'doc/{lang}/readme.md') == (ROOT / f'addon/doc/{lang}/readme.md').read_bytes()
            html = markdown_to_html(md, lang=lang, direction=direction, title=title)
            assert html.encode('utf8') == new.read(f'doc/{lang}/readme.html') == (ROOT / f'addon/doc/{lang}/readme.html').read_bytes()
            before, after, added = Blocks(), Blocks(), Blocks()
            before.feed(old.read(f'doc/{lang}/readme.html').decode('utf8'))
            after.feed(html)
            added.feed(markdown_to_html(insertion, lang=lang, direction=direction, title=title))
            i = after.items.index(added.items[0])
            assert after.items[i:i+3] == added.items
            assert after.items[:i] + after.items[i+3:] == before.items
            assert all(after.items.count(block) == 1 for block in added.items)
        for name in new.namelist():
            if name.endswith('.py'):
                compile(new.read(name), name, 'exec')
    print('PASS: bilingual insertion, source/Markdown/HTML fidelity, no duplicates, ZIP CRC, exact four-file delta, runtime preservation and SHA-256.')


if __name__ == '__main__':
    main()
