from pathlib import Path
p=Path('tools/mp3_nvda_probe.py');s=p.read_text('utf8')
s=s.replace('def service(self):\n  service=self.audio.AudioService(self.plugin._runtime.audio.files)','def service(self,service=None):\n  service=service or self.audio.AudioService(self.plugin._runtime.audio.files)')
marker='  # Generic input route covers braille without requiring a physical display.'
s=s.replace(marker,'''  # Exercise the actual timer preview entry point on NVDA's main STA thread.
  import shutil
  timer_path=self.plugin._runtime.audio.files.user_data_root/'sounds/timers/preview.mp3'
  timer_path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(fixtures/'vbr.mp3',timer_path)
  service,stats=self.service(self.plugin._countdowns.audio)
  self.plugin._countdowns.preview('sounds/timers/preview.mp3')
  yield from self.wait(lambda:stats['bytes']>0)
  yield from self.wait(lambda:not service.busy)
  self.require(stats['close']==1,'actual countdown preview decodes MP3 off GUI thread')
''' +marker)
p.write_text(s,'utf8')
