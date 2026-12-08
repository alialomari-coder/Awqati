"""Only new help lookup/rendering checks; no reinstall or prior acceptance rerun."""
import ctypes
from ctypes import wintypes
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_acceptance822 import ROOT, PACKAGE, EXPECTED, RUNTIME, sha, owner_state
from run_on_this_day_nvda_probe import private_process, nvda_pids

OUT = ROOT / 'reports/acceptance822-remaining'


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = ''
        self.headings = 0
        self.links = 0
    def handle_starttag(self, tag, attrs):
        if tag == 'title': self.in_title = True
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'): self.headings += 1
        if tag == 'a' and dict(attrs).get('href'): self.links += 1
    def handle_endtag(self, tag):
        if tag == 'title': self.in_title = False
    def handle_data(self, data):
        if self.in_title: self.title += data


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert sha(PACKAGE) == EXPECTED
    initial, pids = owner_state(), nvda_pids()
    if not pids: raise RuntimeError('Owner process inventory unavailable; do not start test')
    u = ctypes.WinDLL('user32', use_last_error=True)
    u.CreateDesktopW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    u.CreateDesktopW.restype = wintypes.HANDLE
    u.CloseDesktop.argtypes = [wintypes.HANDLE]
    try:
        for language, accepted in (('ar', 'ar-upgrade'), ('en', 'en-fresh')):
            original = Path(json.loads((ROOT / 'reports/acceptance822-live' / (accepted + '-acceptance.json')).read_text('utf-8'))['profile'])
            profile = Path(tempfile.mkdtemp(prefix='acceptance822-remaining-' + language + '-', dir=ROOT / 'development_baseline'))
            shutil.copytree(original / 'addons/awqati', profile / 'addons/awqati', ignore=shutil.ignore_patterns('__pycache__'))
            # Synthetic data only; disable background weather in this new profile.
            settings = json.loads((original / 'awqati/settings.json').read_text('utf-8'))
            settings['weather']['enabled'] = False
            (profile / 'awqati').mkdir()
            (profile / 'awqati/settings.json').write_text(json.dumps(settings, ensure_ascii=False, indent=2), 'utf-8')
            shutil.copyfile(original / 'awqati/world_clock_updates.json', profile / 'awqati/world_clock_updates.json')
            shutil.copyfile(original / 'nvda.ini', profile / 'nvda.ini')
            scratch = profile / 'scratchpad/globalPlugins'
            scratch.mkdir(parents=True)
            shutil.copyfile(ROOT / 'tools/acceptance822_help_probe.py', scratch / 'remainingHelp.py')
            name = 'AwqatiAcceptance822_Remaining_' + language
            desktop = u.CreateDesktopW(name, None, None, 0, 0x1ff, None)
            if not desktop: raise ctypes.WinError(ctypes.get_last_error())
            try:
                # Same native desktop mechanism already proven in accepted run;
                # probe additionally checks actual desktop before launching Edge.
                logfile = profile / 'remaining.log'
                code = private_process([str(RUNTIME), '--config-path', str(profile), '--log-file', str(logfile), '--debug-logging', '--minimal', '--no-sr-flag'], 'winsta0\\' + name, 60000)
                result = json.loads((profile / 'remaining-result.json').read_text('utf-8'))
                result.update(profile=str(profile), processExitCode=code, packageSha256=sha(PACKAGE))
                dom = profile / 'browser-dom.html'
                if dom.exists():
                    page = Page()
                    page.feed(dom.read_text('utf-8', errors='replace'))
                    result['renderedPage'] = dict(title=page.title, headings=page.headings, links=page.links)
                    result['isolatedBrowserLoadConfirmed'] = result.get('browserExitCode') == 0 and page.headings > 0 and page.links > 0 and 'أوقاتي' in page.title if language == 'ar' else result.get('browserExitCode') == 0 and page.headings > 0 and page.links > 0 and 'Awqati' in page.title
                result['errorHeadersInLog'] = [s for s in logfile.read_text('utf-8', errors='replace').splitlines() if s.startswith('ERROR -')]
                (OUT / (language + '-help.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
                shutil.copyfile(logfile, OUT / (language + '-help.log'))
                print(json.dumps(result, ensure_ascii=False), flush=True)
            finally:
                u.CloseDesktop(desktop)
    finally:
        preservation = dict(personalConfigurationAndAddonUnchanged=initial == owner_state(), ownerNVDAProcessesPreserved=pids <= nvda_pids(),
                            ownerPidsBefore=sorted(pids), ownerPidsAfter=sorted(nvda_pids()), personalFilesChecked=len(initial),
                            activeDesktopNeverSwitched=True, packageUnchanged=sha(PACKAGE) == EXPECTED,
                            previousAcceptanceNotRerun=True, evidenceArchiveUploadAttempted=False)
        (OUT / 'preservation.json').write_text(json.dumps(preservation, indent=2), 'utf-8')
        print(json.dumps(preservation), flush=True)


if __name__ == '__main__': main()
