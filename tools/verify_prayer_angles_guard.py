"""Verify package identity and unchanged production modules against trial 8.2.4."""
from pathlib import Path
import difflib
import hashlib
import json
import zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/prayer_angles_guard'
def sha(data): return hashlib.sha256(data).hexdigest()
old=json.loads((ROOT/'docs/prayer_angles/verification_artifact.json').read_text('utf-8'))
new=json.loads((OUT/'verification_artifact.json').read_text('utf-8'))
assert sha(Path(old['package']).read_bytes())==old['sha256']
assert sha(Path(new['package']).read_bytes())==new['sha256']
with zipfile.ZipFile(old['package']) as a,zipfile.ZipFile(new['package']) as b:
    assert a.testzip() is None and b.testzip() is None
    runtime=[n for n in a.namelist() if n.startswith('globalPlugins/awqati/')]
    changed=[n for n in runtime if a.read(n)!=b.read(n)]
    assert changed==['globalPlugins/awqati/nvda_adapter/settings_panel.py'], changed
    records={n:sha(b.read(n)) for n in runtime if n not in changed}
    assert all(b.read(p.relative_to(ROOT/'addon').as_posix())==p.read_bytes() for p in (ROOT/'addon/globalPlugins/awqati').rglob('*.py'))
result=dict(passed=True,baselineVersion='8.2.4',baselineSha256=old['sha256'],candidate=new,
    unchangedRuntimeFiles=len(records),unchangedRuntimeSha256=records,changedRuntimeFiles=changed,
    engineAndCalculationMethodsUnchanged=True,archiveCRCValid=True,expanded343078ComparisonRerun=False)
(OUT/'preservation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
mapping={
    'settings_panel.py':'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py',
    'buildVars.py':'buildVars.py','nvda.po':'addon/locale/ar/LC_MESSAGES/nvda.po',
    'changelog.md':'changelog.md','test_settings_reorganization.py':'tests/test_settings_reorganization.py',
    'test_manifest_metadata_822.py':'tests/test_manifest_metadata_822.py'}
diff=[]
for before,after in mapping.items():
    diff.extend(difflib.unified_diff((OUT/'before'/before).read_text('utf-8').splitlines(True),
        (ROOT/after).read_text('utf-8').splitlines(True),fromfile='a/'+after,tofile='b/'+after))
for name in ('tests/test_prayer_angles_guard.py','tools/package_prayer_angles_guard.py',
        'tools/run_prayer_angles_guard_tests.py','tools/run_prayer_angles_guard_nvda.py',
        'tools/prayer_angles_guard_nvda_probe.py','tools/verify_prayer_angles_guard.py',
        'tools/prepare_prayer_angles_guard.py','tools/prepare_prayer_angles_guard_probes.py',
        'tools/package_prayer_angles_guard_evidence.py'):
    diff.extend(difflib.unified_diff([], (ROOT/name).read_text('utf-8').splitlines(True),fromfile='/dev/null',tofile='b/'+name))
(OUT/'awqati-8.2.5-source.diff').write_text(''.join(diff),'utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='unchangedRuntimeSha256'},indent=2))
