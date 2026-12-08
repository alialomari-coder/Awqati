"""Run approved bundle in real NVDA, isolated desktop/profile, preserving owner state."""
import ctypes
from ctypes import wintypes
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'addon/globalPlugins')]
from run_on_this_day_nvda_probe import private_process, personal_hashes, nvda_pids
from awqati.domain import default_settings, Location, StoredLocation, LocationKind, CalculationMethod
from awqati.infrastructure import JsonSettingsRepository

EXPECTED = 'd60f04ae1e7751b217f7e9ac4f702324cf8436277c73097671e551ce743ed3db'
OUT = ROOT / 'reports/acceptance822-live'
PACKAGE = ROOT / 'dist/awqati-8.2.2.nvda-addon'
RUNTIME = ROOT / 'development_baseline/nvda-2026.1-portable/nvda_noUIAccess.exe'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def owner_state():
    paths = personal_hashes()
    root = Path.home() / 'AppData/Roaming/nvda/addons/awqati'
    for p in root.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts: paths[str(p)] = sha(p)
    return paths


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert sha(PACKAGE) == EXPECTED
    initial, owners = owner_state(), nvda_pids()
    (OUT / 'owner-before.json').write_text(json.dumps(dict(hashes=initial, pids=sorted(owners)), indent=2), 'utf-8')
    u = ctypes.WinDLL('user32', use_last_error=True)
    u.CreateDesktopW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    u.CreateDesktopW.restype = wintypes.HANDLE
    u.CloseDesktop.argtypes = [wintypes.HANDLE]
    all_results = []
    try:
        for language, mode in (('ar', 'upgrade'), ('en', 'fresh')):
            profile = Path(tempfile.mkdtemp(prefix=f'acceptance822-{language}-{mode}-', dir=ROOT / 'development_baseline'))
            scratch = profile / 'scratchpad/globalPlugins'
            scratch.mkdir(parents=True)
            shutil.copyfile(ROOT / 'tools/acceptance822_probe.py', scratch / 'acceptance822.py')
            (profile / 'nvda.ini').write_text(f'''[general]
    language = {language}
    showWelcomeDialogAtStartup = False
    saveConfigurationOnExit = False
    askToExit = False
[development]
    enableScratchpadDir = True
[keyboard]
    NVDAModifierKeys = 7
    multiPressTimeout = 500
[update]
    autoCheck = False
    startupNotification = False
[addonStore]
    automaticUpdates = disabled
[speech]
    synth = espeak
[braille]
    display = noBraille
''', 'utf-8')
            settings = default_settings()
            settings.location = StoredLocation(LocationKind.CUSTOM, Location('acceptance-riyadh', 'Acceptance Riyadh', 24.6877, 46.7219, 'Asia/Riyadh'))
            settings.prayer.calculation_method = CalculationMethod.MAKKAH
            settings.calendar.hijri_adjustment_days = 2
            settings.general.all_automatic_alerts_enabled = False
            settings.weather.enabled = True
            settings.weather.detail = 'detailed'
            settings.weather.future_days = 4
            settings.weather.upcoming_hours = 12
            settings.weather.unit_system = 'imperial'
            JsonSettingsRepository(profile / 'awqati/settings.json').save(settings)
            shutil.copyfile(profile / 'awqati/settings.json', profile / 'settings-before.json')
            (profile / 'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1, enabled=False, lastSuccessfulCheck=None, lastDataUpdate=None, failures=0, nextAttempt=0, lastError=None)), 'utf-8')
            if mode == 'upgrade':
                with zipfile.ZipFile(ROOT / 'dist/awqati-8.2.1.nvda-addon') as z: z.extractall(profile / 'addons/awqati')
            with zipfile.ZipFile(PACKAGE) as z:
                inventory = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if not n.endswith('/')}
            (profile / 'inventory.json').write_text(json.dumps(inventory), 'utf-8')
            name = 'AwqatiAcceptance822_' + profile.name.replace('-', '_')
            desktop = u.CreateDesktopW(name, None, None, 0, 0x1ff, None)
            if not desktop: raise ctypes.WinError(ctypes.get_last_error())
            try:
                # Prove the requested desktop before any second NVDA starts.
                stamp = profile / 'desktop-preflight.json'
                preflight = "import ctypes,json,pathlib;from ctypes import wintypes;u=ctypes.WinDLL('user32');u.GetThreadDesktop.argtypes=[wintypes.DWORD];u.GetThreadDesktop.restype=wintypes.HANDLE;k=ctypes.WinDLL('kernel32');h=u.GetThreadDesktop(k.GetCurrentThreadId());u.GetUserObjectInformationW.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)];b=ctypes.create_unicode_buffer(512);n=wintypes.DWORD();assert u.GetUserObjectInformationW(h,2,b,1024,ctypes.byref(n));pathlib.Path(" + repr(str(stamp)) + ").write_text(json.dumps({'desktop':b.value}))"
                assert private_process([sys.executable, '-c', preflight], 'winsta0\\' + name) == 0
                assert json.loads(stamp.read_text())['desktop'] == name
                for phase in ('install', 'acceptance'):
                    instruction = dict(phase=phase, package=str(PACKAGE), old_version='8.2.1' if mode == 'upgrade' else None)
                    (profile / 'instruction.json').write_text(json.dumps(instruction), 'utf-8')
                    result_path = profile / 'live-result.json'
                    if result_path.exists(): result_path.rename(profile / 'install-result.json')
                    logfile = profile / (phase + '.log')
                    try:
                        code = private_process([str(RUNTIME), '--config-path', str(profile), '--log-file', str(logfile), '--debug-logging', '--minimal', '--no-sr-flag'], 'winsta0\\' + name, timeout_ms=180000)
                        result = json.loads(result_path.read_text('utf-8')) if result_path.exists() else dict(passed=False, error='NVDA produced no probe result')
                    except Exception as error:
                        code = None
                        result = json.loads(result_path.read_text('utf-8')) if result_path.exists() else dict(passed=False)
                        result.update(runnerError=repr(error), passed=False)
                    result.update(phase=phase, profile=str(profile), mode=mode, language=language, processExitCode=code, packageSha256=sha(PACKAGE))
                    result['errorHeadersInLog'] = [line for line in logfile.read_text('utf-8', errors='replace').splitlines() if line.startswith('ERROR -')] if logfile.exists() else ['missing log']
                    (OUT / f'{language}-{mode}-{phase}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
                    if logfile.exists(): shutil.copyfile(logfile, OUT / f'{language}-{mode}-{phase}.log')
                    all_results.append(result)
                    print(language, mode, phase, 'passed=', result.get('passed'), 'checks=', len(result.get('checks', [])), result.get('error', result.get('runnerError', '')), flush=True)
                    if not result.get('passed') and phase == 'install': break
            finally:
                u.CloseDesktop(desktop)
    finally:
        state = dict(personalConfigurationAndAddonUnchanged=initial == owner_state(), ownerNVDAProcessesPreserved=owners <= nvda_pids(),
                     ownerPidsBefore=sorted(owners), ownerPidsAfter=sorted(nvda_pids()), personalFilesChecked=len(initial),
                     activeDesktopNeverSwitched=True, packageUnchanged=sha(PACKAGE) == EXPECTED, packageSha256=sha(PACKAGE), runs=len(all_results))
        (OUT / 'preservation.json').write_text(json.dumps(state, indent=2), 'utf-8')
        print(json.dumps(state), flush=True)


if __name__ == '__main__': main()
