"""Re-run the previous 48 failures / two errors against frozen .2 and .3.

Both workspaces use identical copies of the pre-correction tests and the same
embedded interpreter, legacy dist package and fixtures. Owner files are read-only.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'docs/weather_menu_visible'
WORK = ROOT / 'development_baseline/weather-menu-comparison'
PACKAGES = {
    '2': ROOT / 'delivery-local/time-tools-correction-20261122/awqati-8.2.3-dev20261122.2.nvda-addon',
    '3': ROOT / 'delivery-local/alarm-weather-trial-20261122/awqati-8.2.3-dev20261122.3.nvda-addon',
}


def prepare():
    AUDIT.mkdir(exist_ok=True)
    previous = json.loads((ROOT / 'docs/alarm_weather_trial/full.json').read_text('utf8'))
    (AUDIT / 'previous-full.json').write_text(json.dumps(previous, ensure_ascii=False, indent=2), 'utf8')
    names = sorted({re.match(r'^\w+ \(([^)]+)\)', row[0]).group(1)
                    for kind in ('failures', 'errors') for row in previous[kind]})
    (AUDIT / 'comparison-methods.json').write_text(json.dumps(names, indent=2), 'utf8')
    for version, package in PACKAGES.items():
        workspace = WORK / version
        if workspace.exists():
            raise RuntimeError('Frozen comparison workspace already exists: ' + str(workspace))
        workspace.mkdir(parents=True)
        for directory in ('tests', 'tools'):
            shutil.copytree(ROOT / directory, workspace / directory, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for file in ROOT.iterdir():
            if file.is_file() and file.suffix in ('.py', '.md', '.tpl', '.txt'):
                shutil.copyfile(file, workspace / file.name)
        for file in (ROOT / 'docs').rglob('*.json'):
            if 'weather_menu_visible' in file.parts:
                continue
            dest = workspace / file.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, dest)
        (workspace / 'dist').mkdir()
        shutil.copyfile(ROOT / 'dist/awqati-8.2.2.nvda-addon', workspace / 'dist/awqati-8.2.2.nvda-addon')
        shutil.copytree(ROOT / 'development_baseline/multipress-audit', workspace / 'development_baseline/multipress-audit')
        with zipfile.ZipFile(package) as archive:
            for name in archive.namelist():
                if name == 'manifest.ini':
                    # Source trees use manifest.ini.tpl; the generated archive
                    # manifest was never an addon source resource in the old run.
                    continue
                target = workspace / 'addon' / name
                if not target.resolve().is_relative_to((workspace / 'addon').resolve()):
                    raise ValueError('Unsafe archive entry')
                if name.endswith('/'):
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(name))
        (workspace / 'package-reference.json').write_text(json.dumps(dict(
            package=str(package), sha256=hashlib.sha256(package.read_bytes()).hexdigest())), 'utf8')
    print('Frozen comparison workspaces prepared; methods:', len(names))


def run(version):
    workspace = WORK / version
    sys.path[:0] = [str(workspace), str(workspace / 'tests'), str(workspace / 'addon/globalPlugins'),
                   str(ROOT / '.build-deps'), 'C:/NVDA/library.zip']
    if not sys.flags.isolated:
        os.environ['PYTHONPATH'] = os.pathsep.join((str(workspace / 'addon/globalPlugins'), str(workspace / 'tests'), str(workspace)))
    names = json.loads((AUDIT / 'comparison-methods.json').read_text('utf8'))
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    prefix = 'comparison-' if sys.flags.isolated else 'comparison-normal-'
    with (AUDIT / (prefix + version + '.log')).open('w', encoding='utf8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    summary = dict(version=version, tests=result.testsRun,
        failures=[(str(test), trace) for test, trace in result.failures],
        errors=[(str(test), trace) for test, trace in result.errors], skipped=result.skipped,
        passed=result.wasSuccessful(), reference=json.loads((workspace / 'package-reference.json').read_text('utf8')))
    (AUDIT / (prefix + version + '.json')).write_text(json.dumps(summary, ensure_ascii=False, indent=2), 'utf8')
    print(version, 'tests', result.testsRun, 'failure records', len(result.failures), 'errors', len(result.errors))


if __name__ == '__main__':
    if '--prepare' in sys.argv:
        prepare()
    else:
        run(sys.argv[1])
