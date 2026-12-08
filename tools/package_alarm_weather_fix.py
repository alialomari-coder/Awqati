"""Build the scoped .5 candidate from the exact .4 baseline; never install it."""
from pathlib import Path
import hashlib
import io
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.build-deps'))
from babel.messages.pofile import read_po
from babel.messages.mofile import write_mo

VERSION = '8.2.3-dev20261122.5'
OUT = ROOT / 'delivery-local/alarm-weather-fix-20261122'
BASE = ROOT / 'delivery-local/weather-menu-visible-20261122/awqati-8.2.3-dev20261122.4.nvda-addon'
CHANGED = tuple('globalPlugins/awqati/' + p for p in (
    'domain/personal_alarms.py', 'infrastructure/alarm_repository.py',
    'application/weather_service.py', 'nvda_adapter/alarm_dialogs.py',
    'nvda_adapter/weather_control.py', 'nvda_adapter/plugin.py'))


def main():
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == '4f8f5c6dc4864e409362755b6e17d9dcc1a35a3bcaf45cf3e3ab489ba675a8df'
    OUT.mkdir(exist_ok=True)
    target = OUT / ('awqati-' + VERSION + '.nvda-addon')
    replacements = {n: (ROOT / 'addon' / n).read_bytes() for n in CHANGED}
    with zipfile.ZipFile(BASE) as base:
        po_name = 'locale/ar/LC_MESSAGES/nvda.po'
        po = base.read(po_name).decode('utf8')
        for message, translation in (('Repeat alarm', 'تكرار التنبيه'),
                ('Refresh weather information now', 'تحديث معلومات الطقس الآن')):
            assert ('msgid "' + message + '"') not in po
            po += '\nmsgid "' + message + '"\nmsgstr "' + translation + '"\n'
        replacements[po_name] = po.encode('utf8')
        mo = io.BytesIO()
        write_mo(mo, read_po(io.BytesIO(replacements[po_name]), locale='ar'))
        replacements[po_name[:-2] + 'mo'] = mo.getvalue()
        for name in (po_name, po_name[:-2] + 'mo'):
            (ROOT / 'addon' / name).write_bytes(replacements[name])
        replacements['manifest.ini'] = base.read('manifest.ini').replace(
            b'version = 8.2.3-dev20261122.4', ('version = ' + VERSION).encode())
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for info in base.infolist():
                archive.writestr(info, replacements.get(info.filename, base.read(info.filename)))
    with zipfile.ZipFile(BASE) as base, zipfile.ZipFile(target) as archive:
        assert archive.namelist() == base.namelist() and archive.testzip() is None
        changed = [n for n in archive.namelist() if archive.read(n) != base.read(n)]
        assert set(changed) == set(replacements)
        for name in archive.namelist():
            if name.endswith('.py'): compile(archive.read(name), name, 'exec')
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (OUT / (target.name + '.sha256')).write_text(digest + '  ' + target.name + '\n', 'utf8')
    result = dict(version=VERSION, base=str(BASE), baselineSHA256=hashlib.sha256(BASE.read_bytes()).hexdigest(),
        package=str(target), sha256=digest, bytes=target.stat().st_size, changedEntries=changed,
        unchangedEntries=len(archive.namelist()) - len(changed), installedInOwnerProfile=False)
    (OUT / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__': main()
