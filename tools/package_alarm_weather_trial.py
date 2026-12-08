"""Build dev .3 strictly from the successful dev .2 archive; never install it."""
from pathlib import Path
import ast
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'delivery-local/time-tools-correction-20261122/awqati-8.2.3-dev20261122.2.nvda-addon'
VERSION = '8.2.3-dev20261122.3'
OUTPUT = ROOT / 'delivery-local/alarm-weather-trial-20261122'
CHANGED = tuple('globalPlugins/awqati/' + p for p in (
    'domain/personal_alarms.py', 'application/personal_alarms.py',
    'application/weather_formatters.py', 'nvda_adapter/alarm_dialogs.py',
    'nvda_adapter/weather_control.py', 'nvda_adapter/plugin.py'))


def main():
    evidence = ROOT / 'docs/alarm_weather_trial'
    assert json.loads((evidence / 'focused.json').read_text('utf8'))['passed']
    for runtime in ('2026.1', 'installed'):
        for language in ('ar', 'en'):
            result = json.loads((evidence / (runtime + '-' + language + '.json')).read_text('utf8'))
            assert result['passed'] and result['processRestart']['passed'] and not result['errorsInLog']
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == '3212b5617bf31afd0edfd1f2c0fd921adb747669faef9b86dfc0f4c053a6b1d9'
    OUTPUT.mkdir(exist_ok=True)
    target = OUTPUT / ('awqati-' + VERSION + '.nvda-addon')
    replacements = {name: (ROOT / 'addon' / name).read_bytes() for name in CHANGED}
    for name, data in replacements.items():
        compile(data, name, 'exec')
    gate = ast.parse(replacements['globalPlugins/awqati/nvda_adapter/weather_control.py'])
    assert next(ast.literal_eval(n.value) for n in gate.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'TOOLS_MENU_ENABLED' for t in n.targets)) is False
    with zipfile.ZipFile(BASE) as base:
        manifest = base.read('manifest.ini').decode('utf8')
        assert manifest.count('version = 8.2.3-dev20261122.2') == 1
        replacements['manifest.ini'] = manifest.replace('version = 8.2.3-dev20261122.2', 'version = ' + VERSION).encode('utf8')
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for info in base.infolist():
                archive.writestr(info, replacements.get(info.filename, base.read(info.filename)))
    with zipfile.ZipFile(BASE) as base, zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None and archive.namelist() == base.namelist()
        changed = [name for name in archive.namelist() if archive.read(name) != base.read(name)]
        assert set(changed) == set(replacements)
        assert all(archive.read(n) == data for n, data in replacements.items())
        for name in archive.namelist():
            if name.endswith('.py'):
                compile(archive.read(name), name, 'exec')
        unchanged = len(archive.namelist()) - len(changed)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (OUTPUT / (target.name + '.sha256')).write_text(digest + '  ' + target.name + '\n', 'utf8')
    result = dict(version=VERSION, base=str(BASE), baselineSHA256=hashlib.sha256(BASE.read_bytes()).hexdigest(),
        package=str(target), sha256=digest, bytes=target.stat().st_size, changedEntries=changed,
        unchangedEntries=unchanged, weatherMenuVisible=False, installed=False)
    (OUTPUT / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
