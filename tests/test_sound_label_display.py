"""Display-only regression checks against the preserved 8.2.14.1 package."""
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import gettext
import json
import shutil
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'addon/globalPlugins'))
from awqati.domain.sound_layout import CONTEXTS, RESOURCES, RECORDINGS, DEFAULTS, SoundSource
from awqati.infrastructure.audio_files import SoundFileService
from awqati.nvda_adapter.sound_staging import SoundStagingSession
from awqati.nvda_adapter.sound_choices import load_choices, _display_labels

BASE = Path(sys.modules['awqati.nvda_adapter.sound_choices'].__file__).parents[1]
PREVIOUS = ROOT/'delivery-local/sound-unified/awqati-8.2.14-dev20261208.1.nvda-addon'

def translator(language):
    return gettext.translation('nvda', localedir=BASE.parents[1]/'locale', languages=[language], fallback=True).gettext

class SoundLabelDisplayTests(unittest.TestCase):
    def test_every_context_uses_original_names_and_matching_default_in_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = SoundFileService(Path(tmp), BASE)
            staging = SoundStagingSession(Path(tmp), files)
            for language in ('ar','en'):
                _ = translator(language)
                for identity in CONTEXTS:
                    with self.subTest(context=identity, language=language):
                        choices = load_choices(staging, identity, None, language, _)
                        ordered = sorted((r for r in RECORDINGS if identity in r['contexts'] and language in r['languages']),
                                         key=lambda r:(r['order'],r['id']))
                        expected = [(f"builtin:{r['id']}", r['arabic' if language=='ar' else 'english']) for r in ordered]
                        self.assertEqual([(c.reference,c.label) for c in choices[1:]], expected)
                        self.assertTrue(all(count==1 for count in Counter(c.label.casefold() for c in choices).values()))
                        default = DEFAULTS.get(identity,{}).get(language)
                        if default:
                            fixed = next(c for c in choices if c.reference=='builtin:'+default)
                            self.assertEqual(choices[0].label,_('Automatic default — currently: {name}').format(name=fixed.label))
                            self.assertIsNone(choices[0].reference)
                        # A saved choice changes neither names nor order.
                        selected = expected[-1][0] if expected else None
                        self.assertEqual(load_choices(staging,identity,selected,language,_),choices)

    def test_catalog_defaults_contexts_and_metadata_are_unchanged(self):
        with zipfile.ZipFile(PREVIOUS) as archive:
            catalog = json.loads(archive.read('globalPlugins/awqati/data/sound_catalog.json'))
            self.assertEqual(catalog['recordings'],list(RECORDINGS))
            self.assertEqual(catalog['defaults'],DEFAULTS)
            self.assertEqual((BASE/'data/sound_catalog.json').read_bytes(),archive.read('globalPlugins/awqati/data/sound_catalog.json'))
            self.assertEqual((BASE/'domain/sound_layout.py').read_bytes(),archive.read('globalPlugins/awqati/domain/sound_layout.py'))

    def test_basic_words_voice_qualifiers_and_mosque_order_survive(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = SoundStagingSession(Path(tmp),SoundFileService(Path(tmp),BASE))
            for language in ('ar','en'):
                choices=load_choices(stage,'prayer.dhuhr.adhan',None,language,translator(language))
                names=[c.label for c in choices[1:]]
                expected=['المسجد الحرام','المسجد النبوي','المسجد الأقصى'] if language=='ar' else ['Al-Masjid al-Haram','Al-Masjid an-Nabawi','Al-Masjid al-Aqsa']
                self.assertEqual(names[:3],expected)
                self.assertIn('أذان مختار' if language=='ar' else 'Selected Adhan',names)
                self.assertIn('عبد العزيز بن ماجد' if language=='ar' else 'Abd al-Aziz bin Majid',names)
                if language=='ar':
                    self.assertTrue(any('صوت رجالي' in name for name in names))
                    self.assertTrue(any('صوت نسائي' in name for name in names))

    def test_personal_names_are_not_stripped_and_commit_keeps_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);files=SoundFileService(root/'profile',BASE,'en')
            stage=SoundStagingSession(files.user_data_root,files)
            personal=root/'Adhan — Bundled sound.wav'
            shutil.copyfile(BASE/'sounds/timers/tick.wav',personal)
            reference=stage.prepare(personal,'time.clock',language='en')
            before=personal.read_bytes()
            pending=load_choices(stage,'time.clock',reference.value,'en',translator('en'))
            self.assertEqual(next(c.label for c in pending if c.reference==reference.value),personal.name)
            commit=stage.begin_commit([reference.value]);stage.complete(commit)
            reopened=SoundStagingSession(files.user_data_root,SoundFileService(files.user_data_root,BASE,'en'))
            self.assertEqual(load_choices(reopened,'time.clock',reference.value,'en',translator('en')),pending)
            self.assertEqual(personal.read_bytes(),before)
            self.assertEqual(files.path_for_reference(reference.value).read_bytes(),before)

    def test_duplicate_names_use_source_only_when_needed_in_both_languages(self):
        for language,base in (('ar','اسم متكرر'),('en','Repeated name')):
            entries=[SimpleNamespace(reference=str(i),source=kind,label=lambda lang,name=base:name)
                     for i,kind in enumerate((SoundSource.BUNDLED,SoundSource.USER,SoundSource.USER))]
            _=translator(language)
            labels=_display_labels(entries,language,_)
            self.assertEqual(len(set(labels.values())),3)
            self.assertEqual(labels['0'],base+' — '+_('Bundled sound'))
            self.assertEqual(labels['1'],base+' — '+_('This event'))
            self.assertEqual(labels['2'],base+' — '+_('This event')+' 2')
            self.assertEqual(_display_labels(entries,language,_),labels)

    def test_collision_qualifiers_cannot_shadow_another_original_name(self):
        names=['Same','same','Same — Bundled sound','Same — Bundled sound 2']
        entries=[SimpleNamespace(reference=str(i),source=SoundSource.BUNDLED,label=lambda lang,name=name:name)
                 for i,name in enumerate(names)]
        labels=_display_labels(entries,'en',lambda s:s)
        self.assertEqual(len({name.casefold() for name in labels.values()}),4)
        self.assertEqual(labels['2'],names[2]);self.assertEqual(labels['3'],names[3])

    def test_missing_personal_choice_retains_only_necessary_unavailable_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage=SoundStagingSession(Path(tmp),SoundFileService(Path(tmp),BASE))
            for language in ('ar','en'):
                reference=f'sounds/v2/time/clock/{language}/Missing.wav'
                _=translator(language)
                choices=load_choices(stage,'time.clock',reference,language,_)
                selected=next(c for c in choices if c.reference==reference)
                self.assertEqual(selected.label,_('Unavailable: {name}').format(name='Missing.wav'))
                self.assertFalse(selected.available)

if __name__=='__main__':unittest.main()
