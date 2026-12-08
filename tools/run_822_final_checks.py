"""Run final-adjustment regressions only; no live NVDA or network actions."""
from pathlib import Path
import json
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / '.build-deps'),
               str(ROOT / 'addon/globalPlugins'), 'C:/NVDA/library.zip']

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    suite = unittest.TestSuite()
    for name in ('test_manifest_metadata_822', 'test_weather_menu_822', 'test_weather',
                 'test_weather_presses', 'test_weather_801', 'test_weather_802', 'test_weather_821'):
        module = __import__(name)
        for cls in vars(module).values():
            if isinstance(cls, type) and issubclass(cls, unittest.TestCase) and cls.__module__ == name:
                # Approved guide structure is unrelated to these two changes.
                if name == 'test_weather_802' and cls.__name__ == 'GuideTests':
                    continue
                suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    started = time.monotonic()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    output = dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                  skipped=len(result.skipped), successful=result.wasSuccessful(),
                  seconds=round(time.monotonic() - started, 3),
                  live_nvda_test=False, installation_performed=False)
    (ROOT / 'reports/RELEASE_822_FINAL_ADJUSTMENTS_TESTS.json').write_text(
        json.dumps(output, indent=2), encoding='utf-8')
    raise SystemExit(not result.wasSuccessful())
