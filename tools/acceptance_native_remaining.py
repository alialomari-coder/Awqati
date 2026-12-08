"""Run remaining native checks sequentially, protecting personal NVDA processes."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
for script,args in (
    ('final_native_audit.py',['--candidate','--keyboard','--acceptance']),
    ('final_lifecycle_audit.py',['--acceptance']),
    ('final_lifecycle_audit.py',['--acceptance','--public-baseline']),
):
    result=subprocess.run([sys.executable,str(ROOT/'tools'/script),*args],cwd=ROOT)
    if result.returncode:raise SystemExit(result.returncode)
