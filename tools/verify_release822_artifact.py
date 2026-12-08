"""Verify the acceptance artifact against source and the preserved release."""
from pathlib import Path
import ast
import gettext
import hashlib
import io
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / '.build-deps'), str(ROOT / 'tests')]
import buildVars
from babel.messages.pofile import read_po
from configobj import ConfigObj
from test_manifest_metadata_822 import (
    EXPECTED_DESCRIPTION_AR, EXPECTED_DESCRIPTION_EN,
    EXPECTED_SUMMARY_AR, EXPECTED_SUMMARY_EN,
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    before = json.loads((ROOT / 'delivery-local/release-8.2.2/before.json').read_text('utf-8'))
    changes = [name for name, sha in before.items()
               if digest((ROOT / name).read_bytes()) != sha]
    assert set(changes) <= {'buildVars.py', 'addon/locale/ar/LC_MESSAGES/nvda.po'}, changes
    metadata = (ROOT / 'buildVars.py').read_bytes()
    assert digest(metadata.replace(b'"addon_version": "8.2.2"', b'"addon_version": "8.2.1"')) == before['buildVars.py']
    po_name = 'addon/locale/ar/LC_MESSAGES/nvda.po'
    if po_name in changes:
        # Only the extra blank EOF line reported by git diff --check may change.
        assert digest((ROOT / po_name).read_bytes() + b'\n') == before[po_name]
    notice_before = (ROOT / 'delivery-local/release-8.2.2/DATA_SOURCES.md.before-eof-cleanup').read_bytes()
    notice = (ROOT / 'DATA_SOURCES.md').read_bytes()
    assert notice == notice_before or notice + b'\n' == notice_before
    old = ROOT / 'dist/awqati-8.2.1.nvda-addon'
    assert digest(old.read_bytes()) == 'ad925257005d160315bf30069fd5f51da44b103d36b5ef86f430838075db2851'
    package = ROOT / 'dist/awqati-8.2.2.nvda-addon'
    with zipfile.ZipFile(package) as archive, zipfile.ZipFile(old) as previous:
        names = archive.namelist()
        assert archive.testzip() is None
        assert len(names) == len(set(names))
        expected = {p.relative_to(ROOT / 'addon').as_posix() for p in (ROOT / 'addon').rglob('*')
                    if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')}
        assert set(names) == expected | {'manifest.ini', 'locale/ar/manifest.ini', 'COPYING.txt', 'DATA_SOURCES.md'}
        for name in expected:
            if not name.endswith('.mo'):
                assert archive.read(name) == (ROOT / 'addon' / name).read_bytes(), name
        manifests = [ConfigObj(io.BytesIO(archive.read(n)), encoding='utf-8', interpolation=False,
                              raise_errors=True) for n in ('manifest.ini', 'locale/ar/manifest.ini')]
        english, arabic = manifests
        assert english['name'] == 'awqati' and english['version'] == '8.2.2'
        for field in ('minimumNVDAVersion', 'lastTestedNVDAVersion', 'updateChannel', 'docFileName'):
            old_manifest = ConfigObj(io.BytesIO(previous.read('manifest.ini')), encoding='utf-8', interpolation=False)
            assert english[field] == old_manifest[field]
        assert english['summary'] == EXPECTED_SUMMARY_EN
        assert arabic['summary'] == EXPECTED_SUMMARY_AR
        assert english['description'] == EXPECTED_DESCRIPTION_EN
        assert arabic['description'] == EXPECTED_DESCRIPTION_AR
        assert english['changelog'] == buildVars.addon_info['addon_changelog']
        counts = {}
        for domain in ('nvda', 'calendar_converter'):
            location = f'locale/ar/LC_MESSAGES/{domain}'
            translator = gettext.GNUTranslations(io.BytesIO(archive.read(location + '.mo')))
            catalog = read_po(io.BytesIO(archive.read(location + '.po')), locale='ar')
            checked = 0
            for message in catalog:
                if message.id and isinstance(message.id, str):
                    assert message.string and not message.fuzzy, message.id
                    assert translator.gettext(message.id) == message.string, message.id
                    checked += 1
            counts[domain] = checked
            if domain == 'nvda':
                assert arabic['changelog'] == translator.gettext(english['changelog'])
        # The whole adapter includes all default gestures, command bodies and menu wiring.
        plugin = 'globalPlugins/awqati/nvda_adapter/plugin.py'
        assert archive.read(plugin) == previous.read(plugin)
        weather = 'globalPlugins/awqati/nvda_adapter/weather_control.py'
        assert archive.read(weather) == previous.read(weather)
        tree = ast.parse(archive.read(weather))
        method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == '_install_menu')
        actions = next(n.value for n in method.body if isinstance(n, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == 'actions' for t in n.targets))
        labels = [n.elts[0].value for n in actions.elts]
        assert labels == ['الحالة الحالية', 'توقعات اليوم', 'توقعات الأيام القادمة',
                          'فتح معلومات الطقس في نافذة نصية', 'تحديث الآن']
        settings_files = [n for n in names if n.endswith('.py') and ('settings' in n or n.endswith('/domain/weather.py'))]
        for name in settings_files:
            assert archive.read(name) == previous.read(name), name
        differences = [n for n in names if n not in previous.namelist() or archive.read(n) != previous.read(n)]
        assert set(names) == set(previous.namelist()), 'Unexpected added or removed package resource'
        assert set(differences) <= {
            'DATA_SOURCES.md', 'manifest.ini', 'locale/ar/manifest.ini',
            'locale/ar/LC_MESSAGES/nvda.po', 'locale/ar/LC_MESSAGES/nvda.mo',
            'locale/ar/LC_MESSAGES/calendar_converter.mo',
            'doc/ar/readme.md', 'doc/ar/readme.html', 'doc/en/readme.md', 'doc/en/readme.html',
            'globalPlugins/awqati/application/on_this_day.py',
            'globalPlugins/awqati/application/on_this_day_presentation.py',
            'globalPlugins/awqati/infrastructure/on_this_day_cache.py',
            'globalPlugins/awqati/infrastructure/on_this_day_wikipedia.py',
        }, differences
    result = dict(passed=True, package=str(package), sha256=digest(package.read_bytes()),
                  bytes=package.stat().st_size, files=len(names), source_changes=changes,
                  old_release_preserved=True, weather_commands=labels, settings_files_verified=len(settings_files),
                  catalogs=counts, differences_from_821=differences,
                  actual_nvda_acceptance='pending; no installation or interactive test performed')
    (ROOT / 'reports/RELEASE_822_ARTIFACT_VERIFICATION.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
