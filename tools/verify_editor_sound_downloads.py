"""Download the connector's temporary references and compare approved originals."""
from pathlib import Path
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/personal_timer_sound_choices_task3'
originals = json.loads((OUT / 'local-delivery-verification.json').read_text('utf8'))['files']
links = json.loads((OUT / '.download-links.tmp.json').read_text('utf8'))
readback = OUT / 'cloud-readback'
readback.mkdir(exist_ok=True)
verified = []
for entry in links:
    target = readback / entry['name']
    assert target.resolve().parent == readback.resolve()
    with urllib.request.urlopen(entry['url'], timeout=40) as response:
        data = response.read()
    target.write_bytes(data)
    expected = next(x for x in originals if Path(x['path']).name == entry['name'])
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    assert digest == expected['sha256'] and target.stat().st_size == expected['bytes'], entry['name']
    verified.append(dict(name=entry['name'], downloadedPath=str(target.resolve()), bytes=len(data), sha256=digest, matched=True))
(OUT / 'download-comparison.json').write_text(json.dumps(verified, ensure_ascii=False, indent=2), 'utf8')
print(json.dumps(verified, ensure_ascii=True))
