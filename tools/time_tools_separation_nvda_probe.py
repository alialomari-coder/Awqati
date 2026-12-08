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
        if hasattr(self, 'state') and self.state.window:
            self.state.window.EndModal(wx.ID_CANCEL)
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

    def close_window(self):
        self.state.window.EndModal(wx.ID_CANCEL)

    def scenarios(self):
        draft = self.state.runtime.settings.open_draft()
        original = self.state.runtime.settings.runtime_settings.clock.automatic_alert_enabled
        draft.settings.clock.automatic_alert_enabled = not original
        timer_id = None
        for identity in ('alarms', 'timers', 'stopwatch', 'world_clock'):
            self.open(identity)
            yield 250
            window = self.state.window
            self.require(window and window.IsModal(), identity + ': independent modal host')
            self.require(window.host.state.selected == identity, identity + ': correct page')
            self.require(wx.Window.FindFocus() is window.host.choice, identity + ': selector focused')
            view = window.host.views[identity]
            self.require(view.IsShown(), identity + ': visible controls')
            # Exercise real wx keyboard navigation without synthesizing global keys.
            window.host.choice.Navigate()
            yield 80
            focus = wx.Window.FindFocus()
            self.require(focus and focus is not window.host.choice, identity + ': forward keyboard traversal')
            if identity == 'alarms':
                alarms = self.module('domain.personal_alarms')
                alarm = alarms.PersonalAlarm.create('Separation alarm', 23, 59, tuple(range(7)), enabled=False)
                view.change(lambda: self.state.runtime.alarms.put(alarm))
                view.refresh(alarm.alarm_id)
                self.require(view.selected().alarm_id == alarm.alarm_id, 'alarm saved and selected')
                view.toggle()
                self.require(self.state.runtime.alarms.alarms[alarm.alarm_id].enabled, 'alarm toggle preserved')
                view.enable_all(False)
            elif identity == 'timers':
                editor_cls = self.module('nvda_adapter.countdown_dialog').TimerEditor
                def save_timer():
                    editor = next(w for w in wx.GetTopLevelWindows() if isinstance(w, editor_cls))
                    self.state.request('world_clock')
                    self.require(self.state.selected == 'timers', 'modal editor prevents switching underlying tool')
                    editor.name.SetValue('Separation timer')
                    editor.minutes.SetValue(2); editor.seconds.SetValue(0)
                    editor.saved.SetValue(True)
                    editor.accept(False)
                wx.CallLater(100, save_timer)
                view.edit()
                timer_id = self.state.countdowns.selected
                self.require(timer_id in self.state.countdowns.service.definitions, 'timer editor saved through independent view')
                self.state.countdowns.change('start', timer_id)
            elif identity == 'stopwatch':
                self.require(not hasattr(view, 'mode'), 'stopwatch operation has no duplicate preferences')
                self.state.stopwatch.toggle()
                self.state.stopwatch.lap()
                self.require(len(self.state.stopwatch.watch.laps) == 1, 'lap created through shared controller')
                self.elapsed = self.state.stopwatch.watch.elapsed_ns()
            else:
                self.require(not hasattr(view, 'automatic'), 'world clock operation has no duplicate policy')
                city = self.state.world_clock.service.catalog.search('London')[0]
                self.state.world_clock.add(city)
                self.require(len(self.state.world_clock.service.rows) == 1, 'city added and persisted')
                self.state.world_clock.service.edit_names(city.city_id, self.state.world_clock.language(), 'Test city', 'Test country')
                self.state.world_clock.refresh(city.city_id)
            self.close_window()
            yield 200
            self.require(self.state.window is None, identity + ': host released on close')
            self.require(all(c.dialog is None for c in self.services[1:]), identity + ': UI references detached')
            self.require(self.services == (self.state.runtime, self.state.countdowns, self.state.stopwatch, self.state.world_clock), identity + ': controllers reused')
        self.require(self.state.stopwatch.watch.elapsed_ns() > self.elapsed, 'stopwatch continues after host closed')
        self.require(self.state.countdowns.service.rows[timer_id]['state'] == 'running', 'timer continues after host closed')
        self.require(self.state.runtime.settings.runtime_settings.clock.automatic_alert_enabled == original, 'opening tools did not apply settings draft')
        draft.discard()
        self.require(timer_id in self.state.countdowns.service.definitions, 'settings discard did not undo saved timer')
        # Open real settings panel; build clock section, then invoke independent
        # operations while its general settings draft remains uncommitted.
        panel_cls = self.module('nvda_adapter.settings_panel').AwqatiSettingsPanel
        panel = panel_cls(self.frame)
        section = self.module('nvda_adapter.settings_sections').SettingsSection
        panel._section = section.CLOCK; panel._render_section()
        self.require(not hasattr(panel, '_time_tools'), 'settings contains no operational host')
        prefs_cls = self.module('nvda_adapter.time_tool_preferences').TimeToolPreferences
        prefs = next(c for c in panel._section_panel.GetChildren() if isinstance(c, prefs_cls))
        panel._draft.settings.clock.automatic_alert_enabled = not original
        for mode in range(4):
            prefs.mode.SetSelection(mode); prefs.change_mode(None)
            self.require(self.state.stopwatch.mode == mode, 'confirmation mode ' + str(mode) + ' saved')
        for action in ('start', 'pause', 'resume', 'lap', 'reset'):
            self.state.stopwatch.preview(action)
            yield 80
            self.state.stopwatch.cancel_feedback()
        prefs.automatic.SetValue(False)
        event = wx.CommandEvent(wx.EVT_CHECKBOX.typeId, prefs.automatic.GetId())
        prefs.automatic.GetEventHandler().ProcessEvent(event)
        self.require(not self.state.world_clock.policy.enabled and self.state.world_clock.auto_job is None, 'saved policy applies with tool closed')
        self.open('stopwatch')
        yield 150
        self.require(self.state.window.host.views['stopwatch'].control is self.state.stopwatch, 'settings and independent host share controller')
        self.close_window()
        yield 150
        panel.onDiscard(); panel.Destroy()
        yield 100
        self.require(self.state.stopwatch.mode == 3 and len(self.state.stopwatch.watch.laps) == 1, 'settings Cancel preserves preferences and laps')
        self.require(self.state.runtime.settings.runtime_settings.clock.automatic_alert_enabled == original, 'settings Cancel preserves applied clock settings')
        self.state.world_clock.set_automatic(True)
        auto_job = self.state.world_clock.auto_job
        self.require(auto_job is not None, 'automatic update deadline exists without world-clock window')
        for identity in ('alarms', 'timers', 'stopwatch', 'world_clock'):
            self.open(identity)
            yield 100
            self.require(self.state.window.host.state.selected == identity, identity + ': reopens')
            self.close_window()
            yield 100
            self.require(self.state.world_clock.auto_job is auto_job, identity + ': no duplicate update deadline')
        self.state.world_clock.set_automatic(False)
        import inputCore
        import keyboardHandler
        import scriptHandler
        modifier = keyboardHandler.getNVDAModifierKeys()[0]
        for code, extra, name, identity in ((0x77, (0x12, False), 'personalAlarms', 'alarms'),
                (ord('Y'), (0x12, False), 'countdownWindow', 'timers'),
                (ord('J'), (0x11, False), 'stopwatchWindow', 'stopwatch')):
            gesture = keyboardHandler.KeyboardInputGesture([modifier, extra], code, 0, False)
            self.require(scriptHandler.findScript(gesture) == getattr(self.plugin, 'script_' + name), name + ': native gesture resolves')
            inputCore.manager.executeGesture(gesture)
            yield 250
            self.require(self.state.window and self.state.selected == identity, name + ': gesture opens independent tool')
            self.close_window()
            yield 100
        world_gesture = keyboardHandler.KeyboardInputGesture([modifier, (0x11, False)], 0x7b, 0, False)
        self.require(scriptHandler.findScript(world_gesture) == self.plugin.script_worldClock, 'NVDA+Ctrl+F12 still resolves to announcements')
        inputCore.manager.executeGesture(world_gesture)
        yield 150
        self.require(self.state.window is None, 'world-clock announcement does not open a window')
        self.state.stopwatch.toggle()
        self.state.countdowns.change('cancel', timer_id)
        self.plugin.terminate()
        yield 150
        self.require(self.state.closed and self.state.window is None, 'plugin termination closes host state')
        # Compose the same production plugin again, as on plugin reload.
        fresh = type(self.plugin)()
        self.require(fresh._context.time_tools.window is None, 'reload starts with no stale host')
        self.require(timer_id in fresh._countdowns.service.definitions, 'reload retains saved timers')
        self.require(len(fresh._world_clock.service.rows) == 1, 'reload retains cities')
        self.require(fresh._stopwatch.mode == 3, 'reload retains confirmation mode')
        wx.CallAfter(fresh._openTimeTool, 'timers')
        yield 150
        fresh_state = fresh._context.time_tools
        # Terminate while an unsaved editor owns a nested modal loop.
        view = fresh_state.window.host.views['timers']
        wx.CallLater(100, fresh.terminate)
        view.edit()
        yield 200
        self.require(fresh_state.closed and fresh_state.window is None, 'reload shutdown unwinds unsaved nested editor and host')

    def finish(self):
        if self.frame:
            self.frame.Destroy(); self.frame = None
        (self.profile / 'live-result.json').write_text(json.dumps(self.result, ensure_ascii=False, indent=2), 'utf8')
        wx.CallLater(300, core.triggerNVDAExit)
