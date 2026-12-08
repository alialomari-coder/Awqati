"""Single final discovery run; only owner's forbidden CSV recalculations excluded."""
from pathlib import Path
import hashlib
import json
import os
import sys
import time
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tests'), str(ROOT/'addon/globalPlugins'), str(ROOT/'.build-deps'),
    str(ROOT/'development_baseline/settings-test-deps'), str(ROOT)]
OUT = ROOT/'docs/task3_final_integration'
PIN = '1bc7f83bfff321e24d6a8ca81d9752599e1f3bc89adbaef6ed50bdfe65b870c1'
PACKAGE = ROOT/'dist/awqati-8.2.5.nvda-addon'

def snapshot():
    paths = [*sorted((ROOT/'addon').rglob('*')), ROOT/'buildVars.py', ROOT/'changelog.md', PACKAGE]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}

def verify_package():
    assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest() == PIN
    with zipfile.ZipFile(PACKAGE) as z:
        assert z.testzip() is None
        modules = list((ROOT/'addon/globalPlugins/awqati').rglob('*.py'))
        assert all(z.read(p.relative_to(ROOT/'addon').as_posix()) == p.read_bytes() for p in modules)
        for p in modules:
            compile(p.read_bytes(), str(p), 'exec')
        manifest = z.read('manifest.ini').decode('utf-8-sig')
        assert '8.2.5' in manifest and '2026.1' in manifest and '2026.3.1' in manifest
    return dict(passed=True, sha256=PIN, size=PACKAGE.stat().st_size,
        archiveCRCValid=True, sourceModulesIdentical=len(modules), compilePassed=True,
        manifest=manifest, rebuilt=False, versionChanged=False)

def main():
    OUT.mkdir(exist_ok=True)
    os.environ['AWQATI_TEST_PACKAGE'] = str(PACKAGE)
    os.environ['PYTHONPATH'] = os.pathsep.join(sys.path[:5])
    for key in list(os.environ):
        if key == 'GIT_CONFIG_COUNT' or key.startswith(('GIT_CONFIG_KEY_', 'GIT_CONFIG_VALUE_')):
            os.environ.pop(key)
    before = snapshot()
    (OUT/'source_before.json').write_text(json.dumps(before, indent=2), 'utf-8')
    package = verify_package()
    (OUT/'package_verification.json').write_text(json.dumps(package, indent=2), 'utf-8')
    if '--affected' in sys.argv:
        suite = unittest.defaultTestLoader.loadTestsFromNames([
            'test_final_help', 'test_lunar_horizon', 'test_lunar_transit', 'test_time_tools_embedding'])
        name = 'affected_after_test_pin_correction'
    elif '--focused' in sys.argv:
        suite = unittest.defaultTestLoader.loadTestsFromName('test_task3_final_integration')
        name = 'integration'
    else:
        import test_prayer_angles_stable_reference as stable
        excluded = ['test_all_six_hundred_manual_rows_equal_candidate_eight_events',
            'test_manual_raw_csv_matches_all_internal_candidate_bits']
        for name in excluded:
            method = getattr(stable.StablePrayerReferenceTests, name)
            setattr(stable.StablePrayerReferenceTests, name, unittest.skip(
                'Owner explicitly excludes repeating previous manual-table calculations; prior evidence reused')(method))
        (OUT/'scope_exclusions.json').write_text(json.dumps(dict(
            excludedTests=excluded, exhaustive343078Rerun=False, newCalculationReference=False,
            reason='Explicit owner scope: do not repeat four table trials or expanded comparison'), indent=2), 'utf-8')
        suite = unittest.defaultTestLoader.discover(str(ROOT/'tests'))
        name = 'full_suite'
    started = time.monotonic()
    with (OUT/(name+'.log')).open('w', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    summary = dict(testsRun=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        skipped=len(result.skipped), passed=result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),
        successful=result.wasSuccessful(), seconds=round(time.monotonic()-started, 3), package=str(PACKAGE))
    after = snapshot()
    summary['productionUnchanged'] = before == after
    (OUT/(name+'.json')).write_text(json.dumps(summary, indent=2), 'utf-8')
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if result.wasSuccessful() and before == after else 1

if __name__ == '__main__':
    raise SystemExit(main())
