"""Build a fresh final-library trial; preserve previous deliveries."""
from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery-local/sound-unified'
VERSION='8.2.14-dev20261208.1'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    files={p.relative_to(ROOT/'addon').as_posix():p.read_bytes() for p in (ROOT/'addon').rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')}
    reference=ROOT/'delivery-local/sound-cleanup/awqati-8.2.13-dev20261207.1.nvda-addon'
    with zipfile.ZipFile(reference) as archive:
        for name in ('manifest.ini','locale/ar/manifest.ini'):
            text=archive.read(name).decode('utf8')
            files[name]=re.sub(r'^version = .*$', 'version = '+VERSION,text,flags=re.M).encode('utf8')
        for name in ('COPYING.txt','DATA_SOURCES.md'):files[name]=(ROOT/name).read_bytes()
        added=sorted(set(files)-set(archive.namelist()))
        removed=sorted(set(archive.namelist())-set(files))
        changed=sorted(n for n in files if n in archive.namelist() and files[n]!=archive.read(n))
    for name,data in files.items():
        if name.endswith('.py'):compile(data,name,'exec')
    catalog=json.loads(files['globalPlugins/awqati/data/sound_catalog.json'])
    assert len(catalog['recordings'])==121
    assert sum(n.endswith('.mp3') for n in files)==121
    assert sum(n.endswith('.wav') for n in files)==12
    for row in catalog['recordings']:
        assert hashlib.sha256(files['globalPlugins/awqati/sounds/official/'+row['path']]).hexdigest()==row['sha256']
    target=OUT/f'awqati-{VERSION}.nvda-addon'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
        for name,data in sorted(files.items()):archive.writestr(name,data)
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        archive.extractall(OUT/'package')
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    result=dict(version=VERSION,file=str(target),bytes=target.stat().st_size,sha256=digest,
        officialMP3=121,operationalWAV=12,added=added,removed=removed,changed=changed,verified=True)
    (OUT/'package-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    (OUT/'SHA256.txt').write_text(digest+'  '+target.name+'\n','utf8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
