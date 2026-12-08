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
  import ctypes
  from ctypes import wintypes
  import speech, NVDAObjects.IAccessible, winUser
  alarms=importlib.import_module(self.prefix+'.nvda_adapter.alarm_dialogs')
  timers=importlib.import_module(self.prefix+'.nvda_adapter.countdown_dialog')
  send=ctypes.WinDLL('user32').SendMessageW
  send.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
  send.restype=wintypes.LPARAM
  for timer in (False,True):
   dialog=timers.TimerEditor(None,self.plugin._countdowns) if timer else alarms.AlarmEditor(None,self.plugin._runtime)
   self.host=dialog;dialog.Show();yield 150
   p=dialog.sound_picker if timer else dialog.sound_panel
   yield from self.wait(lambda:len(p.choices)>1)
   p.choice.SetFocus();yield 100
   self.require(wx.Window.FindFocus()==p.choice,'keyboard focus reaches sound list '+str(timer))
   before=p.choice.GetSelection()
   send(p.choice.GetHandle(),0x100,0x28,0)  # WM_KEYDOWN / VK_DOWN, native combo handler.
   send(p.choice.GetHandle(),0x101,0x28,0)
   yield 100
   self.require(p.choice.GetSelection()!=before,'native Down key changes selection '+str(timer))
   self.require(p.selected==p.choices[p.choice.GetSelection()].reference,'native key selection updates draft '+str(timer))
   self.require(not (self.plugin._countdowns.audio if timer else dialog.preview).busy,'native key selection does not autoplay '+str(timer))
   obj=NVDAObjects.IAccessible.getNVDAObjectFromEvent(p.choice.GetHandle(),winUser.OBJID_CLIENT,0)
   self.require(bool(obj.name),'NVDA reads keyboard-focused list name '+str(timer))
   speech.speakObject(obj,reason=__import__('controlTypes').OutputReason.FOCUS)
   p.choice.Navigate(wx.NavigationKeyEvent.IsForward);yield 100
   self.require(wx.Window.FindFocus()==p.add,'forward dialog navigation reaches Add '+str(timer))
   p.add.Navigate(wx.NavigationKeyEvent.IsBackward);yield 100
   self.require(wx.Window.FindFocus()==p.choice,'reverse dialog navigation returns to list '+str(timer))
   audio,stats=self.service(self.plugin._countdowns.audio if timer else dialog.preview)
   event=wx.CommandEvent(wx.EVT_BUTTON.typeId,p.test.GetId());event.SetEventObject(p.test);p.test.GetEventHandler().ProcessEvent(event)
   yield from self.wait(lambda:stats['bytes']>0)
   speech.speakMessage('Awqati isolated speech during sound preview')
   yield 100
   self.require(stats['bytes']>0,'WavePlayer receives data with NVDA speech request '+str(timer))
   event=wx.CommandEvent(wx.EVT_BUTTON.typeId,p.halt.GetId());event.SetEventObject(p.halt);p.halt.GetEventHandler().ProcessEvent(event)
   yield from self.wait(lambda:not audio.busy)
   speech.speakMessage('Awqati isolated speech after stopping preview')
   self.require(not audio.busy,'preview stops and NVDA still accepts speech '+str(timer))
   dialog.Destroy();self.host=None;yield 150
 def finish(self):
  if self.host and not self.host.IsBeingDeleted(): self.host.Close()
  for service in self.services:service.cancel()
  (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
  wx.CallLater(400,core.triggerNVDAExit)

