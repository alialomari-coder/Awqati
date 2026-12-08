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
  yield from self.editor_scenarios()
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
 def editor_scenarios(self):
  from dataclasses import replace
  import shutil,wave
  runtime=self.plugin._runtime;control=self.plugin._countdowns
  alarms=importlib.import_module(self.prefix+'.nvda_adapter.alarm_dialogs')
  timers=importlib.import_module(self.prefix+'.nvda_adapter.countdown_dialog')
  domain=importlib.import_module(self.prefix+'.domain')
  layout=importlib.import_module(self.prefix+'.domain.sound_layout')
  def click(button):
   event=wx.CommandEvent(wx.EVT_BUTTON.typeId,button.GetId());event.SetEventObject(button);button.GetEventHandler().ProcessEvent(event)
  def choose(picker,reference):
   index=next(i for i,c in enumerate(picker.choices) if c.reference==reference)
   picker.choice.SetSelection(index)
   event=wx.CommandEvent(wx.EVT_CHOICE.typeId,picker.choice.GetId());event.SetEventObject(picker.choice);picker.choice.GetEventHandler().ProcessEvent(event)
  source_path=None
  original_fd=wx.FileDialog
  original_message=wx.MessageBox
  messages=[]
  wx.MessageBox=lambda *a,**k:messages.append(a[0]) or wx.OK
  class FileInput:
   def __init__(s,*a,**k):pass
   def __enter__(s):return s
   def __exit__(s,*a):pass
   def ShowModal(s):return wx.ID_OK
   def GetPath(s):return str(source_path)
  wx.FileDialog=FileInput
  try:
   files=runtime.audio.files
   self.require(files.sound_root.exists(),'settings and editors share the same established sound root')
   for timer in (False,True):
    scope='time.countdown' if timer else 'personal.alarms'
    for ext in ('wav','mp3'):
     dialog=timers.TimerEditor(None,control) if timer else alarms.AlarmEditor(None,runtime)
     self.host=dialog;dialog.Show();yield 100
     picker=dialog.sound_picker if timer else dialog.sound_panel
     yield from self.wait(lambda:bool(picker.choices))
     self.require(bool(picker.choice.GetName()),'native choice accessible name '+scope)
     self.require(not any(c.reference and c.reference.startswith('builtin:') for c in picker.choices) if self.inputs['withoutResources'] else any(c.label.startswith(layout.RESOURCES['countdown.finished' if timer else 'alarm.ring'].label(languageHandler.getLanguage())) for c in picker.choices),'translated bundled resource or safe missing resource '+scope)
     refs=[]
     for index,name in enumerate(('تسجيل عربي','second recording','تسجيل طويل '+('long '*10))):
      source_path=self.profile/(name+str(timer)+'.'+ext)
      if ext=='mp3':shutil.copyfile(Path(self.inputs['fixtures'])/'cbr.mp3',source_path)
      else:
       with wave.open(str(source_path),'wb') as f:
        f.setnchannels(1);f.setsampwidth(1);f.setframerate(8000);f.writeframes(bytes([90+index])*1600)
      click(picker.add)
      yield from self.wait(lambda:not picker.busy and picker.selected is not None and picker.selected.endswith(source_path.name))
      yield from self.wait(lambda:any(c.reference==picker.selected for c in picker.choices))
      self.require(wx.Window.FindFocus()==picker.choice,'focus restored after import '+source_path.name)
      refs.append(picker.selected)
     audio=control.audio if timer else dialog.preview
     # Feed the native WavePlayer while recording delivered PCM byte counts.
     audio,stats=self.service(audio)
     choose(picker,refs[1]);yield 100
     self.require(not audio.busy,'arrow selection is silent '+scope+ext)
     click(picker.test)
     yield from self.wait(lambda:stats['bytes']>0)
     click(picker.halt);yield from self.wait(lambda:not audio.busy)
     self.require(stats['bytes']>0,'native preview decodes '+scope+ext)
     dialog.name.SetValue('Trial '+scope+ext)
     if not timer:dialog.hour.SetValue('9');dialog.minute.SetValue('15')
     if timer:
      dialog.saved.SetValue(True)
      original_editor=timers.TimerEditor
      manager=timers.CountdownDialog(None,control)
      timers.TimerEditor=lambda *a,**k:dialog
      wx.CallLater(50,lambda:dialog.accept(False))
      try:manager.edit()
      finally:timers.TimerEditor=original_editor;manager.Destroy()
      first=control.service.definitions[control.selected]
     else:
      wx.CallLater(50,dialog.save);self.require(dialog.ShowModal()==wx.ID_OK,'native alarm OK accepted')
      first=next(a for a in runtime.alarms.alarms.values() if a.name=='Trial '+scope+ext)
      dialog.Destroy()
     self.host=None;yield 150
     self.require(first.sound_ref==refs[1],'selected second reference persisted '+scope+ext)
     self.require(all(files.path_for_reference(r,validate=False).is_file() for r in refs),'all three additions persisted '+scope+ext)
     service=control.service if timer else runtime.alarms
     second=replace(first,**({'timer_id':__import__('uuid').uuid4().hex} if timer else {'alarm_id':'second-'+ext}),name='Second '+ext)
     service.put(second)
     self.require(second.sound_ref==first.sound_ref,'same reference reused '+scope+ext)
     editor=timers.TimerEditor(None,control,first) if timer else alarms.AlarmEditor(None,runtime,first)
     self.host=editor;editor.Show()
     p=editor.sound_picker if timer else editor.sound_panel
     yield from self.wait(lambda:bool(p.choices))
     self.require(p.selected==refs[1] and set(refs)<={c.reference for c in p.choices},'reopened native list retains three and selection '+scope+ext)
     choose(p,refs[2])
     if timer:
      original_editor=timers.TimerEditor;manager=timers.CountdownDialog(None,control)
      timers.TimerEditor=lambda *a,**k:editor;control.selected=first.timer_id
      wx.CallLater(50,lambda:editor.accept(False))
      try:manager.edit(True)
      finally:timers.TimerEditor=original_editor;manager.Destroy()
     else:
      wx.CallLater(50,editor.save);editor.ShowModal();editor.Destroy()
     records=service.definitions if timer else service.alarms
     key='timer_id' if timer else 'alarm_id'
     self.require(records[getattr(first,key)].sound_ref==refs[2] and records[getattr(second,key)].sound_ref==refs[1],'independent saved selections '+scope+ext)
     editor=timers.TimerEditor(None,control,records[getattr(first,key)]) if timer else alarms.AlarmEditor(None,runtime,records[getattr(first,key)])
     self.host=editor;editor.Show();p=editor.sound_picker if timer else editor.sound_panel
     yield from self.wait(lambda:bool(p.choices));choose(p,None)
     source_path=self.profile/('cancel-'+scope+'.'+ext)
     shutil.copyfile(self.profile/('second recording'+str(timer)+'.'+ext),source_path)
     click(p.add);yield from self.wait(lambda:not p.busy and p.selected is not None and p.selected.endswith(source_path.name))
     cancelled=p.selected
     editor.Destroy();self.host=None;yield 200
     self.require(all(files.path_for_reference(r,validate=False).is_file() for r in refs),'cancel preserves saved files '+scope+ext)
     self.require(not files.path_for_reference(cancelled,validate=False).exists(),'cancel leaves no final new file '+scope+ext)
     self.require(records[getattr(first,key)].sound_ref==refs[2],'cancel preserves prior selection '+scope+ext)
   self.require(not messages,'no error dialogs in successful editor scenarios')
   # Start/pause/resume and operational sounds retain their actual control behavior.
   control.selected=first.timer_id;control.change('start',first.timer_id)
   self.require(control.service.rows[first.timer_id]['state']=='running','actual countdown starts')
   control.change('pause',first.timer_id);self.require(control.service.rows[first.timer_id]['state']=='paused','actual countdown pauses')
   control.change('resume',first.timer_id);self.require(control.service.rows[first.timer_id]['state']=='running','actual countdown resumes')
   control.change('cancel',first.timer_id)
   audio,stats=self.service();finished=[]
   audio.play_preview(domain.AlertEventType.COUNTDOWN,Path(self.inputs['fixtures'])/'long.mp3',lambda:None,finished.append,strict=True)
   yield from self.wait(lambda:stats['bytes']>0)
   self.plugin.script_stopCurrentAudio(None);yield from self.wait(lambda:not audio.busy)
   self.require(stats['stop']>0,'existing stop-current-audio command stops preview')
   yield from self.wait(lambda:not (files.user_data_root/'.settings-staging').exists())
   self.require(not (files.user_data_root/'.settings-staging').exists(),'all editor staging cleaned')
  finally:wx.FileDialog=original_fd;wx.MessageBox=original_message
 def finish(self):
  if self.host and not self.host.IsBeingDeleted(): self.host.Close()
  for service in self.services:service.cancel()
  (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
  wx.CallLater(400,core.triggerNVDAExit)

