"""Run the full existing suite against the isolated settings verification artifact."""
from pathlib import Path
import json
import os
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tests'),str(ROOT/'addon/globalPlugins'),str(ROOT/'.build-deps'),
               str(ROOT/'development_baseline/settings-test-deps'),str(ROOT)]


def main():
    evidence = ROOT/'docs/settings_reorganization'
    receipt = json.loads((evidence/'verification_artifact.json').read_text('utf-8'))
    os.environ['AWQATI_TEST_PACKAGE'] = receipt['package']
    os.environ['PYTHONPATH'] = os.pathsep.join(sys.path[:5])
    # The sandbox can pass an incomplete Git key/value environment to Python.
    # Remove only those per-process overrides, never repository/user Git config.
    for name in list(os.environ):
        if name == 'GIT_CONFIG_COUNT' or name.startswith(('GIT_CONFIG_KEY_','GIT_CONFIG_VALUE_')):
            os.environ.pop(name)
    started = time.monotonic()
    suite = unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    with (evidence/'final_tests.log').open('w',encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    summary = dict(testsRun=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        skipped=len(result.skipped), passed=result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),
        successful=result.wasSuccessful(), seconds=round(time.monotonic()-started,3), package=receipt['package'])
    (evidence/'test_summary.json').write_text(json.dumps(summary,indent=2),'utf-8')
    print(json.dumps(summary,indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__': raise SystemExit(main())
