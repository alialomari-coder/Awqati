"""Run focused or full tests without changing the stable build or installation."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'addon/globalPlugins'),
               str(ROOT / '.build-deps'), 'C:/NVDA/library.zip']
import os
import hashlib
package = ROOT / 'delivery-local/alarm-weather-fix-20261122/awqati-8.2.3-dev20261122.5.nvda-addon'
os.environ['AWQATI_TEST_PACKAGE'] = str(package)
os.environ['PYTHONPATH'] = os.pathsep.join((str(ROOT / 'addon/globalPlugins'), str(ROOT / 'tests'), str(ROOT)))
output = ROOT / 'docs/alarm_weather_fix'
output.mkdir(exist_ok=True)
names = ['test_alarm_weather_fix', 'test_alarm_weather_trial', 'test_personal_alarms', 'test_personal_alarm_followup',
    'test_time_tools_embedding', 'test_time_tools_separation', 'test_countdown',
    'test_countdown_audio_followup', 'test_countdown_shortcuts', 'test_stopwatch',
    'test_stopwatch_followup', 'test_stopwatch_closure', 'test_world_clock',
    'test_world_clock_control', 'test_world_clock_followup', 'test_world_clock_gestures',
    'test_world_clock_updates', 'test_world_clock_weekly', 'test_weather_menu_822',
    'test_weather', 'test_weather_801', 'test_weather_802', 'test_weather_821',
    'test_weather_presses', 'test_alert_scheduler', 'test_release_package', 'test_ui_translation', 'test_converter_integration']
suite = (unittest.defaultTestLoader.discover(str(ROOT / 'tests')) if '--full' in sys.argv
         else unittest.defaultTestLoader.loadTestsFromNames(names))
label = 'full' if '--full' in sys.argv else 'focused'
with (output / (label + '.log')).open('w', encoding='utf8') as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
summary = dict(package=str(package), packageSHA256=hashlib.sha256(package.read_bytes()).hexdigest(), pythonIsolated=bool(sys.flags.isolated), tests=result.testsRun, failures=result.failures, errors=result.errors,
               skipped=result.skipped, passed=result.wasSuccessful())
(output / (label + '.json')).write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), 'utf8')
print(json.dumps({key: (len(value) if key in ('failures', 'errors', 'skipped') else value) for key, value in summary.items()}, ensure_ascii=True))
raise SystemExit(not result.wasSuccessful())
