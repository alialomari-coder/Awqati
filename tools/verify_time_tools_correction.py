"""Validate the isolated trial archive and exact scope; never install it."""
from pathlib import Path
import gettext
import hashlib
import io
import json
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.build-deps'), 'C:/NVDA/library.zip']
from configobj import ConfigObj
from babel.messages.pofile import read_po


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = ROOT / 'delivery-local/time-tools-correction-20261122'
    name = 'awqati-8.2.3-dev20261122.2.nvda-addon'
    package = out / 'build-workspace/dist' / name
    baseline = ROOT / 'development_baseline/time-tools-correction-20261122'
    before = json.loads((baseline / 'source.json').read_text('utf8'))
    changed = [n for n, sha in before.items() if digest(ROOT / n) != sha]
    allowed = {
        'addon/locale/ar/LC_MESSAGES/nvda.po',
        *('addon/globalPlugins/awqati/nvda_adapter/' + n for n in
          ('plugin.py', 'settings_panel.py', 'time_tools.py', 'world_clock_dialog.py')),
        'tools/run_time_tools_separation_checks.py',
        *('tests/' + n for n in ('multipress_history.py', 'test_time_tools_embedding.py',
          'test_time_tools_separation.py', 'time_tools_history.py')),
    }
    assert {Path(n).as_posix() for n in changed} <= allowed, changed
    assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip() == 'codex/time-tools-separation'
    tests = json.loads((ROOT / 'docs/time_tools_correction/unit.json').read_text())
    assert tests['successful'] and not tests['failures'] and not tests['errors']
    live = []
    for runtime in ('2026.1', 'installed'):
        for language in ('ar', 'en'):
            record = json.loads((ROOT / f'docs/time_tools_correction/{runtime}-{language}.json').read_text('utf8'))
            assert record['passed'] and record['exitCode'] == 0 and not record['errorsInLog'], record
            live.append(dict(version=record['version'], language=language, checks=len(record['checks'])))
    preservation = json.loads((ROOT / 'docs/time_tools_correction/preservation.json').read_text())
    assert all(preservation.values())
    source = ROOT / 'addon'
    expected = {p.relative_to(source).as_posix() for p in source.rglob('*')
                if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')}
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        assert archive.testzip() is None
        assert len(names) == len(set(names))
        assert set(names) == expected | {'manifest.ini', 'locale/ar/manifest.ini', 'COPYING.txt', 'DATA_SOURCES.md'}
        assert all(not n.startswith(('/', '\\')) and '..' not in Path(n).parts for n in names)
        for name in expected:
            if not name.endswith('.mo'):
                assert archive.read(name) == (source / name).read_bytes(), name
        python_count = 0
        for name in names:
            if name.endswith('.py'):
                compile(archive.read(name), name, 'exec', dont_inherit=True)
                python_count += 1
        manifest = ConfigObj(io.BytesIO(archive.read('manifest.ini')), encoding='utf8', interpolation=False, raise_errors=True)
        assert manifest['version'] == '8.2.3-dev20261122.2' and manifest['updateChannel'] == 'dev'
        assert manifest['name'] == 'awqati'
        for language in ('ar', 'en'):
            assert 'doc/' + language + '/' + manifest['docFileName'] in names
        counts = {}
        for domain in ('nvda', 'calendar_converter'):
            prefix = 'locale/ar/LC_MESSAGES/' + domain
            translation = gettext.GNUTranslations(io.BytesIO(archive.read(prefix + '.mo')))
            catalog = read_po(io.BytesIO(archive.read(prefix + '.po')), locale='ar')
            messages = [m for m in catalog if isinstance(m.id, str) and m.id]
            for message in messages:
                assert message.string and not message.fuzzy
                assert translation.gettext(message.id) == message.string
            counts[domain] = len(messages)
            if domain == 'nvda':
                assert translation.gettext('Clock Tools') == 'أدوات الساعة'
                assert translation.gettext('Open world clock.') == 'فتح الساعة العالمية.'
        with zipfile.ZipFile(ROOT / 'delivery-local/time-tools-trial-20261122/awqati-8.2.3-dev20261122.nvda-addon') as old:
            differences = sorted(n for n in set(names) | set(old.namelist())
                if n not in names or n not in old.namelist() or archive.read(n) != old.read(n))
            allowed_archive = {'locale/ar/LC_MESSAGES/calendar_converter.mo', 'manifest.ini', 'locale/ar/LC_MESSAGES/nvda.po', 'locale/ar/LC_MESSAGES/nvda.mo',
                *('globalPlugins/awqati/nvda_adapter/' + n for n in
                  ('plugin.py', 'settings_panel.py', 'time_tools.py', 'world_clock_dialog.py', 'clock_tools_menu.py'))}
            assert set(differences) <= allowed_archive, differences
    final = out / package.name
    shutil.copy2(package, final)
    sha = digest(final)
    final.with_suffix(final.suffix + '.sha256').write_text(sha + '  ' + final.name + '\n', 'ascii')
    result = dict(passed=True, package=str(final), sha256=sha, bytes=final.stat().st_size,
        files=len(names), python_files=python_count, catalogs=counts, unit_tests=tests['tests'],
        live=live, preservation=preservation, changed_existing=changed,
        package_differences_from_previous_trial=differences, installed=False, human_acceptance=False)
    (out / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
