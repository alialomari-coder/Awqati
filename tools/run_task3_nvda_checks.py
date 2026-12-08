"""Four real NVDA/version/language combinations; restart each synthetic profile."""
import ctypes
from ctypes import wintypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'addon/globalPlugins')]
from run_on_this_day_nvda_probe import private_process, personal_hashes, nvda_pids

OUT = ROOT/'docs/task3_final_integration'

def main():
    OUT.mkdir(exist_ok=True)
    package = ROOT/'dist/awqati-8.2.5.nvda-addon'
    pin = '1bc7f83bfff321e24d6a8ca81d9752599e1f3bc89adbaef6ed50bdfe65b870c1'
    assert hashlib.sha256(package.read_bytes()).hexdigest() == pin
    before, pids = personal_hashes(), nvda_pids()
    (OUT/'personal_state_before.json').write_text(json.dumps(dict(hashes=before, pids=sorted(pids)), indent=2), 'utf-8')
    api = ctypes.WinDLL('user32', use_last_error=True)
    api.CreateDesktopW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    api.CreateDesktopW.restype = wintypes.HANDLE
    api.CloseDesktop.argtypes = [wintypes.HANDLE]
    executables = [('2026_1', ROOT/'development_baseline/nvda-2026.1-portable/nvda_noUIAccess.exe'),
        ('2026_3_1', Path('C:/Program Files/NVDA/nvda_noUIAccess.exe'))]
    results = []
    try:
        for tag, executable in executables:
            for language in ('ar', 'en'):
                profile = Path(tempfile.mkdtemp(prefix='task3-integration-'+tag+'-'+language+'-', dir=ROOT/'development_baseline'))
                with zipfile.ZipFile(package) as z:
                    z.extractall(profile/'addons/awqati')
                scratch = profile/'scratchpad/globalPlugins'
                scratch.mkdir(parents=True)
                shutil.copy2(ROOT/'tools/task3_nvda_probe.py', scratch/'task3Verification.py')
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
''', 'utf-8')
                # Generate a real 8.2.4 settings file in a separate interpreter.
                code = '''import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from awqati.domain import default_settings, Location, StoredLocation, LocationKind, CalculationMethod, PrayerEventName
from awqati.infrastructure import JsonSettingsRepository
s=default_settings()
s.location=StoredLocation(LocationKind.CUSTOM,Location('fixture','Test Riyadh',24.6877,46.7219,'Asia/Riyadh'))
s.prayer.calculation_method=CalculationMethod.MAKKAH
s.prayer.fajr_angle_override=18.1234567890123
s.prayer.isha_angle_override=17.75
s.prayer.corrections_minutes[PrayerEventName.FAJR]=3
s.general.all_automatic_alerts_enabled=False
s.calendar.hijri_adjustment_days=1
JsonSettingsRepository(Path(sys.argv[2])).save(s)
'''
                subprocess.run([sys.executable, '-c', code, str(ROOT/'docs/prayer_angles/package/addon/globalPlugins'),
                    str(profile/'awqati/settings.json')], check=True, capture_output=True)
                (profile/'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1, enabled=False,
                    lastSuccessfulCheck=None, lastDataUpdate=None, failures=0, nextAttempt=0, lastError=None)), 'utf-8')
                name = 'AwqatiTask3_'+profile.name.replace('-', '_')
                desktop = api.CreateDesktopW(name, None, None, 0, 0x1ff, None)
                if not desktop:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    for phase in (1, 2):
                        (profile/'phase.txt').write_text(str(phase))
                        log = profile/f'nvda-{phase}.log'
                        exit_code = private_process([str(executable), '--config-path', str(profile),
                            '--log-file', str(log), '--debug-logging', '--minimal'], 'winsta0\\'+name)
                        path = profile/f'live-result-{phase}.json'
                        result = json.loads(path.read_text('utf-8')) if path.exists() else dict(passed=False, error='No probe result')
                        errors = [line for line in log.read_text('utf-8', errors='replace').splitlines() if line.startswith('ERROR -')]
                        result.update(exitCode=exit_code, errorHeaders=errors, packageSha256=pin,
                            syntheticProfile=str(profile), privateDesktop=True, phase=phase)
                        target = OUT/f'nvda_{tag}_{language}_phase{phase}.json'
                        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
                        shutil.copy2(log, OUT/f'nvda_{tag}_{language}_phase{phase}.log')
                        results.append(result)
                        print(tag, language, phase, result['passed'], len(result.get('checks', [])), result.get('error', ''), flush=True)
                        if not result['passed'] or exit_code or errors:
                            break
                finally:
                    api.CloseDesktop(desktop)
    finally:
        state = dict(personalConfigurationUnchanged=before == personal_hashes(),
            personalNVDAProcessPreserved=pids <= nvda_pids(), activeDesktopNeverSwitched=True)
        (OUT/'nvda_user_state.json').write_text(json.dumps(state, indent=2), 'utf-8')
    assert all(state.values())
    assert len(results) == 8 and all(r['passed'] and r['exitCode'] == 0 and not r['errorHeaders'] for r in results)

if __name__ == '__main__':
    main()
