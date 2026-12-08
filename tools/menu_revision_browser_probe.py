"""Read-only NVDA/Edge page inspection on a private desktop and profile."""
import ctypes
import importlib
import json
from pathlib import Path
import subprocess
import time
import traceback

import api
import core
import globalPluginHandler
import globalVars
import languageHandler
import textInfos
import versionInfo
import wx


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.profile = Path(globalVars.appArgs.configPath)
        self.windows = set()
        self.result = dict(version=versionInfo.version, language=languageHandler.getLanguage(),
            passed=False, checks=[], pages=[], humanSpeechBrailleAcceptance=False)
        wx.CallLater(2500, self.start)

    def start(self):
        try:
            import systemUtils
            assert systemUtils._getDesktopName().startswith('AwqatiTimeTools_')
            assert self.profile.name.startswith('time-tools-live-')
            self.plugin = next(p for p in globalPluginHandler.runningPlugins
                if p.__module__.endswith('awqati.nvda_adapter.plugin'))
            self.prefix = self.plugin.__module__.rsplit('.nvda_adapter.', 1)[0]
            mod = lambda name: importlib.import_module(self.prefix+'.'+name)
            from datetime import date
            self.record = mod('infrastructure.on_this_day_wikipedia').parse_document(
                json.loads((self.profile/'fixture.json').read_text('utf8')), date(2026,11,11),
                self.result['language'][:2])
            self.heading = mod('application.on_this_day_presentation').heading
            self.writer = mod('infrastructure.on_this_day_pages').LocalDayPages(
                self.profile/'browser-pages', self.open_browser)
            self.translate = self.plugin._on_this_day.translate
            self.keys = iter(('events','births','deaths','observances'))
            self.next_page()
        except Exception:
            self.fail()

    def open_browser(self, filename):
        # A unique browser profile prevents reuse of the owner's browser session.
        self.path = Path(filename)
        self.process = subprocess.Popen([
            r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            '--user-data-dir='+str(self.profile/'edge-test-profile'),
            '--no-first-run', '--no-default-browser-check', '--disable-background-mode',
            '--disable-sync', '--force-renderer-accessibility', self.path.as_uri()],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def next_page(self):
        try:
            self.key = next(self.keys)
        except StopIteration:
            self.result['passed'] = True
            self.finish()
            return
        try:
            self.expected = self.heading(self.record, self.key, self.translate)
            self.writer.open(self.record,self.key,self.translate)
            self.deadline = time.monotonic()+10
            wx.CallLater(100,self.inspect)
        except Exception:
            self.fail()

    def inspect(self):
        try:
            obj = api.getFocusObject()
            buffer = obj.treeInterceptor if obj else None
            if buffer and buffer.isReady and self.expected in (buffer.rootNVDAObject.name or ''):
                # No selection updates, simulated keys, settings changes or speech hooks.
                first = buffer.makeTextInfo(textInfos.POSITION_FIRST)
                first.expand(textInfos.UNIT_LINE)
                selection = buffer.selection.copy()
                selection.expand(textInfos.UNIT_LINE)
                self.result['pages'].append(dict(key=self.key, title=buffer.rootNVDAObject.name,
                    firstLine=first.text, observedCaretLine=selection.text,
                    observedOffset=getattr(buffer.selection,'_startOffset',None),
                    bufferClass=type(buffer).__module__+'.'+type(buffer).__name__))
                assert self.expected in first.text, (self.key,first.text)
                self.result['checks'].append(self.key+': actual Edge document ready, heading at start')
                hwnd = api.getForegroundObject().windowHandle
                user = ctypes.windll.user32
                user.GetAncestor.argtypes=[ctypes.c_void_p,ctypes.c_uint]
                user.GetAncestor.restype=ctypes.c_void_p
                self.windows.add(user.GetAncestor(hwnd,2))
                wx.CallLater(300,self.next_page)
                return
            if time.monotonic() >= self.deadline:
                raise RuntimeError('Timed out waiting for actual Edge/NVDA document: '+self.key)
            wx.CallLater(100,self.inspect)
        except Exception:
            self.fail()

    def fail(self):
        self.result['error']=traceback.format_exc()
        self.finish()

    def finish(self):
        # Only close windows observed on this private desktop, never owner windows.
        for hwnd in self.windows:
            ctypes.windll.user32.PostMessageW(ctypes.c_void_p(hwnd),0x10,0,0)
        (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
        wx.CallLater(500,core.triggerNVDAExit)
