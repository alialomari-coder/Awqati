"""Regression checks for the narrowly approved opening shortcut change."""
import ast
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'addon/globalPlugins/awqati/nvda_adapter/plugin.py'


class StopwatchClosureTests(unittest.TestCase):
    def test_opening_gesture_is_the_only_production_method_change_since_dev8(self):
        previous = subprocess.check_output(['git', 'show', '10d4548:' + PLUGIN.relative_to(ROOT).as_posix()], cwd=ROOT).decode('utf-8')
        old = ast.parse(previous)
        new = ast.parse(PLUGIN.read_text(encoding='utf-8'))
        for tree in (old, new):
            cls = next(node for node in tree.body if isinstance(node, ast.ClassDef))
            method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == 'script_stopwatchWindow')
            # Description and gesture metadata are the only permitted changes.
            method.decorator_list = []
        self.assertEqual(ast.dump(old), ast.dump(new))
        unchanged = [
            'application/stopwatch.py', 'infrastructure/stopwatch.py',
            'nvda_adapter/stopwatch_control.py', 'nvda_adapter/stopwatch_dialog.py',
            'nvda_adapter/stopwatch_formatter.py', 'nvda_adapter/stopwatch_gestures.py',
            'nvda_adapter/audio_service.py', 'nvda_adapter/runtime.py',
        ]
        core = ROOT / 'addon/globalPlugins/awqati'
        unchanged += [path.relative_to(core).as_posix() for path in (core / 'sounds/stopwatch').glob('*.wav')]
        for relative in unchanged:
            with self.subTest(relative=relative):
                path = core / relative
                original = subprocess.check_output(['git', 'show', '10d4548:' + path.relative_to(ROOT).as_posix()], cwd=ROOT)
                current = path.read_bytes()
                if path.suffix == '.py':
                    original, current = original.replace(b'\r\n', b'\n'), current.replace(b'\r\n', b'\n')
                self.assertEqual(original, current)

    def test_command_queues_same_window_helper_and_old_default_is_absent(self):
        tree = ast.parse(PLUGIN.read_text(encoding='utf-8'))
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef))
        method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == 'script_stopwatchWindow')
        metadata = {keyword.arg: keyword.value.value for keyword in method.decorator_list[0].keywords if isinstance(keyword.value, ast.Constant)}
        self.assertEqual('kb:NVDA+control+j', metadata['gesture'])
        source = PLUGIN.read_text(encoding='utf-8').lower()
        self.assertNotIn('gesture="kb:nvda+alt+j"', source)
        method.decorator_list = []
        queued, opened = [], []
        namespace = {'wx': SimpleNamespace(CallAfter=queued.append)}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[])), str(PLUGIN), 'exec'), namespace)
        driver = SimpleNamespace(_showStopwatch=lambda: opened.append(True))
        namespace['script_stopwatchWindow'](driver, None)
        self.assertEqual([], opened)
        self.assertEqual([driver._showStopwatch], queued)
        queued[0]()
        self.assertEqual([True], opened)

    def test_official_version_audit_has_no_existing_default_conflicts(self):
        audit = json.loads((ROOT / 'docs/stopwatch_open_gesture_audit.json').read_text(encoding='utf-8'))
        self.assertTrue(audit['safeForRequestedDefault'])
        self.assertEqual([], audit['awqatiExistingConflictsBeforeChange'])
        self.assertEqual(['2026.1', '2026.2', '2026.3'], [row['version'] for row in audit['nvda']])
        for row in audit['nvda']:
            self.assertEqual([], row['targetFindings'])
            self.assertGreaterEqual(row['sourcePyAndIniFiles'], 500)
            self.assertEqual(40, len(row['commit']))
            self.assertEqual(64, len(row['archiveSha256']))


if __name__ == '__main__':
    unittest.main()
