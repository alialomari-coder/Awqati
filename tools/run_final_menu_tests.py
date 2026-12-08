"""Run the entire suite with the locally available NVDA Python libraries."""
from pathlib import Path
import json
import os
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests'), str(ROOT/'addon/globalPlugins'), str(ROOT/'.build-deps')]
sys.path.append('C:/Program Files/NVDA/library.zip')
os.environ['PYTHONPATH'] = os.pathsep.join((str(ROOT), str(ROOT/'tests'), str(ROOT/'addon/globalPlugins'), str(ROOT/'.build-deps')))
import unittest
out = ROOT/'reports/menu-final'
out.mkdir(exist_ok=True)
label = sys.argv[1] if len(sys.argv) > 1 else 'final'
suite = unittest.defaultTestLoader.discover(str(ROOT/'tests'))
with (out/(label+'.log')).open('w', encoding='utf8') as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
summary = dict(tests=result.testsRun, failures=result.failures, errors=result.errors, skipped=result.skipped,
               passed=result.wasSuccessful(), package=os.environ.get('AWQATI_TEST_PACKAGE'))
(out/(label+'.json')).write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), 'utf8')
print(json.dumps({k: len(v) if isinstance(v,list) else v for k,v in summary.items()}))
raise SystemExit(not result.wasSuccessful())
