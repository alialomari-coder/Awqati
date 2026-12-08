"""Clock-page integration contracts, plus byte-exact dev11 behavior regressions."""
import ast
import hashlib
from copy import deepcopy
import subprocess
from types import SimpleNamespace
import unittest
from time_tools_driver import ROOT, ADAPTER, definitions
import sys
sys.path.insert(0, str(ROOT / "addon/globalPlugins"))
from time_tools_history import restore_dialog_constructor


class View:
    def __init__(self, *args):
        self.shown, self.focus, self.selection = True, False, 0
        self.values = {}
    def Hide(self): self.shown = False
    def Show(self): self.shown = True
    def MoveAfterInTabOrder(self, other): self.after = other
    def SetSelection(self, index): self.selection = index
    def GetSelection(self): return self.selection
    def SetFocus(self): self.focus = True


def host_driver():
    wx = SimpleNamespace(Panel=object, Dialog=object)
    dialog = SimpleNamespace()
    for name in ('_build_controls', '_build_preferences', 'selected', 'refresh', 'edit', 'change', 'delete', 'toggle', 'enable_all',
                 'update_buttons', 'preview', 'change_mode', 'tick'):
        setattr(dialog, name, lambda *args: None)
    ns = definitions('time_tools.py', {'wx': wx, '_': lambda text: text,
        'AlarmManager': dialog, 'CountdownDialog': dialog, 'StopwatchDialog': dialog})
    state = ns['TimeToolsState'](object(), SimpleNamespace(service=object()), SimpleNamespace(watch=object()))
    return None, state, ns


class TimeToolsIntegrationTests(unittest.TestCase):
    def test_destruction_detaches_ui_and_stops_display_timer_only(self):
        _, _, ns = host_driver()
        calls = []
        view = ns['EmbeddedView']()
        control = SimpleNamespace(dialog=view, running=True)
        view.control, view.timer = control, SimpleNamespace(Stop=lambda: calls.append('display'))
        event = SimpleNamespace(GetEventObject=lambda: view, Skip=lambda: None)
        view._detach(event)
        self.assertIsNone(control.dialog)
        self.assertTrue(control.running)
        self.assertEqual(['display'], calls)

    def test_nested_child_destruction_does_not_detach_view(self):
        _, _, ns = host_driver()
        view = ns['EmbeddedView'](); view.control = SimpleNamespace(dialog=view)
        view._detach(SimpleNamespace(GetEventObject=lambda: object(), Skip=lambda: None))
        self.assertIs(view, view.control.dialog)

    def test_clock_contains_no_tool_preferences_or_operational_host(self):
        tree = ast.parse((ADAPTER/'settings_panel.py').read_text('utf-8'))
        method = next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_build_clock')
        self.assertNotIn('TimeToolPreferences', ast.unparse(method))
        self.assertNotIn('TimeToolsHost', ast.unparse(tree))
        self.assertNotIn('show_time_tool', ast.unparse(tree))

    def test_every_dialog_control_and_handler_is_preserved_from_dev11(self):
        from reviewed_release import assert_preserved
        for name in ('alarm_dialogs.py','countdown_dialog.py','stopwatch_dialog.py'):
            assert_preserved(self,'globalPlugins/awqati/nvda_adapter/'+name)
        # Current editor/save behavior is exercised by test_editor_sound_choices,
        # test_sound_retention and real NVDA acceptance, not an obsolete dev11 AST.

    def test_engines_storage_sounds_and_controllers_unchanged_from_dev11(self):
        from reviewed_release import _reference, assert_preserved
        import io, zipfile
        with zipfile.ZipFile(io.BytesIO(_reference())) as archive:
            paths=[n for n in archive.namelist() if n.startswith('globalPlugins/awqati/') and
                   (any('/'+part+'/' in n for part in ('application','domain','infrastructure','sounds')) or
                    n.endswith(('stopwatch_control.py','countdown_control.py')))]
        self.assertGreater(len(paths),200)
        for relative in paths:
            with self.subTest(relative=relative): assert_preserved(self,relative)

    def test_all_script_commands_and_gestures_unchanged(self):
        current = ast.parse((ADAPTER/'plugin.py').read_text('utf-8'))
        from multipress_history import restore_dev17_plugin
        current=restore_dev17_plugin(current)
        previous = ast.parse(subprocess.check_output(['git','show','1a977d9:'+ (ADAPTER/'plugin.py').relative_to(ROOT).as_posix()],cwd=ROOT))
        scripts=lambda tree: [ast.dump(n) for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name.startswith('script_') and n.name not in ('script_worldClock','script_openWorldClock')]
        self.assertEqual(scripts(previous),scripts(current))
        extra=[n for n in ast.walk(current) if isinstance(n,ast.FunctionDef) and n.name=='script_worldClock']
        self.assertEqual(1,len(extra))
        self.assertIn('kb:NVDA+control+f12',ast.unparse(extra[0]))

    def test_open_commands_request_corresponding_independent_tool(self):
        ns = {'wx':SimpleNamespace(), 'compat':SimpleNamespace(open_awqati_settings=lambda cls: calls.append('settings')), 'AwqatiSettingsPanel':object}
        tree = ast.parse((ADAPTER/'plugin.py').read_text('utf-8'))
        methods = [n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name in ('_showAlarms','_showCountdowns','_showStopwatch','_openTimeTool')]
        cls = ast.ClassDef(name='Driver', bases=[], keywords=[], body=methods, decorator_list=[])
        exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),'plugin','exec'),ns)
        driver=ns['Driver'](); driver._terminated=False; driver._countdowns=driver._stopwatch=True
        calls=[]; state=SimpleNamespace(requested=None, request=lambda tool:calls.append(tool))
        driver._context=SimpleNamespace(time_tools=state)
        driver._actions=SimpleNamespace(invalidate_feedback=lambda:None)
        for method,tool in (('_showAlarms','alarms'),('_showCountdowns','timers'),('_showStopwatch','stopwatch')):
            calls.clear(); getattr(driver,method)()
            self.assertEqual([tool],calls)
            self.assertIsNone(state.requested)


    def test_sections_retain_controls_and_pending_input_across_page_switches(self):
        from awqati.nvda_adapter.settings_sections import SettingsSection
        namespace = {'wx': SimpleNamespace(LEFT=1,RIGHT=2,BOTTOM=4,EXPAND=8), 'SettingsSection':SettingsSection}
        tree = ast.parse((ADAPTER/'settings_panel.py').read_text('utf-8'))
        method = next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_render_section')
        exec(compile(ast.Module(body=[method],type_ignores=[]),'section','exec'),namespace)
        driver = SimpleNamespace(_section_panel=None,_section_panels={},section_choice=View(),
            _settings_sizer=SimpleNamespace(Add=lambda *a,**k:None),_layout=lambda:None)
        for name in ('general','prayer','clock','date','adhkar','weather'):
            setattr(driver,'_build_'+name,lambda:View())
        driver._section=SettingsSection.CLOCK; namespace['_render_section'](driver)
        original=driver._section_panel; original.values['pending']='not committed'
        driver._section=SettingsSection.DATE; namespace['_render_section'](driver)
        self.assertFalse(original.shown)
        driver._section=SettingsSection.CLOCK; namespace['_render_section'](driver)
        self.assertIs(original,driver._section_panel)
        self.assertEqual('not committed',original.values['pending'])
        self.assertTrue(original.shown)

    def test_existing_nvda_settings_dialog_activates_awqati_without_reopening(self):
        import sys
        from unittest.mock import patch
        from awqati.nvda_adapter.compat import open_awqati_settings
        class Panel: pass
        calls=[]
        class Dialog:
            categoryClasses=[object,Panel]
            currentCategory=object()
            def IsBeingDeleted(self): return False
            def _doCategoryChange(self,index): calls.append(('category',index))
            def Raise(self): calls.append('raise')
            catListCtrl=SimpleNamespace(Select=lambda i:calls.append(('select',i)),Focus=lambda i:None)
        dialog=Dialog()
        with patch.dict(sys.modules,{'wx':SimpleNamespace(GetTopLevelWindows=lambda:[dialog]),
                'gui':SimpleNamespace(), 'gui.settingsDialogs':SimpleNamespace(NVDASettingsDialog=Dialog)}):
            open_awqati_settings(Panel)
        self.assertEqual([('category',1),('select',1),'raise'],calls)


if __name__=='__main__': unittest.main()
