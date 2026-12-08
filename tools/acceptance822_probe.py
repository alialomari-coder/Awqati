"""Opt-in live acceptance instrumentation; never installed in the product bundle.

Only a dedicated profile on a named noninteractive desktop is accepted.
Speech observers always forward to the real presenter/synth. No provider fixtures.
"""
import hashlib
import importlib
import json
from pathlib import Path
import traceback
import addonHandler
import core
import globalPluginHandler
import globalVars
import inputCore
import keyboardHandler
import languageHandler
import scriptHandler
import speech
import systemUtils
import versionInfo
import wx


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.profile = Path(globalVars.appArgs.configPath)
        if not self.profile.name.startswith('acceptance822-'):
            raise RuntimeError('Dedicated 822 profile required')
        self.result = dict(nvda=versionInfo.version, language=languageHandler.getLanguage(),
                           checks=[], observations=[], speech=[], passed=False,
                           scope='Real NVDA, installer, wx, MSAA, InputManager and live network; programmatic dispatch, no physical keyboard or auditory assessment')
        self.frame = None
        wx.CallLater(3500, lambda: self.guard(self.begin))

    def check(self, ok, label):
        self.result['checks'].append(dict(label=label, passed=bool(ok)))
        self.save()
        return bool(ok)

    def save(self):
        (self.profile / 'live-result.json').write_text(json.dumps(self.result, ensure_ascii=False, indent=2), 'utf-8')

    def guard(self, fn):
        try:
            fn()
        except Exception:
            self.result['error'] = traceback.format_exc()
            self.finish()

    def begin(self):
        if not systemUtils._getDesktopName().startswith('AwqatiAcceptance822_'):
            raise RuntimeError('Private desktop required')
        self.check(True, 'private desktop verified inside NVDA')
        instruction = json.loads((self.profile / 'instruction.json').read_text('utf-8'))
        phase = instruction['phase']
        self.result['phase'] = phase
        addons = [a for a in addonHandler.getAvailableAddons() if a.name == 'awqati']
        if phase == 'install':
            expected = instruction.get('old_version')
            self.check((len(addons) == 1 and addons[0].manifest['version'] == expected) if expected else not addons,
                       'expected baseline add-on before installer')
            if expected:
                self.plugin = next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
                self.check(self.plugin._runtime is not None, '8.2.1 runtime loaded before upgrade')
                self.snapshot('old-runtime.json')
                addons[0].requestRemove()
            bundle = addonHandler.AddonBundle(instruction['package'])
            self.check(bundle.manifest['version'] == '8.2.2', 'installer reads exact 8.2.2 manifest')
            installed = addonHandler.installAddonBundle(bundle)
            self.check(installed is not None and not bundle._installExceptions and installed.isPendingInstall,
                       'real NVDA installer stages bundle without install exceptions')
            self.result['passed'] = all(c['passed'] for c in self.result['checks'])
            self.finish()
            return
        self.plugin = next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
        self.prefix = self.plugin.__module__.rsplit('.nvda_adapter.', 1)[0]
        addon = addons[0]
        self.check(addon.manifest['version'] == '8.2.2' and addon.isRunning and not addon.isPendingInstall,
                   '8.2.2 running after actual process restart')
        inventory = json.loads((self.profile / 'inventory.json').read_text('utf-8'))
        self.check(all(hashlib.sha256((Path(addon.path) / n).read_bytes()).hexdigest() == h for n, h in inventory.items()),
                   'all installed files match approved package')
        self.result['installedFiles'] = len(inventory)
        self.check(Path(importlib.import_module(self.plugin.__module__).__file__).is_relative_to(Path(addon.path)),
                   'plugin loaded from installed archive rather than source tree')
        for name in ('_runtime', '_converter', '_stopwatch', '_countdowns', '_world_clock', '_on_this_day', '_weather'):
            self.check(getattr(self.plugin, name) is not None, 'service initialized: ' + name)
        self.snapshot('new-runtime.json')
        if (self.profile / 'old-runtime.json').exists():
            self.check((self.profile / 'old-runtime.json').read_bytes() == (self.profile / 'new-runtime.json').read_bytes(),
                       'every runtime setting preserved across actual 8.2.1 to 8.2.2 upgrade')
        self.check((self.profile / 'awqati/settings.json').read_bytes() == (self.profile / 'settings-before.json').read_bytes(),
                   'settings file bytes unchanged after install/restart')
        self.weather = self.plugin._weather
        self.wm = importlib.import_module(self.prefix + '.nvda_adapter.weather_control')
        original = self.weather.speak
        def observe(text):
            self.result['speech'].append(dict(source='weather', text=text))
            original(text)
        self.weather.speak = observe
        self.presenter = self.plugin._on_this_day
        original_day = self.presenter.speak
        self.day_speaker = original_day.__self__
        def observe_day(lines):
            self.result['speech'].append(dict(source='history', lines=lines))
            original_day(lines)
        self.presenter.speak = observe_day
        original_message = self.presenter.message
        def observe_message(text):
            self.result['speech'].append(dict(source='history-message', text=text))
            original_message(text)
        self.presenter.message = observe_message
        self.frame = wx.Frame(None, title='Awqati 8.2.2 private acceptance')
        self.opener = wx.Button(self.frame, label='Acceptance return focus')
        self.frame.Show()
        self.opener.SetFocus()
        self.flow = self.scenarios()
        self.advance()

    def snapshot(self, name):
        from dataclasses import asdict
        from enum import Enum
        def convert(v):
            if isinstance(v, Enum): return v.value
            if isinstance(v, dict): return {str(convert(k)): convert(x) for k, x in v.items()}
            if isinstance(v, (tuple, list)): return [convert(x) for x in v]
            return v
        (self.profile / name).write_text(json.dumps(convert(asdict(self.plugin._context.settings.runtime_settings)),
                                                    ensure_ascii=False, sort_keys=True, default=str), 'utf-8')

    def advance(self):
        try:
            delay = next(self.flow)
        except StopIteration:
            self.result['passed'] = all(c['passed'] for c in self.result['checks'])
            self.finish()
            return
        wx.CallLater(delay, lambda: self.guard(self.advance))

    def send(self, letter, script, alt=False):
        modifiers = [keyboardHandler.getNVDAModifierKeys()[0]]
        if alt: modifiers.append((0x12, False))
        gesture = keyboardHandler.KeyboardInputGesture(modifiers, ord(letter), 0, False)
        self.check(scriptHandler.findScript(gesture) == getattr(self.plugin, script), 'InputManager binding ' + script)
        inputCore.manager.executeGesture(gesture)

    def accessible(self, control):
        from NVDAObjects.IAccessible import getNVDAObjectFromEvent
        obj = getNVDAObjectFromEvent(control.GetHandle(), -4, 0)
        info = dict(name=obj.name if obj else None, role=obj.role.name if obj else None)
        self.result['observations'].append(info)
        return info

    def scenarios(self):
        # Wait for an actual provider request, without blocking NVDA's GUI loop.
        for _ in range(60):
            if self.weather.service.cache: break
            yield 250
        self.check(bool(self.weather.service.cache), 'live Open-Meteo weather data obtained')
        items = list(self.weather.weather_menu.GetMenuItems())
        self.result['weatherMenu'] = [i.GetItemLabelText() for i in items]
        self.check(len(items) == 5, 'native Weather submenu contains five commands')
        for index in (0, 1, 2, 4):
            before = len(self.result['speech'])
            event = wx.CommandEvent(wx.wxEVT_MENU, items[index].GetId())
            self.weather.menu.ProcessEvent(event)
            for _ in range(55):
                yield 250
                delivered = self.result['speech'][before:]
                if any(x.get('text') not in ('Please wait', 'يُرجى الانتظار') for x in delivered): break
            self.check(len(self.result['speech']) > before, 'native weather menu command responded: ' + str(index + 1))
        for count, expected in ((1, 'current'), (2, 'today'), (3, 'future')):
            before = len(self.result['speech'])
            scriptHandler.clearLastScript()
            for _ in range(count):
                self.send('W', 'script_weather')
                yield 90
            yield 750
            self.check(self.weather.last_report == expected, 'NVDA+W press count selects ' + expected)
            self.check(len(self.result['speech']) > before, 'NVDA+W result submitted to real speech: ' + expected)
        self.opener.SetFocus()
        event = wx.CommandEvent(wx.wxEVT_MENU, items[3].GetId())
        self.weather.menu.ProcessEvent(event)
        yield 300
        dialog = self.wm.WeatherTextDialog._instance
        self.check(dialog is not None, 'fourth weather menu command opens text window')
        if dialog:
            self.check(bool(dialog.text.GetValue()) and bool(self.accessible(dialog.text)['name']), 'weather report has text and MSAA name')
            self.check(wx.Window.FindFocus() is dialog.text, 'weather report initial focus on text')
            visited = []
            for _ in range(4):
                visited.append(self.accessible(wx.Window.FindFocus()))
                wx.Window.FindFocus().Navigate()
            self.result['weatherTabOrder'] = visited
            self.check(wx.Window.FindFocus() is dialog.text, 'native Tab traversal cycles all four weather controls')
            key = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
            key.SetKeyCode(wx.WXK_ESCAPE)
            dialog.ProcessEvent(key)
            yield 200
            self.check(self.wm.WeatherTextDialog._instance is None, 'Escape event closes weather window')
            self.check(wx.Window.FindFocus() is self.opener, 'closing weather restores opener focus')
        self.send('W', 'script_weatherSettings', alt=True)
        yield 650
        from gui.settingsDialogs import NVDASettingsDialog
        dialogs = [w for w in wx.GetTopLevelWindows() if isinstance(w, NVDASettingsDialog)]
        self.check(len(dialogs) == 1, 'NVDA+Alt+W opens one actual settings dialog')
        if dialogs:
            d = dialogs[0]
            panel = d.currentCategory
            self.check(panel._section.value == 'weather', 'direct shortcut selects Weather settings')
            self.check(bool(self.accessible(panel._section_panel.enabled)['name']), 'weather enable checkbox has MSAA name')
            d.onCancel(wx.CommandEvent())
            yield 200
            # NVDA tracks destroyed dialogs in a WeakKeyDictionary. The probe
            # must release its own Python references before opening another.
            del d, panel
        del dialogs
        import gc
        gc.collect()
        self.send('A', 'script_openSettings', alt=True)
        yield 500
        dialogs = [w for w in wx.GetTopLevelWindows() if isinstance(w, NVDASettingsDialog)]
        self.check(len(dialogs) == 1 and dialogs[0].currentCategory._section.value == 'prayer', 'basic settings shortcut opens Prayer section')
        if dialogs: dialogs[0].onCancel(wx.CommandEvent())
        yield 200
        # Real content commands; do not toggle user preferences.
        for name in ('script_prayerInfo', 'script_timeDateInfo'):
            scriptHandler.clearLastScript()
            getattr(self.plugin, name)(None)
            yield 300
        self.check(bool(self.plugin._content.daily_prayer_times(lambda t: t)), 'prayer information available in live runtime')
        # On This Day uses actual packaged network client, date and language.
        future = self.presenter.service.request(section='events')
        for _ in range(140):
            if future.done(): break
            yield 250
        self.check(future.done(), 'live Wikipedia request completes within acceptance window')
        day = None
        if future.done():
            try:
                day = future.result()
            except Exception as error:
                self.result['observations'].append(dict(wikipediaError=repr(error)))
        self.check(day is not None, 'live Wikipedia daily record obtained')
        if day:
            self.result['historyRecord'] = dict(title=day.title, revision=day.revision, source=day.source_url,
                sections=[dict(key=s.key, entries=len(s.entries), failure=s.failure, detail=s.detail) for s in day.sections])
            # The default command is resolved by its existing identifier; no OS key injection.
            gesture = keyboardHandler.KeyboardInputGesture({(0x2D, True), (0x5B, False)}, 0x7B, 0x58, False)
            self.check(scriptHandler.findScript(gesture) == self.plugin.script_onThisDay, 'On This Day default gesture resolves in InputManager')
            scriptHandler.clearLastScript()
            before = len([s for s in self.result['speech'] if s['source'] == 'history'])
            for _ in range(4):
                inputCore.manager.executeGesture(gesture)
                yield 180
            yield 450
            history = [s for s in self.result['speech'] if s['source'] == 'history'][before:]
            self.check(len(history) == 4, 'four rapid selections submit all four sections to real speech')
            for section in day.sections:
                self.check(not section.failure and bool(section.entries), 'live Wikipedia section readable: ' + section.key)
            self.result['arabicHistoricalSample'] = [e.text for e in day.section('events').entries[:8]]
        speech.cancelSpeech()
        self.check(not self.day_speaker.busy, 'real speech cancellation clears history speaker ownership')
        self.check((self.profile / 'awqati/settings.json').read_bytes() == (self.profile / 'settings-before.json').read_bytes(),
                   'all synthetic saved settings preserved after inspection and Cancel')

    def finish(self):
        try:
            if self.frame: self.frame.Destroy()
            speech.cancelSpeech()
        finally:
            self.save()
            wx.CallLater(300, core.triggerNVDAExit)
