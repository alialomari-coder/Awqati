"""Focused UI acceptance only; never --replace, switch desktop or reuse user profile."""
from pathlib import Path
import ctypes,json,sys,tempfile,shutil,zipfile,hashlib,time
from ctypes import wintypes
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'addon/globalPlugins')]
from run_on_this_day_nvda_probe import private_process,nvda_pids,personal_hashes
from awqati.domain import default_settings,Location,StoredLocation,LocationKind,CalculationMethod
from awqati.infrastructure import JsonSettingsRepository
OUT=ROOT/'reports/final-review/interactive-acceptance'
def main():
    version=sys.argv[sys.argv.index('--version')+1] if '--version' in sys.argv else '2026.1'
    assert version in ('2026.1','2026.3.1')
    destination=OUT if version=='2026.1' else OUT/version
    if '--speech-samples' in sys.argv:destination=OUT/'speech-samples'
    destination.mkdir(exist_ok=True,parents=True)
    original=personal_hashes();pids=nvda_pids()
    api=ctypes.WinDLL('user32',use_last_error=True)
    api.CreateDesktopW.argtypes=[wintypes.LPCWSTR,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p]
    api.CreateDesktopW.restype=wintypes.HANDLE;api.CloseDesktop.argtypes=[wintypes.HANDLE]
    api.CreateWindowStationW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p]
    api.CreateWindowStationW.restype=wintypes.HANDLE
    api.GetProcessWindowStation.restype=wintypes.HANDLE
    api.SetProcessWindowStation.argtypes=[wintypes.HANDLE]
    api.CloseWindowStation.argtypes=[wintypes.HANDLE]
    package=ROOT/'delivery-local/final-review/awqati-8.2.14.nvda-addon'
    digest=hashlib.sha256(package.read_bytes()).hexdigest()
    for language in (('ar',) if '--trial' in sys.argv else ('ar','en')):
        profile=Path(tempfile.mkdtemp(prefix='interactive-acceptance-'+language+'-',dir=ROOT/'development_baseline'))
        with zipfile.ZipFile(package) as z:z.extractall(profile/'addons/awqati')
        scratch=profile/'scratchpad/globalPlugins';scratch.mkdir(parents=True)
        probe='nvda_acceptance_speech_probe.py' if '--speech-samples' in sys.argv else 'interactive_acceptance_probe.py'
        shutil.copyfile(ROOT/'tools'/probe,scratch/'interactiveAcceptance.py')
        (profile/'nvda.ini').write_text(f'''[general]
    language = {language}
    showWelcomeDialogAtStartup = False
    saveConfigurationOnExit = False
    askToExit = False
[development]
    enableScratchpadDir = True
[speech]
    synth = silence
[braille]
    display = noBraille
[update]
    autoCheck = False
    startupNotification = False
[addonStore]
    automaticUpdates = disabled
''','utf8')
        s=default_settings();s.location=StoredLocation(LocationKind.CUSTOM,Location('dammam','Dammam',26.4207,50.0888,'Asia/Riyadh'))
        s.prayer.calculation_method=CalculationMethod.MWL;s.general.all_automatic_alerts_enabled=False
        JsonSettingsRepository(profile/'awqati/settings.json').save(s)
        (profile/'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1,enabled=False,lastSuccessfulCheck=None,lastDataUpdate=None,failures=0,nextAttempt=0,lastError=None)),'utf8')
        for phase in (('first',) if '--trial' in sys.argv or '--speech-samples' in sys.argv else ('first','restart')):
            name='AwqatiInteractive_'+profile.name.replace('-','_')
            station_name='winsta0';station=None
            if '--window-station' in sys.argv:
                station_name='AwqatiIsolated_'+profile.name.replace('-','_')
                station=api.CreateWindowStationW(station_name,0,0xF,None)
                if not station:raise ctypes.WinError(ctypes.get_last_error())
                original_station=api.GetProcessWindowStation()
                if not api.SetProcessWindowStation(station):raise ctypes.WinError(ctypes.get_last_error())
                try:desktop=api.CreateDesktopW(name,None,None,0,0x1ff,None)
                finally:api.SetProcessWindowStation(original_station)
            else:desktop=api.CreateDesktopW(name,None,None,0,0x1ff,None)
            if not desktop:raise ctypes.WinError(ctypes.get_last_error())
            (profile/'phase.json').write_text(json.dumps({'phase':phase}),'utf8')
            try:
                code=private_process([str(ROOT/f'development_baseline/nvda-{version}-portable/nvda_noUIAccess.exe'),'--config-path',str(profile),'--log-file',str(profile/(phase+'.log')),'--debug-logging','--minimal'],station_name+'\\'+name,timeout_ms=170000)
            finally:
                api.CloseDesktop(desktop)
                if station:api.CloseWindowStation(station)
            path=profile/'result.json'
            result=json.loads(path.read_text('utf8')) if path.exists() else dict(passed=False,error='No probe result')
            result.update(profile=str(profile),packageSHA256=digest,exitCode=code,windowStation=station_name)
            log=(profile/(phase+'.log')).read_text('utf8',errors='replace')
            result['errorsInLog']=[line for line in log.splitlines() if line.startswith('ERROR -')]
            target=destination/(language+'-'+phase+'.json')
            if target.exists():
                history=destination/'attempts';history.mkdir(exist_ok=True)
                shutil.copy2(target,history/(target.stem+'-'+str(time.time_ns())+'.json'))
            target.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
            if '--speech-samples' in sys.argv and (profile/'speech.wav').exists():
                shutil.copyfile(profile/'speech.wav',ROOT/f'delivery-local/final-review/NVDA-sample-{language}.wav')
            shutil.copyfile(profile/(phase+'.log'),destination/(language+'-'+phase+'.log'))
            print(language,phase,result.get('passed'),len(result.get('checks',[])),result.get('error',''),flush=True)
            if not result.get('passed') or code or result['errorsInLog']:raise SystemExit(1)
    state=dict(personalSettingsUnchanged=original==personal_hashes(),personalProcessesPreserved=pids<=nvda_pids(),activeDesktopNeverSwitched=True,replaceNeverUsed=True)
    (destination/'user-state.json').write_text(json.dumps(state,indent=2),'utf8');assert all(state.values())
if __name__=='__main__':main()
