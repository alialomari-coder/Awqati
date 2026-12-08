"""Preserve the exact accepted input before the final 8.2.2 adjustments."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery-local/release-8.2.2-final-adjustments'
OUT.mkdir(parents=True, exist_ok=False)
paths = [p for p in (ROOT / 'addon').rglob('*') if p.is_file()
         and '__pycache__' not in p.parts]
paths += [ROOT / n for n in ('buildVars.py', 'changelog.md',
    'tests/test_manifest_metadata_822.py',
    'reports/AWQATI_8_2_2_ACCEPTANCE_BUILD_REPORT_2026-11-21.md',
    'dist/awqati-8.2.2.nvda-addon')]
inventory = {}
for path in paths:
    relative = path.relative_to(ROOT)
    inventory[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
(OUT / 'before.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding='utf-8')
assert inventory['dist/awqati-8.2.2.nvda-addon'] == 'd60f04ae1e7751b217f7e9ac4f702324cf8436277c73097671e551ce743ed3db'
print('Preserved accepted source, report and previous 8.2.2 package:', OUT)
