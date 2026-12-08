"""Focused native NVDA audio-stop acceptance; synthetic profile only."""
from pathlib import Path
import importlib,json,time,traceback
import core,globalPluginHandler,globalVars,languageHandler,versionInfo,wx

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
 def __init__(self):
  super().__init__();self.profile=Path(globalVars.appArgs.configPath)
  if not self.profile.name.startswith('mp3-live-'):raise RuntimeError('Synthetic profile required')
  self.result=dict(version=versionInfo.version,language=languageHandler.getLanguage(),checks=[],passed=False,humanListening=False,physicalKeyCapture=False)
  self.services=[];self.host=None;self.bound=False
  wx.CallLater(2500,lambda:self.guard(self.begin))
 def require(self,value,label):
  if not value:raise AssertionError(label)
  self.result['checks'].append(label)
 def guard(self,fn):
  try:fn()
  except Exception:self.result['error']=traceback.format_exc();self.finish()
 def begin(self):
  import systemUtils
  self.require(systemUtils._getDesktopName().startswith('AwqatiMp3_'),'isolated desktop')
  self.plugin=next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
  self.prefix=self.plugin.__module__.rsplit('.nvda_adapter.',1)[0]
  self.audio=importlib.import_module(self.prefix+'.nvda_adapter.audio_service')
  self.flow=self.scenarios();self.advance()
 def advance(self):
  try:delay=next(self.flow)
  except StopIteration:self.result['passed']=True;self.finish();return
  wx.CallLater(delay,lambda:self.guard(self.advance))
 def wait(self,predicate,seconds=10):
  deadline=time.monotonic()+seconds
  while not predicate():
   if time.monotonic()>deadline:raise AssertionError('asynchronous operation timed out')
   yield 50
 def service(self):
  service=self.audio.AudioService(self.plugin._runtime.audio.files)
  original=service._make_player;stats=dict(bytes=0,stops=0)
  class Proxy:
   def __init__(p,real):p.real=real
   def feed(p,data):stats['bytes']+=len(data);return p.real.feed(data)
   def idle(p):return p.real.idle()
   def stop(p):stats['stops']+=1;return p.real.stop()
   def close(p):return p.real.close()
  service._make_player=lambda source:Proxy(original(source));self.services.append(service)
  return service,stats
 def scenarios(self):
  import inputCore,keyboardHandler,scriptHandler,speech,gui
  import ctypes
  from ctypes import wintypes
  send=ctypes.WinDLL('user32').SendMessageW
  send.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
  send.restype=wintypes.LPARAM
  def click(button):
   self.require(button.IsEnabled(),'native dialog button enabled: '+button.GetLabel())
   send(button.GetHandle(),0xF5,0,0)
  from gui.inputGestures import InputGesturesDialog
  script=self.plugin.script_stopCurrentAudio
  label='إيقاف الصوت الجاري' if languageHandler.getLanguage().startswith('ar') else 'Stop current audio'
  self.require(script.__doc__==label,'localized command name')
  mapping=inputCore.manager.getAllGestureMappings()[script.category][label]
  self.require(mapping.scriptName=='stopCurrentAudio' and not mapping.gestures,'registered command with no default binding')
  # Open the actual NVDA dialog and inspect the native tree, without foreground takeover.
  self.host=InputGesturesDialog(gui.mainFrame);self.host.Show();yield 200
  self.host.filterCtrl.SetValue(label);yield 200
  def children(w):
   for c in w.GetChildren():yield c;yield from children(c)
  trees=[w for w in children(self.host) if isinstance(w,wx.TreeCtrl)]
  self.result['dialogAttributes']=list(vars(self.host))
  self.require(bool(trees),'Input Gestures dialog has native tree')
  tree=trees[0]
  def walk(item):
   if item.IsOk():
    yield item
    child,cookie=tree.GetFirstChild(item)
    while child.IsOk():
     yield from walk(child);child,cookie=tree.GetNextChild(item,cookie)
  root=tree.GetRootItem()
  item=next((i for i in walk(root) if i!=root and label in tree.GetItemText(i)),None)
  self.require(item is not None,'command visible in Input Gestures dialog')
  tree.SelectItem(item);yield 100
  self.result['selectedCommand']=tree.GetItemText(item)
  # The synthetic profile alone receives this test assignment.
  key='kb:control+shift+f12';module=self.plugin.__module__
  self.key=key;self.module=module
  click(self.host.addButton);yield 100
  self.require(inputCore.manager._captureFunc is not None,'Add button enables native gesture capture')
  captured=keyboardHandler.KeyboardInputGesture.fromName('control+shift+f12')
  captured.normalizedIdentifiers=[key]
  inputCore.manager.executeGesture(captured);yield 200
  self.require(inputCore.manager._captureFunc is None,'gesture captured by dialog')
  click(self.host.FindWindowById(wx.ID_OK));self.host=None;self.bound=True;yield 200
  gesture=keyboardHandler.KeyboardInputGesture.fromName('control+shift+f12')
  self.require(scriptHandler.findScript(gesture)==script,'assigned test shortcut resolves through NVDA')
  snapshot=(self.profile/'awqati/settings.json').read_bytes()
  files=self.plugin._runtime.audio.files
  paths=list((files.addon_root/'sounds/official').rglob('*.mp3'))
  adhan=next(p for p in paths if 'adhan' in str(p).lower())
  # Actual bundled Adhan, actual WavePlayer and the actual gesture dispatcher.
  service,stats=self.service();results=[]
  self.require(service.play_path(adhan,lambda:None,results.append),'bundled Adhan starts')
  yield from self.wait(lambda:stats['bytes']>0)
  old=speech.cancelSpeech;cancelled=[];speech.cancelSpeech=lambda *a,**k:cancelled.append(True)
  try:
   inputCore.manager.executeGesture(gesture)
   yield from self.wait(lambda:bool(results),4)
   self.require(results[0].cancelled and stats['stops']>0,'assigned shortcut stops actual Adhan player')
   self.require(not cancelled,'NVDA speech not cancelled by stop shortcut')
  finally:speech.cancelSpeech=old
  # Same command deliberately includes previews and other Awqati sound services.
  preview,preview_stats=self.service();done=[]
  self.require(preview.play_preview(None,adhan,lambda:None,done.append),'preview starts after stop')
  yield from self.wait(lambda:preview_stats['bytes']>0)
  inputCore.manager.executeGesture(keyboardHandler.KeyboardInputGesture.fromName('control+shift+f12'))
  yield from self.wait(lambda:bool(done),4)
  self.require(done[0].cancelled,'same shortcut stops preview')
  ticking=importlib.import_module(self.prefix+'.nvda_adapter.ticking_audio')
  self.result['tickingClass']=ticking.TickingAudio.__name__
  # Outside services are untouched: NVDA speech above, no global/system stop calls.
  self.require((self.profile/'awqati/settings.json').read_bytes()==snapshot,'persisted settings unchanged')
  later=[];service.play_path(files.addon_root/'sounds/timers/tick.wav',lambda:None,later.append)
  yield from self.wait(lambda:bool(later))
  self.require(later[0].completed,'subsequent playback still works')
  self.host=InputGesturesDialog(gui.mainFrame);self.host.Show();yield 100
  self.host.filterCtrl.SetValue(label);yield 100
  tree=self.host.tree;tree.Expand(tree.GetItemByIndex((0,)))
  tree.Expand(tree.GetItemByIndex((0,0)));tree.SelectItem(tree.GetItemByIndex((0,0,0)));yield 100
  click(self.host.removeButton);yield 100
  click(self.host.FindWindowById(wx.ID_OK));self.host=None;self.bound=False;yield 200
  self.require(scriptHandler.findScript(keyboardHandler.KeyboardInputGesture.fromName('control+shift+f12'))!=script,'test shortcut removed')
  self.require(not inputCore.manager.getAllGestureMappings()[script.category][label].gestures,'command unassigned again')
  script(None);script(None);self.result['idleCommandSafe']=True
 def finish(self):
  if self.bound:
   import inputCore
   inputCore.manager.userGestureMap.remove(self.key,self.module,'GlobalPlugin','stopCurrentAudio')
   inputCore.manager.userGestureMap.save();self.bound=False
  if self.host:self.host.Destroy()
  for service in self.services:service.cancel()
  (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
  wx.CallLater(300,core.triggerNVDAExit)
