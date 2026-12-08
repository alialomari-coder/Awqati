"""Real WavePlayer probe in an isolated NVDA process, without human listening."""
from pathlib import Path
import importlib,json,time,traceback,sys
import core,globalPluginHandler,globalVars,languageHandler,versionInfo,wx
ROOT=Path(__file__).resolve().parents[0]  # fixtures are supplied by runner.json
class GlobalPlugin(globalPluginHandler.GlobalPlugin):
 def __init__(self):
  super().__init__();self.profile=Path(globalVars.appArgs.configPath)
  if not self.profile.name.startswith('sound-layout-live-'):raise RuntimeError('synthetic profile required')
  self.inputs=json.loads((self.profile/'runner.json').read_text('utf8'))
  self.result=dict(version=versionInfo.version,language=languageHandler.getLanguage(),checks=[],passed=False,humanListening=False)
  self.services=[];self.host=None
  wx.CallLater(2200,lambda:self.guard(self.begin))
 def require(self,value,label):
  if not value:raise AssertionError(label)
  self.result['checks'].append(label)
  (self.profile/'live-progress.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
 def guard(self,fn):
  try:fn()
  except Exception:self.result['error']=traceback.format_exc();self.finish()
 def begin(self):
  import systemUtils
  self.require(systemUtils._getDesktopName().startswith('AwqatiSound_'),'private desktop verified')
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
  from datetime import timedelta
  import wave
  domain=importlib.import_module(self.prefix+'.domain')
  layout=importlib.import_module(self.prefix+'.domain.sound_layout')
  application=importlib.import_module(self.prefix+'.application')
  staging_module=importlib.import_module(self.prefix+'.nvda_adapter.sound_staging')
  source=self.profile/'اختبار تكامل.wav'
  with wave.open(str(source),'wb') as w:
   w.setnchannels(1);w.setsampwidth(1);w.setframerate(8000);w.writeframes(bytes([100])*800)
  files=self.plugin._runtime.audio.files
  staging=staging_module.SoundStagingSession(files.user_data_root,files)
  refs={identity:staging.prepare(source,identity).value for identity in layout.CONTEXTS}
  commit=staging.begin_commit(set(refs.values()),include_all_prepared=True);staging.complete(commit)
  audio,stats=self.service()
  scheduler=application.AlertScheduler(self.plugin._runtime.now)
  errors=[]
  presenter=application.AlertPresenter(scheduler,audio,self.plugin._runtime.speech,
   message_formatter=lambda event,language:event.event_id,on_error=errors.append)
  T=domain.AlertEventType
  for identity,reference in refs.items():
   parts=identity.split('.');metadata={}
   if parts[0]=='prayer':
    metadata['event_name']=parts[1]
    kind={'before_adhan':T.PRAYER_PRE_ALERT,'adhan':T.PRAYER_TIME,'before_iqama':T.IQAMA_PRE_ALERT,'iqama':T.IQAMA_TIME}[parts[2]]
   elif parts[0]=='event':
    metadata['event_name']=parts[1]
    kind={'before':T.PRAYER_PRE_ALERT,'after':T.PRAYER_POST_ALERT}.get(parts[2],{'sunrise':T.SUNRISE,'midnight':T.MIDNIGHT,'last_third':T.LAST_THIRD}[parts[1]])
   elif parts[0]=='reminder':
    if parts[1]=='recurring':kind=T.RECURRING_DHIKR;metadata['dhikr_id']=parts[2]
    else:kind={'morning':T.MORNING_ADHKAR,'evening':T.EVENING_ADHKAR,'friday_hour':T.FRIDAY_HOUR,'daily_wird':T.DAILY_WIRD}[parts[1]]
   else:kind={'time.clock':T.CLOCK,'time.countdown':T.COUNTDOWN,'personal.alarms':T.PERSONAL_ALARM}[identity]
   if kind is T.PERSONAL_ALARM:metadata.update(duration=1,alarm_id='synthetic-dispatch')
   now=self.plugin._runtime.now.now()
   event=domain.AlertEvent('dispatch.'+identity,kind,now,action=domain.AlertAction.SOUND,
    sound_ref=reference,grace_period=timedelta(minutes=1),metadata=metadata,
    reference_at=domain.Instant(now.value+timedelta(minutes=1)))
   self.require(layout.event_context(event)==identity,'event resolves correct sound context '+identity)
   self.require(files.resolve(event).path==files.user_data_root/reference,'event resolves exact selected file '+identity)
   before=stats['bytes']
   self.require(scheduler.schedule(event),'scheduler accepts due synthetic event '+identity)
   self.require(presenter.present_next(now),'presenter starts synthetic event '+identity)
   yield from self.wait(lambda:stats['bytes']>before)
   self.require(stats['bytes']>before,'scheduled real WavePlayer received PCM '+identity)
   presenter.cancel_current();yield from self.wait(lambda:not audio.busy)
   self.require(presenter.current is None and scheduler.current is None,'scheduler lease released '+identity)
  presenter.close();scheduler.shutdown()
  self.require(not errors,'all synthetic dispatches have no presenter error')
  watch=self.plugin._stopwatch
  watch.toggle();self.require(watch.watch.state=='running','real stopwatch starts')
  yield 120
  watch.toggle();self.require(watch.watch.state=='paused','real stopwatch pauses')
  watch.toggle();self.require(watch.watch.state=='running','real stopwatch resumes')
  yield 120
  watch.toggle()
  ticks=importlib.import_module(self.prefix+'.nvda_adapter.ticking_audio')
  ticker=ticks.TickingAudio(files.addon_root,audio._make_player,errors.append,resource_resolver=files.bundled_path)
  for index in (0,1):
   before=stats['bytes'];ticker.play(index)
   yield from self.wait(lambda:stats['bytes']>before)
   self.require(stats['bytes']>before,'real tick PCM '+str(index))
   yield from self.wait(lambda:not ticker.playing)
  ticker.close();self.require(not errors,'operational sounds have no errors')
 def finish(self):
  if self.host and not self.host.IsBeingDeleted(): self.host.Close()
  for service in self.services:service.cancel()
  (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
  wx.CallLater(400,core.triggerNVDAExit)

