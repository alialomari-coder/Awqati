from pathlib import Path
import ctypes
from ctypes import wintypes
import json,sys,tempfile,zipfile,shutil,hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/official_sound_library_task1'
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'addon/globalPlugins')]
from run_on_this_day_nvda_probe import private_process,nvda_pids
from awqati.domain import default_settings,Location,StoredLocation,LocationKind,CalculationMethod
from awqati.infrastructure import JsonSettingsRepository
# Exclusive task-owned lock prevents another probe being mistaken for the owner.
lock_path=OUT/'native-run.lock'
native_lock=lock_path.open('x')
pids=nvda_pids()
(OUT/('keyboard-process-before.json' if 'keyboard' in __file__ else 'process-before.json')).write_text(json.dumps(sorted(pids)), 'utf8')
original_private_process=private_process
def private_process(argv, desktop, timeout_ms):
 profile=Path(argv[argv.index('--config-path')+1]).resolve()
 assert profile.parent== (ROOT/'development_baseline').resolve() and profile.name.startswith('sound-layout-live-')
 assert desktop=='winsta0\\AwqatiSound_'+profile.name.replace('-','_')
 # STARTUPINFO.lpDesktop is tested using a child before starting NVDA.
 stamp=profile/'desktop-preflight.json'
 code="import ctypes,json,pathlib;from ctypes import wintypes;u=ctypes.WinDLL('user32');u.GetThreadDesktop.argtypes=[wintypes.DWORD];u.GetThreadDesktop.restype=wintypes.HANDLE;k=ctypes.WinDLL('kernel32');h=u.GetThreadDesktop(k.GetCurrentThreadId());u.GetUserObjectInformationW.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)];b=ctypes.create_unicode_buffer(512);n=wintypes.DWORD();assert u.GetUserObjectInformationW(h,2,b,1024,ctypes.byref(n));pathlib.Path("+repr(str(stamp))+").write_text(json.dumps({'desktop':b.value}))"
 assert original_private_process([sys.executable,'-c',code],desktop,timeout_ms=10000)==0
 assert json.loads(stamp.read_text())['desktop']==desktop.split('\\')[1]
 # The launcher only owns the handles returned by CreateProcessW for this child.
 return original_private_process(argv,desktop,timeout_ms=timeout_ms)
package=OUT/'awqati-8.2.11-dev20261206.1.nvda-addon'
pin=hashlib.sha256(package.read_bytes()).hexdigest()
missing='--without-resources' in sys.argv
suffix='_without_resources' if missing else ''
api=ctypes.WinDLL('user32',use_last_error=True)
api.CreateDesktopW.argtypes=[wintypes.LPCWSTR,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p];api.CreateDesktopW.restype=wintypes.HANDLE
api.CloseDesktop.argtypes=[wintypes.HANDLE]
results=[]
try:
 for tag,exe in [('2026_1',ROOT/'development_baseline/nvda-2026.1-portable/nvda_noUIAccess.exe'),('2026_3_1',ROOT/'development_baseline/nvda-2026.3.1-portable/nvda_noUIAccess.exe')]:
  if '--2026-1-only' in sys.argv and tag != '2026_1': continue
  if '--current-only' in sys.argv and tag != '2026_3_1': continue
  for lang in ('ar','en'):
   if '--ar-only' in sys.argv and lang != 'ar': continue
   profile=Path(tempfile.mkdtemp(prefix='sound-layout-live-'+tag+'-'+lang+'-',dir=ROOT/'development_baseline'))
   preserved=profile/'awqati/sounds/time/clock'/lang/'previous-user.wav'
   preserved.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(ROOT/'addon/globalPlugins/awqati/sounds/timers/tick.wav',preserved)
   preserved_hash=hashlib.sha256(preserved.read_bytes()).hexdigest()
   # Model an in-place add-on update in an isolated NVDA configuration.
   with zipfile.ZipFile(ROOT/'docs/sound_final_task4/awqati-8.2.10-dev20261202.1.nvda-addon') as previous:
    previous.extractall(profile/'addons/awqati')
   # NVDA replaces the add-on tree on upgrade; user data lives outside it.
   for retired in ('clock/clock.wav','alarms/alarm.wav','timers/finished.wav'):
    (profile/'addons/awqati/globalPlugins/awqati/sounds'/retired).unlink()
   assert hashlib.sha256(package.read_bytes()).hexdigest()==pin
   with zipfile.ZipFile(package) as z:
    z.extractall(profile/'addons/awqati', members=[n for n in z.namelist() if not missing or not n.lower().endswith(('.wav','.mp3'))])
   scratch=profile/'scratchpad/globalPlugins';scratch.mkdir(parents=True)
   shutil.copyfile(ROOT/'tools/official_sound_nvda_probe.py',scratch/'soundLayoutVerification.py')
   (profile/'runner.json').write_text(json.dumps(dict(fixtures=str(ROOT/'tests/fixtures/audio_mp3'),withoutResources=missing)),'utf8')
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
   name='AwqatiSound_'+profile.name.replace('-','_');desktop=api.CreateDesktopW(name,None,None,0,0x1ff,None)
   if not desktop:raise ctypes.WinError(ctypes.get_last_error())
   try:code=private_process([str(exe),'--config-path',str(profile),'--log-file',str(profile/'nvda.log'),'--debug-logging','--minimal'],'winsta0\\'+name,timeout_ms=110000)
   finally:api.CloseDesktop(desktop)
   path=profile/'live-result.json';r=json.loads(path.read_text('utf8')) if path.exists() else dict(passed=False,error='no result')
   r.update(exitCode=code,syntheticProfile=str(profile),packageSHA256=pin)
   assert r.get('version')==tag.replace('_','.'),(tag,r.get('version'))
   log=(profile/'nvda.log').read_text('utf8',errors='replace');r['errorsInLog']=[s for s in log.splitlines() if s.startswith('ERROR -')]
   (OUT/f'nvda_{tag}_{lang}{suffix}.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8');shutil.copyfile(profile/'nvda.log',OUT/f'nvda_{tag}_{lang}{suffix}.log')
   results.append(r);print(tag,lang,r['passed'],len(r.get('checks',[])),r.get('error',''),flush=True)
   if not r['passed']:raise RuntimeError('probe failed')
   # Restart the same synthetic configuration and verify saved personal sounds.
   desktop=api.CreateDesktopW(name,None,None,0,0x1ff,None)
   if not desktop:raise ctypes.WinError(ctypes.get_last_error())
   try:restart_code=private_process([str(exe),'--config-path',str(profile),'--log-file',str(profile/'restart.log'),'--debug-logging','--minimal'],'winsta0\\'+name,timeout_ms=110000)
   finally:api.CloseDesktop(desktop)
   restarted=json.loads(path.read_text('utf8'))
   restart_log=(profile/'restart.log').read_text('utf8',errors='replace')
   restarted.update(exitCode=restart_code,packageSHA256=pin,errorsInLog=[s for s in restart_log.splitlines() if s.startswith('ERROR -')],previousPersonalFilePreserved=hashlib.sha256(preserved.read_bytes()).hexdigest()==preserved_hash,existingConfigurationPreserved=not JsonSettingsRepository(profile/'awqati/settings.json').load().general.all_automatic_alerts_enabled)
   (OUT/f'restart_nvda_{tag}_{lang}.json').write_text(json.dumps(restarted,ensure_ascii=False,indent=2),'utf8')
   shutil.copyfile(profile/'restart.log',OUT/f'restart_nvda_{tag}_{lang}.log')
   assert restarted['passed'] and restart_code==0 and not restarted['errorsInLog'] and restarted['previousPersonalFilePreserved'] and restarted['existingConfigurationPreserved']
   print(tag,lang,'restart passed',flush=True)
finally:
 after_pids=nvda_pids()
 state=dict(personalProfileNotOpened=True,personalNVDAProcessPreserved=pids<=after_pids,activeDesktopNeverSwitched=True)
 (OUT/('keyboard-process-after.json' if 'keyboard' in __file__ else 'process-after.json')).write_text(json.dumps(sorted(after_pids)), 'utf8')
 native_lock.close();lock_path.unlink()
 (OUT/('nvda_user_state'+suffix+'.json')).write_text(json.dumps(state,indent=2),'utf8')
assert all(state.values()) and len(results)==((1 if '--ar-only' in sys.argv else 2) * (1 if '--current-only' in sys.argv or '--2026-1-only' in sys.argv else 2)) and all(r['passed'] and not r['errorsInLog'] and r['exitCode']==0 for r in results)
