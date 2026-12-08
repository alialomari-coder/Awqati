"""Build a minimal 8.2.3 candidate from the immutable reviewed package."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'delivery-local/final-menu-8.2.3/awqati-8.2.3.nvda-addon'
PACKAGE = ROOT / 'dist/awqati-8.2.3.nvda-addon'
OUT = ROOT / 'reports/menu-revision'
EXPECTED_BASE = '1daaf95913ad5a9ae8f342ee9a3c68506fced6b0909c5fde3d8733133da4cbd0'
MENU = 'globalPlugins/awqati/nvda_adapter/clock_tools_menu.py'
CHANGED = {MENU} | {f'doc/{lang}/readme.{ext}' for lang in ('ar', 'en') for ext in ('md', 'html')}


def main():
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == EXPECTED_BASE
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(BASE) as old:
        before = old.read(MENU).decode('utf8')
        after = (ROOT / 'addon' / MENU).read_text('utf8')
        assert after == before.replace('            self.append(self.menu, "qibla", _("Show Qibla direction"))\n', '')
        # Preserve all other entries, including metadata, translations and services.
        with zipfile.ZipFile(PACKAGE, 'w') as new:
            for entry in old.infolist():
                data = (ROOT / 'addon' / entry.filename).read_bytes() if entry.filename in CHANGED else old.read(entry)
                new.writestr(entry, data)
    with zipfile.ZipFile(BASE) as old, zipfile.ZipFile(PACKAGE) as new:
        assert old.namelist() == new.namelist()
        assert new.testzip() is None
        changed = [name for name in old.namelist() if old.read(name) != new.read(name)]
        assert set(changed) == CHANGED
        for name in new.namelist():
            if name.endswith('.py'):
                compile(new.read(name), name, 'exec')
        result = dict(baseline=str(BASE), baselineSHA256=EXPECTED_BASE,
            package=str(PACKAGE), sha256=hashlib.sha256(PACKAGE.read_bytes()).hexdigest(),
            bytes=PACKAGE.stat().st_size, entries=len(new.namelist()), changedEntries=changed,
            unchangedEntries=len(new.namelist())-len(changed),
            onlyRuntimeChange='Removed Qibla menu append statement',
            allOtherRuntimeAndDataByteIdentical=True, pagesByteIdentical=True,
            version='8.2.3', candidate=True, installedInOwnerProfile=False, published=False)
    (OUT / 'package-verification.json').write_text(json.dumps(result, indent=2), 'utf8')
    (ROOT / 'dist' / (PACKAGE.name+'.sha256')).write_text(result['sha256']+'  '+PACKAGE.name+'\n', 'utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
