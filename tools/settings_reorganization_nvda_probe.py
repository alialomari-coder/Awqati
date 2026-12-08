"""Actual NVDA/wx/MSAA checks in a guarded synthetic profile/private desktop.

Uses wx standard navigation, not physical keys or human auditory acceptance.
No production focus/key/speech handlers are replaced.
"""
from pathlib import Path
import importlib
import json
import traceback
import core
import globalPluginHandler
import globalVars
import languageHandler
import versionInfo
import wx


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.profile = Path(globalVars.appArgs.configPath)
        if not self.profile.name.startswith('settings-reorganization-'):
            raise RuntimeError('Dedicated settings verification profile required')
        self.result = dict(version=versionInfo.version, language=languageHandler.getLanguage(), checks=[], objects=[], passed=False,
            scope='Actual NVDA/wx/MSAA on private desktop; standard wx navigation and choice events; no physical keyboard or human listening claim')
        self.host = None
        wx.CallLater(3000, lambda:self.guard(self.begin))

    def require(self, value, label):
        if not value: raise AssertionError(label)
        self.result['checks'].append(label)

    def guard(self, callback):
        try: callback()
        except Exception:
            self.result['error'] = traceback.format_exc()
            self.finish()

    def obj(self, control):
        from NVDAObjects.IAccessible import getNVDAObjectFromEvent
        obj = getNVDAObjectFromEvent(control.GetHandle(), -4, 0)
        self.require(obj is not None, 'actual NVDA accessibility object exists')
        self.result['objects'].append(dict(name=obj.name, value=obj.value, role=obj.role.name))
        return obj

    def begin(self):
        import systemUtils
        self.require(systemUtils._getDesktopName().startswith('AwqatiSettings_'), 'private desktop verified')
        plugin = next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
        self.prefix = plugin.__module__.rsplit('.nvda_adapter.', 1)[0]
        self.module = importlib.import_module(self.prefix+'.nvda_adapter.settings_panel')
        self.sections = importlib.import_module(self.prefix+'.nvda_adapter.settings_sections')
        self.compat = importlib.import_module(self.prefix+'.nvda_adapter.compat')
        self.flow = self.scenarios()
        self.advance()

    def advance(self):
        try: delay = next(self.flow)
        except StopIteration:
            self.result['passed'] = True
            self.finish()
            return
        wx.CallLater(delay, lambda:self.guard(self.advance))

    def switch(self, section):
        p = self.panel
        p.section_choice.SetSelection(self.sections.SECTION_ORDER.index(section))
        event = wx.CommandEvent(wx.EVT_CHOICE.typeId, p.section_choice.GetId())
        event.SetEventObject(p.section_choice)
        p.section_choice.GetEventHandler().ProcessEvent(event)

    def belongs(self, control, parent):
        while control:
            if control is parent: return True
            control = control.GetParent()
        return False

    def scenarios(self):
        from gui.settingsDialogs import NVDASettingsDialog
        S = self.sections.SettingsSection
        self.compat.open_awqati_settings(self.module.AwqatiSettingsPanel)
        yield 700
        self.host = next(w for w in wx.GetTopLevelWindows() if isinstance(w, NVDASettingsDialog))
        p = self.panel = self.host.currentCategory
        self.require(isinstance(p, self.module.AwqatiSettingsPanel), 'real NVDA settings dialog opens Awqati category')
        self.require(p._section is S.GENERAL, 'normal settings opener defaults to General')
        self.require(wx.Window.FindFocus() is p.section_choice, 'normal opener focuses section choice')
        arabic = self.result['language'].startswith('ar')
        expected = ['عام','مواقيت الصلاة','الساعة','التقويم','الطقس','تنبيهات الأذكار'] if arabic else ['General','Prayer times','Clock','Calendar','Weather','Dhikr alerts']
        self.require(list(p.section_choice.GetStrings()) == expected, 'all section labels localized and ordered')
        obj = self.obj(p.section_choice)
        self.require(obj.name.rstrip(':') == ('اختر قسم الإعدادات' if arabic else 'Choose settings section'), 'NVDA section selector name localized')
        self.require(obj.value == expected[0], 'NVDA exposes selected General value')
        self.require(obj.role.name in ('COMBOBOX','POPUPMENU'), 'NVDA recognizes native selection control')
        general = p._section_panel
        original_location = p.location_controls.pending
        original_start = p.quiet_start.GetValue()
        p.quiet_start.ChangeValue('23:41')
        p.location_controls.city.ChangeValue('pending search text')
        for section in self.sections.SECTION_ORDER:
            self.switch(section)
            yield 200
            self.require(wx.Window.FindFocus() is p.section_choice, section.value+' change retains selector focus')
            self.require(all(panel.IsShown() == (key is section) for key,panel in p._section_panels.items()), section.value+' only selected section shown')
            self.require(p.location_controls.country.IsShownOnScreen() == (section is S.GENERAL), section.value+' General visibility follows parent')
            p.section_choice.Navigate(wx.NavigationKeyEvent.IsForward)
            yield 100
            focus = wx.Window.FindFocus()
            self.require(self.belongs(focus,p._section_panel) and focus.IsShownOnScreen(), section.value+' forward Tab navigation enters visible section')
            if section is S.GENERAL:
                self.require(focus is p.location_controls.country, 'General first Tab reaches country')
            focus.Navigate(0)
            yield 100
            self.require(wx.Window.FindFocus() is p.section_choice, section.value+' backward Tab navigation returns to selector')
        self.switch(S.GENERAL)
        self.require(p._section_panel is general, 'General panel retained without duplicate controls')
        self.require(p.quiet_start.GetValue() == '23:41', 'pending quiet time retained')
        self.require(p.location_controls.city.GetValue() == 'pending search text', 'pending city input retained')
        self.require(p.location_controls.pending == original_location, 'assigned pending location retained')
        p.quiet_enabled.SetValue(True)
        p._on_quiet_toggle(wx.CommandEvent())
        p.quiet_end.ChangeValue('invalid')
        self.switch(S.CLOCK)
        try: p._candidate_from_controls()
        except self.module.SettingsValidationError as error: p._focus_validation_path(error.path)
        else: raise AssertionError('invalid time accepted')
        self.require(p._section is S.GENERAL and wx.Window.FindFocus() is p.quiet_end, 'invalid hidden General field reveals section and receives focus')
        p.quiet_enabled.SetValue(False); p._on_quiet_toggle(wx.CommandEvent())
        self.switch(S.DATE); p._focus_validation_path('general.quietHours.end')
        self.require(wx.Window.FindFocus() is p.quiet_enabled, 'disabled quiet group never receives hidden-field focus')
        self.switch(S.DATE); p._focus_validation_path('location.location.timezoneId')
        self.require(p._section is S.GENERAL and wx.Window.FindFocus() is p.location_controls.custom_button, 'location error reveals General and custom location button')
        p.quiet_start.ChangeValue(original_start)
        p.quiet_end.ChangeValue('07:00')
        # Check save/apply only inside the synthetic test profile, then cancel a new edit.
        p.all_alerts.SetValue(False)
        self.require(p.isValid(), 'existing saved settings remain valid after section moves')
        p.onSave()
        self.require(not p._settings.runtime_settings.general.all_automatic_alerts_enabled, 'General setting applied through original settings service')
        p.all_alerts.SetValue(True)
        self.compat.open_awqati_settings(self.module.AwqatiSettingsPanel, S.WEATHER)
        yield 200
        self.require(p._section is S.WEATHER and wx.Window.FindFocus() is p.section_choice, 'direct weather opening preserved')
        self.compat.open_awqati_settings(self.module.AwqatiSettingsPanel)
        yield 200
        self.require(p._section is S.GENERAL and p.all_alerts.GetValue(), 'reopening existing dialog retains unsaved General edit')
        self.host.Close()
        yield 250
        self.require(not p._settings.runtime_settings.general.all_automatic_alerts_enabled, 'cancel discards pending General edit after apply')

    def finish(self):
        if self.host and not self.host.IsBeingDeleted(): self.host.Close()
        (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf-8')
        wx.CallLater(400, core.triggerNVDAExit)
