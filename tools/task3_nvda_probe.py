"""Task-three probe: real NVDA settings buttons in a synthetic private profile."""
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
        if not self.profile.name.startswith('task3-integration-'):
            raise RuntimeError('Synthetic task-three profile required')
        self.phase = int((self.profile/'phase.txt').read_text())
        self.result = dict(version=versionInfo.version, language=languageHandler.getLanguage(),
            phase=self.phase, checks=[], objects=[], passed=False)
        self.host = None
        wx.CallLater(2500, lambda: self.guard(self.begin))

    def require(self, value, label):
        if not value:
            raise AssertionError(label)
        self.result['checks'].append(label)

    def guard(self, callback):
        try:
            callback()
        except Exception:
            self.result['error'] = traceback.format_exc()
            self.finish()

    def begin(self):
        import systemUtils
        self.require(systemUtils._getDesktopName().startswith('AwqatiTask3_'), 'private desktop verified')
        plugin = next(p for p in globalPluginHandler.runningPlugins
            if p.__module__.endswith('awqati.nvda_adapter.plugin'))
        prefix = plugin.__module__.rsplit('.nvda_adapter.', 1)[0]
        self.module = importlib.import_module(prefix+'.nvda_adapter.settings_panel')
        self.sections = importlib.import_module(prefix+'.nvda_adapter.settings_sections')
        self.compat = importlib.import_module(prefix+'.nvda_adapter.compat')
        self.flow = self.scenarios()
        self.advance()

    def advance(self):
        try:
            delay = next(self.flow)
        except StopIteration:
            self.result['passed'] = True
            self.finish()
            return
        wx.CallLater(delay, lambda: self.guard(self.advance))

    def switch(self, section):
        p = self.panel
        p.section_choice.SetSelection(self.sections.SECTION_ORDER.index(section))
        e = wx.CommandEvent(wx.EVT_CHOICE.typeId, p.section_choice.GetId())
        e.SetEventObject(p.section_choice)
        p.section_choice.GetEventHandler().ProcessEvent(e)

    def obj(self, control, expected):
        from NVDAObjects.IAccessible import getNVDAObjectFromEvent
        obj = getNVDAObjectFromEvent(control.GetHandle(), -4, 0)
        self.require(obj is not None, 'real NVDA accessibility object exists')
        self.result['objects'].append(dict(name=obj.name, value=obj.value, role=obj.role.name))
        self.require(obj.name.rstrip(':') == expected, 'accessible name: '+expected)

    def click(self, identity):
        control = self.host.FindWindowById(identity, self.host)
        self.require(control is not None and control.IsEnabled(), 'standard NVDA button available '+str(identity))
        e = wx.CommandEvent(wx.EVT_BUTTON.typeId, identity)
        e.SetEventObject(control)
        control.GetEventHandler().ProcessEvent(e)

    def select(self, key, index):
        control = self.panel._controls['prayer.'+key]
        control.SetSelection(index)
        e = wx.CommandEvent(wx.EVT_CHOICE.typeId, control.GetId())
        e.SetEventObject(control)
        control.GetEventHandler().ProcessEvent(e)

    def toggle(self, value):
        control = self.panel._custom_angles
        control.SetValue(value)
        e = wx.CommandEvent(wx.EVT_CHECKBOX.typeId, control.GetId())
        e.SetEventObject(control)
        control.GetEventHandler().ProcessEvent(e)

    def open(self):
        from gui.settingsDialogs import NVDASettingsDialog
        self.compat.open_awqati_settings(self.module.AwqatiSettingsPanel)
        self.host = next(w for w in wx.GetTopLevelWindows() if isinstance(w, NVDASettingsDialog))
        self.panel = self.host.currentCategory

    def read(self):
        return (self.profile/'awqati/settings.json').read_bytes()

    def graph(self):
        return json.loads(self.read())

    def scenarios(self):
        from gui.settingsDialogs import NVDASettingsDialog
        S = self.sections.SettingsSection
        arabic = self.result['language'].startswith('ar')
        self.open()
        yield 350
        p = self.panel
        self.require(p._section is S.GENERAL, 'General is default section')
        self.require(wx.Window.FindFocus() is p.section_choice, 'section selector receives initial focus')
        labels = ['عام','مواقيت الصلاة','الساعة','التقويم','الطقس','تنبيهات الأذكار'] if arabic else ['General','Prayer times','Clock','Calendar','Weather','Dhikr alerts']
        self.require(list(p.section_choice.GetStrings()) == labels, 'six sections localized in correct order')
        self.obj(p.section_choice, 'اختر قسم الإعدادات' if arabic else 'Choose settings section')
        self.switch(S.PRAYER)
        yield 100
        self.obj(p._custom_angles, 'تخصيص زاويتي الفجر والعشاء' if arabic else 'Customize Fajr and Isha angles')
        if self.phase == 4:
            expected = json.loads((self.profile/'expected-customized.json').read_text('utf-8'))
            self.require(self.graph() == expected, 'new 825 customizations and entire graph survive actual NVDA restart')
            self.require(p._custom_angles.GetValue() and p._angle_panel.IsShown(), 'new saved customization visible after restart')
            self.require(p._draft.settings.prayer.fajr_angle_override == expected['prayer']['fajrAngleOverride'], 'restarted customized Fajr restored')
            self.require(p._draft.settings.prayer.isha_angle_override == expected['prayer']['ishaAngleOverride'], 'restarted customized Isha restored')
            before = self.read()
            self.click(wx.ID_CANCEL)
            yield 150
            self.host = None
            self.require(before == self.read(), 'restart and Cancel do not rewrite customized settings')
            return
        if self.phase == 3:
            self.require(not p._custom_angles.GetValue(), 'warning followup begins with cleared angles')
            before = self.read()
            def answer(accept):
                dialog = next(w for w in wx.GetTopLevelWindows() if isinstance(w, wx.Dialog) and w is not self.host)
                try:
                    self.require(dialog.GetDefaultItem().GetId() == wx.ID_CANCEL, 'warning default is Cancel')
                    self.require(wx.Window.FindFocus().GetId() == wx.ID_CANCEL, 'warning focuses Cancel')
                    self.require(dialog.GetEscapeId() == wx.ID_CANCEL, 'warning Escape cancels')
                    self.obj(dialog.FindWindowById(wx.ID_CANCEL, dialog), 'إلغاء' if arabic else 'Cancel')
                finally:
                    dialog.EndModal(wx.ID_OK if accept else wx.ID_CANCEL)
            for accept in (False, True):
                wx.CallLater(120, lambda accepted=accept: self.guard(lambda: answer(accepted)))
                self.toggle(True)
                self.require(p._custom_angles.GetValue() == accept and p._angle_panel.IsShown() == accept, 'warning decision controls visibility '+str(accept))
                self.require(wx.Window.FindFocus() is p._custom_angles, 'warning restores checkbox focus '+str(accept))
                self.require(before == self.read(), 'warning alone never writes settings')
            yield 200  # Let wx finish restoring the owner after nested modal dialogs.
            self.select('fajrAngleOverride', 3)
            self.select('ishaAngleOverride', 4)
            self.result['newDraftAngles'] = [p._draft.settings.prayer.fajr_angle_override, p._draft.settings.prayer.isha_angle_override]
            self.require(self.result['newDraftAngles'] == [11, 11.5], 'new angle choice events update draft')
            yield 100
            self.click(wx.ID_OK)
            yield 200
            self.result['newSavedAngles'] = [self.graph()['prayer']['fajrAngleOverride'], self.graph()['prayer']['ishaAngleOverride']]
            self.host = None
            self.require(self.graph()['prayer']['fajrAngleOverride'] == 11, 'OK saves new Fajr customization')
            self.require(self.graph()['prayer']['ishaAngleOverride'] == 11.5, 'OK saves new Isha customization')
            (self.profile/'expected-customized.json').write_bytes(self.read())
            return
        if self.phase == 2:
            self.require(not p._custom_angles.GetValue() and not p._angle_panel.IsShown(), 'restart after OK retains cleared overrides')
            self.require(self.graph() == json.loads((self.profile/'expected-after-ok.json').read_text('utf-8')), 'restart preserves complete saved graph')
            self.click(wx.ID_CANCEL)
            yield 150
            self.host = None
            return
        self.require(p._custom_angles.GetValue() and p._angle_panel.IsShown(), '824 saved customization visible without warning')
        self.require(p._draft.settings.prayer.fajr_angle_override == 18.1234567890123, '824 precise Fajr retained')
        self.require(p._draft.settings.prayer.isha_angle_override == 17.75, '824 independent Isha retained')
        original = self.read()
        expected = self.graph()
        # Cancel on a never-applied dialog preserves the original 8.2.4 bytes.
        self.toggle(False)
        self.require(not p._angle_panel.IsShown(), 'uncheck hides angles in draft')
        self.click(wx.ID_CANCEL)
        yield 200
        self.host = None
        self.require(self.read() == original, 'actual Cancel preserves 824 settings byte for byte')
        self.open()
        yield 200
        p = self.panel
        self.switch(S.PRAYER)
        self.require(p._custom_angles.GetValue(), 'Cancel then reopen restores customization')
        self.select('fajrAngleOverride', 1)
        self.select('ishaAngleOverride', 2)
        angles = (p._draft.settings.prayer.fajr_angle_override, p._draft.settings.prayer.isha_angle_override)
        for section in self.sections.SECTION_ORDER:
            self.switch(section)
            yield 80
            self.require(wx.Window.FindFocus() is p.section_choice, section.value+' selector focus retained')
            self.require(all(w.IsShown() == (key is section) for key,w in p._section_panels.items()), section.value+' only selected section visible')
            p.section_choice.Navigate(wx.NavigationKeyEvent.IsForward)
            yield 60
            focus = wx.Window.FindFocus()
            parent = focus
            while parent and parent is not p._section_panel:
                parent = parent.GetParent()
            self.require(parent is p._section_panel and focus.IsShownOnScreen(), section.value+' Tab enters visible controls')
            focus.Navigate(0)
            yield 60
            self.require(wx.Window.FindFocus() is p.section_choice, section.value+' Shift Tab returns to selector')
        self.switch(S.PRAYER)
        self.require((p._draft.settings.prayer.fajr_angle_override, p._draft.settings.prayer.isha_angle_override) == angles, 'angle draft retained across all six sections')
        p._custom_angles.SetFocus()
        p._custom_angles.Navigate(wx.NavigationKeyEvent.IsForward)
        yield 80
        self.require(wx.Window.FindFocus() is p._controls['prayer.fajrAngleOverride'], 'Tab checkbox to Fajr')
        p._controls['prayer.fajrAngleOverride'].Navigate(wx.NavigationKeyEvent.IsForward)
        yield 80
        self.require(wx.Window.FindFocus() is p._controls['prayer.ishaAngleOverride'], 'Tab Fajr to Isha')
        self.click(wx.ID_APPLY)
        yield 250
        self.require(self.host.IsShown(), 'actual Apply keeps settings open')
        saved = self.graph()
        expected['prayer']['fajrAngleOverride'] = angles[0]
        expected['prayer']['ishaAngleOverride'] = angles[1]
        self.require(saved == expected, 'Apply preserves all unrelated old settings and saves both angles')
        applied = self.read()
        self.toggle(False)
        self.click(wx.ID_CANCEL)
        yield 200
        self.host = None
        self.require(self.read() == applied, 'actual Cancel after Apply retains applied bytes')
        self.open()
        yield 200
        p = self.panel
        self.switch(S.PRAYER)
        self.require((p._draft.settings.prayer.fajr_angle_override, p._draft.settings.prayer.isha_angle_override) == angles, 'reopened applied angles restored')
        self.select('fajrAngleOverride', 0)
        self.select('ishaAngleOverride', 0)
        self.require(p._angle_panel.IsShown(), 'last default remains visible until save')
        p._controls['prayer.ishaAngleOverride'].SetFocus()
        self.click(wx.ID_APPLY)
        yield 200
        self.require(not p._angle_panel.IsShown() and not p._custom_angles.GetValue(), 'Apply clears and hides angles')
        # NVDA's real Apply subsequently runs dialog.postInit, moving focus to
        # the category list. The panel's immediate checkbox rescue is already
        # covered by the guard unit test; here check final host-dialog safety.
        focus = wx.Window.FindFocus()
        self.result['focusAfterApply'] = dict(name=focus.GetName(), type=type(focus).__name__)
        self.require(focus.IsShownOnScreen() and focus.AcceptsFocus(), 'real Apply ends on a visible focusable control')
        self.require(not p._angle_panel.IsDescendant(focus), 'real Apply never leaves focus inside hidden angles')
        p._custom_angles.SetFocus()
        p._custom_angles.Navigate(wx.NavigationKeyEvent.IsForward)
        yield 80
        self.require(wx.Window.FindFocus() not in (p._controls['prayer.fajrAngleOverride'],p._controls['prayer.ishaAngleOverride']), 'hidden angles excluded from Tab order')
        self.switch(S.GENERAL)
        p.quiet_start.ChangeValue('23:41')
        self.click(wx.ID_OK)
        yield 200
        self.host = None
        self.require(not any(isinstance(w, NVDASettingsDialog) for w in wx.GetTopLevelWindows()), 'actual OK closes settings')
        final = self.graph()
        self.require(final['prayer']['fajrAngleOverride'] is None and final['prayer']['ishaAngleOverride'] is None, 'OK retains cleared angles')
        self.require(final['general']['quietHours']['start'] == dict(hour=23, minute=41), 'OK saves General edit')
        (self.profile/'expected-after-ok.json').write_bytes(self.read())

    def finish(self):
        if self.host and not self.host.IsBeingDeleted():
            self.host.Close()
        (self.profile/f'live-result-{self.phase}.json').write_text(json.dumps(self.result, ensure_ascii=False, indent=2), 'utf-8')
        wx.CallLater(400, core.triggerNVDAExit)
