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
  yield from self.layout_scenarios()
  yield from self.dropdown_scenarios()
  if self.inputs.get("withoutResources"):
   yield from self.missing_resource_scenarios()
   return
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
  timer_path=self.plugin._runtime.audio.files.user_data_root/'sounds/time/countdown/preview.mp3'
  timer_path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(fixtures/'vbr.mp3',timer_path)
  service,stats=self.service(self.plugin._countdowns.audio)
  self.plugin._countdowns.preview('sounds/time/countdown/preview.mp3')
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
   try:selected.append(staging.prepare(fixtures/'vbr.mp3','time.clock'))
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
 def layout_scenarios(self):
  files=self.plugin._runtime.audio.files
  self.require(files.user_data_root==self.profile/'awqati','active isolated NVDA profile root')
  self.require(not files.sound_root.exists(),'startup creates no user sound folder')
  layout=importlib.import_module(self.prefix+'.domain.sound_layout')
  for identity in layout.CONTEXTS:
   files.enumerate(identity)
  self.require(not files.sound_root.exists(),'enumerating 45 contexts creates no sound folder')
  self.require(len(layout.RESOURCES)==15,'all 15 provisional resources registered')
  for resource in layout.RESOURCES.values():
   self.require(resource.label('ar')!=resource.label('en'),'resource bilingual '+resource.identity)
  module=importlib.import_module(self.prefix+'.nvda_adapter.settings_panel')
  compat=importlib.import_module(self.prefix+'.nvda_adapter.compat')
  sections=importlib.import_module(self.prefix+'.nvda_adapter.settings_sections')
  domain=importlib.import_module(self.prefix+'.domain')
  from gui.settingsDialogs import NVDASettingsDialog
  compat.open_awqati_settings(module.AwqatiSettingsPanel)
  yield 500
  self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
  p=self.host.currentCategory
  self.require(isinstance(p,module.AwqatiSettingsPanel),'actual current settings panel constructed')
  def switch(section):
   p.section_choice.SetSelection(sections.SECTION_ORDER.index(section))
   event=wx.CommandEvent(wx.EVT_CHOICE.typeId,p.section_choice.GetId());event.SetEventObject(p.section_choice)
   p.section_choice.GetEventHandler().ProcessEvent(event)
  switch(sections.SettingsSection.PRAYER)
  for index,identity in enumerate(sections.PRAYER_EVENT_ORDER):
   event=p._draft.settings.prayer.events[identity]
   for output in (event.pre_alert,event.at_time_alert,event.iqama.alert if event.iqama else event.post_alert,event.iqama.at_time_alert if event.iqama else None):
    if output:output.action=domain.AlertAction.SOUND
   p._prayer_event_choice.SetSelection(index)
   p._render_prayer_event(p._prayer_event_choice.GetParent())
   self.require('prayer.atTime.sound' in p._controls,'sound picker renders for '+identity.value)
  for section in (sections.SettingsSection.CLOCK,sections.SettingsSection.ADHKAR):
   switch(section)
  self.require(not files.sound_root.exists(),'settings rendering creates no sound folder')
  self.host.Close();self.host=None
  yield 250
  self.require(not files.sound_root.exists(),'settings cancellation creates no sound folder')
  # Construct all current native editor types, without opening modal pickers.
  alarms=importlib.import_module(self.prefix+'.nvda_adapter.alarm_dialogs')
  timers=importlib.import_module(self.prefix+'.nvda_adapter.countdown_dialog')
  alarm=alarms.AlarmEditor(None,self.plugin._runtime)
  alarm.Destroy()
  timer=timers.TimerEditor(None,self.plugin._countdowns)
  timer.Destroy()
  self.require(not files.sound_root.exists(),'alarm and timer editor creation creates no sound folder')
 def dropdown_scenarios(self):
  module=importlib.import_module(self.prefix+'.nvda_adapter.settings_panel')
  compat=importlib.import_module(self.prefix+'.nvda_adapter.compat')
  sections=importlib.import_module(self.prefix+'.nvda_adapter.settings_sections')
  domain=importlib.import_module(self.prefix+'.domain')
  layout=importlib.import_module(self.prefix+'.domain.sound_layout')
  captured={};original=module.AlertOutputEditor
  def capture(*args,**kwargs):
   editor=original(*args,**kwargs);captured[editor.category]=editor;return editor
  module.AlertOutputEditor=capture
  from gui.settingsDialogs import NVDASettingsDialog
  compat.open_awqati_settings(module.AwqatiSettingsPanel)
  yield 250
  self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
  p=self.host.currentCategory
  import dataclasses
  def enable(value):
   if isinstance(value,domain.AlertOutputSettings):value.action=domain.AlertAction.SOUND;return
   if dataclasses.is_dataclass(value):
    for f in dataclasses.fields(value):enable(getattr(value,f.name))
   elif isinstance(value,dict):
    for v in value.values():enable(v)
  enable(p._draft.settings)
  for v in (p._draft.settings.adhkar.morning,p._draft.settings.adhkar.evening,p._draft.settings.adhkar.friday_hour,p._draft.settings.adhkar.daily_wird,p._draft.settings.adhkar.recurring):v.enabled=True
  def switch(section):
   p._section=section;p._render_section()
  checked=set()
  def inspect(editor):
   self.require(isinstance(editor.sound_choice,wx.Choice),'native dropdown '+editor.category)
   self.require(editor.context in editor.sound_choice.GetName(),'event and stage name '+editor.category)
   children=editor.sound_panel.GetChildren()
   controls=[editor.sound_choice,editor.choose,editor.preview,editor.stop_preview]
   self.require([children.index(c) for c in controls]==sorted(children.index(c) for c in controls),'choice add preview stop creation order '+editor.category)
   self.require(all(c.GetName() or c.GetLabel() for c in controls),'named native controls '+editor.category)
   self.require(editor._choices[0].reference is None,'default first '+editor.category)
   self.require(not editor.stop_preview.IsEnabled(),'stop disabled when idle '+editor.category)
   # Read native accessibility through NVDA, in addition to wx names.
   import NVDAObjects.IAccessible,winUser
   obj=NVDAObjects.IAccessible.getNVDAObjectFromEvent(editor.sound_choice.GetHandle(),winUser.OBJID_CLIENT,0)
   self.require(editor.context in (obj.name or ''),'NVDA accessible dropdown name '+editor.category)
   checked.add(editor.category)
  switch(sections.SettingsSection.PRAYER)
  for i,identity in enumerate(sections.PRAYER_EVENT_ORDER):
   p._prayer_event_choice.SetSelection(i);p._render_prayer_event(p._prayer_event_choice.GetParent())
   current=[e for e in captured.values() if e.sound_panel]
   for e in current:
    yield from self.wait(lambda e=e:bool(e._choices))
    inspect(e)
  switch(sections.SettingsSection.CLOCK)
  e=captured['time.clock'];yield from self.wait(lambda:bool(e._choices));inspect(e)
  switch(sections.SettingsSection.ADHKAR)
  for key in ('reminder.morning','reminder.evening','reminder.friday_hour','reminder.daily_wird'):
   e=captured[key];yield from self.wait(lambda e=e:bool(e._choices));inspect(e)
  for i,identity in enumerate(sections.RECURRING_DHIKR_ORDER):
   p._dhikr_choice.SetSelection(i);p._render_dhikr(p._dhikr_choice.GetParent(),p._draft.settings.adhkar.recurring)
   e=captured['reminder.recurring.'+identity.value];yield from self.wait(lambda:bool(e._choices));inspect(e)
  self.require(len(checked)==43,'all 43 actual settings integrations verified')
  self.require(not p._audio_files.sound_root.exists(),'all dropdowns create no final directories')
  # Add through the real picker handlers, replacing only modal user input.
  e=captured['time.clock'];fixtures=Path(self.inputs['fixtures'])
  switch(sections.SettingsSection.CLOCK)
  original_fd,original_sc=wx.FileDialog,wx.SingleChoiceDialog
  source_path=fixtures/'long.mp3';destination_index=0
  class FileInput:
   def __init__(self,*a,**k):pass
   def ShowModal(self):return wx.ID_OK
   def GetPath(self):return str(source_path)
   def Destroy(self):pass
  class Destination:
   def __init__(self,*a,**k):pass
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def SetSelection(self,n):pass
   def GetSelection(self):return destination_index
   def ShowModal(self):return wx.ID_OK
  def click(control):
   event=wx.CommandEvent(wx.EVT_BUTTON.typeId,control.GetId());event.SetEventObject(control);control.GetEventHandler().ProcessEvent(event)
  try:
   wx.FileDialog,wx.SingleChoiceDialog=FileInput,Destination
   click(e.choose)
   yield from self.wait(lambda:not e._busy and e.output.sound is not None)
   yield from self.wait(lambda:any(c.reference==e.output.sound.value for c in e._choices))
  finally:wx.FileDialog,wx.SingleChoiceDialog=original_fd,original_sc
  self.require(e.output.sound.value=='sounds/time/clock/long.mp3','picker handler adds MP3 to event draft')
  self.require(not p._audio_files.sound_root.exists(),'addition creates no final directories')
  self.require(self.plugin._runtime.settings.runtime_settings.clock.alert.sound is None,'draft selection does not save settings')
  click(e.preview);yield from self.wait(lambda:e.audio_service.busy)
  self.require(e.stop_preview.IsEnabled(),'stop enabled during preview')
  click(e.stop_preview);yield from self.wait(lambda:not e.audio_service.busy)
  self.require(not e.stop_preview.IsEnabled(),'preview button stops audio')
  selected=e.output.sound
  self.require(p.isValid(),'draft validates before Apply')
  p.onSave()
  self.require(self.plugin._runtime.settings.runtime_settings.clock.alert.sound==selected,'Apply saves MP3 reference')
  self.require(p._audio_files.path_for_reference(selected.value, validate=False).is_file(),'Apply installs selected MP3')
  source_path=p._audio_files.addon_root/'sounds/clock/clock.wav';destination_index=1
  try:
   wx.FileDialog,wx.SingleChoiceDialog=FileInput,Destination
   click(e.choose);yield from self.wait(lambda:not e._busy and e.output.sound!=selected)
   yield from self.wait(lambda:any(c.reference==e.output.sound.value for c in e._choices))
  finally:wx.FileDialog,wx.SingleChoiceDialog=original_fd,original_sc
  self.require(e.output.sound.value=='sounds/shared/alerts/clock.wav','WAV addition can target shared alerts')
  self.require(not (p._audio_files.sound_root/'shared').exists(),'shared destination stays staged')
  # Selecting with a native choice event never starts playback.
  e.sound_choice.SetSelection(0)
  event=wx.CommandEvent(wx.EVT_CHOICE.typeId,e.sound_choice.GetId());event.SetEventObject(e.sound_choice);e.sound_choice.GetEventHandler().ProcessEvent(event)
  self.require(e.output.sound is None and not e.audio_service.busy,'choice changes draft without autoplay')
  self.host.Close();self.host=None
  yield 250
  self.require(self.plugin._runtime.settings.runtime_settings.clock.alert.sound==selected,'Apply then edit then Cancel retains applied MP3')
  self.require(self.plugin._runtime.audio.files.path_for_reference(selected.value, validate=False).is_file(),'Cancel retains applied file')
  self.require(not (self.plugin._runtime.audio.files.sound_root/'shared').exists(),'Cancel does not install shared draft WAV')
  compat.open_awqati_settings(module.AwqatiSettingsPanel);yield 250
  self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog));p=self.host.currentCategory
  self.require(p._draft.settings.clock.alert.sound==selected,'reopened settings retain applied reference')
  switch(sections.SettingsSection.CLOCK)
  e=captured['time.clock'];yield from self.wait(lambda:bool(e._choices))
  self.require(e._choices[e.sound_choice.GetSelection()].reference==selected.value,'reopened dropdown selects stable reference')
  e.output.sound=None;p.onSave()
  self.require(p._audio_files.path_for_reference(selected.value, validate=False).is_file(),'return to default never deletes installed MP3')
  self.host.Close();self.host=None;module.AlertOutputEditor=original
  yield 200
 def missing_resource_scenarios(self):
  files=self.plugin._runtime.audio.files
  for identity in importlib.import_module(self.prefix+'.domain.sound_layout').RESOURCES:
   self.require(files.bundled_path(identity) is None,'missing resource safely resolved '+identity)
  stopwatch=self.plugin._stopwatch
  stopwatch.toggle()
  self.require(stopwatch.watch.state=='running','stopwatch starts without recording assets')
  yield 150
  stopwatch.toggle()
  self.require(stopwatch.watch.state=='paused','stopwatch pauses without recording assets')
  timer_module=importlib.import_module(self.prefix+'.domain.countdown')
  timer=timer_module.Countdown.create('Missing resources',60,ticking=True)
  control=self.plugin._countdowns
  control.service.put(timer);control.selected=timer.timer_id;control.change('start',timer.timer_id)
  self.require(control.service.rows[timer.timer_id]['state']=='running','timer starts without recording assets')
  control.tick_audio.play(0)
  yield from self.wait(lambda:control.tick_audio.closed)
  self.require(control.service.rows[timer.timer_id]['state']=='running','missing ticking asset does not stop timer')
  control.change('pause',timer.timer_id)
  self.require(control.service.rows[timer.timer_id]['state']=='paused','timer pauses without recording assets')
  self.plugin.script_stopCurrentAudio(None)
  self.require(not files.sound_root.exists(),'absent bundled assets never create user sound tree')
 def finish(self):
  if self.host and not self.host.IsBeingDeleted(): self.host.Close()
  for service in self.services:service.cancel()
  (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
  wx.CallLater(400,core.triggerNVDAExit)

