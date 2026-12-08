"""Behavioral UI regressions with lightweight wx doubles; not NVDA acceptance."""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'addon/globalPlugins'))
from awqati.application.settings_service import SettingsDraft
from awqati.domain import default_settings, ClockTime, SettingsValidationError
from awqati.nvda_adapter.settings_sections import SECTION_ORDER, SettingsSection, focus_target_for_path


class Window:
    focused = None

    def __init__(self, parent=None, **kwargs):
        self.parent = parent
        self.children = []
        if parent is not None:
            parent.children.append(self)
        self.value = kwargs.get('value', False)
        self.shown = True
        self.selection = 0
        self.bindings = {}

    def SetSizer(self, sizer): self.sizer = sizer
    def SetValue(self, value): self.value = value
    def GetValue(self): return self.value
    def SetSelection(self, value): self.selection = value
    def GetSelection(self): return self.selection
    def SetFocus(self): Window.focused = self
    def Show(self, value=True): self.shown = value
    def Hide(self): self.Show(False)
    def Bind(self, kind, callback): self.bindings[kind] = callback
    def MoveAfterInTabOrder(self, control): self.after = control
    def SetLabel(self, value): self.label = value
    def IsShownOnScreen(self): return self.shown and (self.parent is None or self.parent.IsShownOnScreen())


class Sizer:
    def __init__(self, *args, **kwargs): self.items = []
    def Add(self, item, **kwargs): self.items.append(item)
    def AddGrowableCol(self, *args): pass


class SettingsReorganizationTests(unittest.TestCase):
    def setUp(self):
        source = ROOT/'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py'
        tree = ast.parse(source.read_text('utf-8'))
        self.cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'AwqatiSettingsPanel')
        names = ('_build_general', '_render_section', '_on_section', '_register', 'postInit',
                 '_on_quiet_toggle', '_focus_validation_path', '_candidate_from_controls')
        methods = [n for n in self.cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
        self.wx = SimpleNamespace(**{n: 1 for n in ('VERTICAL', 'HORIZONTAL', 'LEFT', 'RIGHT', 'BOTTOM', 'ALL', 'EXPAND', 'ALIGN_CENTER_VERTICAL')},
            Panel=Window, Button=Window, CheckBox=Window, TextCtrl=Window, StaticText=Window,
            BoxSizer=Sizer, FlexGridSizer=Sizer, EVT_BUTTON='button', EVT_CHECKBOX='check')
        def location(parent, sizer, service, current):
            controls = SimpleNamespace(parent=parent, pending=current)
            for name in ('country', 'city', 'detect_button', 'custom_button', 'summary'):
                setattr(controls, name, Window(parent))
            return controls
        self.calls = []
        self.context = SimpleNamespace(location_setup=object(), **{n: (lambda n=n: self.calls.append(n))
            for n in ('show_qibla', 'copy_diagnostics', 'check_data_updates')})
        def parse_clock(value):
            hour, minute = map(int, value.split(':'))
            if not 0 <= hour <= 23 or not 0 <= minute <= 59: raise ValueError(value)
            return ClockTime(hour, minute)
        namespace = dict(wx=self.wx, _=lambda s:s, N_=lambda s:s, _context_or_raise=lambda:self.context,
            LocationControls=location, SECTION_ORDER=SECTION_ORDER, SettingsSection=SettingsSection,
            focus_target_for_path=focus_target_for_path, deepcopy=deepcopy, _parse_clock=parse_clock,
            SettingsValidationError=SettingsValidationError)
        module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), *methods], type_ignores=[])
        exec(compile(ast.fix_missing_locations(module), str(source), 'exec'), namespace)
        self.panel = Window()
        for name in names:
            setattr(self.panel, name, namespace[name].__get__(self.panel))
        p = self.panel
        p._controls = {}; p._section_panels = {}; p._section_panel = None
        p._settings_sizer = Sizer(); p._layout = lambda:None
        p._draft = SettingsDraft(default_settings())
        p.section_choice = Window(p)
        p._section = SettingsSection.GENERAL
        for section in ('prayer', 'clock', 'date', 'weather', 'adhkar'):
            setattr(p, '_build_'+section, lambda:Window(p))
        p._render_section()

    def switch(self, section):
        self.panel.section_choice.SetSelection(SECTION_ORDER.index(section))
        self.panel._on_section(SimpleNamespace(Skip=lambda:None))

    def test_general_controls_share_one_section_parent_and_selector_precedes_it(self):
        p = self.panel; general = p._section_panel
        self.assertIs(p.children[0], p.section_choice)
        self.assertEqual(p.children, [p.section_choice, general])
        for control in (p.location_controls.country, p.location_controls.city, p.location_controls.summary,
                        p.location_controls.detect_button, p.location_controls.custom_button, p.show_qibla,
                        p.all_alerts, p.quiet_enabled, p.quiet_panel, p.copy_diagnostics, p.check_data_updates):
            self.assertIs(control.parent, general)
        self.assertIs(general.after, p.section_choice)
        p.postInit(); self.assertIs(Window.focused, p.section_choice)

    def test_all_switches_hide_other_panels_preserve_controls_and_pending_values(self):
        p = self.panel; original = p._section_panel
        pending = object(); p.location_controls.pending = pending
        p.quiet_start.SetValue('23:41'); p.all_alerts.SetValue(False)
        for section in (*SECTION_ORDER[1:], *reversed(SECTION_ORDER)):
            self.switch(section)
            self.assertIs(Window.focused, p.section_choice)
            for key, panel in p._section_panels.items():
                self.assertEqual(panel.shown, key is section)
        self.assertIs(p._section_panel, original)
        self.assertIs(p.location_controls.pending, pending)
        self.assertEqual(p.quiet_start.GetValue(), '23:41')
        self.assertFalse(p.all_alerts.GetValue())

    def test_candidate_keeps_general_values_without_mutating_draft(self):
        p = self.panel; before = deepcopy(p._draft.settings)
        p.all_alerts.SetValue(False); p.quiet_enabled.SetValue(True)
        p.quiet_start.SetValue('22:34'); p.quiet_end.SetValue('05:12'); p.apply_prayer.SetValue(True)
        self.switch(SettingsSection.CLOCK)
        candidate = p._candidate_from_controls()
        self.assertEqual(candidate.general.quiet_hours.start, ClockTime(22, 34))
        self.assertEqual(candidate.general.quiet_hours.end, ClockTime(5, 12))
        self.assertTrue(candidate.general.quiet_hours.apply_to_prayer_alerts)
        self.assertFalse(candidate.general.all_automatic_alerts_enabled)
        self.assertEqual(p._draft.settings, before)
        self.assertEqual(candidate.schema_version, before.schema_version)

    def test_invalid_general_time_reveals_general_and_focuses_visible_target(self):
        p = self.panel; p.quiet_enabled.SetValue(True); p._on_quiet_toggle(SimpleNamespace(Skip=lambda:None))
        p.quiet_end.SetValue('bad'); self.switch(SettingsSection.DATE)
        with self.assertRaises(SettingsValidationError) as caught: p._candidate_from_controls()
        p._focus_validation_path(caught.exception.path)
        self.assertIs(p._section, SettingsSection.GENERAL)
        self.assertTrue(p.quiet_panel.shown)
        self.assertIs(Window.focused, p.quiet_end)

    def test_disabled_quiet_group_error_focuses_enable_checkbox(self):
        p = self.panel; p.quiet_enabled.SetValue(False)
        p._on_quiet_toggle(SimpleNamespace(Skip=lambda:None)); self.switch(SettingsSection.CLOCK)
        p._focus_validation_path('general.quietHours.start.hour')
        self.assertIs(p._section, SettingsSection.GENERAL)
        self.assertFalse(p.quiet_panel.shown)
        self.assertIs(Window.focused, p.quiet_enabled)

    def test_location_error_reveals_general_and_general_commands_remain_bound(self):
        p = self.panel; self.switch(SettingsSection.PRAYER)
        p._focus_validation_path('location.location.timezoneId')
        self.assertIs(p._section, SettingsSection.GENERAL)
        self.assertIs(Window.focused, p.location_controls.custom_button)
        for control in (p.show_qibla, p.copy_diagnostics, p.check_data_updates):
            control.bindings['button'](SimpleNamespace(Skip=lambda:None))
        self.assertEqual(self.calls, ['show_qibla', 'copy_diagnostics', 'check_data_updates'])

    def test_make_settings_creates_only_selector_before_rendering_section(self):
        method = next(n for n in self.cls.body if isinstance(n, ast.FunctionDef) and n.name == 'makeSettings')
        calls = sorted((n for n in ast.walk(method) if isinstance(n, ast.Call)), key=lambda n:(n.lineno, n.col_offset))
        constructors = [n.func.attr for n in calls if isinstance(n.func, ast.Attribute)
                        and isinstance(n.func.value, ast.Name) and n.func.value.id == 'wx']
        self.assertEqual(constructors, ['StaticText', 'Choice'])
        self.assertFalse(any(isinstance(n.func, ast.Name) and n.func.id == 'LocationControls' for n in calls))

    def test_real_settings_opener_chooses_general_or_explicit_weather_and_focuses_selector(self):
        from awqati.nvda_adapter.compat import open_awqati_settings
        p = self.panel
        class Dialog:
            currentCategory = p
            categoryClasses = [Window]
            catListCtrl = SimpleNamespace(Select=lambda i:None, Focus=lambda i:None)
            def IsBeingDeleted(self): return False
            def Raise(self): pass
        dialog = Dialog()
        with patch.dict(sys.modules, {'wx':SimpleNamespace(GetTopLevelWindows=lambda:[dialog]),
                'gui':SimpleNamespace(), 'gui.settingsDialogs':SimpleNamespace(NVDASettingsDialog=Dialog)}):
            for requested, expected in ((SettingsSection.WEATHER, SettingsSection.WEATHER), (None, SettingsSection.GENERAL)):
                open_awqati_settings(Window, requested)
                self.assertIs(p._section, expected)
                self.assertEqual(p.section_choice.GetSelection(), SECTION_ORDER.index(expected))
                self.assertIs(Window.focused, p.section_choice)

    def test_saving_validation_and_other_sections_match_captured_local_baseline(self):
        baseline = ROOT/'docs/settings_reorganization/before/addon/globalPlugins/awqati/nvda_adapter/settings_panel.py'
        previous = ast.parse(baseline.read_text('utf-8'))
        old_class = next(n for n in previous.body if isinstance(n, ast.ClassDef) and n.name == self.cls.name)
        changed = {'makeSettings', '_build_general', 'postInit', '_render_section', '_focus_validation_path', '_build_prayer'}
        changed.update(('_sync_custom_angles', '_confirm_custom_angles', '_on_custom_angles', '_render_prayer_event'))
        # The at-Iqama change adds one editor in _render_prayer_event.
        # test_iqama_at_alert checks that addition and preserves all other AST nodes.
        # Check panel behavior below rather than pinning the whole file:
        # the shared AlertOutputEditor now also accepts MP3.
        # The sole save-path addition normalizes UI only after a successful save.
        current_save = deepcopy(next(n for n in self.cls.body if isinstance(n, ast.FunctionDef) and n.name == 'onSave'))
        # Saving from the dropdown now stops its preview before committing.
        stop_preview = current_save.body.pop(0)
        self.assertEqual(ast.unparse(stop_preview), 'self._audio.cancel()')
        addition = current_save.body.pop()
        self.assertIsInstance(addition, ast.If)
        self.assertIn('_sync_custom_angles', ast.unparse(addition))
        # Settings now commit every addition; selection persistence is unchanged.
        commit_call = next(n for n in ast.walk(current_save) if isinstance(n, ast.Call)
                           and isinstance(n.func, ast.Attribute) and n.func.attr == 'begin_commit')
        self.assertEqual([(k.arg, ast.literal_eval(k.value)) for k in commit_call.keywords],
                         [('include_all_prepared', True)])
        commit_call.keywords = []
        old_save = next(n for n in old_class.body if isinstance(n, ast.FunctionDef) and n.name == 'onSave')
        self.assertEqual(ast.dump(current_save), ast.dump(old_save))
        changed.add('onSave')
        def normalize_scope(node):
            node = deepcopy(node)
            for call in ast.walk(node):
                if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'AlertOutputEditor':
                    call.args[5] = ast.Constant('sound-context')
            return ast.dump(node)
        old = {n.name:normalize_scope(n) for n in old_class.body if isinstance(n, ast.FunctionDef) and n.name not in changed}
        current = {n.name:normalize_scope(n) for n in self.cls.body if isinstance(n, ast.FunctionDef) and n.name not in changed}
        self.assertEqual(current, old)

    def test_detection_completion_never_focuses_a_hidden_general_control(self):
        source = ROOT/'addon/globalPlugins/awqati/nvda_adapter/ui.py'
        tree = ast.parse(source.read_text('utf-8'))
        method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == '_finish_detection')
        self.wx.Window = SimpleNamespace(FindFocus=lambda:Window.focused)
        self.wx.MessageBox = lambda *args:None
        self.wx.OK = self.wx.ICON_WARNING = 1
        namespace = dict(wx=self.wx, _=lambda s:s, _detection_message=lambda failure:'Detection failed')
        module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0),method], type_ignores=[])
        exec(compile(ast.fix_missing_locations(module), str(source), 'exec'), namespace)
        controls = self.panel.location_controls
        controls._detecting = True
        for section in (SettingsSection.CLOCK, SettingsSection.GENERAL):
            self.switch(section)
            namespace['_finish_detection'](controls, SimpleNamespace(location=None, failure='unavailable'))
            expected = controls.detect_button if section is SettingsSection.GENERAL else self.panel.section_choice
            self.assertIs(Window.focused, expected)
            self.assertTrue(Window.focused.IsShownOnScreen())
            self.assertFalse(controls._detecting)


if __name__ == '__main__': unittest.main()
