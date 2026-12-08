"""Record actual NVDA/eSpeak PCM for two real accessible settings controls."""
import globalPluginHandler,globalVars,wx,core,languageHandler,versionInfo
import json,importlib,inspect,time,wave,ctypes
from pathlib import Path

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__();self.root=Path(globalVars.appArgs.configPath)
        if not self.root.name.startswith('interactive-acceptance-'):raise RuntimeError('Test profile required')
        self.result=dict(passed=False,checks=[],language=languageHandler.getLanguage(),version=versionInfo.version)
        self.records=[];self.last=0;self.started=time.monotonic();self.host=None
        wx.CallLater(2500,self.begin)
    def begin(self):
        try:
            import systemUtils
            if not systemUtils._getDesktopName().startswith('AwqatiInteractive_'):raise RuntimeError('Private desktop required')
            self.plugin=next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
            prefix=self.plugin.__module__.rsplit('.nvda_adapter.',1)[0]
            settings=importlib.import_module(prefix+'.nvda_adapter.settings_panel')
            importlib.import_module(prefix+'.nvda_adapter.compat').open_awqati_settings(settings.AwqatiSettingsPanel)
            wx.CallLater(350,self.capture)
        except Exception:self.fail()
    def capture(self):
        try:
            import nvwave,synthDriverHandler,speech
            from gui.settingsDialogs import NVDASettingsDialog
            self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
            p=self.host.currentCategory
            original=nvwave.WavePlayer;signature=inspect.signature(original.__init__);owner=self
            class CapturePlayer(original):
                def __init__(self,*args,**kwargs):
                    bound=signature.bind(self,*args,**kwargs);bound.apply_defaults()
                    owner.result['format']={k:bound.arguments[k] for k in ('channels','samplesPerSec','bitsPerSample')}
                    super().__init__(*args,**kwargs)
                def feed(self,data,*args,**kwargs):
                    if isinstance(data,(bytes,bytearray)):raw=bytes(data)
                    else:raw=ctypes.string_at(data,kwargs.get('size',args[0] if args else 0))
                    owner.records.append(raw);owner.last=time.monotonic()
                    return super().feed(data,*args,**kwargs)
            nvwave.WavePlayer=CapturePlayer
            if not synthDriverHandler.setSynth('espeak'):raise RuntimeError('eSpeak could not initialize')
            synth=synthDriverHandler.getSynth();language=self.result['language'].split('_')[0]
            voice=next(v.id for v in synth.availableVoices.values() if v.language and v.language.split('_')[0].split('-')[0]==language)
            synth.voice=voice;speech.cancelSpeech();self.result['voice']=voice
            self.result['synthesizer']='NVDA eSpeak';self.records=[];self.last=time.monotonic()
            from speech import extensions
            self.hook=extensions.pre_speech;self.hook.register(self.spoken)
            from NVDAObjects.IAccessible import getNVDAObjectFromEvent
            for c in (p.section_choice,p.all_alerts):
                obj=getNVDAObjectFromEvent(c.GetHandle(),-4,0)
                if obj is None or not obj.name:raise RuntimeError('Unnamed sample control')
                speech.speakObjectProperties(obj,name=True,role=True,states=True,value=True)
                self.result['checks'].append('Actual MSAA object voiced: '+obj.name)
            wx.CallLater(300,self.poll)
        except Exception:self.fail()
    def spoken(self,speechSequence,**kwargs):
        self.result.setdefault('speech',[]).append([item for item in speechSequence if isinstance(item,str)])
    def poll(self):
        try:
            if time.monotonic()-self.started>35:raise TimeoutError('No completed speech PCM')
            if self.records and time.monotonic()-self.last>2:
                fmt=self.result['format'];pcm=b''.join(self.records)
                with wave.open(str(self.root/'speech.wav'),'wb') as output:
                    output.setnchannels(fmt['channels']);output.setsampwidth(fmt['bitsPerSample']//8);output.setframerate(fmt['samplesPerSec']);output.writeframes(pcm)
                self.result.update(passed=True,bytes=len(pcm),seconds=len(pcm)/(fmt['channels']*fmt['samplesPerSec']*fmt['bitsPerSample']//8))
                self.result['checks'].append('Actual synthesizer PCM recorded without replacing the real WavePlayer transport')
                self.finish();return
            wx.CallLater(200,self.poll)
        except Exception:self.fail()
    def fail(self):
        import traceback
        self.result['error']=traceback.format_exc();self.finish()
    def finish(self):
        if getattr(self,'hook',None):self.hook.unregister(self.spoken)
        (self.root/'result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
        if self.host:self.host.Close()
        wx.CallLater(250,core.triggerNVDAExit)
