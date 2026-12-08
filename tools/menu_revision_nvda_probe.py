"""Real wx/NVDA integration in synthetic profiles on a private desktop.

Programmatic navigation is evidence, not human speech/braille acceptance.
"""
import importlib
import json
from pathlib import Path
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
        if not self.profile.name.startswith('time-tools-live-'):
            raise RuntimeError('Synthetic time-tools profile required')
        self.result = dict(version=versionInfo.version, language=languageHandler.getLanguage(),
            checks=[], passed=False, humanSpeechBrailleAcceptance=False)
        self.frame = None
        wx.CallLater(2500, self.start)

    def require(self, value, label):
        if not value:
            raise AssertionError(label)
        self.result['checks'].append(label)

    def module(self, name):
        return importlib.import_module(self.prefix + '.' + name)

    def start(self):
        try:
            import systemUtils
            self.require(systemUtils._getDesktopName().startswith('AwqatiTimeTools_'), 'private desktop verified')
            self.plugin = next(p for p in globalPluginHandler.runningPlugins
                if p.__module__.endswith('awqati.nvda_adapter.plugin'))
            self.prefix = self.plugin.__module__.rsplit('.nvda_adapter.', 1)[0]
            self.state = self.plugin._context.time_tools
            self.services = (self.state.runtime, self.state.countdowns, self.state.stopwatch, self.state.world_clock)
            self.frame = wx.Frame(None, title='Time tools isolated focus target')
            self.opener = wx.Button(self.frame, label='Return focus')
            self.frame.Show(); self.opener.SetFocus()
            self.flow = self.scenarios()
            self.advance()
        except Exception:
            self.failed()

    def failed(self):
        self.result['error'] = traceback.format_exc()
        if hasattr(self, 'state'):
            self.state.close()
        self.finish()

    def advance(self):
        try:
            delay = next(self.flow)
            wx.CallLater(delay, self.advance)
        except StopIteration:
            self.result['passed'] = True
            self.finish()
        except Exception:
            self.failed()

    def open(self, tool):
        wx.CallAfter(self.plugin._openTimeTool, tool)

    def close_window(self, identity):
        self.state.close_window(identity)

    def scenarios(self):
        import inputCore, keyboardHandler, scriptHandler
        original = self.state.runtime.settings.runtime_settings.clock.automatic_alert_enabled
        draft = self.state.runtime.settings.open_draft()
        draft.settings.clock.automatic_alert_enabled = not original
        menu = self.plugin._clock_tools_menu
        tray = menu.parent
        menu_count = tray.GetMenuItemCount()
        self.require(list(menu.items) == ['alarms','timers','stopwatch','world_clock'], 'clock-only menu order')
        self.require(not self.plugin._weather.menu_item, 'central owner keeps weather service independent')
        self.require(menu.menu.GetMenuItemCount() == 6 and menu.tools.GetMenuItemCount() == 4, 'six main entries and four clock tools visible')
        self.require(not hasattr(self.module('nvda_adapter.time_tools'), 'TimeToolsHost'), 'no shared host class')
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
        self.require('qibla' not in menu.commands, 'qibla: absent from menu')
        self.plugin._announce_qibla()
        yield 300
        ui.message=original_message
        self.require(bool(spoken),'qibla: existing command still speaks')

        modifier = keyboardHandler.getNVDAModifierKeys()[0]
        bindings = (('alarms',0x77,0x12,'personalAlarms'),('timers',ord('Y'),0x12,'countdownWindow'),
            ('stopwatch',ord('J'),0x11,'stopwatchWindow'),('world_clock',ord('O'),0x12,'openWorldClock'))
        # Resolve the new binding without the add-on to detect a native conflict.
        new_gesture = keyboardHandler.KeyboardInputGesture([modifier,(0x12,False)],ord('O'),0,False)
        import globalCommands
        self.require(globalCommands.commands.getScript(new_gesture) is None, 'new gesture has no NVDA global command conflict')
        qibla_gesture = keyboardHandler.KeyboardInputGesture([modifier],ord('G'),0,False)
        self.require(scriptHandler.findScript(qibla_gesture)==self.plugin.script_ghurubiQibla,
            'qibla: NVDA+G resolves to unchanged multipress command')
        timer_id = None
        for identity, code, extra, script in bindings:
            gesture = keyboardHandler.KeyboardInputGesture([modifier,(extra,False)],code,0,False)
            self.require(scriptHandler.findScript(gesture) == getattr(self.plugin,'script_'+script),identity+': native gesture resolution')
            inputCore.manager.executeGesture(gesture)
            yield 250
            window = self.state.windows[identity]
            view = window.view
            self.require(not window.IsModal() and window.identity == identity,identity+': independent window')
            self.require(not hasattr(window,'host'),identity+': no selector container')
            focus = wx.Window.FindFocus()
            self.result.setdefault('focus',[]).append(dict(tool=identity,name=focus.GetName() if focus else None,cls=type(focus).__name__ if focus else None,expected=type(getattr(view,'list',getattr(view,'toggle',None))).__name__))
            self.require(focus is (getattr(view,'list',None) or getattr(view,'toggle',None)),identity+': initial focus inside window')
            # Native forward/backward navigation, including the last Close button.
            first = focus
            names = []
            for _ in range(30):
                focused=wx.Window.FindFocus()
                if focused: names.append(focused.GetName())
                if focused is window.close_button: break
                focused.Navigate(wx.NavigationKeyEvent.IsForward)
            self.require(wx.Window.FindFocus() is window.close_button,identity+': forward Tab reaches Close')
            window.close_button.Navigate(wx.NavigationKeyEvent.IsBackward)
            self.require(wx.Window.FindFocus() is not window.close_button,identity+': reverse Tab leaves Close')
            self.state.request(identity)
            self.require(self.state.windows[identity] is window,identity+': duplicate open reuses window')
            if identity == 'alarms':
                alarms=self.module('domain.personal_alarms')
                alarm=alarms.PersonalAlarm.create('Correction alarm',23,59,tuple(range(7)),enabled=False)
                view.change(lambda:self.state.runtime.alarms.put(alarm));view.refresh(alarm.alarm_id)
                self.require(view.selected().alarm_id==alarm.alarm_id,'alarm saved and selected')
                view.toggle();self.require(self.state.runtime.alarms.alarms[alarm.alarm_id].enabled,'alarm toggled')
                view.enable_all(False)
            elif identity == 'timers':
                editor_cls=self.module('nvda_adapter.countdown_dialog').TimerEditor
                def save_timer():
                    editor=next(w for w in wx.GetTopLevelWindows() if isinstance(w,editor_cls))
                    self.state.request('world_clock')
                    self.require('world_clock' not in self.state.windows,'modal editor blocks other tool')
                    editor.name.SetValue('Correction timer');editor.minutes.SetValue(2);editor.seconds.SetValue(0)
                    editor.saved.SetValue(True);editor.accept(False)
                wx.CallLater(100,save_timer);view.edit()
                timer_id=self.state.countdowns.selected
                self.require(timer_id in self.state.countdowns.service.definitions,'timer editor saved')
                self.state.countdowns.change('start',timer_id)
            elif identity == 'stopwatch':
                self.require(view.mode.GetCount()==4 and view.preview.GetCount()==5,'all stopwatch preferences restored')
                for mode in range(4):
                    view.mode.SetSelection(mode);view.change_mode(None)
                    self.require(self.state.stopwatch.mode==mode,'confirmation mode '+str(mode)+' persists')
                for action in ('start','pause','resume','lap','reset'):
                    self.state.stopwatch.preview(action);yield 800;self.state.stopwatch.cancel_feedback();yield 100
                self.state.stopwatch.toggle();self.state.stopwatch.lap()
                self.elapsed=self.state.stopwatch.watch.elapsed_ns()
                self.require(len(self.state.stopwatch.watch.laps)==1,'stopwatch lap recorded')
            else:
                self.require(hasattr(view,'automatic'),'world clock automatic option restored')
                view.automatic.SetValue(True);view.change_automatic(None)
                self.require(self.state.world_clock.policy.enabled and self.state.world_clock.auto_job,'automatic policy scheduled')
                city=self.state.world_clock.service.catalog.search('London')[0]
                self.state.world_clock.add(city)
                self.state.world_clock.service.edit_names(city.city_id,self.state.world_clock.language(),'Test city','Test country')
                self.state.world_clock.refresh(city.city_id)
                self.require(len(self.state.world_clock.service.rows)==1,'world clock city persisted')
                view.automatic.SetValue(False);view.change_automatic(None)
                self.require(not self.state.world_clock.policy.enabled,'automatic policy disabled')
            # Exercise the standard Cancel action used by Escape.
            event=wx.CommandEvent(wx.EVT_BUTTON.typeId,wx.ID_CANCEL)
            window.close_button.GetEventHandler().ProcessEvent(event)
            yield 120
            self.require(identity not in self.state.windows,identity+': cancel closes window')
            self.require(all(c.dialog is None for c in self.services[1:]),identity+': display observers detached')
            self.require(self.services==(self.state.runtime,self.state.countdowns,self.state.stopwatch,self.state.world_clock),identity+': controllers unchanged')
        self.require(self.state.stopwatch.watch.elapsed_ns()>self.elapsed,'stopwatch continues after window closed')
        self.require(self.state.countdowns.service.rows[timer_id]['state']=='running','timer continues after window closed')
        self.require(self.state.runtime.settings.runtime_settings.clock.automatic_alert_enabled==original,'tools do not apply general settings draft')
        draft.discard()
        panel_cls=self.module('nvda_adapter.settings_panel').AwqatiSettingsPanel
        panel=panel_cls(self.frame)
        section=self.module('nvda_adapter.settings_sections').SettingsSection
        panel._section=section.CLOCK;panel._render_section()
        def descendants(parent):
            for child in parent.GetChildren():
                yield child
                yield from descendants(child)
        prefs_cls=self.module('nvda_adapter.time_tool_preferences').TimeToolPreferences
        self.require(not any(isinstance(c,prefs_cls) for c in descendants(panel)),'clock settings have no tool preferences')
        self.require(panel.show_qibla.IsEnabled(), 'qibla: settings button enabled')
        spoken=[]; original_message=ui.message; ui.message=spoken.append
        try:
            panel.show_qibla.ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId,panel.show_qibla.GetId()))
            self.require(bool(spoken),'qibla: settings button invokes existing announcement')
        finally:
            ui.message=original_message
        panel.onDiscard();panel.Destroy()
        # Actual menu command events must defer opening until native menu returns.
        for identity in menu.items:
            item=menu.items[identity]
            event=wx.CommandEvent(wx.EVT_MENU.typeId,item.GetId())
            menu.tools.ProcessEvent(event)
            self.require(identity not in self.state.windows,identity+': menu defers open')
            yield 300
            self.require(identity in self.state.windows,identity+': menu opens correct window')
            self.close_window(identity);yield 80
        # Distinct tools can be alive together, without shared visible navigation.
        self.state.request('timers');self.state.request('stopwatch')
        self.require(len(self.state.windows)==2,'two independent tool windows coexist')
        self.close_window('timers');self.close_window('stopwatch');yield 100
        announce=keyboardHandler.KeyboardInputGesture([modifier,(0x11,False)],0x7b,0,False)
        self.require(scriptHandler.findScript(announce)==self.plugin.script_worldClock,'announcement gesture unchanged')
        inputCore.manager.executeGesture(announce);yield 100
        self.require(not self.state.windows,'announcement opens no tool window')
        self.state.stopwatch.toggle();self.state.countdowns.change('cancel',timer_id)
        self.plugin.terminate();yield 150
        self.require(self.state.closed and not self.state.windows,'termination clears all windows')
        self.require(tray.GetMenuItemCount()==menu_count-1,'termination removes exactly own menu')
        fresh=type(self.plugin)()
        self.require(tray.GetMenuItemCount()==menu_count,'reload creates one menu only')
        self.require(timer_id in fresh._countdowns.service.definitions,'reload preserves timers')
        self.require(len(fresh._world_clock.service.rows)==1,'reload preserves cities')
        self.require(fresh._stopwatch.mode==3,'reload preserves confirmation mode')
        fresh._openTimeTool('timers');yield 100
        fresh_state=fresh._context.time_tools
        view=fresh_state.windows['timers'].view
        wx.CallLater(100,fresh.terminate)
        view.edit();yield 200
        self.require(fresh_state.closed and not fresh_state.windows,'shutdown unwinds nested editor before destroying tool')
        self.require(tray.GetMenuItemCount()==menu_count-1,'reload shutdown removes menu')

    def finish(self):
        if self.frame:
            self.frame.Destroy(); self.frame = None
        (self.profile / 'live-result.json').write_text(json.dumps(self.result, ensure_ascii=False, indent=2), 'utf8')
        wx.CallLater(300, core.triggerNVDAExit)
