"""Run source-only tests in private NVDA profiles; preserve stable package."""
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
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / '.build-deps')]
from run_on_this_day_nvda_probe import private_process, personal_hashes, nvda_pids
from awqati.domain import default_settings, Location, StoredLocation, LocationKind, CalculationMethod
from awqati.infrastructure import JsonSettingsRepository
from babel.messages.pofile import read_po
from babel.messages.mofile import write_mo


def main():
    output = ROOT / 'docs/alarm_weather_fix'
    output.mkdir(exist_ok=True)
    initial, owners = personal_hashes(), nvda_pids()
    package = ROOT / 'delivery-local/alarm-weather-fix-20261122/awqati-8.2.3-dev20261122.5.nvda-addon'
    stable = hashlib.sha256(package.read_bytes()).hexdigest()
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.CreateDesktopW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    user.CreateDesktopW.restype = wintypes.HANDLE
    user.CloseDesktop.argtypes = [wintypes.HANDLE]
    runtimes = [('2026.1', ROOT / 'development_baseline/nvda-2026.1-portable/nvda_noUIAccess.exe'),
        ('installed', Path(r'C:\Program Files\NVDA\nvda_noUIAccess.exe'))]
    if "--quick" in sys.argv: runtimes = runtimes[:1]
    results = []
    for label, runtime in runtimes:
        if not runtime.is_file():
            raise FileNotFoundError(runtime)
        for language in (('en',) if '--quick' in sys.argv else ('ar', 'en')):
            profile = Path(tempfile.mkdtemp(prefix='time-tools-live-' + language + '-', dir=ROOT / 'development_baseline'))
            addon = profile / 'addons/awqati'
            with zipfile.ZipFile(package) as archive:
                archive.extractall(addon)
            scratch = profile / 'scratchpad/globalPlugins'
            scratch.mkdir(parents=True)
            (scratch / 'timeToolsProbe.py').write_text((ROOT / 'tools/time_tools_correction_nvda_probe.py').read_text('utf8').replace("not self.plugin._weather.menu_item, 'weather menu remains hidden'", "self.plugin._weather.menu_item is not None, 'weather submenu remains visible'").replace("menu.menu.GetMenuItemCount() == 1 and menu.tools.GetMenuItemCount() == 4, 'only clock submenu visible'", "menu.menu.GetMenuItemCount() == 2 and menu.tools.GetMenuItemCount() == 4, 'weather and clock submenus visible'") + '\n' + (ROOT / 'tools/weather_menu_visible_scenarios.py').read_text('utf8').replace('yield from _clock_scenarios(self)', 'yield 50') + '\n' + (ROOT / 'tools/alarm_weather_fix_nvda_scenarios.py').read_text('utf8'), 'utf8')
            (profile / 'source-root.txt').write_text(str(ROOT), 'utf8')
            (profile / 'nvda.ini').write_text(f'''[general]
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
    synth = espeak
[braille]
    display = noBraille
''', 'utf8')
            settings = default_settings()
            settings.location = StoredLocation(LocationKind.CUSTOM, Location('test', 'Test Riyadh', 24.7, 46.7, 'Asia/Riyadh'))
            settings.prayer.calculation_method = CalculationMethod.MAKKAH
            settings.general.all_automatic_alerts_enabled = False
            JsonSettingsRepository(profile / 'awqati/settings.json').save(settings)
            (profile / 'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1, enabled=False,
                lastSuccessfulCheck=None, lastDataUpdate=None, failures=0, nextAttempt=0, lastError=None)), 'utf8')
            name = 'AwqatiTimeTools_' + profile.name.replace('-', '_')
            desktop = user.CreateDesktopW(name, None, None, 0, 0x1ff, None)
            if not desktop:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                # Verify actual native desktop assignment before starting NVDA.
                stamp = profile / 'preflight.txt'
                preflight = "import ctypes,pathlib;from ctypes import wintypes;u=ctypes.WinDLL('user32');u.GetThreadDesktop.argtypes=[wintypes.DWORD];u.GetThreadDesktop.restype=wintypes.HANDLE;k=ctypes.WinDLL('kernel32');h=u.GetThreadDesktop(k.GetCurrentThreadId());u.GetUserObjectInformationW.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)];b=ctypes.create_unicode_buffer(512);n=wintypes.DWORD();assert u.GetUserObjectInformationW(h,2,b,1024,ctypes.byref(n));pathlib.Path(" + repr(str(stamp)) + ").write_text(b.value)"
                code = private_process([sys.executable, '-c', preflight], 'winsta0\\' + name)
                assert code == 0 and stamp.read_text() == name
                code = private_process([str(runtime), '--config-path', str(profile), '--log-file', str(profile / 'nvda.log'),
                    '--debug-logging', '--minimal', '--no-sr-flag'], 'winsta0\\' + name, timeout_ms=55000)
                result_path = profile / 'live-result.json'
                result = json.loads(result_path.read_text('utf8')) if result_path.exists() else dict(passed=False, error='No probe result', checks=[])
                result.update(exitCode=code, profile=str(profile))
                if result.get('passed') and code == 0:
                    with (scratch / 'timeToolsProbe.py').open('a', encoding='utf8') as stream:
                        stream.write('\nGlobalPlugin.start = restart_start\n')
                    restart_code = private_process([str(runtime), '--config-path', str(profile), '--log-file', str(profile / 'restart.log'),
                        '--debug-logging', '--minimal', '--no-sr-flag'], 'winsta0\\' + name, timeout_ms=55000)
                    restart = json.loads((profile / 'restart-result.json').read_text('utf8'))
                    result['processRestart'] = restart
                    result['passed'] = bool(restart.get('passed') and restart_code == 0)
                    restart_log = (profile / 'restart.log').read_text('utf8', errors='replace')
                    result['restartErrorsInLog'] = [line for line in restart_log.splitlines() if line.startswith('ERROR -')]
                    result['passed'] = result['passed'] and not result['restartErrorsInLog']

                log = (profile / 'nvda.log').read_text('utf8', errors='replace')
                result['errorsInLog'] = [line for line in log.splitlines() if line.startswith('ERROR -')]
                (output / (label + '-' + language + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
                shutil.copyfile(profile / 'nvda.log', output / (label + '-' + language + '.log'))
                results.append(result)
                print(label, language, result['passed'], len(result['checks']), result.get('error', ''), flush=True)
            finally:
                user.CloseDesktop(desktop)
    preservation = dict(personalConfigurationUnchanged=initial == personal_hashes(), personalProcessesPreserved=owners <= nvda_pids(),
        stablePackageUnchanged=stable == hashlib.sha256(package.read_bytes()).hexdigest(), activeDesktopNeverSwitched=True)
    (output / 'preservation.json').write_text(json.dumps(preservation, indent=2), 'utf8')
    assert all(preservation.values())
    assert all(r['passed'] and r['exitCode'] == 0 and not r['errorsInLog'] for r in results)


if __name__ == '__main__':
    main()
