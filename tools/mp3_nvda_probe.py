"""Real WavePlayer probe in an isolated NVDA process, without human listening."""
from pathlib import Path
import importlib,json,time,traceback,sys
import core,globalPluginHandler,globalVars,languageHandler,versionInfo,wx
ROOT=Path(__file__).resolve().parents[0]  # fixtures are supplied by runner.json
class GlobalPlugin(globalPluginHandler.GlobalPlugin):
 def __init__(self):
  super().__init__();self.profile=Path(globalVars.appArgs.configPath)
  if not self.profile.name.startswith('mp3-live-'):raise RuntimeError('synthetic profile required')
  self.inputs=json.loads((self.profile/'runner.json').read_text('utf8'))
  self.result=dict(version=versionInfo.version,language=languageHandler.getLanguage(),checks=[],passed=False,humanListening=False)
  self.services=[];self.host=None
  wx.CallLater(2200,lambda:self.guard(self.begin))
 def require(self,value,label):
  if not value:raise AssertionError(label)
  self.result['checks'].append(label)
 def guard(self,fn):
  try:fn()
  except Exception:self.result['error']=traceback.format_exc();self.finish()
 def begin(self):
  import systemUtils
  self.require(systemUtils._getDesktopName().startswith('AwqatiMp3_'),'private desktop verified')
  self.plugin=next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
  self.prefix=self.plugin.__module__.rsplit('.nvda_adapter.',1)[0]
  self.audio=importlib.import_module(self.prefix+'.nvda_adapter.audio_service')
  self.files=importlib.import_module(self.prefix+'.infrastructure.audio_files')
  self.flow=self.scenarios();self.advance()
 def advance(self):
  try:delay=next(self.flow)
  except StopIteration:self.result['passed']=True;self.finish();return
  wx.CallLater(delay,lambda:self.guard(self.advance))
 def wait(self,predicate,seconds=8):
  deadline=time.monotonic()+seconds
  while not predicate():
   if time.monotonic()>=deadline:raise AssertionError('async operation timed out')
   yield 50
 def service(self,service=None):
  service=service or self.audio.AudioService(self.plugin._runtime.audio.files)
  original=service._make_player;stats=dict(bytes=0,stop=0,close=0)
  class Proxy:
   def __init__(p,real):p.real=real
   def feed(p,data):stats['bytes']+=len(data);return p.real.feed(data)
   def idle(p):return p.real.idle()
   def stop(p):stats['stop']+=1;return p.real.stop()
   def close(p):stats['close']+=1;return p.real.close()
  service._make_player=lambda source:Proxy(original(source))
  self.services.append(service);return service,stats
 def scenarios(self):
  import inputCore,keyboardHandler,speech
  script=self.plugin.script_stopCurrentAudio
  self.require(script.__doc__==('إيقاف الصوت الجاري' if languageHandler.getLanguage().startswith('ar') else 'Stop current audio'),'translated command description')
  self.require(script.category==self.plugin.script_openSettings.category,'Awqati gesture category')
  self.require(not getattr(script,'gestures',None),'no default gesture')
  mappings=inputCore.manager.getAllGestureMappings()
  self.require(mappings[script.category][script.__doc__].scriptName=='stopCurrentAudio','command listed in Input Gestures')
  self.require(not mappings[script.category][script.__doc__].gestures,'Input Gestures has no default binding')
  fixtures=Path(self.inputs['fixtures']);wav=Path(self.plugin._runtime.audio.files.addon_root)/'sounds/clock/clock.wav'
  initial_windows={w.GetHandle() for w in wx.GetTopLevelWindows() if w.IsShown()}
  audit=[]
  def audit_hook(name,args):
   if name in ('subprocess.Popen','os.startfile','os.system'):audit.append(name)
  sys.addaudithook(audit_hook)
  for name,path in [('WAV',wav),('CBR',fixtures/'cbr.mp3'),('VBR',fixtures/'vbr.mp3'),('stereo',fixtures/'stereo.MP3')]:
   service,stats=self.service();results=[];started=[];ticks=[]
   timer=wx.Timer();timer.Bind(wx.EVT_TIMER,lambda e:ticks.append(time.monotonic()));timer.Start(30)
   self.require(service.play_path(path,lambda:started.append(True),results.append),name+' accepted')
   yield from self.wait(lambda:bool(results))
   timer.Stop();r=results[0]
   self.require(r.started and r.completed and not r.error and not r.cancelled,name+' actual WavePlayer completed')
   self.require(stats['bytes']>1000 and stats['close']==1,name+' real PCM fed and player closed')
   self.require(len(ticks)>3,name+' main event loop responsive')
  for name,path,preview in [('WAV',wav,False),('MP3',fixtures/'long.mp3',False),('preview',fixtures/'long.mp3',True)]:
   service,stats=self.service();results=[];started=[]
   args=(None,path,lambda:started.append(True),results.append) if preview else (path,lambda:started.append(True),results.append)
   self.require((service.play_preview if preview else service.play_path)(*args),name+' stop test accepted')
   yield from self.wait(lambda:bool(started))
   original_cancel=speech.cancelSpeech;cancelled=[]
   speech.cancelSpeech=lambda *a,**k:cancelled.append(True)
   try:
    gesture=keyboardHandler.KeyboardInputGesture.fromName('f12');gesture.script=script
    start=time.monotonic();inputCore.manager.executeGesture(gesture)
    yield from self.wait(lambda:bool(results),3)
    self.require(not cancelled,name+' input routing did not cancel NVDA speech')
    self.require(gesture.speechEffectWhenExecuted is None,name+' gesture speech cancellation suppressed')
    self.require(time.monotonic()-start<1.5,name+' prompt stop and cleanup')
   finally:speech.cancelSpeech=original_cancel
   self.require(results[0].cancelled and stats['stop']>0 and stats['close']==1,name+' actual player stopped and closed')
   again=[];self.require(service.play_path(fixtures/'cbr.mp3',lambda:None,again.append),name+' restart accepted')
   yield from self.wait(lambda:bool(again));self.require(again[0].completed,name+' restart completed')
  # Exercise the actual timer preview entry point on NVDA's main STA thread.
  import shutil
  timer_path=self.plugin._runtime.audio.files.user_data_root/'sounds/timers/preview.mp3'
  timer_path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(fixtures/'vbr.mp3',timer_path)
  service,stats=self.service(self.plugin._countdowns.audio)
  self.plugin._countdowns.preview('sounds/timers/preview.mp3')
  yield from self.wait(lambda:stats['bytes']>0)
  yield from self.wait(lambda:not service.busy)
  self.require(stats['close']==1,'actual countdown preview decodes MP3 off GUI thread')
  # Generic input route covers braille without requiring a physical display.
  class BrailleProbe(inputCore.InputGesture):
   def _get_identifiers(self):return ['br:awqatiProbe']
   def _get_displayName(self):return 'synthetic braille audio stop'
  gesture=BrailleProbe();gesture.script=script
  self.plugin._preserve_speech_for_audio_stop(gesture)
  self.require(gesture.speechEffectWhenExecuted is None,'braille gesture preserves speech')
  self.plugin.script_stopCurrentAudio(None);self.plugin.script_stopCurrentAudio(None)
  self.require(not audit,'no subprocess or external player launched by audio')
  self.require(initial_windows=={w.GetHandle() for w in wx.GetTopLevelWindows() if w.IsShown()},'no visible playback window')
  # Construct the real native picker; selection itself is not performed manually.
  with wx.FileDialog(None,'audio probe',wildcard='Audio files (*.wav;*.mp3)|*.wav;*.mp3',style=wx.FD_OPEN|wx.FD_FILE_MUST_EXIST) as dialog:
   self.require('*.mp3' in dialog.GetWildcard() and '*.wav' in dialog.GetWildcard(),'native Windows picker accepts both formats')
  # Actual packaged import/storage and persistence in a synthetic profile.
  staging_module=importlib.import_module(self.prefix+'.nvda_adapter.sound_staging')
  domain=importlib.import_module(self.prefix+'.domain');repository=importlib.import_module(self.prefix+'.infrastructure.settings_repository')
  staging=staging_module.SoundStagingSession(self.profile/'storage',self.files.SoundFileService(self.profile/'storage',Path()))
  import threading
  selected=[]
  def import_worker():
   try:selected.append(staging.prepare(fixtures/'vbr.mp3','clock'))
   except Exception as error:selected.append(error)
  threading.Thread(target=import_worker,daemon=True).start()
  yield from self.wait(lambda:bool(selected))
  self.require(isinstance(selected[0],domain.SoundReference),'real staging accepts MP3')
  ref=selected[0];commit=staging.begin_commit({ref.value});staging.complete(commit)
  settings=domain.default_settings();settings.clock.alert.sound=ref
  repo=repository.JsonSettingsRepository(self.profile/'storage/settings.json');repo.save(settings)
  self.require(repo.load().clock.alert.sound==ref,'MP3 selection survives repository reload')
  # Error path uses real Media Foundation and reports without a modal dialog.
  for path in (fixtures/'absent.mp3',self.profile/'bad.mp3'):
   if path.name=='bad.mp3':path.write_bytes(b'not MP3')
   service,_=self.service();result=[]
   service.play_path(path,lambda:None,result.append)
   yield from self.wait(lambda:bool(result))
   self.require(bool(result[0].error) and not result[0].started,'missing/corrupt MP3 safely reports failure')
 def finish(self):
  for service in self.services:service.cancel()
  (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
  wx.CallLater(400,core.triggerNVDAExit)

