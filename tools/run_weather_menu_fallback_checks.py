"""Focused retained-weather tests against the .6 candidate; no installation."""
from pathlib import Path
import hashlib
import json
import os
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'addon/globalPlugins'), str(ROOT / '.build-deps'), 'C:/NVDA/library.zip']
package = ROOT / 'delivery-local/weather-menu-fallback-20261122/awqati-8.2.3-dev20261122.6.nvda-addon'
os.environ['AWQATI_TEST_PACKAGE'] = str(package)
os.environ['PYTHONPATH'] = os.pathsep.join((str(ROOT / 'addon/globalPlugins'), str(ROOT / 'tests'), str(ROOT)))
out = ROOT / 'docs/weather_menu_fallback'
out.mkdir(exist_ok=True)
names = ['test_weather_menu_fallback', 'test_weather', 'test_weather_801', 'test_weather_802',
    'test_weather_821', 'test_weather_presses', 'test_release_package', 'test_ui_translation']
suite = unittest.defaultTestLoader.loadTestsFromNames(names)
with (out / 'focused.log').open('w', encoding='utf8') as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
summary = dict(package=str(package), packageSHA256=hashlib.sha256(package.read_bytes()).hexdigest(),
    tests=result.testsRun, failures=result.failures, errors=result.errors, skipped=result.skipped,
    passed=result.wasSuccessful(), actualSystemPopupTested=False)
(out / 'focused.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), 'utf8')
print(json.dumps({k:len(v) if k in ('failures','errors','skipped') else v for k,v in summary.items()}))
raise SystemExit(not result.wasSuccessful())
