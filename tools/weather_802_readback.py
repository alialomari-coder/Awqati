"""Verify only the explicit differential Drive transfers; never mirror folders."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
request = ROOT/'development_baseline/weather802-private-readback.json'
rows = json.loads(request.read_text('utf-8'))
mode = sys.argv[1]
assert mode in ('before', 'after')

def verify(item):
    url = urlparse(item['download_url'])
    assert url.scheme == 'https' and (url.hostname or '').endswith('.oaiusercontent.com')
    local = (ROOT/item['path']).resolve()
    assert local.is_relative_to(ROOT)
    with urlopen(item['download_url'], timeout=45) as response:
        cloud = response.read(max(local.stat().st_size*2, 1024*1024)+1)
    digest = hashlib.sha256(cloud).hexdigest()
    expected = item['before'] if mode == 'before' else hashlib.sha256(local.read_bytes()).hexdigest()
    return dict(path=item['path'], id=item['id'], cloudSha256=digest,
                expectedSha256=expected, matched=digest == expected)

with ThreadPoolExecutor(max_workers=4) as pool:
    result = list(pool.map(verify, rows))
out = ROOT/'docs/weather_802/sync.json'
receipt = json.loads(out.read_text('utf-8')) if out.exists() else {}
merged = {r['path']: r for r in receipt.get(mode, [])}
merged.update({r['path']: r for r in result})
receipt[mode] = list(merged.values())
receipt['conflicts'] = [r['path'] for r in receipt.get('before',[]) if not r['matched']]
if mode == 'after':
    receipt['successful'] = all(r['matched'] for r in receipt[mode]) and not receipt['conflicts']
out.write_text(json.dumps(receipt,ensure_ascii=False,indent=2),'utf-8')
request.unlink()
print(json.dumps(dict(mode=mode,verified=len(result),matched=sum(r['matched'] for r in result),conflicts=receipt['conflicts'])))
