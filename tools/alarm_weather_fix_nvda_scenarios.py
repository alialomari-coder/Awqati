"""Additional .5 cases executed in real isolated NVDA processes, ar and en."""
_previous_scenarios = GlobalPlugin.scenarios
_previous_restart = restart_start


def fix_scenarios(self):
    from datetime import datetime, timezone
    from dataclasses import replace
    from types import SimpleNamespace
    import sys
    root = Path((self.profile / 'source-root.txt').read_text('utf8'))
    sys.path.insert(0, str(root / 'tests'))
    from support.weather_fixtures import fixture
    dialogs = self.module('nvda_adapter.alarm_dialogs')
    runtime = self.state.runtime
    language = self.result['language']
    editor = dialogs.AlarmEditor(self.frame, runtime)
    self.require(not editor.repeat.GetValue() and not editor.days.IsShown() and not editor.days_label.IsShown(),
        'new alarm: recurrence unchecked and days hidden')
    self.require(editor.repeat.GetLabel() == ('تكرار التنبيه' if language.startswith('ar') else 'Repeat alarm'),
        'localized repeat checkbox name')
    expected_days = ('أحد', 'اثنين', 'ثلاثاء', 'أربعاء', 'خميس', 'جمعة', 'سبت') if language.startswith('ar') else dialogs.DAY_NAMES
    self.require(tuple(editor.days.GetStrings()) == expected_days, 'localized recurrence day names')
    editor.hour.SetValue('23'); editor.minute.SetValue('58')
    editor.repeat.SetValue(True)
    event = wx.CommandEvent(wx.EVT_CHECKBOX.typeId, editor.repeat.GetId())
    event.SetInt(1)
    editor.repeat.Command(event)
    self.require(editor.days.IsShown() and editor.days_label.IsShown(), 'native checkbox event shows days')
    errors = []
    original_error = editor.error
    editor.error = lambda message, field: errors.append((message, field))
    editor.save()
    self.require(not editor.saved and errors[-1][1] is editor.days, 'repeat without days rejected with correct focus target')
    editor.error = original_error
    editor.days.SetSelection(0); editor.days.SetSelection(3)
    editor.repeat.SetValue(False); editor.visibility()
    self.require(not editor.days.IsShown() and tuple(editor.days.GetSelections()) == (0, 3), 'hiding days retains selections')
    editor.repeat.SetValue(True); editor.visibility()
    self.require(tuple(editor.days.GetSelections()) == (0, 3), 'reactivating days restores selections')
    editor.repeat.SetValue(False); editor.visibility()
    editor.name.SetValue('Saved recurrence choices')
    wx.CallLater(80, editor.save)
    self.require(editor.ShowModal() == wx.ID_OK and editor.saved, 'new one-time alarm saved with remembered days')
    editor.Destroy()
    saved = next(a for a in runtime.alarms.alarms.values() if a.name == 'Saved recurrence choices')
    self.require(saved.weekdays == () and saved.saved_weekdays == (6, 2), 'stored inactive days separate from scheduled days')
    # Reopen, edit and enable recurrence, then disable it again before process restart.
    for enabled in (True, False):
        editor = dialogs.AlarmEditor(self.frame, runtime, saved)
        self.require(tuple(editor.days.GetSelections()) == (0, 3), 'edit restores remembered days')
        editor.repeat.SetValue(enabled); editor.visibility()
        wx.CallLater(80, editor.save)
        self.require(editor.ShowModal() == wx.ID_OK, 'edit saves recurrence ' + str(enabled))
        editor.Destroy()
        saved = runtime.alarms.alarms[saved.alarm_id]
        self.require(saved.weekdays == ((6, 2) if enabled else ()), 'edited recurrence controls actual schedule')
    (self.profile / 'fix-restart-expected.json').write_text(json.dumps(dict(alarm_id=saved.alarm_id)), 'utf8')
    # Exercise all three real production entry points with the real weather service.
    weather = self.plugin._weather
    service = weather.service
    weather.presses.close()
    if weather.timer: weather.timer.Stop(); weather.timer = None
    original_speak = weather.speak
    original_launch, original_clock, original_utcnow = service.launch, service.clock, service.utcnow
    original_fetch = service.provider.fetch
    current = datetime.now(timezone.utc)
    zone = weather.zones.get_timezone('Asia/Riyadh')
    data = self.module('infrastructure.weather_provider').parse_weather(fixture(current, zone), zone)
    settings = self.module('domain.weather').WeatherSettings(enabled=True)
    service.configure(settings, runtime.settings.runtime_settings.location.location)
    service.utcnow = lambda: current
    jobs, messages = [], []
    service.launch = jobs.append
    weather.speak = messages.append
    tick = [10000]
    service.clock = lambda: tick[0]
    cache_class = self.module('application.weather_service').CacheEntry
    error_class = self.module('domain.weather').WeatherError
    panel = self.module('nvda_adapter.weather_settings').WeatherSettingsPanel(self.frame, settings, lambda: runtime.settings.runtime_settings.location, weather)
    self.require(panel.refresh.GetLabel() == ('تحديث الآن' if language.startswith('ar') else 'Refresh now'),
        'existing settings refresh button retained')
    def menu_refresh():
        item = weather.weather_menu.FindItemByPosition(3)
        weather.weather_menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId()))
    for route in ('shortcut', 'settings', 'menu'):
        for fail in (False, True):
            messages.clear(); jobs.clear()
            tick[0] += 1000
            service.blocked = dict(weather=0, air=0)
            service.errors = dict(weather=None, air=None)
            service.last_attempt = dict(weather=float('-inf'), air=float('-inf'))
            service.cache = cache_class(data, tick[0])
            weather.last_report = 'future'
            def fetch(*args):
                if fail: raise error_class('network')
                return data
            service.provider.fetch = fetch
            if route == 'shortcut': self.plugin.script_weatherRefresh(None)
            elif route == 'settings': panel.refresh.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, panel.refresh.GetId()))
            else: menu_refresh()
            yield 220
            self.require(messages == ['يُرجى الانتظار' if language.startswith('ar') else 'Please wait'], route + ': exactly one wait before network completion')
            self.require(len(jobs) == 1, route + ': actual provider fetch requested')
            jobs.pop()()
            yield 150
            expected = weather.tr('تعذر جلب الطقس؛ يرجى المحاولة لاحقًا', 'Weather could not be retrieved; please try later') if fail else weather.formatter().format(data, 'current', weather.location_name(), service.air_data())
            self.require(messages[-1] == expected and len(messages) == 2, route + ': ' + ('failure does not report cached success' if fail else 'success announces current weather instead of previous future report'))
    panel.Destroy()
    service.launch, service.clock, service.utcnow = original_launch, original_clock, original_utcnow
    service.provider.fetch = original_fetch
    weather.speak = original_speak
    # Return weather to the disabled state expected by the inherited regression probe.
    settings.enabled = False
    service.configure(settings, service.location)
    yield from _previous_scenarios(self)


GlobalPlugin.scenarios = fix_scenarios


def restart_start(self):
    try:
        plugin = next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
        self.prefix = plugin.__module__.rsplit('.nvda_adapter.', 1)[0]
        runtime = plugin._context.time_tools.runtime
        expected = json.loads((self.profile / 'fix-restart-expected.json').read_text('utf8'))
        alarm = runtime.alarms.alarms[expected['alarm_id']]
        self.require(alarm.weekdays == () and alarm.saved_weekdays == (6, 2), 'new NVDA process restores disabled recurrence choices')
        dialogs = self.module('nvda_adapter.alarm_dialogs')
        editor = dialogs.AlarmEditor(None, runtime, alarm)
        self.require(not editor.repeat.GetValue() and not editor.days.IsShown() and tuple(editor.days.GetSelections()) == (0, 3), 'new process editor restores hidden selections')
        editor.repeat.SetValue(True); editor.visibility()
        wx.CallLater(80, editor.save)
        self.require(editor.ShowModal() == wx.ID_OK, 'new process re-enables and saves remembered recurrence')
        editor.Destroy()
        self.require(runtime.alarms.alarms[alarm.alarm_id].weekdays == (6, 2), 'new process scheduled days match remembered selections')
    except Exception:
        self.result['error'] = traceback.format_exc()
        self.result['passed'] = False
        (self.profile / 'restart-result.json').write_text(json.dumps(self.result, ensure_ascii=False, indent=2), 'utf8')
        wx.CallLater(300, core.triggerNVDAExit)
        return
    _previous_restart(self)
