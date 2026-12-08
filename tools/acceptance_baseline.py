"""Preserve the previous audit and enumerate failed methods before maintenance."""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/final-review/acceptance'
OUT.mkdir(exist_ok=True)
baseline = OUT / 'baseline'
if not baseline.exists():
    shutil.copytree(ROOT / 'reports/final-review/isolated-suite', baseline)
    shutil.copy2(ROOT / 'reports/final-review/FINAL-REPORT-AR.txt', baseline)
    shutil.copy2(ROOT / 'reports/final-review/REMAINING-TEST-FINDINGS-AR.txt', baseline)
    shutil.copytree(ROOT / 'tests', baseline / 'tests', ignore=shutil.ignore_patterns('__pycache__'))
records = []
for path in sorted(baseline.glob('test_*.json')):
    result = json.loads(path.read_text('utf8'))
    methods = {}
    for kind in ('failures', 'errors'):
        for name, trace in result[kind]:
            method = name.split(')')[0] + ')'
            row = methods.setdefault(method, dict(module=result['module'], method=method, evidence=[]))
            row['evidence'].append(dict(kind=kind, case=name, traceback=trace))
    records.extend(methods.values())
(OUT / 'baseline-methods.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), 'utf8')
print('Preserved baseline; failed methods:', len(records))
