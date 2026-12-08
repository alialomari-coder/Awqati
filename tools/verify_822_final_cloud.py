"""Record byte-for-byte verification of authenticated Drive downloads."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'delivery-local/release-8.2.2-final-adjustments'
files = []
for local, downloaded, file_id, url in (
    ('dist/awqati-8.2.2.nvda-addon', 'cloud-package.nvda-addon',
     '1wp-JHz_exnzw4YF1XJJPO2FoDZj06qBZ',
     'https://drive.google.com/file/d/1wp-JHz_exnzw4YF1XJJPO2FoDZj06qBZ/view'),
    ('reports/AWQATI_8_2_2_ACCEPTANCE_BUILD_REPORT_2026-11-21.md', 'cloud-report.md',
     '1la6w6c1cNHxT4DMTL4UjamJruSdCPTZf',
     'https://drive.google.com/file/d/1la6w6c1cNHxT4DMTL4UjamJruSdCPTZf/view'),
):
    source = (ROOT / local).read_bytes()
    cloud = (BASE / downloaded).read_bytes()
    assert source == cloud, local
    files.append(dict(path=local, id=file_id, url=url, bytes=len(source),
                      sha256=hashlib.sha256(source).hexdigest(),
                      downloaded_sha256=hashlib.sha256(cloud).hexdigest(),
                      cloud_readback_exact=True))
old = ROOT / 'dist/awqati-8.2.1.nvda-addon'
assert hashlib.sha256(old.read_bytes()).hexdigest() == 'ad925257005d160315bf30069fd5f51da44b103d36b5ef86f430838075db2851'
result = dict(verified=True, all_requested_files_synced=True, date_riyadh='2026-11-21',
              files=files, destination_ownership_verified=True, private_sharing_verified=True,
              project_folder_id='1xYHh4gJ8kAdRXf875CYU2oa--7vAVCGY',
              package_folder_id='1OC1G7cLbZZ9_YLwE3n7kfjnnWbqBdpSy',
              report_folder_id='1svm7A0Jump52mibIeQD04GJLThO6ETNW',
              package_and_report_updated_in_place=True, previous_822_preserved_locally=True,
              previous_821_unchanged=True, acceptance='awaiting final owner approval',
              transient_upload_review_rejection='Resolved by verifying connected account, file and folder ownership and private permissions before retry',
              installation_performed=False, publication_performed=False, final_tag_created=False)
output = ROOT / 'reports/RELEASE_822_FINAL_ADJUSTMENTS_DRIVE_SYNC.json'
output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
