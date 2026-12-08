"""Run combined integration groups on the freshly audited source and package."""
from pathlib import Path
import os, subprocess, sys

ROOT=Path(__file__).resolve().parents[1]
environment=dict(os.environ,AWQATI_REVIEW_OUTPUT=str(ROOT/'reports/final-review/acceptance/groups'))
failed=[]
for package in (False,True):
    for group in ('astronomy','integration','sounds','services'):
        command=[sys.executable,str(ROOT/'tools/final_review_checks.py'),group]
        if package:command.append('--package')
        if subprocess.run(command,cwd=ROOT,env=environment).returncode:
            failed.append((group,package))
if failed:raise SystemExit(str(failed))
