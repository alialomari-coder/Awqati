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
        from reviewed_release import assert_preserved
        core=ROOT/'addon/globalPlugins/awqati'
        for relative in ('nvda_adapter/plugin.py','application/stopwatch.py','infrastructure/stopwatch.py',
                         'nvda_adapter/stopwatch_control.py','nvda_adapter/stopwatch_dialog.py',
                         'nvda_adapter/stopwatch_formatter.py','nvda_adapter/audio_service.py'):
            assert_preserved(self,'globalPlugins/awqati/'+relative)
        self.assertFalse((core/'nvda_adapter/stopwatch_gestures.py').exists())
        from sound_history import assert_updated_stopwatch_sound
        for path in (core/'sounds/stopwatch').glob('*.wav'):
            original=subprocess.check_output(['git','show','10d4548:'+path.relative_to(ROOT).as_posix()],cwd=ROOT)
            assert_updated_stopwatch_sound(self,original,path)
        tree=ast.parse(PLUGIN.read_text('utf8'))
        opening=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='script_stopwatchWindow')
        gestures=[k.value.value for d in opening.decorator_list for k in d.keywords if k.arg=='gesture']
        self.assertEqual(gestures,['kb:NVDA+control+j'])

    def test_runtime_changes_are_limited_to_countdown_reservation_and_discard_hooks(self):
        relative = 'addon/globalPlugins/awqati/nvda_adapter/runtime.py'
        old = subprocess.check_output(['git', 'show', '10d4548:' + relative], cwd=ROOT).decode('utf-8')
        current = (ROOT / relative).read_text(encoding='utf-8')
        block = '\tdef _discard(self, event, outcome):\n\t\tself.alarms.discarded(event, outcome)\n\t\tif getattr(self, "countdowns", None):\n\t\t\ttry:\n\t\t\t\tself.countdowns.handled(event, outcome)\n\t\t\texcept OSError:\n\t\t\t\t# The timer controller reports its storage_error. A failed\n\t\t\t\t# timer write must not prevent expiry of unrelated alerts.\n\t\t\t\tpass\n\n'
        hook = '\t\tif getattr(self, "countdowns", None):\n\t\t\tself.countdowns.handled(event)\n'
        self.assertEqual(1, current.count(block))
        self.assertEqual(1, current.count(hook))
        normalized = current.replace(block, '').replace(hook, '').replace('on_discard=self._discard', 'on_discard=self.alarms.discarded')
        self.assertEqual(ast.dump(ast.parse(old)), ast.dump(ast.parse(normalized)))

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
