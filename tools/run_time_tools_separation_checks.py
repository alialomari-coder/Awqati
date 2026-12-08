"""Time-tool regressions only. Never build or install a package."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / '.build-deps'),
               str(ROOT / 'addon/globalPlugins'), 'C:/NVDA/library.zip']

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--focused', action='store_true')
    args = parser.parse_args()
    names = ['test_time_tools_embedding', 'test_time_tools_separation',
        'test_personal_alarms', 'test_personal_alarm_followup',
        'test_countdown', 'test_countdown_audio_followup', 'test_countdown_shortcuts',
        'test_stopwatch', 'test_stopwatch_followup', 'test_stopwatch_closure',
        'test_world_clock', 'test_world_clock_control', 'test_world_clock_followup',
        'test_world_clock_gestures', 'test_world_clock_updates', 'test_world_clock_weekly',
        'test_settings_service', 'test_settings_repository']
    if args.focused:
        names = names[:2]
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromNames(names))
    output = ROOT / 'docs/time_tools_correction'
    output.mkdir(exist_ok=True)
    (output / ('unit-focused.json' if args.focused else 'unit.json')).write_text(json.dumps(dict(tests=result.testsRun,
        failures=result.failures, errors=result.errors, skipped=result.skipped,
        successful=result.wasSuccessful()), default=str, indent=2), 'utf8')
    raise SystemExit(not result.wasSuccessful())
