"""Bundle only final, successful evidence and verify cloud readback locally."""
from pathlib import Path
import hashlib
import json
import zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/prayer_angles_guard'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
receipt=json.loads((OUT/'verification_artifact.json').read_text('utf-8'))
local=Path(receipt['package']);remote=OUT/'cloud-readback'/local.name
assert remote.read_bytes()==local.read_bytes()
with zipfile.ZipFile(remote) as z:assert z.testzip() is None
cloud=dict(id='1R-U6WO-Jj-22Mf51oRqclWwCmFt9YyrN',size=remote.stat().st_size,
    sha256=sha(remote),localSha256=sha(local),identical=True,downloadedFromDrive=True,
    archiveCRCValid=True,readable=True)
(OUT/'package_cloud_verification.json').write_text(json.dumps(cloud,indent=2),'utf-8')
tests=json.loads((OUT/'test_summary.json').read_text('utf-8'));assert tests['successful']
for language in ('ar','en'):
    evidence=json.loads((OUT/f'nvda_2026_1_{language}.json').read_text('utf-8'))
    assert evidence['passed'] and evidence['packageSha256']==receipt['sha256']
    assert not evidence['errorHeadersInLog']
names=['focused_tests.log','test_summary.json','verification_artifact.json','preservation.json',
    'nvda_2026_1_ar.json','nvda_2026_1_en.json','nvda_user_state.json','package_cloud_verification.json']
summary={name:dict(size=(OUT/name).stat().st_size,sha256=sha(OUT/name)) for name in names}
(OUT/'evidence_manifest.json').write_text(json.dumps(summary,indent=2),'utf-8')
with zipfile.ZipFile(OUT/'awqati-8.2.5-test-evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in [*names,'evidence_manifest.json']:z.write(OUT/name,name)
with zipfile.ZipFile(OUT/'awqati-8.2.5-test-evidence.zip') as z:assert z.testzip() is None
files=[local,OUT/'awqati-8.2.5-report.md',OUT/'awqati-8.2.5-source.diff',OUT/'awqati-8.2.5-test-evidence.zip']
manifest={p.name:dict(path=str(p),size=p.stat().st_size,sha256=sha(p)) for p in files}
(OUT/'delivery_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps(manifest,ensure_ascii=False,indent=2))
