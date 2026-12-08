"""Normalize explicitly changed one-time methods for older whole-file guards.

Behavior of these methods is covered by test_alarm_weather_trial; every other
method continues to be compared against the earlier historical release.
"""
import ast
from copy import deepcopy
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def before_once(tree, relative):
    tree = deepcopy(tree)
    # .5 intentionally changes only these recurrence editor/storage boundaries.
    # New behavior has disk, UI and real NVDA restart coverage in fix tests.
    with zipfile.ZipFile(ROOT / 'delivery-local/weather-menu-visible-20261122/awqati-8.2.3-dev20261122.4.nvda-addon') as archive:
        if relative.endswith('domain/personal_alarms.py'):
            cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
            cls.body = [n for n in cls.body if not (isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == 'saved_weekdays')]
        elif relative.endswith('infrastructure/alarm_repository.py'):
            old = ast.parse(archive.read('globalPlugins/awqati/infrastructure/alarm_repository.py'))
            old_load = next(n for n in ast.walk(old) if isinstance(n, ast.FunctionDef) and n.name == 'load')
            cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
            cls.body = [deepcopy(old_load) if isinstance(n, ast.FunctionDef) and n.name == 'load' else n for n in cls.body]
        elif relative.endswith('alarm_dialogs.py'):
            old = ast.parse(archive.read('globalPlugins/awqati/nvda_adapter/alarm_dialogs.py'))
            tree.body = [n for n in tree.body if not (isinstance(n, ast.FunctionDef) and n.name == 'repeat_day_names') and not (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'REPEAT_DAY_NAMES_AR' for t in n.targets))]
            for name, methods in (('AlarmEditor', {'__init__', 'visibility', 'save'}), ('AlarmManager', {'refresh'})):
                old_cls = next(n for n in old.body if isinstance(n, ast.ClassDef) and n.name == name)
                originals = {n.name: n for n in old_cls.body if isinstance(n, ast.FunctionDef)}
                cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name)
                cls.body = [deepcopy(originals[n.name]) if isinstance(n, ast.FunctionDef) and n.name in methods else n for n in cls.body]
    if relative.endswith('application/personal_alarms.py'):
        with zipfile.ZipFile(ROOT / 'delivery-local/time-tools-correction-20261122/awqati-8.2.3-dev20261122.2.nvda-addon') as archive:
            old = ast.parse(archive.read('globalPlugins/awqati/application/personal_alarms.py'))
        original = next(n for n in old.body if isinstance(n, ast.ClassDef) and n.name == 'PersonalAlarmService')
        current = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'PersonalAlarmService')
        allowed = {'__init__', 'put', 'enable_all', 'next_occurrence', 'events', 'next_run', 'claimed', 'discarded'}
        methods = {n.name: n for n in original.body if isinstance(n, ast.FunctionDef)}
        current.body = [deepcopy(methods[n.name]) if isinstance(n, ast.FunctionDef) and n.name in allowed else n
                        for n in current.body if not (isinstance(n, ast.FunctionDef) and n.name == '_new_once')]
    elif relative.endswith('domain/personal_alarms.py'):
        with zipfile.ZipFile(ROOT / 'delivery-local/time-tools-correction-20261122/awqati-8.2.3-dev20261122.2.nvda-addon') as archive:
            old = ast.parse(archive.read('globalPlugins/awqati/domain/personal_alarms.py'))
        # Optional weekdays intentionally changes validation, not other fields.
        original = next(n for n in old.body if isinstance(n, ast.ClassDef))
        current = next(n for n in tree.body if isinstance(n, ast.ClassDef))
        previous = next(n for n in original.body if isinstance(n, ast.FunctionDef) and n.name == '__post_init__')
        current.body = [deepcopy(previous) if isinstance(n, ast.FunctionDef) and n.name == '__post_init__' else n for n in current.body]
        validation = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == 'validate_alarm_fields')
        tree.body = [deepcopy(validation) if isinstance(n, ast.FunctionDef) and n.name == validation.name else n for n in tree.body]
    elif relative.endswith('alarm_dialogs.py'):
        addition = ast.dump(ast.parse('if not alarm.weekdays: days = _("Once")').body[0])
        class OnceLabel(ast.NodeTransformer):
            def visit_If(self, node):
                return None if ast.dump(node) == addition else self.generic_visit(node)
        tree = OnceLabel().visit(tree)
    return tree
