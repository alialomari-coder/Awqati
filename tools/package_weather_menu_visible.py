"""Create a candidate trial from .3, changing menu visibility and version only."""
from pathlib import Path
import ast
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery-local/weather-menu-visible-20261122'
BASE = ROOT / 'delivery-local/alarm-weather-trial-20261122/awqati-8.2.3-dev20261122.3.nvda-addon'
VERSION = '8.2.3-dev20261122.4'
WEATHER = 'globalPlugins/awqati/nvda_adapter/weather_control.py'


def main():
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == '4e414e6f585546f166b13c6c45268d2879fb368abfd6c1d5e8b046970edc9f2d'
    OUT.mkdir(exist_ok=True)
    target = OUT / ('awqati-' + VERSION + '.nvda-addon')
    with zipfile.ZipFile(BASE) as base:
        current = (ROOT / 'addon' / WEATHER).read_bytes()
        old_tree, new_tree = ast.parse(base.read(WEATHER)), ast.parse(current)
        gate = next(n for n in new_tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'TOOLS_MENU_ENABLED' for t in n.targets))
        assert ast.literal_eval(gate.value) is True
        gate.value = ast.Constant(False)
        assert ast.dump(old_tree) == ast.dump(new_tree), 'Only visibility may change in production'
        replacements = {WEATHER: current,
            'manifest.ini': base.read('manifest.ini').replace(b'version = 8.2.3-dev20261122.3', b'version = 8.2.3-dev20261122.4')}
        for name in base.namelist():
            if name.startswith('globalPlugins/') and not name.endswith('/') and name != WEATHER:
                assert (ROOT / 'addon' / name).read_bytes().replace(b'\r\n', b'\n') == base.read(name).replace(b'\r\n', b'\n'), name
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for info in base.infolist():
                archive.writestr(info, replacements.get(info.filename, base.read(info.filename)))
    with zipfile.ZipFile(BASE) as base, zipfile.ZipFile(target) as archive:
        assert archive.namelist() == base.namelist() and archive.testzip() is None
        changed = [n for n in archive.namelist() if archive.read(n) != base.read(n)]
        assert set(changed) == set(replacements)
        for name in archive.namelist():
            if name.endswith('.py'):
                compile(archive.read(name), name, 'exec')
        preserved = len(archive.namelist()) - len(changed)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (OUT / (target.name + '.sha256')).write_text(digest + '  ' + target.name + '\n', 'utf8')
    result = dict(version=VERSION, package=str(target), sha256=digest, bytes=target.stat().st_size,
        base=str(BASE), baselineSHA256=hashlib.sha256(BASE.read_bytes()).hexdigest(), changedEntries=changed,
        unchangedEntries=preserved, productionBehaviorChange='TOOLS_MENU_ENABLED: False -> True',
        weatherMenuVisible=True, installedInOwnerProfile=False)
    (OUT / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
