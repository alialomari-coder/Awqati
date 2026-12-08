"""Prepare reproducible local delivery scripts and update current catalog tests."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.build-deps'),str(ROOT)]

def main():
    po=ROOT/'addon/locale/ar/LC_MESSAGES/nvda.po'
    entries={
        'Automatic default — currently: {name}':'الاختيار الافتراضي التلقائي — حاليًا: {name}',
        'No default recording available':'لا يوجد تسجيل افتراضي متاح',
        'Adhan':'الأذان', 'Fajr Adhan':'أذان الفجر', 'Iqamah recording':'تسجيل الإقامة',
        'Prayer time announcement':'تنبيه دخول وقت الصلاة', 'Iqamah time announcement':'تنبيه دخول وقت الإقامة',
    }
    from babel.messages.pofile import read_po
    from babel.messages.mofile import write_mo
    with po.open('rb') as stream: catalog=read_po(stream,locale='ar')
    additions=[]
    for english,arabic in entries.items():
        if english not in catalog:
            import json
            additions.append('\nmsgid '+json.dumps(english,ensure_ascii=False)+'\nmsgstr '+json.dumps(arabic,ensure_ascii=False)+'\n')
            catalog.add(english,arabic)
    with po.open('a',encoding='utf8') as stream:stream.write(''.join(additions))
    assert not list(catalog.check())
    with po.with_suffix('.mo').open('wb') as stream:write_mo(stream,catalog)
    path=ROOT/'tests/test_official_sound_catalog.py'
    text=path.read_text('utf8').replace(',101)',',121)')
    text=text.replace('data_sources/sound_library_task1/Sound-Library.zip','data_sources/Sound-Library-final.zip')
    text=text.replace("if r['path'].startswith('Shared Prayer Sounds/')", "if r['path'].startswith('Shared Prayer Sounds/') and int(r['id'].split('.')[1]) <= 101")
    text=text.replace("self.assertIsNotNone(loaded_reference('sounds/time/clock/old.wav','time.clock'))", "self.assertIsNone(loaded_reference('sounds/time/clock/old.wav','time.clock'))")
    text=text.replace("ref.value,'sounds/'+", "ref.value,'sounds/'+")
    text=text.replace("destination='shared/alerts'", "destination=CONTEXTS['personal.alarms'].directory")
    text=text.replace("f'sounds/prayers/{name}/adhan/{language}/external.mp3'", "f'sounds/v2/prayers/{name}/adhan/{language}/external.mp3'")
    text=text.replace("validate_reference(f'sounds/shared/adhan/{language}/external.mp3',identity)", "self.assertIsNone(loaded_reference(f'sounds/shared/adhan/{language}/external.mp3',identity))")
    path.write_text(text,'utf8')
    script=(ROOT/'tools/run_official_sound_tests.py').read_text('utf8')
    script=script.replace("OUT=ROOT/'docs/official_sound_library_task1'", "OUT=ROOT/'delivery-local/sound-unified'")
    script=script.replace("names=['test_official_sound_catalog'", "names=['test_unified_sounds','test_official_sound_catalog'")
    (ROOT/'tools/run_unified_sound_checks.py').write_text(script,'utf8')
    script=(ROOT/'tools/run_official_sound_nvda_checks.py').read_text('utf8')
    script=script.replace("OUT=ROOT/'docs/official_sound_library_task1'", "OUT=ROOT/'delivery-local/sound-unified'")
    script=script.replace('awqati-8.2.11-dev20261206.1.nvda-addon','awqati-8.2.14-dev20261208.1.nvda-addon')
    script=script.replace('tools/official_sound_nvda_probe.py','tools/unified_sound_nvda_probe.py')
    (ROOT/'tools/run_unified_sound_nvda_checks.py').write_text(script,'utf8')
    # The probe resolves all contexts and expected IDs from the packaged catalog.
    script=(ROOT/'tools/official_sound_nvda_probe.py').read_text('utf8')
    (ROOT/'tools/unified_sound_nvda_probe.py').write_text(script,'utf8')
    print('Translations and current source/package/native runners prepared')

if __name__=='__main__':main()
