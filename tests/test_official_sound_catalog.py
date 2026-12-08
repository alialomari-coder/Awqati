"""Approved library invariants, Windows decoder, language and persistence checks."""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
import hashlib
import json
import sys
import tempfile
import unittest
import wave
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'addon/globalPlugins'))
from awqati.domain.sound_layout import CONTEXTS, RESOURCES, RECORDINGS, validate_reference, loaded_reference
from awqati.infrastructure.audio_files import SoundFileService, open_audio, validate_audio
from awqati.nvda_adapter.sound_staging import SoundStagingSession, SoundNameConflict
from awqati.nvda_adapter.sound_choices import load_choices
from awqati.domain import AlertEvent, AlertEventType, default_settings, SoundReference, PrayerEventName
from awqati.infrastructure import JsonSettingsRepository

ADDON = ROOT/'addon/globalPlugins/awqati'

class OfficialCatalogTests(unittest.TestCase):
    def test_archive_exact_bytes_and_unique_ids(self):
        catalog = json.loads((ADDON/'data/sound_catalog.json').read_text('utf8'))
        self.assertEqual(catalog['recordings'], list(RECORDINGS))
        self.assertEqual(len(RECORDINGS),121)
        self.assertEqual(len({r['id'] for r in RECORDINGS}),121)
        self.assertEqual(len({r['path'] for r in RECORDINGS}),121)
        with zipfile.ZipFile(ROOT/'data_sources/Sound-Library-final.zip') as archive:
            names = {n.removeprefix('Sound-Library/') for n in archive.namelist() if n.endswith('.mp3')}
            self.assertEqual(names,{r['path'] for r in RECORDINGS})
            for r in RECORDINGS:
                p = PurePosixPath(r['path'])
                self.assertFalse(p.is_absolute()); self.assertNotIn('..',p.parts)
                data = (ADDON/'sounds/official'/r['path']).read_bytes()
                self.assertEqual(data,archive.read('Sound-Library/'+r['path']))
                self.assertEqual(hashlib.sha256(data).hexdigest(),r['sha256'])
                self.assertTrue(r['contexts'])
                for identity in r['contexts']:
                    self.assertIn(r['id'],CONTEXTS[identity].resources)
                    validate_reference('builtin:'+r['id'],identity)

    def test_all_contexts_languages_and_display_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = SoundFileService(Path(tmp),ADDON)
            staging = SoundStagingSession(Path(tmp),files)
            for identity in CONTEXTS:
                for language in ('ar','en'):
                    choices = load_choices(staging,identity,None,language,lambda s:s)
                    actual = {c.reference for c in choices if c.reference}
                    expected = {'builtin:'+r['id'] for r in RECORDINGS if identity in r['contexts'] and language in r['languages']}
                    self.assertEqual(actual,expected,(identity,language))
                    for r in RECORDINGS:
                        if 'builtin:'+r['id'] not in actual: continue
                        label = RESOURCES[r['id']].label(language)
                        self.assertNotIn('.mp3',label)
                        if language == 'en': self.assertTrue(label.isascii(),label)
                        else: self.assertTrue(any('\u0600'<=c<='\u06ff' for c in label),label)
            self.assertFalse(files.sound_root.exists())

    def test_empty_functional_folders_and_shared_recordings(self):
        catalog = json.loads((ADDON/'data/sound_catalog.json').read_text('utf8'))
        self.assertEqual(len(catalog['folders']),49)
        for row in catalog['folders']:
            recordings = [r for r in RECORDINGS if r['path'].startswith(row['path']+'/')]
            self.assertEqual(row['empty'],not recordings)
        self.assertEqual(CONTEXTS['event.midnight.after'].resources,())
        common = [r for r in RECORDINGS if r['path'].startswith('Shared Prayer Sounds/') and int(r['id'].split('.')[1]) <= 101]
        self.assertTrue(all(len(r['contexts'])==5 for r in common))
        en = [r for r in RECORDINGS if '/Recurring Adhkar/' in r['path'] and '/en/' in r['path']]
        self.assertEqual(len(en),9)
        self.assertTrue(all(r['languages']==['en'] for r in en))

    def test_decode_every_original_mp3_to_end(self):
        for r in RECORDINGS:
            with self.subTest(path=r['path']),open_audio(ADDON/'sounds/official'/r['path']) as stream:
                count = 0
                while data := stream.readframes(8192): count += len(data)
                self.assertGreater(count,0)
            if 'time.countdown' in r['contexts']:
                validate_audio(ADDON/'sounds/official'/r['path'],max_seconds=30)

    def test_personal_languages_conflicts_commit_cancel_and_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'mine.wav'
            def write(value):
                with wave.open(str(source),'wb') as stream:
                    stream.setnchannels(1);stream.setsampwidth(1);stream.setframerate(8000);stream.writeframes(bytes([value])*800)
            write(128)
            files = SoundFileService(root/'profile/awqati',ADDON)
            for identity in CONTEXTS:
                for language in ('ar','en'):
                    target = files.directory(identity,language,create=True)
                    self.assertEqual(target,files.sound_root/CONTEXTS[identity].directory/language)
                    stage = SoundStagingSession(files.user_data_root,files)
                    ref = stage.prepare(source,identity,language=language)
                    self.assertEqual(ref.value,'sounds/'+CONTEXTS[identity].directory+'/'+language+'/mine.wav')
                    commit = stage.begin_commit([ref.value]);stage.complete(commit)
                    self.assertEqual(files.path_for_reference(ref.value).read_bytes(),source.read_bytes())
                    reopened = SoundFileService(files.user_data_root,ADDON,language)
                    self.assertIn(ref.value,{r.reference for r in reopened.enumerate(identity)})
            stage = SoundStagingSession(files.user_data_root,files)
            write(129)
            with self.assertRaises(SoundNameConflict):stage.prepare(source,'time.clock',language='ar')
            cancel_source = root/'cancel.wav'
            cancel_source.write_bytes(source.read_bytes())
            ref = stage.prepare(cancel_source,'personal.alarms',language='en')
            stage.discard()
            self.assertFalse(files.path_for_reference(ref.value,validate=False).exists())

    def test_legacy_fallback_and_settings_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = SoundFileService(Path(tmp),ADDON,'ar')
            for kind,metadata,identity in (
                (AlertEventType.CLOCK,{},'time.clock'),
                (AlertEventType.PRAYER_TIME,{'event_name':'fajr'},'prayer.fajr.adhan'),
                (AlertEventType.IQAMA_TIME,{'event_name':'isha'},'prayer.isha.iqama'),
                (AlertEventType.SUNRISE,{},'event.sunrise.at_time')):
                event = AlertEvent('test',kind,datetime.now(timezone.utc),sound_ref='builtin:clock.chime',metadata=metadata)
                self.assertEqual(files.resolve(event).path,files.default_for_context(identity))
            self.assertIsNone(loaded_reference('builtin:clock.chime','time.clock'))
            self.assertIsNone(loaded_reference('sounds/time/clock/old.wav','time.clock'))
            settings = default_settings();settings.general.all_automatic_alerts_enabled=False
            repository = JsonSettingsRepository(Path(tmp)/'settings.json')
            repository.save(settings)
            restored = repository.load()
            self.assertFalse(restored.general.all_automatic_alerts_enabled)

    def test_prayer_announcements_persist_in_existing_adhan_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            files=SoundFileService(Path(tmp),ADDON)
            stage=SoundStagingSession(Path(tmp),files)
            repo=JsonSettingsRepository(Path(tmp)/'settings.json')
            for language in ('ar','en'):
                for name in ('fajr','dhuhr','asr','maghrib','isha'):
                    identity=f'prayer.{name}.adhan'
                    choices=load_choices(stage,identity,None,language,lambda s:s)
                    for choice in choices:
                        if not choice.reference:continue
                        settings=default_settings()
                        settings.prayer.events[PrayerEventName(name)].at_time_alert.sound=SoundReference(choice.reference)
                        repo.save(settings)
                        self.assertEqual(repo.load().prayer.events[PrayerEventName(name)].at_time_alert.sound.value,choice.reference)
                        self.assertTrue(files.path_for_reference(choice.reference,identity).is_file())
                    # Existing external/personal Adhan scopes require no schema change.
                    validate_reference(f'sounds/v2/prayers/{name}/adhan/{language}/external.mp3',identity)
                    self.assertIsNone(loaded_reference(f'sounds/shared/adhan/{language}/external.mp3',identity))
                with self.assertRaises(ValueError):
                    validate_reference(f'sounds/prayers/fajr/adhan/{language}/fajr-only.mp3','prayer.dhuhr.adhan')

if __name__ == '__main__':unittest.main()
