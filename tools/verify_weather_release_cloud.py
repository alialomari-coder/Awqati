"""Compare Drive connector original-byte readbacks with local release files."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]

def verify(item):
    source = (ROOT / item['path']).resolve()
    assert source.is_relative_to(ROOT)
    address = urlparse(item['download_url'])
    assert address.scheme == 'https' and (address.hostname or '').endswith('.oaiusercontent.com')
    local = source.read_bytes()
    with urlopen(item['download_url'], timeout=45) as response: remote = response.read(len(local) + 1)
    digest = lambda data: hashlib.sha256(data).hexdigest()
    return dict(path=item['path'], id=item['id'], localBytes=len(local), cloudBytes=len(remote),
                localSha256=digest(local), cloudSha256=digest(remote), matched=digest(local) == digest(remote))

def main():
    request = Path(sys.argv[1]).resolve()
    assert request.is_relative_to(ROOT / 'development_baseline')
    rows = json.loads(request.read_text('utf-8-sig'))
    with ThreadPoolExecutor(max_workers=4) as pool: results = list(pool.map(verify, rows))
    report = dict(successful=all(row['matched'] for row in results), verifiedCount=len(results),
        method='SHA-256 of original bytes from authenticated Google Drive connector readback', files=results)
    output = ROOT / 'docs/weather_task3' / (sys.argv[2] if len(sys.argv) > 2 else 'cloud_hashes.json')
    assert output.resolve().is_relative_to(ROOT / 'docs/weather_task3')
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf-8')
    request.unlink()
    print(json.dumps({k:v for k,v in report.items() if k != 'files'}))
    assert report['successful']

if __name__ == '__main__': main()
