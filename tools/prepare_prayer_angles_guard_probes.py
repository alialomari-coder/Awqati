"""Derive a separate live NVDA probe, preserving 8.2.4 evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'tools/prayer_angles_nvda_probe.py').read_text('utf-8')
point="        for key,name in (('fajrAngleOverride'"
insertion='''        checkbox=p._custom_angles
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
'''
assert point in source
source=source.replace(point,insertion+point)
source=source.replace("        self.panel.onSave()\n        self.require(settings_service.runtime_settings.prayer.fajr_angle_override is None", "        self.require(self.panel._angle_panel.IsShown(), 'last default stays visible before Apply')\n        self.panel.onSave()\n        self.require(not self.panel._custom_angles.GetValue() and not self.panel._angle_panel.IsShown(), 'Apply clears checkbox and hides default angles')\n        self.require(self.panel._custom_angles.IsShownOnScreen(), 'checkbox still accessible after clearing')\n        self.require(settings_service.runtime_settings.prayer.fajr_angle_override is None")
(ROOT/'tools/prayer_angles_guard_nvda_probe.py').write_text(source,'utf-8')
