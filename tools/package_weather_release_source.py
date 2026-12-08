"""Create a new source/evidence archive; never replace historical archives."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/weather_task3'
target = ROOT / 'delivery-local/awqati-8.0.0-source-and-evidence.zip'
target.parent.mkdir(exist_ok=True)
assert not target.exists(), 'Refusing to replace an existing release archive'
paths = [p for folder in ('addon', 'tests', 'tools', 'docs') for p in (ROOT / folder).rglob('*')
         if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')]
paths += [p for p in ROOT.iterdir() if p.is_file() and (p.suffix in ('.md','.py','.tpl','.txt') or p.name == 'sconstruct')]
paths += [ROOT / 'dist/awqati-8.0.0.nvda-addon']
inventory = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
with zipfile.ZipFile(target, 'x', compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted(inventory): z.write(ROOT / name, name)
    z.writestr('release-source-inventory.json', json.dumps(inventory, ensure_ascii=False, indent=2))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(name)).hexdigest() == sha for name, sha in inventory.items())
result = dict(path=str(target), bytes=target.stat().st_size, sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
              entriesVerified=len(inventory), successful=True, personalProfilesIncluded=False,
              protectedHistoricalArchivesIncludedOrModified=False)
(OUT / 'source_archive.json').write_text(json.dumps(result, indent=2), 'utf-8')
print(json.dumps(result))
