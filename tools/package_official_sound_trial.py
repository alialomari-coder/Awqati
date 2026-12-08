"""Build a separate source-current trial, preserving all previous releases."""
from pathlib import Path
from copy import copy
import difflib
import hashlib
import json
import re
import zipfile
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'addon/globalPlugins'))
from awqati.domain.sound_layout import CONTEXTS
OUT = ROOT/'docs/official_sound_library_task1'
VERSION = '8.2.11-dev20261206.1'
BASE = ROOT/'docs/sound_final_task4/awqati-8.2.10-dev20261202.1.nvda-addon'

def main():
    OUT.mkdir(exist_ok=True)
    replacements = {}
    for path in (ROOT/'addon').rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.pyc','.pyo'):
            name = path.relative_to(ROOT/'addon').as_posix()
            replacements[name] = path.read_bytes()
            if path.suffix == '.py':compile(replacements[name],name,'exec')
    retired = {'globalPlugins/awqati/sounds/'+n for n in ('clock/clock.wav','alarms/alarm.wav','timers/finished.wav')}
    target = OUT/f'awqati-{VERSION}.nvda-addon'
    with zipfile.ZipFile(BASE) as base:
        for name in ('manifest.ini','locale/ar/manifest.ini'):
            text = base.read(name).decode('utf8')
            text = re.sub(r'^version = .*$', 'version = '+VERSION,text,flags=re.M)
            text = re.sub(r'^updateChannel = .*$', 'updateChannel = dev',text,flags=re.M)
            replacements[name] = text.encode('utf8')
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
            for entry in base.infolist():
                if entry.filename not in replacements and entry.filename not in retired:
                    archive.writestr(copy(entry),base.read(entry.filename))
            for name,data in sorted(replacements.items()):archive.writestr(name,data)
        patch = []
        for name,data in replacements.items():
            if not name.endswith('.py'):continue
            before = base.read(name) if name in base.namelist() else b''
            if before != data:
                patch.extend(difflib.unified_diff(before.decode('utf8').splitlines(True),data.decode('utf8').splitlines(True),fromfile='previous/'+name,tofile='trial/'+name))
        (OUT/'source-changes.patch').write_text(''.join(patch),'utf8')
    catalog = json.loads((ROOT/'addon/globalPlugins/awqati/data/sound_catalog.json').read_text('utf8'))
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        audio = [n for n in archive.namelist() if n.endswith(('.mp3','.wav'))]
        assert len(audio)==113 and not retired.intersection(archive.namelist())
        for r in catalog['recordings']:
            data = archive.read('globalPlugins/awqati/sounds/official/'+r['path'])
            assert hashlib.sha256(data).hexdigest()==r['sha256']
        archive.extractall(OUT/'package')
    (OUT/'folder-mapping.tsv').write_text('Source folder\tContexts\tPersonal folder pattern\tEmpty\n'+''.join(
        r['path']+'\t'+', '.join(r['contexts'])+'\t'+', '.join('sounds/'+CONTEXTS[c].directory+'/{ar,en}' for c in r['contexts'])+'\t'+str(r['empty'])+'\n' for r in catalog['folders']),'utf8')
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (OUT/'SHA256.txt').write_text(digest+'  '+target.name+'\n','utf8')
    (OUT/'package-verification.json').write_text(json.dumps(dict(version=VERSION,sha256=digest,officialMP3=101,operationalWAV=12,bytes=target.stat().st_size,baseSHA256=hashlib.sha256(BASE.read_bytes()).hexdigest()),indent=2),'utf8')
    print(target.name,digest)

if __name__=='__main__':main()
