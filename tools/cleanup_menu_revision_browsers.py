"""Stop only Edge process trees with this run's exact synthetic profile paths."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    profiles = []
    for path in (ROOT/'reports/menu-revision/browser').glob('*.json'):
        result = json.loads(path.read_text('utf8'))
        if 'profile' in result:
            profile = Path(result['profile']).resolve()
            assert profile.parent == (ROOT/'development_baseline').resolve()
            assert profile.name.startswith('time-tools-live-')
            profiles.append(str(profile/'edge-test-profile').casefold())
    script = 'Get-CimInstance Win32_Process -Filter "Name = \'msedge.exe\'" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'
    raw = subprocess.check_output(['powershell','-NoProfile','-Command',script],text=True).strip()
    processes = json.loads(raw) if raw else []
    if isinstance(processes,dict):
        processes=[processes]
    stopped=[]
    for process in processes:
        command=(process.get('CommandLine') or '').casefold()
        if '--user-data-dir=' in command and any(path in command for path in profiles):
            pid = int(process['ProcessId'])
            # The exact unique --user-data-dir proves ownership before tree cleanup.
            code = subprocess.run(['taskkill','/PID',str(pid),'/T','/F'],capture_output=True).returncode
            stopped.append(dict(pid=pid,exitCode=code))
    raw = subprocess.check_output(['powershell','-NoProfile','-Command',script],text=True).strip()
    remaining = json.loads(raw) if raw else []
    if isinstance(remaining,dict):
        remaining=[remaining]
    remaining = [p['ProcessId'] for p in remaining if any(
        path in (p.get('CommandLine') or '').casefold() for path in profiles)]
    result = dict(syntheticProfiles=len(profiles),stopped=stopped,remaining=remaining)
    (ROOT/'reports/menu-revision/browser/cleanup.json').write_text(json.dumps(result,indent=2),'utf8')
    print(json.dumps(result))
    assert not remaining


if __name__=='__main__':
    main()
