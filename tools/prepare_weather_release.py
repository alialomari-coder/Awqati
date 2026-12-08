"""Prepare task-three release metadata and guarded artifact test runners once."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / 'docs/weather_task3'
out.mkdir(exist_ok=True)
baseline = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for folder in ('addon', 'backups', 'dist') for p in (ROOT / folder).rglob('*')
    if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')}
assert not (out / 'source_before.json').exists(), 'Do not replace initial evidence'
(out / 'source_before.json').write_text(json.dumps(baseline, indent=2), 'utf-8')
p = ROOT / 'buildVars.py'
s = p.read_text('utf-8').replace('"addon_version": "7.1.0"', '"addon_version": "8.0.0"')
s = s.replace('"addon_changelog": "Version 8 integrates', '"addon_changelog": "Version 8.0.0 adds optional Open-Meteo weather, current conditions, daily and hourly forecasts, customizable units, accessible reports, and an optional daily synopsis summary. Weather is disabled by default and requires an Internet connection when enabled. Migrates 7.1.0 settings while preserving existing functions. Version 7.1 integrates')
p.write_text(s, 'utf-8')

s = (ROOT / 'tools/release71_install_probe.py').read_text('utf-8')
s = s.replace('release71', 'release8').replace("== '7.1.0'", "== '8.0.0'").replace('7.1.0 bundle', '8.0.0 bundle').replace('7.0.0 loaded', '7.1.0 loaded')
(ROOT / 'tools/release8_install_probe.py').write_text(s, 'utf-8')

s = (ROOT / 'tools/run_release71_nvda_checks.py').read_text('utf-8')
s = s.replace('6-to-7', '7.1-to-8').replace('release_7_1_0', 'weather_task3').replace('release71', 'release8')
s = s.replace("package = ROOT / 'dist/awqati-7.1.0.nvda-addon'", "package = ROOT / 'dist/awqati-8.0.0.nvda-addon'")
s = s.replace('awqati-7.0.0.nvda-addon', 'awqati-7.1.0.nvda-addon').replace("oldVersion='7.0.0'", "oldVersion='7.1.0'")
s = s.replace("settings_before = hashlib", "raw = json.loads((profile / 'awqati/settings.json').read_text('utf-8'))\n\t\t\traw.pop('weather', None)\n\t\t\traw['schemaVersion'] = 1\n\t\t\t(profile / 'awqati/settings.json').write_text(json.dumps(raw, ensure_ascii=False, indent=2), 'utf-8')\n\t\t\tsettings_before = hashlib")
s = s.replace("(('ui', 'converter_integration_nvda_probe.py'),)", "(('synopsis', 'daily_synopsis_nvda_probe.py'), ('ui', 'converter_integration_nvda_probe.py'))")
s = s.replace("and result['syntheticSettingsUnchanged'] and not", "and (phase != 'install' or result['syntheticSettingsUnchanged']) and not")
(ROOT / 'tools/run_release8_nvda_checks.py').write_text(s, 'utf-8')

s = (ROOT / 'tools/weather_live_check.py').read_text('utf-8').replace('docs/weather_task2', 'docs/weather_task3')
(ROOT / 'tools/weather_release_live_check.py').write_text(s, 'utf-8')
