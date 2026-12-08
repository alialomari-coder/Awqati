"""Prepare an isolated verification artifact; preserve existing release/build outputs."""
from pathlib import Path
import compileall
import hashlib
import json
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / '.build-deps')]
from tools.build_translations import build_manifest_metadata
import buildVars


def main():
    evidence = ROOT/'docs/settings_reorganization'
    # Reuse only configobj from the bundled NVDA runtime, avoiding installation
    # and avoiding adding its entire library.zip (which shadows unittest).
    dependencies = ROOT/'development_baseline/settings-test-deps'
    dependencies.mkdir(exist_ok=True)
    with zipfile.ZipFile(ROOT/'development_baseline/nvda-2026.1-portable/library.zip') as archive:
        for name in archive.namelist():
            if name.startswith('configobj/') or name == 'validate.pyc':
                if '..' in Path(name).parts: raise RuntimeError('Unsafe bundled dependency path')
                archive.extract(name, dependencies)
    target = Path(tempfile.mkdtemp(prefix='settings-reorganization-artifact-', dir=ROOT/'development_baseline'))
    staging = target/'addon'
    mo = ROOT/'addon/locale/ar/LC_MESSAGES/nvda.mo'
    backup = evidence/'before/addon/locale/ar/LC_MESSAGES/nvda.mo'
    backup.parent.mkdir(parents=True, exist_ok=True)
    if mo.exists() and not backup.exists(): shutil.copy2(mo, backup)
    from babel.messages.pofile import read_po
    from babel.messages.mofile import write_mo
    with mo.with_suffix('.po').open('rb') as stream: catalog = read_po(stream, locale='ar')
    with mo.open('wb') as stream: write_mo(stream, catalog)
    shutil.copytree(ROOT/'addon', staging, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for name in ('COPYING.txt', 'DATA_SOURCES.md'): shutil.copy2(ROOT/name, staging/name)
    build_manifest_metadata(staging, pot_path=target/'messages.pot')
    package = target/f"awqati-{buildVars.addon_info['addon_version']}.nvda-addon"
    with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(staging.rglob('*')):
            if path.is_file(): archive.write(path, path.relative_to(staging).as_posix())
    compiled = all(compileall.compile_dir(str(ROOT/name), quiet=1) for name in ('addon', 'tests'))
    receipt = dict(package=str(package), sha256=hashlib.sha256(package.read_bytes()).hexdigest(),
                   compilePassed=compiled, releasePublished=False, installedInPersonalProfile=False)
    (evidence/'verification_artifact.json').write_text(json.dumps(receipt, indent=2), 'utf-8')
    print(json.dumps(receipt, indent=2))
    if not compiled: raise RuntimeError('Compilation failed')


if __name__ == '__main__': main()
