"""Final-library regressions for classification, migration and stable choices."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import unittest
import shutil

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'addon/globalPlugins'))
from awqati.domain.sound_layout import CONTEXTS, RECORDINGS, RESOURCES, DEFAULTS, loaded_reference
from awqati.infrastructure.audio_files import SoundFileService
from awqati.nvda_adapter.sound_staging import SoundStagingSession
from awqati.nvda_adapter.sound_choices import load_choices
from awqati.domain import default_settings, PrayerEventName, SoundReference
from awqati.infrastructure import JsonSettingsRepository
from awqati.domain import AlertEvent, AlertEventType
from datetime import datetime, timezone
from unittest.mock import patch

BASE=Path(sys.modules['awqati.domain.sound_layout'].__file__).parents[1]

class UnifiedSoundsTests(unittest.TestCase):
    def test_future_default_change_does_not_change_explicit_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            files=SoundFileService(Path(tmp),BASE,'en')
            first,second=CONTEXTS['time.clock'].resources[:2]
            fixed=AlertEvent('fixed',AlertEventType.CLOCK,datetime.now(timezone.utc),sound_ref='builtin:'+first)
            automatic=AlertEvent('auto',AlertEventType.CLOCK,datetime.now(timezone.utc))
            with patch.dict(DEFAULTS['time.clock'],{'en':second}):
                self.assertEqual(files.resolve(fixed).path,files.bundled_path(first))
                self.assertEqual(files.resolve(automatic).path,files.bundled_path(second))

    def test_previous_ids_hashes_and_operational_resources(self):
        previous=json.loads((ROOT/'docs/official_sound_library_task1/sound_catalog.json').read_text('utf8'))
        current={r['id']:r for r in RECORDINGS}
        for old in previous['recordings']:
            for key in ('id','sha256','path','contexts','languages','arabic','english'):
                self.assertEqual(current[old['id']][key],old[key])
        with __import__('zipfile').ZipFile(ROOT/'delivery-local/sound-cleanup/awqati-8.2.13-dev20261207.1.nvda-addon') as archive:
            wavs=[n for n in archive.namelist() if n.endswith('.wav')]
            self.assertEqual(len(wavs),12)
            for n in wavs:self.assertEqual((BASE/Path(n).relative_to('globalPlugins/awqati')).read_bytes(),archive.read(n))
        audio=[p for p in (BASE/'sounds').rglob('*') if p.suffix.lower() in ('.mp3','.wav')]
        self.assertEqual(len(audio),133)
        self.assertTrue(all('official' in p.parts for p in audio if p.suffix=='.mp3'))

    def test_categories_and_names(self):
        groups={name:[r for r in RECORDINGS if r['category']==name] for name in ('adhan','fajr_adhan','iqama','effect')}
        self.assertEqual([len(v) for v in groups.values()],[11,3,3,3])
        for r in groups['adhan']:
            self.assertEqual(r['contexts'],[f'prayer.{p}.adhan' for p in ('dhuhr','asr','maghrib','isha')])
        for r in groups['fajr_adhan']:self.assertEqual(r['contexts'],['prayer.fajr.adhan'])
        for r in groups['iqama']:self.assertEqual(len(r['contexts']),5)
        self.assertEqual({tuple(r['contexts']) for r in groups['effect']},
            {('prayer.fajr.before_adhan',),('prayer.maghrib.before_adhan',),('event.sunrise.at_time',)})
        for r in RECORDINGS:
            self.assertNotIn('عبدالعزيز',r['arabic'])
            self.assertTrue(r['english'].replace('—','-').isascii())
            self.assertNotIn('.mp3',r['arabic'])
        selected=next(r for r in RECORDINGS if r['arabic']=='أذان مختار')
        self.assertEqual(selected['english'],'Selected Adhan')

    def test_all_contexts_default_explicit_order_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            files=SoundFileService(Path(tmp),BASE)
            stage=SoundStagingSession(Path(tmp),files)
            repo=JsonSettingsRepository(Path(tmp)/'settings.json')
            for lang in ('ar','en'):
                for identity,scope in CONTEXTS.items():
                    choices=load_choices(stage,identity,None,lang,lambda s:s)
                    ids=[c.reference for c in choices]
                    self.assertEqual(len(ids),len(set(ids)))
                    preferred=DEFAULTS.get(identity,{}).get(lang)
                    if preferred:
                        self.assertIn(RESOURCES[preferred].label(lang),choices[0].label)
                        self.assertEqual(files.default_for_context(identity,lang,validate=False),files.bundled_path(preferred,validate=False))
                        self.assertIn('builtin:'+preferred,ids)
                    if identity in ('prayer.dhuhr.adhan','prayer.asr.adhan','prayer.maghrib.adhan','prayer.isha.adhan'):
                        rows={r['id']:r for r in RECORDINGS}
                        names=[rows[c.reference[8:]]['arabic'] for c in choices[1:] if c.reference.startswith('builtin:')]
                        self.assertEqual(names[:3],['المسجد الحرام','المسجد النبوي','المسجد الأقصى'])
                # Every recording in each prayer selector survives repository reload.
                for name in ('fajr','dhuhr','asr','maghrib','isha'):
                    for stage_name,field in (('adhan',lambda e:e.at_time_alert),('iqama',lambda e:e.iqama.at_time_alert)):
                        for r in RECORDINGS:
                            if f'prayer.{name}.{stage_name}' not in r['contexts']:continue
                            settings=default_settings()
                            field(settings.prayer.events[PrayerEventName(name)]).sound=SoundReference('builtin:'+r['id'])
                            repo.save(settings)
                            self.assertEqual(field(repo.load().prayer.events[PrayerEventName(name)]).sound.value,'builtin:'+r['id'])

    def test_old_personal_files_untouched_hidden_and_reimportable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            files=SoundFileService(root,BASE,'ar')
            stage=SoundStagingSession(root,files)
            old=root/'sounds/prayers/fajr/iqama/ar/ali_mullah.mp3'
            old.parent.mkdir(parents=True)
            shutil.copyfile(BASE/'sounds/timers/tick.wav',old.with_suffix('.wav'))
            old=old.with_suffix('.wav');digest=hashlib.sha256(old.read_bytes()).hexdigest()
            ref=old.relative_to(root).as_posix()
            self.assertIsNone(loaded_reference(ref,'prayer.fajr.iqama'))
            self.assertNotIn(ref,[c.reference for c in load_choices(stage,'prayer.fajr.iqama',ref,'ar',lambda s:s)])
            settings=default_settings();settings.general.all_automatic_alerts_enabled=False
            repo=JsonSettingsRepository(root/'settings.json');repo.save(settings)
            data=json.loads(repo.path.read_text('utf8')) if hasattr(repo,'path') else json.loads((root/'settings.json').read_text('utf8'))
            data['prayer']['events']['fajr']['iqama']['atTimeAlert']['sound']={'value':ref}
            (root/'settings.json').write_text(json.dumps(data),'utf8')
            restored=repo.load()
            self.assertIsNone(restored.prayer.events[PrayerEventName.FAJR].iqama.at_time_alert.sound)
            self.assertFalse(restored.general.all_automatic_alerts_enabled)
            imported=stage.prepare(old,'prayer.fajr.iqama',language='ar')
            self.assertTrue(imported.value.startswith('sounds/v2/'))
            commit=stage.begin_commit([imported.value]);stage.complete(commit)
            self.assertIn(imported.value,[e.reference for e in files.enumerate('prayer.fajr.iqama')])
            self.assertNotIn(imported.value,[e.reference for e in files.enumerate('prayer.dhuhr.iqama')])
            self.assertEqual(hashlib.sha256(old.read_bytes()).hexdigest(),digest)

if __name__=='__main__':unittest.main()
