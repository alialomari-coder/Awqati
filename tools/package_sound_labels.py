"""Package the display correction with a strict two-file binary diff."""
from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery-local/sound-unified'
VERSION='8.2.14-dev20261208.2'
PREVIOUS=OUT/'awqati-8.2.14-dev20261208.1.nvda-addon'
MODULE='globalPlugins/awqati/nvda_adapter/sound_choices.py'

def main():
    with zipfile.ZipFile(PREVIOUS) as archive:
        files={name:archive.read(name) for name in archive.namelist()}
    for path in (ROOT/'addon').rglob('*'):
        if not path.is_file() or '__pycache__' in path.parts or path.suffix in ('.pyc','.pyo'):continue
        name=path.relative_to(ROOT/'addon').as_posix()
        if name==MODULE:
            files[name]=path.read_bytes();compile(files[name],name,'exec')
        else:assert path.read_bytes()==files[name],('Out-of-scope change',name)
    files['manifest.ini']=re.sub(r'^version = .*$', 'version = '+VERSION,files['manifest.ini'].decode('utf8'),flags=re.M).encode('utf8')
    with zipfile.ZipFile(PREVIOUS) as archive:
        changed=sorted(name for name,data in files.items() if data!=archive.read(name))
        assert changed==[MODULE,'manifest.ini'],changed
    assert sum(n.endswith('.mp3') for n in files)==121
    assert sum(n.endswith('.wav') for n in files)==12
    target=OUT/f'awqati-{VERSION}.nvda-addon'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
        for name,data in sorted(files.items()):archive.writestr(name,data)
    with zipfile.ZipFile(target) as archive:assert archive.testzip() is None
    result=dict(version=VERSION,file=str(target),bytes=target.stat().st_size,
        sha256=hashlib.sha256(target.read_bytes()).hexdigest(),previousSHA256=hashlib.sha256(PREVIOUS.read_bytes()).hexdigest(),
        changed=changed,unchangedMP3=121,unchangedWAV=12,verified=True)
    (OUT/'labels-package-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    (OUT/'labels-SHA256.txt').write_text(result['sha256']+'  '+target.name+'\n','utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
