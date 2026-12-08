import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'addon/globalPlugins'))
from awqati.infrastructure.audio_files import validate_audio,open_audio
for n in ('cbr','vbr'):
 p=Path('docs/mp3_audio_trial')/(n+'.mp3')
 print(n,validate_audio(p))
 with open_audio(p) as s:
  data=s.readframes(1000000);print(len(data));s.rewind();print(len(s.readframes(10)))
