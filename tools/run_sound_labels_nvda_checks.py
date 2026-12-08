"""Run the existing isolated native matrix with short-name assertions."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery-local/sound-unified'
code=(ROOT/'tools/run_unified_sound_nvda_checks.py').read_text('utf8')
for old,new in (
    ('awqati-8.2.14-dev20261208.1.nvda-addon','awqati-8.2.14-dev20261208.2.nvda-addon'),
    ('tools/unified_sound_nvda_probe.py','tools/sound_labels_nvda_probe.py'),
    ('native-run.lock','labels-native-run.lock'),
    ('process-before.json','labels-process-before.json'),('process-after.json','labels-process-after.json'),
    ("OUT/f'nvda_","OUT/f'labels_nvda_"),("OUT/f'restart_nvda_","OUT/f'labels_restart_nvda_"),
    ("'nvda_user_state'","'labels_nvda_user_state'"),
):code=code.replace(old,new)
anchor="   shutil.copyfile(ROOT/'tools/sound_labels_nvda_probe.py',scratch/'soundLayoutVerification.py')"
assert code.count(anchor)==1
code=code.replace(anchor,anchor+"\n   shutil.copyfile(ROOT/'tools/unified_sound_nvda_probe.py',scratch/'unifiedSoundBase.txt')")
(OUT/'labels-effective-native-runner.py').write_text(code,'utf8')
exec(compile(code,str(ROOT/'tools/run_unified_sound_nvda_checks.py'),'exec'),
     {'__file__':str(ROOT/'tools/run_sound_labels_nvda_checks.py'),'__name__':'__main__'})
