"""Appended to the accepted clock probe in isolated synthetic NVDA profiles.

Native command-event integration is not proof of audible speech completion or
foreground restoration after keyboard selection of a real tray popup.
"""
_clock_scenarios = GlobalPlugin.scenarios


def scenarios(self):
    from datetime import datetime, timedelta, timezone
    import sys
    import globalVars
    root = Path((self.profile / 'source-root.txt').read_text('utf8'))
    sys.path.insert(0, str(root / 'tests'))
    from support.weather_fixtures import fixture
    models = self.module('domain')
    alarms = self.module('domain.personal_alarms')
    service_class = self.module('application.personal_alarms').PersonalAlarmService
    repository_class = self.module('infrastructure.alarm_repository').AlarmRepository
    now = models.Instant(datetime(2026, 11, 22, 8, tzinfo=timezone.utc))
    repo = repository_class(self.profile / 'isolated-alarms.json')
    service = service_class(repo, lambda: timezone.utc, lambda: now)
    alarm = alarms.PersonalAlarm.create('منبه تجريبي' if self.result['language'].startswith('ar') else 'Trial alarm', 9, 0, ())
    service.put(alarm)
    due = service.next_run(alarm, now)
    now = models.Instant(due.value + timedelta(minutes=1))
    restarted = service_class(repo, lambda: timezone.utc, lambda: now)
    event = restarted.events(now, include_recent=True)[0]
    self.require(event.scheduled_at == due, 'disk restart preserves one-time deadline inside NVDA')
    restarted.claimed(event)
    self.require(restarted.snooze(now), 'one-time snooze supported')
    restarted.finish(event, 'snoozed')
    restarted = service_class(repo, lambda: timezone.utc, lambda: now)
    event = restarted.events(now)[0]
    self.require(event.metadata['snooze'], 'disk restart preserves one-time snooze')
    restarted.claimed(event)
    restarted.finish(event, 'completed')
    self.require(not restarted.alarms[alarm.alarm_id].enabled and not restarted.events(now, include_recent=True),
                 'one-time alarm retained disabled without replay')
    pending_repo = repository_class(self.profile / 'restart-pending-alarms.json')
    pending_service = service_class(pending_repo, lambda: timezone.utc, lambda: now)
    pending_alarm = alarms.PersonalAlarm.create('Restart pending', 10, 0, ())
    pending_service.put(pending_alarm)
    (self.profile / 'restart-expected.json').write_text(json.dumps(dict(
        alarm_id=pending_alarm.alarm_id, due=pending_service.next_run(pending_alarm, now).value.isoformat())), 'utf8')
    editor_class = self.module('nvda_adapter.alarm_dialogs').AlarmEditor
    editor = editor_class(self.frame, self.state.runtime)
    self.require(not editor.days.GetSelections(), 'new alarm keeps original empty weekday selection')
    editor.hour.SetValue('23'); editor.minute.SetValue('59')
    wx.CallLater(100, editor.save)
    self.require(editor.ShowModal() == wx.ID_OK and editor.saved, 'real editor saves without weekdays')
    editor.Destroy()
    yield 150
    self.opener.SetFocus()
    yield 150
    weather = self.plugin._weather
    control_module = self.module('nvda_adapter.weather_control')
    self.require(control_module.TOOLS_MENU_ENABLED, 'experimental weather menu enabled')
    menu = self.plugin._clock_tools_menu
    self.require(weather.menu_item is not None, 'weather submenu installed automatically at startup')
    weather._install_menu(menu.menu)  # Repeated attachment must be idempotent.
    self.require(menu.menu.GetMenuItemCount() == 2 and menu.tools.GetMenuItemCount() == 4,
                 'candidate weather submenu shares Awqati menu with four clock tools')
    self.require(weather.weather_menu.GetMenuItemCount() == 4, 'four weather menu commands')
    messages = []
    original_speak = weather.speak
    import speech
    from speech.extensions import filter_speechSequence, pre_speechCanceled
    from speech.commands import CallbackCommand
    completed, cancelled = [], []
    pending = [None]
    def record_speak(message):
        messages.append(message)
        pending[0] = message
        original_speak(message)
    def observe(sequence):
        text = pending[0]
        if text and any(isinstance(item, str) and text in item for item in sequence):
            return list(sequence) + [CallbackCommand(lambda: completed.append(text))]
        return sequence
    def cancelled_speech():
        if pending[0] and pending[0] not in completed:
            cancelled.append(pending[0])
    filter_speechSequence.register(observe)
    pre_speechCanceled.register(cancelled_speech)
    weather.speak = record_speak
    def choose(index):
        item = weather.weather_menu.FindItemByPosition(index)
        weather.weather_menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId()))
    focus = wx.Window.FindFocus()
    choose(0)
    self.require(not messages, 'immediate disabled error deferred outside EVT_MENU')
    yield 300
    self.require(len(messages) == 1 and wx.Window.FindFocus() is focus, 'error delivered once without moving focus')
    for _ in range(80):
        if messages[0] in completed:
            break
        yield 100
    self.require(messages[0] in completed, 'immediate error reaches real synthesizer completion callback')
    self.require(messages[0] not in cancelled, 'immediate error speech is not cancelled before completion')
    pending[0] = None
    settings = self.module('domain.weather').WeatherSettings(enabled=True)
    zone = weather.zones.get_timezone('Asia/Riyadh')
    actual_now = datetime.now(timezone.utc)
    data = self.module('infrastructure.weather_provider').parse_weather(fixture(actual_now, zone), zone)
    service = weather.service
    service.settings = settings
    service.location = self.state.runtime.settings.runtime_settings.location.location
    # Populate the real service cache; no network required.
    cache_class = self.module('application.weather_service').CacheEntry
    service.cache = cache_class(data, service.clock())
    old_refresh = service.refresh
    service.refresh = lambda *args: None
    previous_text = None
    for index, report in enumerate(('current', 'today', 'future')):
        before = len(messages)
        choose(index)
        dialog = control_module.WeatherTextDialog._instance
        self.require((dialog is None if previous_text is None else dialog.text.GetValue() == previous_text),
                     'cached text command deferred: ' + report)
        yield 300
        dialog = control_module.WeatherTextDialog._instance
        expected = weather.formatter().menu_text(data, report, weather.location_name(), service.air_data())
        self.require(dialog is not None and dialog.text.GetValue().replace('\r\n', '\n') == expected,
                     'exact requested cached text report: ' + report)
        self.require(dialog.text.GetValue() != previous_text, 'report replaces previous text: ' + report)
        self.require(wx.Window.FindFocus() is dialog.text, 'requested text receives focus: ' + report)
        self.require(len(messages) == before, 'menu report does not use spoken route: ' + report)
        from NVDAObjects.IAccessible import getNVDAObjectFromEvent
        import textInfos
        accessible = getNVDAObjectFromEvent(dialog.text.GetHandle(), -4, 0)
        self.require(accessible is not None, 'native NVDA report object exists: ' + report)
        self.require(accessible.makeTextInfo(textInfos.POSITION_ALL).text.replace('\r\n', '\n') == expected,
                     'NVDA exposes complete report text: ' + report)
        dialog.text.SetSelection(0, dialog.text.GetLastPosition())
        self.require(dialog.text.GetStringSelection().replace('\r\n', '\n') == expected,
                     'entire report selectable for copy: ' + report)
        dialog.text.SetInsertionPoint(0)
        self.require('، ' not in expected and ', ' not in expected, 'independent weather values on separate lines: ' + report)
        dialog.text.Navigate(wx.NavigationKeyEvent.IsForward)
        self.require(wx.Window.FindFocus() is dialog.copy_button, 'Tab reaches Copy report: ' + report)
        dialog.copy_button.Navigate(wx.NavigationKeyEvent.IsBackward)
        self.require(wx.Window.FindFocus() is dialog.text, 'Shift+Tab returns to report: ' + report)
        previous_text = dialog.text.GetValue()
    dialog.Close()
    yield 150
    self.require(wx.Window.FindFocus() is self.opener, 'closing weather restores opener focus')
    service.refresh = old_refresh
    weather.speak = original_speak
    filter_speechSequence.unregister(observe)
    pre_speechCanceled.unregister(cancelled_speech)
    self.result['speechCompletionCallbacks'] = len(completed)
    self.result['nativePopupSpeechAcceptance'] = False
    self.result['weatherVisibleInDelivery'] = True
    yield from _clock_scenarios(self)


GlobalPlugin.scenarios = scenarios


def restart_start(self):
    try:
        plugin = next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
        self.prefix = plugin.__module__.rsplit('.nvda_adapter.', 1)[0]
        service_class = self.module('application.personal_alarms').PersonalAlarmService
        repository_class = self.module('infrastructure.alarm_repository').AlarmRepository
        models = self.module('domain')
        from datetime import datetime, timezone, timedelta
        expected = json.loads((self.profile / 'restart-expected.json').read_text('utf8'))
        due = datetime.fromisoformat(expected['due'])
        now = models.Instant(due - timedelta(minutes=1))
        repo = repository_class(self.profile / 'restart-pending-alarms.json')
        service = service_class(repo, lambda: timezone.utc, lambda: now)
        alarm = service.alarms[expected['alarm_id']]
        self.require(service.next_run(alarm, now).value == due, 'new NVDA process restores exact pending deadline')
        event = service.events(now)[0]
        service.claimed(event); service.finish(event, 'completed')
        self.require(not service.alarms[alarm.alarm_id].enabled, 'new NVDA process retains completed alarm disabled')
        self.result['passed'] = True
    except Exception:
        self.result['error'] = traceback.format_exc()
    (self.profile / 'restart-result.json').write_text(json.dumps(self.result, ensure_ascii=False, indent=2), 'utf8')
    wx.CallLater(300, core.triggerNVDAExit)
