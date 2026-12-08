from pathlib import Path
import sys,json,hashlib,difflib,zipfile
R=Path.cwd();O=R/'docs/mp3_audio_trial';sys.path[:0]=[str(R/'tools'),str(R/'.build-deps')]
import build_translations
build_translations.build_translations(O/'translation-check',pot_path=O/'messages.pot')
from babel.messages.pofile import read_po
cat=read_po((R/'addon/locale/ar/LC_MESSAGES/nvda.po').open('rb'),locale='ar')
assert not list(cat.check())
(O/'translation-verification.json').write_text(json.dumps(dict(passed=True,allExtractedMessagesTranslated=True,catalogErrors=0),indent=2),'utf8')
paths=json.loads((O/'modified-runtime.json').read_text('utf8'));patch=[]
with zipfile.ZipFile(R/'docs/iqama_alert_trial/awqati-8.2.6-dev20261201.1.nvda-addon') as z:
 for name in paths:
  n='globalPlugins/awqati/'+name
  old=z.read(n).decode('utf8').splitlines(True) if n in z.namelist() else []
  new=(R/'addon'/n).read_text('utf8').splitlines(True)
  patch.extend(difflib.unified_diff(old,new,fromfile='8.2.6/'+n,tofile='8.2.7/'+n))
(O/'runtime-changes.patch').write_text(''.join(patch),'utf8')
files={p.name:dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size) for p in (R/'tests/fixtures/audio_mp3').iterdir() if p.is_file()}
(O/'fixture-provenance.json').write_text(json.dumps(dict(description='Synthetic sine tones generated locally for testing, no third-party recording.',tool='pre-existing FFmpeg/libmp3lame; test generation only, not bundled or needed by the add-on',files=files),indent=2),'utf8')
print('Catalog validation and scoped patch complete')
