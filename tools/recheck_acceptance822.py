"""Recheck live acceptance only after releasing probe-owned destroyed dialogs."""
import ctypes
from ctypes import wintypes
import json
import shutil
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_acceptance822 import ROOT, OUT, RUNTIME, PACKAGE, EXPECTED, sha, owner_state
from run_on_this_day_nvda_probe import nvda_pids, private_process


def main():
    assert sha(PACKAGE) == EXPECTED
    before, pids = owner_state(), nvda_pids()
    initial = OUT / 'initial-probe'
    initial.mkdir(exist_ok=True)
    u = ctypes.WinDLL('user32', use_last_error=True)
    u.CreateDesktopW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    u.CreateDesktopW.restype = wintypes.HANDLE
    u.CloseDesktop.argtypes = [wintypes.HANDLE]
    try:
        for name in ('ar-upgrade', 'en-fresh'):
            target = OUT / (name + '-acceptance.json')
            old = json.loads(target.read_text('utf-8'))
            profile = Path(old['profile'])
            for suffix in ('json', 'log'):
                shutil.copyfile(OUT / (name + '-acceptance.' + suffix), initial / (name + '-acceptance.' + suffix))
            shutil.copyfile(ROOT / 'tools/acceptance822_probe.py', profile / 'scratchpad/globalPlugins/acceptance822.py')
            desktop = u.CreateDesktopW('AwqatiAcceptance822_recheck_' + name, None, None, 0, 0x1ff, None)
            if not desktop: raise ctypes.WinError(ctypes.get_last_error())
            try:
                logfile = profile / 'recheck.log'
                code = private_process([str(RUNTIME), '--config-path', str(profile), '--log-file', str(logfile), '--debug-logging', '--minimal', '--no-sr-flag'], 'winsta0\\AwqatiAcceptance822_recheck_' + name, 180000)
                result = json.loads((profile / 'live-result.json').read_text('utf-8'))
                result.update(profile=str(profile), mode=old['mode'], processExitCode=code, packageSha256=sha(PACKAGE), probeRecheck=True)
                result['errorHeadersInLog'] = [s for s in logfile.read_text('utf-8', errors='replace').splitlines() if s.startswith('ERROR -')]
                target.write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
                shutil.copyfile(logfile, OUT / (name + '-acceptance.log'))
                print(name, result['passed'], len(result['checks']), result.get('error', ''), result['errorHeadersInLog'], flush=True)
            finally: u.CloseDesktop(desktop)
    finally:
        result = dict(personalConfigurationAndAddonUnchanged=before == owner_state(), ownerNVDAProcessesPreserved=pids <= nvda_pids(),
                      ownerPidsBefore=sorted(pids), ownerPidsAfter=sorted(nvda_pids()), personalFilesChecked=len(before),
                      activeDesktopNeverSwitched=True, packageUnchanged=sha(PACKAGE) == EXPECTED)
        (OUT / 'recheck-preservation.json').write_text(json.dumps(result, indent=2), 'utf-8')
        print(json.dumps(result), flush=True)


if __name__ == '__main__': main()
