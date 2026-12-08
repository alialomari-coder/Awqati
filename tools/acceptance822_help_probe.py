"""Remaining-only help lookup and isolated browser rendering evidence.

Does not claim NVDA Browse Mode, actual keys, foreground focus or listening.
"""
import json
from pathlib import Path
import subprocess
import traceback
import addonHandler
import core
import globalPluginHandler
import globalVars
import languageHandler
import systemUtils
import versionInfo
import wx


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.profile = Path(globalVars.appArgs.configPath)
        if not self.profile.name.startswith('acceptance822-remaining-'):
            raise RuntimeError('Remaining-acceptance profile required')
        self.result = dict(nvda=versionInfo.version, language=languageHandler.getLanguage(),
                           nvdaHeadingAndLinkNavigation='not performed', physicalShortcuts='not performed',
                           auditoryAssessment='not performed', weatherMenuKeyboardNavigation='not performed',
                           scope='NVDA help-path resolution and isolated headless Edge loading only')
        self.process = None
        self.ticks = 0
        wx.CallLater(3000, self.start)

    def start(self):
        try:
            desktop = systemUtils._getDesktopName()
            if not desktop.startswith('AwqatiAcceptance822_Remaining_'):
                raise RuntimeError('Private desktop required')
            self.result['desktop'] = desktop
            addon = next(a for a in addonHandler.getAvailableAddons() if a.name == 'awqati')
            path = Path(addon.getDocFilePath())
            expected = Path(addon.path) / 'doc' / self.result['language'].split('_')[0] / 'readme.html'
            self.result['helpPath'] = str(path)
            self.result['nvdaHelpLookupCorrect'] = path.resolve() == expected.resolve() and path.is_file()
            if not self.result['nvdaHelpLookupCorrect']:
                raise RuntimeError('NVDA did not select the expected localized installed help')
            browser = Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
            if not browser.is_file(): raise RuntimeError('Existing Edge runtime unavailable')
            self.dom = self.profile / 'browser-dom.html'
            self.stdout = self.dom.open('wb')
            self.stderr = (self.profile / 'browser-stderr.log').open('wb')
            self.process = subprocess.Popen([str(browser), '--headless=new', '--disable-gpu',
                '--no-first-run', '--no-default-browser-check', '--disable-background-networking',
                '--disable-sync', '--user-data-dir=' + str(self.profile / 'isolated-edge-data'),
                '--dump-dom', path.resolve().as_uri()], stdout=self.stdout, stderr=self.stderr)
            self.result['browserMode'] = 'headless; dedicated user-data-dir; no NVDA virtual buffer or keyboard claim'
            self.poll()
        except Exception:
            self.result['error'] = traceback.format_exc()
            self.finish()

    def poll(self):
        self.ticks += 1
        if self.process.poll() is None:
            if self.ticks < 120:
                wx.CallLater(250, self.poll)
                return
            self.process.terminate()
            self.result['browserTimedOut'] = True
        else:
            self.result['browserExitCode'] = self.process.returncode
        self.stdout.close()
        self.stderr.close()
        self.result['browserDomBytes'] = self.dom.stat().st_size
        self.finish()

    def finish(self):
        (self.profile / 'remaining-result.json').write_text(json.dumps(self.result, ensure_ascii=False, indent=2), 'utf-8')
        wx.CallLater(200, core.triggerNVDAExit)
