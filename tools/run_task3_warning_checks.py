"""Focused 2026.3.1 warning and new-customization restart followup only."""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from run_on_this_day_nvda_probe import private_process, personal_hashes, nvda_pids

def main():
    out = ROOT/'docs/task3_final_integration'
    before, owners = personal_hashes(), nvda_pids()
    api = ctypes.WinDLL('user32', use_last_error=True)
    api.CreateDesktopW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    api.CreateDesktopW.restype = wintypes.HANDLE
    api.CloseDesktop.argtypes = [wintypes.HANDLE]
    results = []
    try:
        for language in ('ar', 'en'):
            receipt = json.loads((out/f'nvda_2026_3_1_{language}_phase2.json').read_text('utf-8'))
            profile = Path(receipt['syntheticProfile']).resolve()
            assert profile.is_relative_to(ROOT/'development_baseline') and profile.name.startswith('task3-integration-')
            shutil.copy2(ROOT/'tools/task3_nvda_probe.py', profile/'scratchpad/globalPlugins/task3Verification.py')
            name = 'AwqatiTask3_warning_'+language
            desktop = api.CreateDesktopW(name, None, None, 0, 0x1ff, None)
            if not desktop:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                for phase in (3, 4):
                    (profile/'phase.txt').write_text(str(phase))
                    log = profile/f'nvda-{phase}.log'
                    code = private_process(['C:/Program Files/NVDA/nvda_noUIAccess.exe', '--config-path', str(profile),
                        '--log-file', str(log), '--debug-logging', '--minimal'], 'winsta0\\'+name)
                    result = json.loads((profile/f'live-result-{phase}.json').read_text('utf-8'))
                    result['exitCode'] = code
                    result['errorHeaders'] = [line for line in log.read_text('utf-8', errors='replace').splitlines() if line.startswith('ERROR -')]
                    result['packageSha256'] = receipt['packageSha256']
                    (out/f'nvda_2026_3_1_{language}_phase{phase}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
                    shutil.copy2(log, out/f'nvda_2026_3_1_{language}_phase{phase}.log')
                    results.append(result)
                    print(language, phase, result['passed'], len(result['checks']), result.get('error', ''), flush=True)
                    if not result['passed']:
                        break
            finally:
                api.CloseDesktop(desktop)
    finally:
        state = dict(personalConfigurationUnchanged=before == personal_hashes(),
            personalNVDAProcessPreserved=owners <= nvda_pids(), activeDesktopNeverSwitched=True)
        (out/'warning_user_state.json').write_text(json.dumps(state, indent=2), 'utf-8')
    assert all(state.values()) and len(results) == 4 and all(r['passed'] and not r['exitCode'] and not r['errorHeaders'] for r in results)

if __name__ == '__main__':
    main()
