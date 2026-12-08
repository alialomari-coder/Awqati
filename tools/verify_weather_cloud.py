"""Hash raw Drive readbacks provided by the connector; never use account credentials."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def verify(item):
    source = (ROOT / item["path"]).resolve()
    if not source.is_relative_to(ROOT): raise ValueError("Readback source outside workspace")
    parsed = urlparse(item["download_url"])
    if parsed.scheme != "https" or not (parsed.hostname or "").endswith(".oaiusercontent.com"):
        raise ValueError("Unexpected connector download host")
    local = source.read_bytes()
    with urlopen(item["download_url"], timeout=30) as response:
        remote = response.read(len(local) + 1)
    local_sha = hashlib.sha256(local).hexdigest()
    cloud_sha = hashlib.sha256(remote).hexdigest()
    return dict(path=item["path"], id=item["id"], localBytes=len(local), cloudBytes=len(remote),
                localSha256=local_sha, cloudSha256=cloud_sha, matched=local_sha == cloud_sha)


def main():
    request_file = Path(sys.argv[1]).resolve()
    if not request_file.is_relative_to(ROOT / "development_baseline"):
        raise ValueError("Temporary connector references must remain inside the test workspace")
    requests = json.loads(request_file.read_text("utf-8-sig"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(verify, requests))
    report = dict(successful=all(row["matched"] for row in results), verifiedCount=len(results),
                  method="Raw original bytes downloaded from authenticated Google Drive connector references; SHA-256 compared with current local sources", files=results)
    (ROOT / "docs/weather_task2/cloud_hashes.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
    request_file.unlink()  # Ephemeral signed URLs are never included in delivery.
    print(json.dumps({key: value for key, value in report.items() if key != "files"}))
    if not report["successful"]: raise SystemExit(1)


if __name__ == "__main__": main()
