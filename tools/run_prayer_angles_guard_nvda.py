"""Run real NVDA 2026.1 in two new synthetic profiles on private desktops.

Never switches desktops or installs into the owner's profile. Reuses the
project's guarded Win32 process launcher; no package installation or downloads.
"""
import ctypes
from ctypes import wintypes
import json
import os
import hashlib
import zipfile
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from run_on_this_day_nvda_probe import private_process, personal_hashes, nvda_pids
from awqati.domain import default_settings, Location, StoredLocation, LocationKind, CalculationMethod
from awqati.infrastructure import JsonSettingsRepository


def main():
    output = ROOT/'docs/prayer_angles_guard'
    receipt = json.loads((output/'verification_artifact.json').read_text('utf-8'))
    package=Path(receipt['package'])
    assert hashlib.sha256(package.read_bytes()).hexdigest()==receipt['sha256']
    executable=os.environ.get('AWQATI_NVDA_EXE', str(ROOT/'development_baseline/nvda-2026.1-portable/nvda_noUIAccess.exe'))
    tag=os.environ.get('AWQATI_NVDA_TAG','2026_1')
    staging = Path(receipt['staging'])
    # Verify the probe uses the latest production modules, not a stale artifact.
    for name in ('settings_panel.py','settings_sections.py','compat.py','ui.py'):
        relative = Path('globalPlugins/awqati/nvda_adapter')/name
        if (staging/relative).read_bytes() != (ROOT/'addon'/relative).read_bytes():
            raise RuntimeError('Rebuild verification artifact after changing '+name)
    initial, owners = personal_hashes(), nvda_pids()
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.CreateDesktopW.argtypes = [wintypes.LPCWSTR,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p]
    user.CreateDesktopW.restype = wintypes.HANDLE
    user.CloseDesktop.argtypes = [wintypes.HANDLE]
    results = []
    for language in ('ar','en'):
        profile = Path(tempfile.mkdtemp(prefix='prayer-angles-'+language+'-', dir=ROOT/'development_baseline'))
        with zipfile.ZipFile(package) as archive:
            archive.extractall(profile/'addons/awqati')
        scratch = profile/'scratchpad/globalPlugins'; scratch.mkdir(parents=True)
        shutil.copy2(ROOT/'tools/prayer_angles_guard_nvda_probe.py', scratch/'settingsVerification.py')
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
        settings = default_settings()
        settings.location = StoredLocation(LocationKind.CUSTOM, Location('fixture','Test Riyadh',24.6877,46.7219,'Asia/Riyadh'))
        settings.prayer.calculation_method = CalculationMethod.MAKKAH
        settings.general.all_automatic_alerts_enabled = False
        JsonSettingsRepository(profile/'awqati/settings.json').save(settings)
        (profile/'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1,enabled=False,
            lastSuccessfulCheck=None,lastDataUpdate=None,failures=0,nextAttempt=0,lastError=None)), 'utf-8')
        name = 'AwqatiSettings_'+profile.name.replace('-','_')
        desktop = user.CreateDesktopW(name,None,None,0,0x1ff,None)
        if not desktop: raise ctypes.WinError(ctypes.get_last_error())
        try:
            code = private_process([executable,
                '--config-path',str(profile),'--log-file',str(profile/'nvda.log'),'--debug-logging','--minimal'], 'winsta0\\'+name)
            path = profile/'live-result.json'
            result = json.loads(path.read_text('utf-8')) if path.exists() else dict(passed=False,error='No live result')
            result.update(processExitCode=code,profile=str(profile))
            result.update(packageSha256=receipt['sha256'],physicalKeyboardAcceptance=False,
                auditoryAcceptance=False,brailleAcceptance=False)
            result['errorHeadersInLog'] = [line for line in (profile/'nvda.log').read_text('utf-8',errors='replace').splitlines() if line.startswith('ERROR -')]
            target=output/f'nvda_{tag}_{language}.json'
            if target.exists():
                digest=hashlib.sha256(target.read_bytes()).hexdigest()[:12]
                shutil.copy2(target,output/f'nvda_{tag}_{language}_previous_{digest}.json')
            target.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
            results.append(result)
            print(language,result['passed'],len(result.get('checks',[])),result.get('error',''),flush=True)
        finally: user.CloseDesktop(desktop)
    state = dict(personalConfigurationUnchanged=initial==personal_hashes(), personalNVDAProcessPreserved=owners<=nvda_pids(), activeDesktopNeverSwitched=True)
    (output/'nvda_user_state.json').write_text(json.dumps(state,indent=2),'utf-8')
    assert all(state.values())
    assert all(r['passed'] and r['processExitCode']==0 and not r['errorHeadersInLog'] for r in results)


if __name__ == '__main__': main()
