"""Build an isolated 8.2.5 trial without replacing any prior package."""
from pathlib import Path
import compileall
import hashlib
import json
import shutil
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'.build-deps')]
from tools.build_translations import build_manifest_metadata
import buildVars

def main():
    evidence=ROOT/'docs/prayer_angles_guard'
    staging=evidence/'package/addon'
    # Only refresh this task's own staging tree, leaving old releases intact.
    shutil.copytree(ROOT/'addon',staging,dirs_exist_ok=True,
        ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.pyo'))
    for name in ('COPYING.txt','DATA_SOURCES.md'):shutil.copy2(ROOT/name,staging/name)
    build_manifest_metadata(staging,pot_path=evidence/'messages.pot')
    package=ROOT/'dist'/f"awqati-{buildVars.addon_info['addon_version']}.nvda-addon"
    package.parent.mkdir(exist_ok=True)
    if package.exists():
        digest=hashlib.sha256(package.read_bytes()).hexdigest()[:12]
        retained=evidence/('previous-trial-'+digest+'.nvda-addon')
        if not retained.exists():shutil.copy2(package,retained)
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(staging.rglob('*')):
            if path.is_file():z.write(path,path.relative_to(staging).as_posix())
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        assert not any('__pycache__' in n or n.endswith(('.pyc','.pyo')) for n in z.namelist())
        assert b'8.2.5' in z.read('manifest.ini')
        for path in (ROOT/'addon/globalPlugins/awqati').rglob('*.py'):
            assert z.read(path.relative_to(ROOT/'addon').as_posix())==path.read_bytes()
    receipt=dict(package=str(package),sha256=hashlib.sha256(package.read_bytes()).hexdigest(),
        size=package.stat().st_size,staging=str(staging),
        compilePassed=compileall.compile_dir(str(ROOT/'addon'),quiet=1),
        installedInPersonalProfile=False,published=False)
    (evidence/'verification_artifact.json').write_text(json.dumps(receipt,indent=2),'utf-8')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
