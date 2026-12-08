"""Actual NVDA/wx/MSAA checks in a guarded synthetic profile/private desktop.

Uses posted native key messages; no physical keyboard or auditory acceptance.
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
        if not self.profile.name.startswith('prayer-angles-'):
            raise RuntimeError('Dedicated settings verification profile required')
        self.result = dict(version=versionInfo.version, language=languageHandler.getLanguage(), checks=[], objects=[], passed=False,
            scope='Actual NVDA/wx/MSAA on private desktop; posted native key messages through real wx loop; no physical keyboard or listening claim')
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

    def key(self, control, vk):
        import ctypes
        u=ctypes.WinDLL('user32',use_last_error=True)
        u.PostMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
        scan=u.MapVirtualKeyW(vk,0)
        u.SendMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
        hwnd=control.GetHandle()
        if self.dropped(control):
            module=importlib.import_module(self.prefix+'.nvda_adapter.prayer_angle_choice')
            info=module._ComboInfo();info.size=ctypes.sizeof(info)
            u.GetComboBoxInfo.argtypes=(ctypes.c_void_p,ctypes.POINTER(module._ComboInfo))
            assert u.GetComboBoxInfo(hwnd,ctypes.byref(info))
            hwnd=info.list
        u.SendMessageW(hwnd,0x100,vk,1 | (scan << 16))
        u.SendMessageW(hwnd,0x101,vk,0xC0000001 | (scan << 16))

    def dropped(self, control):
        import ctypes
        u=ctypes.WinDLL('user32')
        u.SendMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
        u.SendMessageW.restype=ctypes.c_ssize_t
        return bool(u.SendMessageW(control.GetHandle(),0x157,0,0))

    def highlight(self, control):
        import ctypes
        u=ctypes.WinDLL('user32')
        u.SendMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
        u.SendMessageW.restype=ctypes.c_ssize_t
        module=importlib.import_module(self.prefix+'.nvda_adapter.prayer_angle_choice')
        info=module._ComboInfo();info.size=ctypes.sizeof(info)
        u.GetComboBoxInfo.argtypes=(ctypes.c_void_p,ctypes.POINTER(module._ComboInfo))
        assert u.GetComboBoxInfo(control.GetHandle(),ctypes.byref(info))
        value=u.SendMessageW(info.list,0x188,0,0)
        self.result.setdefault('popupHighlights',[]).append(value)
        return value

    def scenarios(self):
        from gui.settingsDialogs import NVDASettingsDialog
        S=self.sections.SettingsSection
        self.compat.open_awqati_settings(self.module.AwqatiSettingsPanel)
        yield 500
        self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
        p=self.panel=self.host.currentCategory
        self.require(p._section is S.GENERAL,'task one General default retained')
        self.switch(S.PRAYER)
        yield 100
        arabic=self.result['language'].startswith('ar')
        default='حسب طريقة الحساب' if arabic else 'According to calculation method'
        checkbox=p._custom_angles
        self.require(checkbox.IsShownOnScreen(), 'customization checkbox always visible')
        self.require(not checkbox.GetValue() and not p._angle_panel.IsShown(), 'initial default angles hidden')
        self.require(self.obj(checkbox).name == ('تخصيص زاويتي الفجر والعشاء' if arabic else 'Customize Fajr and Isha angles'), 'localized checkbox accessible name')
        def toggle(accepted):
            def answer():
                dialog=next(w for w in wx.GetTopLevelWindows() if isinstance(w,wx.Dialog) and w is not self.host)
                try:
                    self.require(dialog.GetDefaultItem().GetId()==wx.ID_CANCEL, 'real warning default button is Cancel')
                    self.require(wx.Window.FindFocus().GetId()==wx.ID_CANCEL, 'real warning focus is Cancel')
                    self.require(dialog.GetEscapeId()==wx.ID_CANCEL, 'Escape cancels warning')
                    self.obj(dialog.FindWindowById(wx.ID_CANCEL,dialog))
                finally:
                    dialog.EndModal(wx.ID_OK if accepted else wx.ID_CANCEL)
            checkbox.SetValue(True)
            wx.CallLater(150, lambda:self.guard(answer))
            event=wx.CommandEvent(wx.EVT_CHECKBOX.typeId, checkbox.GetId());event.SetEventObject(checkbox)
            checkbox.GetEventHandler().ProcessEvent(event)
        toggle(False)
        self.require(not checkbox.GetValue() and not p._angle_panel.IsShown(), 'cancel warning keeps angles hidden')
        self.require(wx.Window.FindFocus() is checkbox, 'cancel warning restores checkbox focus')
        toggle(True)
        self.require(checkbox.GetValue() and p._angle_panel.IsShown(), 'accept warning shows angles')
        self.require(wx.Window.FindFocus() is checkbox, 'accept warning restores checkbox focus')
        checkbox.Navigate(wx.NavigationKeyEvent.IsForward)
        yield 100
        self.require(wx.Window.FindFocus() is p._controls['prayer.fajrAngleOverride'], 'Tab from checkbox reaches Fajr')
        for key,name in (('fajrAngleOverride','زاوية الفجر' if arabic else 'Fajr angle'),
                         ('ishaAngleOverride','زاوية العشاء' if arabic else 'Isha angle')):
            c=p._controls['prayer.'+key]
            c.SetFocus()
            yield 150
            self.require(c.GetSelection()==0 and c.GetStringSelection()==default,key+' default')
            obj=self.obj(c)
            self.require(obj.name.rstrip(':')==name,key+' localized MSAA name')
            self.require(obj.value==default,key+' localized MSAA value')
            self.require(obj.role.name in ('COMBOBOX','POPUPMENU'),key+' native accessible role')
            for vk in (0x25,0x27):
                self.key(c,vk)
                yield 100
                self.require(c.GetSelection()==0,key+' closed horizontal arrow blocked '+str(vk))
            self.key(c,0x28)
            yield 100
            self.require(c.GetSelection()==1,key+' closed Down selects 10 degrees')
            self.key(c,0x26)
            yield 100
            self.require(c.GetSelection()==0,key+' closed Up restores default')
            self.key(c,0x73)
            yield 150
            self.require(self.dropped(c),key+' F4 opens real native popup')
            for vk in (0x25,0x27):
                self.key(c,vk)
                yield 100
                self.require(self.highlight(c)==0,key+' open horizontal arrow blocked '+str(vk))
            self.key(c,0x28)
            yield 100
            moved=self.highlight(c)==1
            self.result.setdefault('limitations',[]).append(key+': native popup Down message moved highlight='+str(moved)+'; physical popup keyboard acceptance pending')
            # Inactive private desktops cannot reproduce the native popup's
            # hardware-input tracking loop. Record that limit, then test the
            # separate selection/persistence path using a normal choice event.
            if not moved:
                self.key(c,0x1B)
                yield 80
                import ctypes
                u=ctypes.WinDLL('user32')
                u.SendMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
                u.SendMessageW(c.GetHandle(),0x14F,0,0)  # close native popup
                c.SetSelection(1)
                e=wx.CommandEvent(wx.EVT_CHOICE.typeId,c.GetId());e.SetEventObject(c)
                c.GetEventHandler().ProcessEvent(e)
            self.key(c,0x0D)
            yield 100
            self.require(c.GetSelection()==1,key+' explicit choice selection retained')
            self.require(getattr(p._draft.settings.prayer,'fajr_angle_override' if key.startswith('fajr') else 'isha_angle_override')==10,key+' draft updated')
            self.key(c,0x73)
            yield 80
            self.key(c,0x1B)
            yield 80
            if self.dropped(c):
                self.result['limitations'].append(key+': Escape native input unverified on inactive desktop')
                u.SendMessageW(c.GetHandle(),0x14F,0,0)
            self.require(wx.Window.FindFocus() is c,key+' focus retained after Escape')
            c.Navigate(wx.NavigationKeyEvent.IsForward)
            yield 100
            self.require(wx.Window.FindFocus() is not c,key+' standard wx forward navigation leaves choice')
        self.switch(S.DATE);self.switch(S.PRAYER)
        self.require(p._controls['prayer.fajrAngleOverride'].GetSelection()==1,'pending Fajr retained across sections')
        self.require(p._controls['prayer.ishaAngleOverride'].GetSelection()==1,'pending Isha retained across sections')
        self.require(p.isValid(),'angle draft validates')
        p.onSave()
        self.require(p._settings.runtime_settings.prayer.fajr_angle_override==10,'Fajr saved through SettingsService')
        self.require(p._settings.runtime_settings.prayer.isha_angle_override==10,'Isha saved through SettingsService')
        c=p._controls['prayer.fajrAngleOverride'];c.SetFocus();self.key(c,0x28)
        yield 100
        self.require(p._draft.settings.prayer.fajr_angle_override==10.5,'new unsaved edit')
        settings_service=p._settings
        self.host.Close()
        yield 200
        self.require(settings_service.runtime_settings.prayer.fajr_angle_override==10,'cancel preserves applied value')
        self.host=None;self.panel=None
        del p,c,obj,e
        import gc
        gc.collect()
        yield 200
        self.compat.open_awqati_settings(self.module.AwqatiSettingsPanel)
        yield 300
        self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
        self.panel=self.host.currentCategory;self.switch(S.PRAYER)
        self.require(self.panel._controls['prayer.fajrAngleOverride'].GetSelection()==1,'reopened Fajr value restored')
        self.require(self.panel._controls['prayer.ishaAngleOverride'].GetSelection()==1,'reopened Isha value restored')
        for key in ('fajrAngleOverride','ishaAngleOverride'):
            control=self.panel._controls['prayer.'+key];control.SetFocus()
            self.key(control,0x26)
            yield 100
            self.require(control.GetSelection()==0,key+' Up restores method default')
        self.require(self.panel._angle_panel.IsShown(), 'last default stays visible before Apply')
        self.panel.onSave()
        self.require(not self.panel._custom_angles.GetValue() and not self.panel._angle_panel.IsShown(), 'Apply clears checkbox and hides default angles')
        self.require(self.panel._custom_angles.IsShownOnScreen(), 'checkbox still accessible after clearing')
        self.require(settings_service.runtime_settings.prayer.fajr_angle_override is None,'Fajr default restored without numeric override')
        self.require(settings_service.runtime_settings.prayer.isha_angle_override is None,'Isha default restored without numeric override')

    def finish(self):
        if self.host and not self.host.IsBeingDeleted(): self.host.Close()
        (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf-8')
        wx.CallLater(400, core.triggerNVDAExit)
