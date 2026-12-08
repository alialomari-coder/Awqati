"""Strictly compare the final package to the accepted 8.2.2 package."""
from pathlib import Path
import ast
import difflib
import gettext
import hashlib
import io
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / '.build-deps'), str(ROOT / 'tests')]
sys.path.append('C:/NVDA/library.zip')
from configobj import ConfigObj
from babel.messages.pofile import read_po
from test_manifest_metadata_822 import (EXPECTED_DESCRIPTION_AR, EXPECTED_DESCRIPTION_EN,
    EXPECTED_SUMMARY_AR, EXPECTED_SUMMARY_EN)

BASE = ROOT / 'delivery-local/release-8.2.2-final-adjustments'
PACKAGE = ROOT / 'dist/awqati-8.2.2.nvda-addon'
WEATHER = 'globalPlugins/awqati/nvda_adapter/weather_control.py'
MANIFESTS = ('manifest.ini', 'locale/ar/manifest.ini')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    before = json.loads((BASE / 'before.json').read_text('utf-8'))
    previous_path = BASE / 'dist/awqati-8.2.2.nvda-addon'
    assert sha(previous_path.read_bytes()) == before['dist/awqati-8.2.2.nvda-addon']
    allowed_source = {'addon/' + WEATHER, 'addon/locale/ar/LC_MESSAGES/nvda.po',
                      'buildVars.py', 'changelog.md', 'tests/test_manifest_metadata_822.py',
                      'reports/AWQATI_8_2_2_ACCEPTANCE_BUILD_REPORT_2026-11-21.md',
                      'dist/awqati-8.2.2.nvda-addon'}
    changed_sources = [n for n, h in before.items() if sha((ROOT / n).read_bytes()) != h]
    assert set(changed_sources) <= allowed_source, changed_sources
    for name in ('buildVars.py', 'addon/locale/ar/LC_MESSAGES/nvda.po', 'changelog.md'):
        old = (BASE / name).read_bytes().decode('utf-8')
        expected = old.replace('Version 8.2.2 — in preparation', 'Version 8.2.2').replace(
            'الإصدار 8.2.2 — قيد الإعداد', 'الإصدار 8.2.2').replace(
            '# 8.2.2 — قيد الإعداد، 21 نوفمبر 2026', '# 8.2.2 — 21 نوفمبر 2026')
        assert (ROOT / name).read_bytes().decode('utf-8') == expected, name
    differences = []
    text_diffs = []
    with zipfile.ZipFile(PACKAGE) as current, zipfile.ZipFile(previous_path) as previous:
        names = current.namelist()
        assert current.testzip() is None
        assert len(names) == len(set(names))
        assert set(names) == set(previous.namelist())
        expected_names = {p.relative_to(ROOT / 'addon').as_posix() for p in (ROOT / 'addon').rglob('*')
                          if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')}
        assert set(names) == expected_names | {*MANIFESTS, 'COPYING.txt', 'DATA_SOURCES.md'}
        for name in expected_names:
            if not name.endswith('.mo'):
                assert current.read(name) == (ROOT / 'addon' / name).read_bytes(), name
        for name in names:
            old, new = previous.read(name), current.read(name)
            if old != new:
                differences.append(dict(path=name, old_sha256=sha(old), new_sha256=sha(new),
                                        old_bytes=len(old), new_bytes=len(new)))
                if not name.endswith('.mo'):
                    text_diffs.extend(difflib.unified_diff(old.decode('utf-8').splitlines(True),
                        new.decode('utf-8').splitlines(True), fromfile='previous/' + name, tofile='final/' + name))
        assert {d['path'] for d in differences} == {*MANIFESTS, WEATHER,
                    'locale/ar/LC_MESSAGES/nvda.po', 'locale/ar/LC_MESSAGES/nvda.mo',
                    'locale/ar/LC_MESSAGES/calendar_converter.mo'}
        for path, summary, description in zip(MANIFESTS,
                (EXPECTED_SUMMARY_EN, EXPECTED_SUMMARY_AR), (EXPECTED_DESCRIPTION_EN, EXPECTED_DESCRIPTION_AR)):
            new = ConfigObj(io.BytesIO(current.read(path)), encoding='utf-8', interpolation=False)
            old = ConfigObj(io.BytesIO(previous.read(path)), encoding='utf-8', interpolation=False)
            assert new['summary'] == old['summary'] == summary
            assert new['description'] == old['description'] == description
            for key in old:
                if key != 'changelog':
                    assert new[key] == old[key], key
            expected = old['changelog'].replace(' — in preparation', '').replace(' — قيد الإعداد', '')
            assert new['changelog'] == expected
        tree = ast.parse(current.read(WEATHER))
        prior_tree = ast.parse(previous.read(WEATHER))
        methods = lambda t: {n.name: ast.dump(n) for n in ast.walk(t) if isinstance(n, ast.FunctionDef)}
        old_methods, new_methods = methods(prior_tree), methods(tree)
        assert old_methods.keys() == new_methods.keys()
        assert {n for n in old_methods if old_methods[n] != new_methods[n]} == {'__init__', 'close'}
        assert next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'TOOLS_MENU_ENABLED' for t in n.targets)) is False
        catalogs = {}
        for domain in ('nvda', 'calendar_converter'):
            prefix = f'locale/ar/LC_MESSAGES/{domain}'
            translator = gettext.GNUTranslations(io.BytesIO(current.read(prefix + '.mo')))
            prior_translator = gettext.GNUTranslations(io.BytesIO(previous.read(prefix + '.mo')))
            old_messages = {k: v for k, v in prior_translator._catalog.items() if k}
            new_messages = {k: v for k, v in translator._catalog.items() if k}
            if domain == 'nvda':
                old_messages = {k.replace('Version 8.2.2 — in preparation', 'Version 8.2.2')
                    if isinstance(k, str) else k:
                    v.replace('الإصدار 8.2.2 — قيد الإعداد', 'الإصدار 8.2.2')
                    for k, v in old_messages.items()}
            assert new_messages == old_messages, domain
            assert {k: v for k, v in translator._info.items() if k != 'pot-creation-date'} == {
                k: v for k, v in prior_translator._info.items() if k != 'pot-creation-date'}, domain
            catalog = read_po(io.BytesIO(current.read(prefix + '.po')), locale='ar')
            count = 0
            for message in catalog:
                if message.id and isinstance(message.id, str):
                    assert message.string and not message.fuzzy
                    assert translator.gettext(message.id) == message.string
                    assert 'قيد الإعداد' not in message.id + message.string
                    assert 'in preparation' not in message.id + message.string
                    count += 1
            catalogs[domain] = count
        help_files = [n for n in names if n.startswith(('doc/ar/', 'doc/en/'))]
        for name in help_files:
            assert current.read(name) == previous.read(name)
        settings_files = [n for n in names if n.endswith('.py') and 'settings' in n]
        for name in settings_files:
            assert current.read(name) == previous.read(name)
    result = dict(passed=True, package=str(PACKAGE), sha256=sha(PACKAGE.read_bytes()),
                  bytes=PACKAGE.stat().st_size, files=len(names),
                  previous_sha256=before['dist/awqati-8.2.2.nvda-addon'],
                  differences=differences, source_changes=changed_sources,
                  help_files_unchanged=help_files, settings_files_unchanged=len(settings_files),
                  catalogs=catalogs, all_other_package_bytes_unchanged=True,
                  converter_binary_difference='POT creation timestamp only; all translations identical',
                  gestures_and_plugin_byte_identical=True, menu_registration_enabled=False,
                  actual_nvda_retest=False, installation_performed=False,
                  publication_performed=False, final_tag_created=False)
    output = ROOT / 'reports/RELEASE_822_FINAL_ADJUSTMENTS_VERIFICATION.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    (ROOT / 'reports/RELEASE_822_FINAL_ADJUSTMENTS_PACKAGE.diff').write_text(''.join(text_diffs), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
