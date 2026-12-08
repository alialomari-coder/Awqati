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
  yield from self.retention_scenarios()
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
 def retention_scenarios(self):
  module=importlib.import_module(self.prefix+'.nvda_adapter.settings_panel')
  compat=importlib.import_module(self.prefix+'.nvda_adapter.compat')
  sections=importlib.import_module(self.prefix+'.nvda_adapter.settings_sections')
  domain=importlib.import_module(self.prefix+'.domain')
  from gui.settingsDialogs import NVDASettingsDialog
  import shutil,wave
  sources=self.profile/'retention-sources';sources.mkdir()
  original_editor=module.AlertOutputEditor;captured={}
  def capture(*a,**k):
   e=original_editor(*a,**k);captured[e.category]=e;return e
  module.AlertOutputEditor=capture
  def click(control):
   self.require(control is not None,'native button exists')
   event=wx.CommandEvent(wx.EVT_BUTTON.typeId,control.GetId());event.SetEventObject(control);control.GetEventHandler().ProcessEvent(event)
  def choose(e,reference):
   e.sound_choice.SetSelection(next(i for i,c in enumerate(e._choices) if c.reference==reference))
   event=wx.CommandEvent(wx.EVT_CHOICE.typeId,e.sound_choice.GetId());event.SetEventObject(e.sound_choice);e.sound_choice.GetEventHandler().ProcessEvent(event)
  def open_settings():
   compat.open_awqati_settings(module.AwqatiSettingsPanel)
  def current():
   self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
   p=self.host.currentCategory;p._draft.settings.clock.alert.action=domain.AlertAction.SOUND
   p._section=sections.SettingsSection.CLOCK;p._render_section();return p,captured['time.clock']
  original_fd,original_sc,original_message=wx.FileDialog,wx.SingleChoiceDialog,wx.MessageBox
  selected_source=None;destination=0;messages=[]
  class FileInput:
   def __init__(self,*a,**k):pass
   def ShowModal(self):return wx.ID_OK
   def GetPath(self):return str(selected_source)
   def Destroy(self):pass
  class Destination:
   def __init__(self,*a,**k):pass
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def SetSelection(self,n):pass
   def GetSelection(self):return destination
   def ShowModal(self):return wx.ID_OK
  def add(e,path,index):
   nonlocal selected_source,destination
   selected_source=path;destination=index
   wx.FileDialog,wx.SingleChoiceDialog=FileInput,Destination
   try:click(e.choose)
   finally:wx.FileDialog,wx.SingleChoiceDialog=original_fd,original_sc
  wx.MessageBox=lambda *a,**k:(messages.append(a[0]),wx.OK)[1]
  try:
   for ext in ('wav','mp3'):
    for shared in (False,True):
     label=ext+('-shared' if shared else '-private');open_settings();yield 300;p,e=current()
     yield from self.wait(lambda:bool(e._choices))
     service,stats=self.service(e.audio_service)
     refs=[]
     for i in range(3):
      source=sources/(label+'-'+str(i+1)+'.'+ext)
      if ext=='wav':
       with wave.open(str(source),'wb') as w:w.setnchannels(1);w.setsampwidth(1);w.setframerate(8000);w.writeframes(bytes([80+i])*1600)
      else:shutil.copyfile(Path(self.inputs['fixtures'])/'cbr.mp3',source)
      add(e,source,1 if shared else 0)
      yield from self.wait(lambda:not e._busy)
      self.require(e.output.sound is not None,label+' added '+str(i+1))
      ref=e.output.sound.value;refs.append(ref)
      yield from self.wait(lambda:any(c.reference==ref for c in e._choices))
      before=stats['bytes'];closed=stats['close'];click(e.preview)
      yield from self.wait(lambda:stats['close']>closed and not service.busy,15)
      self.require(stats['bytes']>before and not service.busy,label+' actual WavePlayer preview '+str(i+1))
     choose(e,refs[1]);self.require(e.output.sound.value==refs[1],label+' second selected')
     self.require(all(not (p._audio_files.user_data_root/ref).exists() for ref in refs),label+' new batch stays staged')
     # Exercise the real NVDA OK button, then reopen a fresh category.
     click(self.host.FindWindowById(wx.ID_OK,self.host));yield 350
     self.require(not messages,label+' OK produced no errors')
     self.host=None;open_settings();yield 300;p,e=current()
     yield from self.wait(lambda:bool(e._choices))
     self.require({*refs}<={c.reference for c in e._choices},label+' all three listed after OK and reopen')
     self.require(e._choices[e.sound_choice.GetSelection()].reference==refs[1],label+' second retained after reopen')
     self.require(all((p._audio_files.user_data_root/ref).is_file() for ref in refs),label+' all three permanently installed')
     choose(e,refs[0]);click(self.host.FindWindowById(wx.ID_APPLY,self.host));yield 150
     self.require(self.plugin._runtime.settings.runtime_settings.clock.alert.sound.value==refs[0],label+' switch and Apply saves first')
     self.require(all((p._audio_files.user_data_root/ref).is_file() for ref in refs),label+' switching keeps all files')
     choose(e,None);click(self.host.FindWindowById(wx.ID_APPLY,self.host));yield 150
     self.require(self.plugin._runtime.settings.runtime_settings.clock.alert.sound is None,label+' default reference saved')
     extra=sources/(label+'-unapplied.'+ext);shutil.copyfile(source,extra)
     add(e,extra,1 if shared else 0);yield from self.wait(lambda:not e._busy)
     extra_ref=e.output.sound.value
     click(self.host.FindWindowById(wx.ID_CANCEL,self.host));self.host=None;yield 300
     root=self.plugin._runtime.audio.files.user_data_root
     self.require(not (root/extra_ref).exists(),label+' Cancel discards only new unapplied addition')
     self.require(all((root/ref).is_file() for ref in refs),label+' Apply then Cancel keeps all previous additions')
     self.require(self.plugin._runtime.settings.runtime_settings.clock.alert.sound is None,label+' Cancel preserves applied default')
     yield from self.wait(lambda:not (root/'.settings-staging').exists())
     self.require(not (root/'.settings-staging').exists(),label+' staging cleaned')
   self.require(not messages,'no error dialogs during all retention scenarios')
   # Existing global stop command also stops previews with this package.
   audio,stats=self.service();started=[];finished=[]
   self.require(audio.play_preview(domain.AlertEventType.CLOCK,Path(self.inputs['fixtures'])/'long.mp3',lambda:started.append(True),finished.append,strict=True),'global stop preview accepted')
   yield from self.wait(lambda:bool(started))
   self.plugin.script_stopCurrentAudio(None)
   yield from self.wait(lambda:bool(finished))
   self.require(finished[0].cancelled and stats['stop']>0,'global stop cancels actual MP3 preview')
  finally:
   wx.FileDialog,wx.SingleChoiceDialog,wx.MessageBox=original_fd,original_sc,original_message
   module.AlertOutputEditor=original_editor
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

