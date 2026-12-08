"""Derive isolated integration checks from the approved clock-tool scenarios."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    probe=(ROOT/'tools/time_tools_correction_nvda_probe.py').read_text('utf8')
    probe=probe.replace("self.require(not self.plugin._weather.menu_item, 'weather menu remains hidden')",
        "self.require(not self.plugin._weather.menu_item, 'central owner keeps weather service independent')")
    probe=probe.replace("menu.menu.GetMenuItemCount() == 1", "menu.menu.GetMenuItemCount() == 7")
    probe=probe.replace("'only clock submenu visible'", "'seven main entries and four clock tools visible'")
    marker="        self.require(not hasattr(self.module('nvda_adapter.time_tools'), 'TimeToolsHost'), 'no shared host class')"
    extra='''
        # Native wx menu command routing, actual report/converter windows and focus.
        text_class = self.module('nvda_adapter.text_dialog').SelectableTextDialog
        for key in ('prayers', 'daily'):
            event=wx.CommandEvent(wx.EVT_MENU.typeId,menu.commands[key].GetId())
            menu.menu.ProcessEvent(event)
            self.require(text_class._instance is None,key+': no window during menu handler')
            yield 350
            report=text_class._instance
            self.require(report is not None and bool(report.text.GetValue()),key+': correct existing report opens')
            self.require(wx.Window.FindFocus() is report.text,key+': report text has focus')
            report.text.Navigate(wx.NavigationKeyEvent.IsForward)
            self.require(isinstance(wx.Window.FindFocus(),wx.Button),key+': Tab reaches close button')
            report.Close();yield 150
            self.require(text_class._instance is None,key+': close releases report')
            self.require(wx.Window.FindFocus() is self.opener,key+': focus returns to opener')
        converter=self.plugin._converter
        def close_converter():
            try:
                self.require(bool(converter.dialogs),'converter: menu opens existing modal')
                dialog=converter.dialogs[-1]
                self.require('CalendarConverterDialog'==type(dialog).__name__,'converter: basic dialog reused')
                self.require(wx.Window.FindFocus() is not None,'converter: focus exists')
                dialog.EndModal(wx.ID_CANCEL)
            except Exception:
                self.failed()
        wx.CallLater(500,close_converter)
        menu.menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId,menu.commands['converter'].GetId()))
        yield 700
        self.require(not converter.dialogs,'converter: closes without stranded modal')
        # Page generation uses recorded source fixtures and the original HTML writer.
        # Browser launch is intercepted to keep the private desktop isolated.
        from datetime import date
        presentation=self.plugin._on_this_day
        original_request=presentation.service.request
        original_today=presentation.today
        original_open=presentation.open_page
        original_web=presentation.web_mode
        pages=self.module('infrastructure.on_this_day_pages').LocalDayPages
        parser=self.module('infrastructure.on_this_day_wikipedia').parse_document
        source=self.profile/'fixture.json'
        record=parser(json.loads(source.read_text('utf8')),date(2026,11,11),self.result['language'][:2])
        opened=[]
        writer=pages(self.profile/'test-pages',opened.append)
        presentation.today=lambda:record.local_date
        presentation.open_page=writer.open
        presentation.service.request=lambda callback,**kwargs:callback(record)
        for mode in (False,True):
            presentation.web_mode=lambda mode=mode:mode
            for key in ('events','births','deaths','observances'):
                previous=len(opened)
                menu.day_menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId,menu.commands[key].GetId()))
                self.require(len(opened)==previous,key+': no browser launch during menu handler')
                yield 300
                self.require(len(opened)==previous+1 and key in opened[-1],key+': existing HTML page opens in mode '+str(mode))
                self.require(Path(opened[-1]).is_file(),key+': page exists')
        presentation.service.request=original_request;presentation.today=original_today
        presentation.open_page=original_open;presentation.web_mode=original_web
        # Error and speech output must also be outside the menu handler.
        spoken=[]; original_say=self.plugin._weather.speak
        self.plugin._weather.speak=spoken.append
        for key in ('current','today','future'):
            count=len(spoken)
            menu.weather_menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId,menu.commands[key].GetId()))
            self.require(count==len(spoken),key+': disabled service stays silent during menu event')
            yield 300
            self.require(len(spoken)==count+1,key+': disabled message arrives after menu event')
        self.plugin._weather.speak=original_say
        # Successful cached reports use the real provider parser and text window.
        from datetime import datetime, timezone
        fixture_scope={}
        exec((self.profile/'weather_fixture.py').read_text('utf8'),fixture_scope)
        weather=self.plugin._weather;service=weather.service
        now=datetime.now(timezone.utc);zone=weather.zones.get_timezone('Asia/Riyadh')
        data=self.module('infrastructure.weather_provider').parse_weather(fixture_scope['fixture'](now,zone),zone)
        settings=self.module('domain.weather').WeatherSettings(enabled=True)
        service.configure(settings,self.state.runtime.settings.runtime_settings.location.location)
        cache=self.module('application.weather_service').CacheEntry
        service.cache=cache(data,service.clock())
        weather_dialog=self.module('nvda_adapter.weather_control').WeatherTextDialog
        for key in ('current','today','future'):
            menu.weather_menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId,menu.commands[key].GetId()))
            self.require(weather_dialog._instance is None,key+': no premature weather window')
            yield 300
            dialog=weather_dialog._instance
            self.require(dialog is not None,key+': existing weather text window opens')
            expected=weather.formatter().menu_text(data,key,weather.location_name(),service.air_data())
            self.require(dialog.text.GetValue()==expected,key+': exact accepted line-oriented report')
            self.require(len(expected.splitlines())>4,key+': report has independent lines')
            self.require(wx.Window.FindFocus() is dialog.text,key+': weather text focused')
            self.require(hasattr(dialog,'copy_button'),key+': copy button retained')
            dialog.Close();yield 150
            self.require(weather_dialog._instance is None,key+': weather window closes')
        settings.enabled=False;service.configure(settings,service.location)
        import ui
        original_message=ui.message;spoken=[];ui.message=spoken.append
        menu.menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId,menu.commands['qibla'].GetId()))
        self.require(not spoken,'qibla: no premature speech')
        yield 300
        ui.message=original_message
        self.require(bool(spoken),'qibla: existing function announces after menu event')
'''
    assert marker in probe
    probe=probe.replace(marker,marker+extra)
    (ROOT/'tools/final_menu_nvda_probe.py').write_text(probe,'utf8')
    runner=(ROOT/'tools/run_time_tools_correction_nvda.py').read_text('utf8')
    runner=runner.replace("ROOT / 'docs/time_tools_correction'","ROOT / 'reports/menu-final/native-final'")
    runner=runner.replace("output.mkdir(exist_ok=True)","output.mkdir(parents=True, exist_ok=True)")
    runner=runner.replace("ROOT / 'dist/awqati-8.2.2.nvda-addon'","ROOT / 'dist/awqati-8.2.3.nvda-addon'")
    begin=runner.index('            shutil.copytree(ROOT / \'addon\'')
    end=runner.index("            scratch =",begin)
    runner=runner[:begin]+'''            addon.mkdir(parents=True)
            with zipfile.ZipFile(package) as archive:
                archive.extractall(addon)
'''+runner[end:]
    runner=runner.replace('tools/time_tools_correction_nvda_probe.py','tools/final_menu_nvda_probe.py')
    marker="            (profile / 'nvda.ini').write_text"
    pos=runner.index(marker)
    runner=runner[:pos]+'''            fixture = ROOT / ('tests/fixtures/on_this_day/' + ('ar_0.json' if language=='ar' else 'en_3.json'))
            shutil.copyfile(fixture, profile / 'fixture.json')
            shutil.copyfile(ROOT / 'tests/support/weather_fixtures.py', profile / 'weather_fixture.py')
'''+runner[pos:]
    # Correct fixture path is grounded in repository inventory below.
    (ROOT/'tools/run_final_menu_native.py').write_text(runner,'utf8')
    print('Prepared native isolated package checks')
if __name__=='__main__':main()
