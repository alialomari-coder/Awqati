"""The acceptance gate must fail on missing/crashed child results."""
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('acceptance_suite',ROOT/'tools/final_isolated_suite.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

class SuiteRunnerTests(unittest.TestCase):
    def test_crashed_child_cannot_reuse_old_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            previous=out/'test_example.json'
            previous.write_text('{"passed":true}', 'utf8')
            with patch.object(runner,'OUT',out), patch.object(runner.subprocess,'run',return_value=SimpleNamespace(returncode=7)):
                self.assertEqual(runner.run('test_example')['exitCode'],7)
            self.assertFalse(previous.exists())

    def test_missing_result_is_failure_and_is_not_counted_as_test_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'tests').mkdir()
            (root/'tests/test_example.py').write_text('', 'utf8')
            out=root/'results'
            with patch.object(runner,'ROOT',root),patch.object(runner,'OUT',out), \
                 patch.object(runner.sys,'argv',['runner']),patch.dict(runner.os.environ), \
                 patch.object(runner,'run',return_value={'module':'test_example','exitCode':7}):
                self.assertTrue(runner.main())
            result=json.loads((out/'summary.json').read_text('utf8'))
            self.assertEqual(result['missingResults'],['test_example'])
            self.assertEqual(result['tests'],0)
            self.assertEqual(result['passingModules'],[])
