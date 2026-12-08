"""Remove only the unverified refresh menu entry from the exact .5 package."""
from pathlib import Path
import ast
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'delivery-local/alarm-weather-fix-20261122/awqati-8.2.3-dev20261122.5.nvda-addon'
OUT = ROOT / 'delivery-local/weather-menu-fallback-20261122'
VERSION = '8.2.3-dev20261122.6'
ENTRY = 'globalPlugins/awqati/nvda_adapter/weather_control.py'


def main():
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == 'ab0cbbae8370ad35e79bf5d2dd3aa7df4eed19d1323cdd57a03f757a591990a5'
    OUT.mkdir(exist_ok=True)
    target = OUT / ('awqati-' + VERSION + '.nvda-addon')
    with zipfile.ZipFile(BASE) as base:
        source = (ROOT / 'addon' / ENTRY).read_bytes()
        before, after = ast.parse(base.read(ENTRY)), ast.parse(source)
        actions = next(n for n in ast.walk(before) if isinstance(n, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == 'actions' for t in n.targets))
        removed = actions.value.elts.pop()
        assert len(actions.value.elts) == 3
        assert removed.elts[0].value == 'تحديث معلومات الطقس الآن'
        assert isinstance(removed.elts[2], ast.Attribute) and removed.elts[2].attr == 'refresh_now'
        assert ast.dump(before) == ast.dump(after), 'No other production change is permitted'
        replacements = {ENTRY: source, 'manifest.ini': base.read('manifest.ini').replace(
            b'version = 8.2.3-dev20261122.5', ('version = ' + VERSION).encode())}
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for info in base.infolist(): archive.writestr(info, replacements.get(info.filename, base.read(info.filename)))
    with zipfile.ZipFile(BASE) as base, zipfile.ZipFile(target) as archive:
        assert archive.namelist() == base.namelist() and archive.testzip() is None
        changed = [n for n in archive.namelist() if archive.read(n) != base.read(n)]
        assert set(changed) == set(replacements)
        for name in archive.namelist():
            if name.endswith('.py'): compile(archive.read(name), name, 'exec')
        preserved = len(archive.namelist()) - len(changed)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (OUT / (target.name + '.sha256')).write_text(digest + '  ' + target.name + '\n', 'utf8')
    result = dict(version=VERSION, base=str(BASE), baselineSHA256=hashlib.sha256(BASE.read_bytes()).hexdigest(),
        package=str(target), sha256=digest, bytes=target.stat().st_size, changedEntries=changed,
        unchangedEntries=preserved, installedInOwnerProfile=False, fallbackApplied=True,
        actualOwnerPopupVerified=False, ownerPopupBlocker='Computer Use reports higher integrity for nvda.exe')
    (OUT / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__': main()
