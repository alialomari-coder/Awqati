"""Official NVDA package lifecycle APIs, synthetic profiles only."""
from pathlib import Path
import json, traceback
import globalPluginHandler,globalVars,addonHandler,core,wx,versionInfo,languageHandler

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__();self.root=Path(globalVars.appArgs.configPath)
        if not self.root.name.startswith('final-lifecycle-'):raise RuntimeError('Synthetic profile required')
        self.command=json.loads((self.root/'command.json').read_text('utf8'))
        self.result=dict(phase=self.command['phase'],version=versionInfo.version,language=languageHandler.getLanguage(),checks=[],passed=False,manual=False)
        wx.CallLater(2500,self.run)
    def require(self,value,label):
        if not value:raise AssertionError(label)
        self.result['checks'].append(label)
    def run(self):
        try:
            import systemUtils
            self.require(systemUtils._getDesktopName().startswith('AwqatiLifecycle_'),'private desktop')
            phase=self.command['phase']
            plugins=[p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin')]
            if phase in ('install','removed-install'):
                self.require(not plugins,'add-on absent before installation')
            else:
                self.require(len(plugins)==1 and plugins[0]._runtime is not None,'one initialized runtime')
                version=addonHandler.getCodeAddon(plugins[0].__class__).manifest['version']
                self.require(version==(self.command.get('baselineVersion','8.2.14-dev20261208.2') if phase=='baseline' else self.command['candidateVersion']),'expected package loaded')
                self.require(json.loads((self.root/'awqati/settings.json').read_text('utf8'))==json.loads((self.root/'settings-before.json').read_text('utf8')),'all persisted settings unchanged')
            if phase in ('baseline','upgraded'):
                existing=next(a for a in addonHandler.getAvailableAddons() if a.name=='awqati')
                existing.requestRemove();self.result['checks'].append('official removal requested')
            if phase in ('install','baseline','removed-install'):
                path=self.command['baseline'] if phase=='install' else self.command['candidate']
                bundle=addonHandler.AddonBundle(path);installed=addonHandler.installAddonBundle(bundle)
                self.require(installed is not None and not bundle._installExceptions,'official AddonBundle installation succeeded')
            self.require((self.root/'awqati/sentinel.txt').read_text('utf8')=='preserve synthetic data','unrelated data preserved')
            self.result['passed']=True
        except Exception:self.result['error']=traceback.format_exc()
        (self.root/('result-'+self.command['phase']+'.json')).write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
        wx.CallLater(300,core.triggerNVDAExit)
