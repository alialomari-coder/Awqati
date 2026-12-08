"""Create a new, verified 8.0.1 source and evidence archive; preserve old archives."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/weather_801'
target = ROOT/'delivery-local/awqati-8.0.1-source-and-evidence.zip'
assert not target.exists(), 'Refusing to replace a historical delivery archive'
paths = [p for folder in ('addon','tests','tools','docs') for p in (ROOT/folder).rglob('*')
         if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')]
paths += [p for p in ROOT.iterdir() if p.is_file() and not p.name.startswith('.')
          and (p.suffix in ('.md','.py','.tpl','.txt') or p.name == 'sconstruct')]
paths.append(ROOT/'dist/awqati-8.0.1.nvda-addon')
inventory = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as archive:
    for name in sorted(inventory): archive.write(ROOT/name,name)
    archive.writestr('release-source-inventory.json',json.dumps(inventory,ensure_ascii=False,indent=2))
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    assert all(hashlib.sha256(archive.read(name)).hexdigest()==sha for name,sha in inventory.items())
result = dict(successful=True,path=str(target),bytes=target.stat().st_size,
    sha256=hashlib.sha256(target.read_bytes()).hexdigest(),verifiedEntries=len(inventory),personalProfilesIncluded=False)
(OUT/'source_archive.json').write_text(json.dumps(result,indent=2),'utf-8')
print(json.dumps(result))
