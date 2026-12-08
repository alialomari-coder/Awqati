"""Reuse approved checks with isolated package extraction and new evidence names."""
from pathlib import Path
import sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery-local/sound-unified'

def main():
    code=(ROOT/'tools/run_unified_sound_checks.py').read_text('utf8')
    code=code.replace("names=['test_unified_sounds'", "names=['test_sound_label_display','test_unified_sounds'")
    code=code.replace("label='packaged' if packaged else 'source'", "label='labels-packaged' if packaged else 'labels-source'")
    if '--focus' in sys.argv:
        code=code.replace("names=['test_sound_label_display','test_unified_sounds']", "names=['test_sound_label_display']")
    with tempfile.TemporaryDirectory(prefix='awqati-label-checks-') as tmp:
        if '--package' in sys.argv:
            with zipfile.ZipFile(OUT/'awqati-8.2.14-dev20261208.2.nvda-addon') as archive:archive.extractall(tmp)
        code=code.replace("runtime=OUT/'package/globalPlugins' if packaged else ROOT/'addon/globalPlugins'",
                          'runtime=Path('+repr(str(Path(tmp)/'globalPlugins'))+") if packaged else ROOT/'addon/globalPlugins'")
        exec(compile(code,str(ROOT/'tools/run_unified_sound_checks.py'),'exec'),
             {'__file__':str(ROOT/'tools/run_unified_sound_checks.py'),'__name__':'__main__'})

if __name__=='__main__':main()
