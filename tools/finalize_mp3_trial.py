from pathlib import Path
import hashlib,json,zipfile
R=Path.cwd();O=R/'docs/mp3_audio_trial';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
package=O/'awqati-8.2.7-dev20261201.1.nvda-addon';pin=sha(package)
source=json.loads((O/'source-tests.json').read_text('utf8'));pack=json.loads((O/'packaged-tests.json').read_text('utf8'))
live=[json.loads(p.read_text('utf8')) for p in sorted(O.glob('nvda_2026_*_??.json'))]
assert source['passed'] and pack['passed'] and source['tests']==pack['tests']==475
assert len(live)==4 and all(x['passed'] and x['packageSHA256']==pin and x['exitCode']==0 and not x['errorsInLog'] for x in live)
state=json.loads((O/'nvda_user_state.json').read_text('utf8'));assert all(state.values())
protected=json.loads((O/'protected.json').read_text('utf8'));assert all(sha(R/n)==v for n,v in protected.items())
result=dict(version='8.2.7-dev20261201.1',packageSHA256=pin,sourceTests=source['tests'],packagedTests=pack['tests'],NVDARealSessions=len(live),NVDARealChecks=sum(len(x['checks']) for x in live),allPassed=True,humanListening=False,ARM64Tested=False,personalState=state,previousPackagesUnchanged=True)
(O/'final-test-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
paths=[p for p in O.iterdir() if p.suffix in ('.json','.log','.patch','.pot') and p.name!='drive-verification.json']
paths += [R/'tools'/n for n in ('run_mp3_trial_checks.py','run_mp3_nvda_checks.py','mp3_nvda_probe.py','package_mp3_trial.py','audit_mp3_delivery.py')]
paths += [R/'tests'/n for n in ('test_mp3_audio.py','test_iqama_at_alert.py','test_settings_reorganization.py','test_countdown_audio_followup.py')]
paths += list((R/'tests/fixtures/audio_mp3').glob('*'))
paths += [R/'addon/globalPlugins/awqati'/n for n in json.loads((O/'modified-runtime.json').read_text('utf8'))]
target=O/'mp3-trial-test-results.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in paths:z.write(p,p.relative_to(R).as_posix())
with zipfile.ZipFile(target) as z:assert z.testzip() is None
report=O/'mp3-trial-technical-report-ar.md'
(O/'mp3-trial-SHA256SUMS.txt').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in (package,report,target)),'utf8')
print(json.dumps(result));print('Delivery files ready')
