"""Focused native keyboard messages, wx navigation and NVDA speech regression.

Targets private-desktop HWNDs only; never injects input into the user's desktop.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
probe=(ROOT/'tools/editor_sound_nvda_probe.py').read_text('utf8')
start=probe.index(' def scenarios(self):')
end=probe.index(' def finish(self):')
probe=probe[:start]+''' def scenarios(self):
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
''' +probe[end:]
compile(probe,'sound_keyboard_nvda_probe.py','exec')
(ROOT/'tools/sound_keyboard_nvda_probe.py').write_text(probe,'utf8')
runner=(ROOT/'tools/run_sound_final_nvda_checks.py').read_text('utf8')
runner=runner.replace('sound_final_nvda_probe.py','sound_keyboard_nvda_probe.py')
runner=runner.replace("OUT/f'nvda_", "OUT/f'keyboard_nvda_").replace("'nvda_user_state'","'keyboard_nvda_user_state'")
(ROOT/'tools/run_sound_keyboard_nvda_checks.py').write_text(runner,'utf8')
