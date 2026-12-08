"""Create a scoped trial from the preserved stable 8.2.5; never install."""
from pathlib import Path
import hashlib
import io
import json
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'.build-deps'))
from babel.messages.pofile import read_po
from babel.messages.mofile import write_mo

OUT = ROOT/'docs/iqama_alert_trial'
BASE = ROOT/'docs/release_8_2_5_listfix/awqati-8.2.5-final-listfix.nvda-addon'
VERSION = '8.2.6-dev20261201.1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert sha(BASE) == '81e5eda534625ebd3715195ee8a06dd4fe897ce80a3061a4f4a63f369f99f806'
    code_root = OUT/'before/addon/globalPlugins/awqati'
    code = ['globalPlugins/awqati/'+p.relative_to(code_root).as_posix() for p in code_root.rglob('*.py')]
    paths = code+[f'doc/{l}/readme.{e}' for l in ('ar','en') for e in ('md','html')]+['locale/ar/LC_MESSAGES/nvda.po']
    replacements = {n:(ROOT/'addon'/n).read_bytes() for n in paths}
    mo = io.BytesIO()
    write_mo(mo, read_po(io.BytesIO(replacements['locale/ar/LC_MESSAGES/nvda.po']), locale='ar'))
    replacements['locale/ar/LC_MESSAGES/nvda.mo'] = mo.getvalue()
    target = OUT/f'awqati-{VERSION}.nvda-addon'
    with zipfile.ZipFile(BASE) as base:
        for n in code:
            assert base.read(n).decode('utf8').replace('\r\n','\n') == (OUT/'before/addon'/n).read_text('utf8'), n
        for n, text in (
            ('manifest.ini', 'Trial: optional alerts at estimated Iqama for each prayer; default Silent. Uses existing WAV controls and alert policies.'),
            ('locale/ar/manifest.ini', 'تجريبي: تنبيه اختياري عند الإقامة لكل صلاة، والقيمة الافتراضية كتم، مع عناصر WAV وسياسات التنبيه الحالية.')):
            manifest = base.read(n).decode('utf8')
            manifest = re.sub(r'^version = .*$', 'version = '+VERSION, manifest, flags=re.M)
            manifest = re.sub(r'^updateChannel = .*$', 'updateChannel = dev', manifest, flags=re.M)
            manifest = re.sub(r'changelog = """.*?"""', 'changelog = """'+text+'"""', manifest, flags=re.S)
            replacements[n] = manifest.encode('utf8')
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for info in base.infolist(): z.writestr(info, replacements.get(info.filename, base.read(info.filename)))
    with zipfile.ZipFile(BASE) as base, zipfile.ZipFile(target) as z:
        assert z.testzip() is None and z.namelist() == base.namelist()
        changed = [n for n in z.namelist() if z.read(n) != base.read(n)]
        assert set(changed) == set(replacements)
        for n in z.namelist():
            if n.endswith('.py'): compile(z.read(n), n, 'exec')
        z.extractall(OUT/'package')
    protected = json.loads((OUT/'protected.json').read_text('utf8'))
    assert all(sha(ROOT/n)==v for n,v in protected.items())
    result = dict(version=VERSION, package=str(target), sha256=sha(target), bytes=target.stat().st_size,
        baseline=str(BASE), baselineSHA256=sha(BASE), changedEntries=changed,
        unchangedEntries=len(z.namelist())-len(changed), stablePackagesUnchanged=True,
        installed=False, published=False)
    (OUT/'package-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2),'utf8')
    print(json.dumps(result, ensure_ascii=True))


if __name__ == '__main__': main()
