"""Hash authenticated original-byte Drive readbacks without storing bearer URLs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
from urllib.request import urlopen
ROOT = Path(__file__).resolve().parents[1]
request = Path(sys.argv[1]).resolve()
assert request.is_relative_to(ROOT/'development_baseline')
rows = json.loads(request.read_text('utf-8'))
def verify(item):
    source = (ROOT/item['path']).resolve()
    assert source.is_relative_to(ROOT)
    url = urlparse(item['download_url'])
    assert url.scheme == 'https' and (url.hostname or '').endswith('.oaiusercontent.com')
    local = source.read_bytes()
    with urlopen(item['download_url'],timeout=45) as response: cloud = response.read(len(local)+1)
    digest = lambda data: hashlib.sha256(data).hexdigest()
    return dict(path=item['path'],id=item['id'],localBytes=len(local),cloudBytes=len(cloud),
        localSha256=digest(local),cloudSha256=digest(cloud),matched=digest(local)==digest(cloud))
with ThreadPoolExecutor(max_workers=4) as pool: results = list(pool.map(verify, rows))
out = ROOT/'docs/weather_801'/sys.argv[2]
assert out.resolve().is_relative_to(ROOT/'docs/weather_801')
report = dict(successful=all(r['matched'] for r in results),verifiedCount=len(results),
    method='SHA-256 of original bytes read through authenticated Google Drive connector',files=results)
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
request.unlink()
print(json.dumps({k:v for k,v in report.items() if k!='files'}))
assert report['successful']
