"""Rerun bilingual real NVDA checks without rewriting historical evidence."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
candidate='--candidate' in sys.argv
keyboard='--keyboard' in sys.argv
acceptance='--acceptance' in sys.argv
relative='reports/final-review/native'+('-candidate' if candidate else '')+('-keyboard' if keyboard else '')
if acceptance:relative='reports/final-review/acceptance/native'+('-keyboard' if keyboard else '')
OUT=ROOT/relative
OUT.mkdir(parents=True,exist_ok=True)
source='run_sound_keyboard_nvda_checks.py' if keyboard else 'run_unified_sound_nvda_checks.py'
code=(ROOT/'tools'/source).read_text('utf8')
code=code.replace("OUT=ROOT/'delivery-local/sound-unified'", "OUT=ROOT/"+repr(relative))
code=code.replace("OUT=ROOT/'docs/sound_final_task4'", "OUT=ROOT/"+repr(relative))
target='delivery-local/final-review/awqati-8.2.14.nvda-addon' if candidate else 'delivery-local/sound-unified/awqati-8.2.14-dev20261208.2.nvda-addon'
code=code.replace("package=OUT/'awqati-8.2.14-dev20261208.1.nvda-addon'", "package=ROOT/"+repr(target))
code=code.replace("package=OUT/'awqati-8.2.10-dev20261202.1.nvda-addon'", "package=ROOT/"+repr(target))
assert "OUT=ROOT/"+repr(relative) in code and "package=ROOT/"+repr(target) in code
if not keyboard:
    code=code.replace('tools/unified_sound_nvda_probe.py','tools/sound_labels_nvda_probe.py')
    anchor="   shutil.copyfile(ROOT/'tools/sound_labels_nvda_probe.py',scratch/'soundLayoutVerification.py')"
    assert code.count(anchor)==1
    code=code.replace(anchor,anchor+"\n   shutil.copyfile(ROOT/'tools/unified_sound_nvda_probe.py',scratch/'unifiedSoundBase.txt')")
    if acceptance:
        code=code.replace("shutil.copyfile(ROOT/'tools/sound_labels_nvda_probe.py',scratch/'soundLayoutVerification.py')", "shutil.copyfile(ROOT/'tools/acceptance_nvda_probe.py',scratch/'soundLayoutVerification.py')")
        new_anchor="   shutil.copyfile(ROOT/'tools/acceptance_nvda_probe.py',scratch/'soundLayoutVerification.py')"
        assert code.count(new_anchor)==1
        code=code.replace(new_anchor,new_anchor+"\n   shutil.copyfile(ROOT/'tools/sound_labels_nvda_probe.py',scratch/'soundLabelBase.txt')")
exec(compile(code,str(ROOT/'tools/run_unified_sound_nvda_checks.py'),'exec'),{'__file__':str(__file__),'__name__':'__main__'})
