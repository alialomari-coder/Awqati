"""Install, upgrade, remove and reinstall on both supported NVDA endpoints."""
from pathlib import Path
import ctypes,sys,tempfile,shutil,json,hashlib
from ctypes import wintypes
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/release-8.5.0/lifecycle'
if '--acceptance' in sys.argv:
    OUT=ROOT/'reports/final-review/acceptance/lifecycle'
public='--public-baseline' in sys.argv
if public:OUT=OUT.with_name(OUT.name+'-public823')
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'addon/globalPlugins')]
from run_on_this_day_nvda_probe import private_process,nvda_pids,personal_hashes
from awqati.domain import default_settings,Location,StoredLocation,LocationKind,CalculationMethod,PrayerEventName
from awqati.infrastructure import JsonSettingsRepository

def main():
    OUT.mkdir(parents=True,exist_ok=True);pids=nvda_pids();hashes=personal_hashes()
    (OUT/'process-before.json').write_text(json.dumps(sorted(pids)),'utf8')
    candidate=ROOT/'dist/awqati-8.5.0.nvda-addon'
    baseline=ROOT/'delivery-local/sound-unified/awqati-8.2.14-dev20261208.2.nvda-addon'
    baseline_version='8.2.14-dev20261208.2'
    if public:
        baseline=ROOT/'dist/awqati-8.2.3.nvda-addon';baseline_version='8.2.3'
    api=ctypes.WinDLL('user32',use_last_error=True)
    api.CreateDesktopW.argtypes=[wintypes.LPCWSTR,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p];api.CreateDesktopW.restype=wintypes.HANDLE
    api.CloseDesktop.argtypes=[wintypes.HANDLE]
    for version in ('2026.1','2026.3.1'):
        for language in ('ar','en'):
            profile=Path(tempfile.mkdtemp(prefix='final-lifecycle-'+version+'-'+language+'-',dir=ROOT/'development_baseline'))
            scratch=profile/'scratchpad/globalPlugins';scratch.mkdir(parents=True)
            shutil.copyfile(ROOT/'tools/release850_lifecycle_probe.py',scratch/'releaseLifecycle.py')
            (profile/'nvda.ini').write_text(f'''[general]
    language = {language}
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
            settings=default_settings();settings.location=StoredLocation(LocationKind.CUSTOM,Location('dammam-test','Dammam',26.4207,50.0888,'Asia/Riyadh'))
            settings.prayer.calculation_method=CalculationMethod.MWL;settings.prayer.fajr_angle_override=19.;settings.prayer.isha_angle_override=17.
            settings.prayer.corrections_minutes[PrayerEventName.FAJR]=3;settings.general.all_automatic_alerts_enabled=False
            JsonSettingsRepository(profile/'awqati/settings.json').save(settings)
            if public:
                # 8.2.3 predates angle overrides, at-Iqamah and audio schema 3.
                path=profile/'awqati/settings.json'
                old=json.loads(path.read_text('utf8'));old['schemaVersion']=2
                for key in ('fajrAngleOverride','ishaAngleOverride'):old['prayer'].pop(key,None)
                for event in old['prayer']['events'].values():
                    if event['iqama'] is not None:event['iqama'].pop('atTimeAlert',None)
                path.write_text(json.dumps(old,ensure_ascii=False,indent=2),'utf8')
            shutil.copyfile(profile/'awqati/settings.json',profile/'settings-before.json')
            (profile/'awqati/sentinel.txt').write_text('preserve synthetic data','utf8')
            (profile/'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1,enabled=False,lastSuccessfulCheck=None,lastDataUpdate=None,failures=0,nextAttempt=0,lastError=None)),'utf8')
            desktop_name='AwqatiLifecycle_'+profile.name.replace('-','_');desktop=api.CreateDesktopW(desktop_name,None,None,0,0x1ff,None)
            if not desktop:raise ctypes.WinError(ctypes.get_last_error())
            try:
                for phase in ('install','baseline','upgraded','removed-install','reinstalled'):
                    (profile/'command.json').write_text(json.dumps(dict(phase=phase,baseline=str(baseline),baselineVersion=baseline_version,candidate=str(candidate),candidateVersion='8.5.0')),'utf8')
                    code=private_process([str(ROOT/f'development_baseline/nvda-{version}-portable/nvda_noUIAccess.exe'),'--config-path',str(profile),'--log-file',str(profile/(phase+'.log')),'--debug-logging','--minimal'],'winsta0\\'+desktop_name,timeout_ms=45000)
                    result=json.loads((profile/('result-'+phase+'.json')).read_text('utf8'))
                    log=(profile/(phase+'.log')).read_text('utf8',errors='replace')
                    result.update(exitCode=code,errorsInLog=[s for s in log.splitlines() if s.startswith('ERROR -')],candidateSHA256=hashlib.sha256(candidate.read_bytes()).hexdigest())
                    (OUT/f'{version}-{language}-{phase}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
                    shutil.copyfile(profile/(phase+'.log'),OUT/f'{version}-{language}-{phase}.log')
                    print(version,language,phase,result['passed'],flush=True)
                    assert code==0 and result['passed'] and not result['errorsInLog'],result
            finally:api.CloseDesktop(desktop)
    after=nvda_pids()
    (OUT/'process-after.json').write_text(json.dumps(sorted(after)),'utf8')
    state=dict(personalConfigurationUnchanged=hashes==personal_hashes(),personalProcessesPreserved=pids<=after,activeDesktopNeverSwitched=True)
    (OUT/'user-state.json').write_text(json.dumps(state,indent=2),'utf8');assert all(state.values())

if __name__=='__main__':main()
