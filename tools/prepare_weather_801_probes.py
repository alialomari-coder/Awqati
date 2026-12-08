"""Create release-specific real NVDA and isolated clipboard regression gates."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
s = (ROOT/'tools/run_weather_nvda_checks.py').read_text('utf-8')
s = s.replace('docs/weather_task2', 'docs/weather_801').replace('awqati-7.1.0.nvda-addon', 'awqati-8.0.0.nvda-addon')
start = s.index('        shutil.copytree(ROOT / "addon", addon')
end = s.index('        scratch = ', start)
s = s[:start] + '''        with zipfile.ZipFile(ROOT / "dist/awqati-8.0.1.nvda-addon") as archive:
            assert archive.testzip() is None
            archive.extractall(addon)
''' + s[end:]
s = s.replace('tools/weather_nvda_probe.py', 'tools/weather_801_nvda_probe.py')
s = s.replace('result.update(exitCode=code, profile=str(profile))', 'result.update(exitCode=code, profile=str(profile), packageSha256=hashlib.sha256((ROOT / "dist/awqati-8.0.1.nvda-addon").read_bytes()).hexdigest())')
(ROOT/'tools/run_weather_801_nvda_checks.py').write_text(s, 'utf-8')

s = (ROOT/'tools/weather_nvda_probe.py').read_text('utf-8')
s = s.replace('self.require("Open-Meteo" in summary, "cached daily summary includes attribution")', '''self.require("Open-Meteo" not in summary and ("المحسوسة" in summary or "feels like" in summary), "daily information follows detailed current report without attribution")
        self.require(all("Open-Meteo" not in text and "CAMS" not in text for text in self.result["reports"]), "all three spoken reports omit provider credits")''')
s = s.replace('self.require(wx.Window.FindFocus().GetId() == wx.ID_CLOSE, "Tab reaches Close from report")', '''self.require(wx.Window.FindFocus() is dialog.copy_button, "Tab reaches Copy report from text")
        self.require(bool(self.obj(dialog.copy_button).name), "Copy report has native accessible name")
        dialog.copy_button.Navigate()
        self.require(wx.Window.FindFocus().GetId() == wx.ID_CLOSE, "Tab reaches Close after Copy report")''')
s = s.replace('self.require("Open-Meteo" in self.plugin._content.daily_info_text(self.result["language"]), "daily synopsis appends cache summary")', '''daily = self.plugin._content.daily_info_text(self.result["language"])
        self.require("Open-Meteo" not in daily and summary in daily, "daily information appends selected detailed weather")''')
# One extra reverse Tab now crosses Copy report.
s = s.replace('self.require(wx.Window.FindFocus() is dialog.text, "Shift Tab returns to report")', '''self.require(wx.Window.FindFocus() is dialog.copy_button, "Shift Tab reaches Copy report")
        dialog.copy_button.Navigate(wx.NavigationKeyEvent.IsBackward)
        self.require(wx.Window.FindFocus() is dialog.text, "Shift Tab returns to report")''')
point = '        # Invalidate in-flight speech immediately when disabled.'
s = s.replace(point, '''        # Exercise real shortcut routing with a disabled service and existing drafts.
        settings_dialogs = importlib.import_module("gui.settingsDialogs")
        sections = importlib.import_module(self.prefix + ".nvda_adapter.settings_sections")
        self.require([s.value for s in sections.SECTION_ORDER] == ["prayer", "clock", "date", "weather", "adhkar"], "requested section order")
        draft = self.weather.settings.open_draft(); draft.settings.weather.enabled = False
        self.weather.settings.apply(draft)
        gesture = keyboardHandler.KeyboardInputGesture.fromName("NVDA+alt+w")
        self.require(scriptHandler.findScript(gesture) == self.plugin.script_weatherSettings, "NVDA Alt W resolves direct settings command")
        self.plugin.script_weatherSettings(None)
        yield 600
        settings_dialog = next(w for w in wx.GetTopLevelWindows() if isinstance(w, settings_dialogs.NVDASettingsDialog))
        panel = settings_dialog.currentCategory
        self.require(panel._section == sections.SettingsSection.WEATHER, "direct shortcut selects Weather while disabled")
        self.require(not panel._section_panel.enabled.GetValue(), "disabled weather can be enabled from direct settings")
        panel._section_panel.enabled.SetValue(True)
        panel._section_panel.enable(True)
        self.plugin.script_openSettings(None)
        yield 200
        self.require(panel._section == sections.SettingsSection.PRAYER, "general settings retain Prayer default")
        self.plugin.script_weatherSettings(None)
        yield 200
        self.require(panel._section_panel.enabled.GetValue(), "existing draft survives section shortcuts")
        settings_dialog.onCancel(wx.CommandEvent())
        yield 200
        self.require(not self.weather.service.enabled, "Cancel discards edited weather enablement")
        draft = self.weather.settings.open_draft(); draft.settings.weather.enabled = True
        self.weather.settings.apply(draft)
        yield 400
''' + point)
(ROOT/'tools/weather_801_nvda_probe.py').write_text(s, 'utf-8')

s = (ROOT/'tools/run_weather_clipboard_checks.py').read_text('utf-8').expandtabs(4).replace('docs/weather_task2/clipboard.json', 'docs/weather_801/clipboard.json')
s = s.replace("d.text.Copy()", '''d.text.Copy()
            # Verify both native selection-copy and the new complete-report button.
            manual=wx.TextDataObject();assert wx.TheClipboard.Open()
            try:assert wx.TheClipboard.GetData(manual)
            finally:wx.TheClipboard.Close()
            assert manual.GetText().replace('\\r\\n','\\n')==text
            d.text.SetSelection(0,0)
            event=wx.CommandEvent(wx.wxEVT_BUTTON, d.copy_button.GetId())
            d.copy_button.ProcessEvent(event)''')
(ROOT/'tools/run_weather_801_clipboard_checks.py').write_text(s, 'utf-8')
