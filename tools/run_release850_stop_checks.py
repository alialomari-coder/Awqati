from pathlib import Path
import ctypes
from ctypes import wintypes
import json,sys,tempfile,zipfile,shutil,hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/release-8.5.0/audio-stop'
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'addon/globalPlugins')]
from run_on_this_day_nvda_probe import private_process,personal_hashes,nvda_pids
from awqati.domain import default_settings,Location,StoredLocation,LocationKind,CalculationMethod
from awqati.infrastructure import JsonSettingsRepository
before,pids=personal_hashes(),nvda_pids()
OUT.mkdir(parents=True,exist_ok=True)
package=ROOT/'dist/awqati-8.5.0.nvda-addon'
pin=hashlib.sha256(package.read_bytes()).hexdigest()
api=ctypes.WinDLL('user32',use_last_error=True)
api.CreateDesktopW.argtypes=[wintypes.LPCWSTR,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p];api.CreateDesktopW.restype=wintypes.HANDLE
api.CloseDesktop.argtypes=[wintypes.HANDLE]
results=[]
try:
 for tag,exe in [('2026_1',ROOT/'development_baseline/nvda-2026.1-portable/nvda_noUIAccess.exe'),('2026_3_1',ROOT/'development_baseline/nvda-2026.3.1-portable/nvda_noUIAccess.exe')]:
  for lang in ('ar','en'):
   profile=Path(tempfile.mkdtemp(prefix='mp3-live-'+tag+'-'+lang+'-',dir=ROOT/'development_baseline'))
   assert hashlib.sha256(package.read_bytes()).hexdigest()==pin
   with zipfile.ZipFile(package) as z:z.extractall(profile/'addons/awqati')
   scratch=profile/'scratchpad/globalPlugins';scratch.mkdir(parents=True)
   shutil.copyfile(ROOT/'tools/release850_stop_probe.py',scratch/'mp3Verification.py')
   (profile/'runner.json').write_text(json.dumps(dict(fixtures=str(ROOT/'tests/fixtures/audio_mp3'))),'utf8')
   (profile/'nvda.ini').write_text(f'''[general]
    language = {lang}
    showWelcomeDialogAtStartup = False
    saveConfigurationOnExit = False
    askToExit = False
[development]
    enableScratchpadDir = True
[update]
    autoCheck = False
    startupNotification = False
[addonStore]
    automaticUpdates = disabled
[speech]
    synth = silence
[braille]
    display = noBraille
''','utf8')
   settings=default_settings();settings.location=StoredLocation(LocationKind.CUSTOM,Location('fixture','Test Riyadh',24.6877,46.7219,'Asia/Riyadh'));settings.prayer.calculation_method=CalculationMethod.MAKKAH;settings.general.all_automatic_alerts_enabled=False
   JsonSettingsRepository(profile/'awqati/settings.json').save(settings)
   (profile/'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1,enabled=False,lastSuccessfulCheck=None,lastDataUpdate=None,failures=0,nextAttempt=0,lastError=None)),'utf8')
   name='AwqatiMp3_'+profile.name.replace('-','_');desktop=api.CreateDesktopW(name,None,None,0,0x1ff,None)
   if not desktop:raise ctypes.WinError(ctypes.get_last_error())
   try:code=private_process([str(exe),'--config-path',str(profile),'--log-file',str(profile/'nvda.log'),'--debug-logging','--minimal'],'winsta0\\'+name,timeout_ms=55000)
   finally:api.CloseDesktop(desktop)
   path=profile/'live-result.json';r=json.loads(path.read_text('utf8')) if path.exists() else dict(passed=False,error='no result')
   r.update(exitCode=code,syntheticProfile=str(profile),packageSHA256=pin)
   log=(profile/'nvda.log').read_text('utf8',errors='replace');r['errorsInLog']=[s for s in log.splitlines() if s.startswith('ERROR -')]
   result_path=OUT/f'nvda_{tag}_{lang}.json'
   if result_path.exists():
    import time
    attempts=OUT/'attempts';attempts.mkdir(exist_ok=True)
    shutil.copy2(result_path,attempts/(result_path.stem+'-'+str(time.time_ns())+'.json'))
   result_path.write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8');shutil.copyfile(profile/'nvda.log',OUT/f'nvda_{tag}_{lang}.log')
   results.append(r);print(tag,lang,r['passed'],len(r.get('checks',[])),r.get('error',''),flush=True)
   if not r['passed']:raise RuntimeError('probe failed')
finally:
 state=dict(personalConfigurationUnchanged=before==personal_hashes(),personalNVDAProcessPreserved=pids<=nvda_pids(),activeDesktopNeverSwitched=True)
 (OUT/'nvda_user_state.json').write_text(json.dumps(state,indent=2),'utf8')
assert all(state.values()) and len(results)==4 and all(r['passed'] and not r['errorsInLog'] and r['exitCode']==0 for r in results)
