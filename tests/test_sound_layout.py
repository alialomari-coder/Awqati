"""Current layout contract; all writes are confined to TemporaryDirectory."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import json
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "addon/globalPlugins"))
from awqati.domain.sound_layout import (
    CONTEXTS, RESOURCES, PRAYERS, STAGES, EVENTS, DHIKR, SoundSource,
    context, validate_reference, loaded_reference, settings_context, event_context,
)
from awqati.domain import AlertAction, AlertEvent, AlertEventType, Instant, SoundReference, default_settings, validate_settings
from awqati.infrastructure.audio_files import SoundFileService, safe_reference_path, user_data_root, validate_audio
from awqati.nvda_adapter.sound_staging import SoundStagingSession, SoundNameConflict, SoundPreparationCancelled
from awqati.nvda_adapter.audio_service import AudioService
from awqati.infrastructure.settings_repository import JsonSettingsRepository, _encode
from awqati.infrastructure.alarm_repository import AlarmRepository
from awqati.domain.personal_alarms import PersonalAlarm
from awqati.domain.countdown import Countdown
from awqati.application.countdown import CountdownService


def wav(path, value=128):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(1); f.setframerate(8000)
        f.writeframes(bytes([value]) * 800)


class LayoutIdentityTests(unittest.TestCase):
    def test_exact_supported_contexts(self):
        self.assertEqual(len(CONTEXTS), 45)
        for prayer in PRAYERS:
            for stage in STAGES:
                self.assertEqual(context(f"prayer.{prayer}.{stage}").directory, f"v2/prayers/{prayer}/{stage}")
        for name in EVENTS:
            for stage in ("before", "at_time", "after"):
                self.assertEqual(context(f"event.{name}.{stage}").directory, f"v2/events/{name}/{stage}")
        for name in DHIKR:
            self.assertEqual(context("reminder.recurring." + name).directory, "v2/reminders/recurring/" + name)
        for name in ("morning", "evening", "friday_hour", "daily_wird"):
            self.assertEqual(context("reminder." + name).directory, "v2/reminders/" + name)
        for identity, directory in (("time.clock", "time/clock"), ("time.countdown", "time/countdown"), ("personal.alarms", "personal/alarms")):
            self.assertEqual(context(identity).directory, "v2/" + directory)
        with self.assertRaises(ValueError): context("prayer.fajr.after_adhan")

    def test_active_profiles_and_portable_roots(self):
        for profile in (Path("C:/profiles/Arabic"), Path("D:/portable/userConfig"), Path("C:/profiles/English")):
            self.assertEqual(user_data_root(profile), profile / "awqati")
        source = (ROOT / "addon/globalPlugins/awqati/nvda_adapter/plugin.py").read_text("utf8")
        self.assertIn("user_data_root(globalVars.appArgs.configPath)", source)
        self.assertNotIn("AppData", source)

    def test_sources_and_scope_restrictions(self):
        from awqati.domain.sound_layout import DEFAULTS
        self.assertEqual(validate_reference(None), SoundSource.NONE)
        for identity, scope in CONTEXTS.items():
            for language in ('ar', 'en'):
                ref = f'sounds/{scope.directory}/{language}/general.MP3'
                self.assertEqual(validate_reference(ref, identity), SoundSource.USER)
            for key in scope.resources:
                self.assertEqual(validate_reference('builtin:'+key, identity), SoundSource.BUNDLED)
            with self.assertRaises(ValueError):
                validate_reference('sounds/shared/alerts/general.MP3', identity)
        for ref, identity in (('sounds/v2/prayers/fajr/adhan/en/a.wav','prayer.isha.adhan'),
                              ('sounds/v2/time/clock/en/a.wav','personal.alarms'),
                              ('builtin:stopwatch.start','time.countdown'),
                              ('builtin:clock.chime','time.clock')):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                validate_reference(ref, identity)

    def test_reject_noncanonical_paths_and_windows_aliases(self):
        for ref in ("C:/x.wav", "/sounds/time/clock/x.wav", "sounds/time/clock/../x.wav", "sounds//time/clock/x.wav",
                    "sounds/time/clock/./x.wav", "sounds\\time\\clock\\x.wav", "sounds/time/clock/a.wav:stream",
                    "sounds/time/clock/CON.wav", "sounds/time/clock/a.wav.", "sounds/time/clock/x.exe", "builtin:unknown",
                    "sounds/alerts/x.wav", "sounds/clock/old.wav", "sounds/adhan/x.wav"):
            with self.subTest(ref=ref), self.assertRaises(ValueError): validate_reference(ref)

    def test_resource_labels_for_all_fifteen_and_user_names(self):
        self.assertEqual(len(RESOURCES), 133)
        for resource in RESOURCES.values():
            self.assertTrue(resource.label("ar_SA")); self.assertTrue(resource.label("en_US"))
            self.assertNotEqual(resource.label("ar"), resource.label("en"))
        self.assertEqual(SoundReference("builtin:"+CONTEXTS["personal.alarms"].resources[0]).source, SoundSource.BUNDLED)

    def test_context_mapping_for_settings_and_events(self):
        self.assertEqual(settings_context("prayer.events.fajr.iqama.atTimeAlert.sound"), "prayer.fajr.iqama")
        self.assertEqual(settings_context("prayer.events.lastThird.postAlert.sound"), "event.last_third.after")
        self.assertEqual(settings_context("adhkar.recurring.items.subhanAllah.alert.sound"), "reminder.recurring.subhanAllah")
        event = AlertEvent("e", AlertEventType.IQAMA_TIME, Instant(datetime.now(timezone.utc)), metadata={"event_name": "fajr"})
        self.assertEqual(event_context(event), "prayer.fajr.iqama")


class FilesAndCommitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.root = self.base / "profile" / "awqati"
        self.files = SoundFileService(self.root, self.base / "missing-addon")
        self.source = self.base / "تسجيل عربي English & (1).WAV"
        wav(self.source)
        self.sessions = []

    def tearDown(self):
        for session in self.sessions:
            session.discard()
            # Wait for this isolated session's cleanup worker, not arbitrary time.
            with session._io_lock: pass
        self.tmp.cleanup()

    def session(self):
        s = SoundStagingSession(self.root, self.files); self.sessions.append(s); return s

    def test_reads_missing_layout_create_nothing(self):
        for identity in CONTEXTS:
            self.assertFalse(self.files.directory(identity).exists())
            self.assertEqual(self.files.enumerate(identity), ())
        self.files.ensure_sound_directories()
        self.assertFalse(self.root.exists())

    def test_first_save_only_creates_necessary_ancestors_and_preserves_name(self):
        session = self.session()
        ref = session.prepare(self.source, "prayer.fajr.adhan")
        self.assertEqual(ref.value, "sounds/v2/prayers/fajr/adhan/en/" + self.source.name)
        self.assertFalse(self.files.sound_root.exists())
        self.assertEqual(session.resolve(ref).read_bytes(), self.source.read_bytes())
        commit = session.begin_commit([ref.value]); session.complete(commit)
        self.assertEqual({p.relative_to(self.files.sound_root).as_posix() for p in self.files.sound_root.rglob("*") if p.is_dir()},
                         {"v2", "v2/prayers", "v2/prayers/fajr", "v2/prayers/fajr/adhan", "v2/prayers/fajr/adhan/en"})
        self.assertEqual(self.files.enumerate("prayer.fajr.adhan")[0].label("en"), self.source.name)
        self.assertEqual(self.files.enumerate("prayer.fajr.adhan")[0].label("ar"), self.source.name)

    def test_shared_file_reused_for_two_events_without_copy(self):
        session = self.session()
        ref = session.prepare(self.source, 'prayer.fajr.adhan', language='en')
        session.complete(session.begin_commit([ref.value]))
        another = self.session()
        same = another.prepare(self.root/ref.value, 'prayer.fajr.adhan', language='en')
        self.assertEqual(same, ref)
        self.assertFalse(another._staged)
        other = another.prepare(self.root/ref.value, 'prayer.isha.adhan', language='en')
        self.assertNotEqual(other, ref)
        self.assertEqual(another.resolve(other).read_bytes(), self.source.read_bytes())
        self.assertEqual(self.files.enumerate('prayer.isha.adhan'), ())
        self.assertEqual(len(list(self.files.sound_root.rglob('*.WAV'))), 1)

    def test_no_cross_scope_import_destination(self):
        with self.assertRaises(ValueError): self.session().prepare(self.source, "time.clock", destination="shared/adhan")
        self.assertFalse(self.files.sound_root.exists())

    def test_same_name_same_content_reuses_existing(self):
        s = self.session(); ref = s.prepare(self.source, "time.clock")
        s.complete(s.begin_commit([ref.value]))
        other = self.session(); self.assertEqual(other.prepare(self.source, "time.clock"), ref)
        self.assertFalse(other._staged)

    def test_different_content_conflict_before_and_during_commit(self):
        s = self.session(); ref = s.prepare(self.source, "time.clock")
        target = self.root / ref.value; target.parent.mkdir(parents=True); wav(target, 100)
        before = target.read_bytes()
        with self.assertRaises(SoundNameConflict) as caught: s.begin_commit([ref.value])
        self.assertEqual(caught.exception.code, "soundNameConflict")
        with self.assertRaises(SoundNameConflict): self.session().prepare(self.source, "time.clock")
        self.assertEqual(target.read_bytes(), before)

    def test_case_insensitive_windows_conflict(self):
        s = self.session(); ref = s.prepare(self.source, "time.clock")
        s.complete(s.begin_commit([ref.value]))
        lower = self.base / self.source.name.lower(); wav(lower, 90)
        with self.assertRaises(SoundNameConflict): self.session().prepare(lower, "time.clock")

    def test_cancel_and_failed_persistence_rollback(self):
        s = self.session(); ref = s.prepare(self.source, "time.clock")
        commit = s.begin_commit([ref.value]); s.rollback(commit)
        self.assertFalse(self.files.sound_root.exists())
        self.assertTrue(s.resolve(ref).exists())
        s.discard()
        with self.assertRaises(SoundPreparationCancelled): s.prepare(self.source, "time.clock")
        self.assertFalse(self.files.sound_root.exists())

    def test_copy_failure_leaves_final_tree_absent(self):
        s = self.session()
        with patch("awqati.nvda_adapter.sound_staging.os.replace", side_effect=OSError("copy failed")):
            with self.assertRaises(OSError): s.prepare(self.source, "time.clock")
        self.assertFalse(self.files.sound_root.exists())

    def test_directory_creation_failure_rolls_back(self):
        s = self.session(); ref = s.prepare(self.source, "time.clock")
        with patch("pathlib.Path.mkdir", side_effect=PermissionError("denied")):
            with self.assertRaises(PermissionError): s.begin_commit([ref.value])
        self.assertFalse(self.files.sound_root.exists())

    def test_link_failure_rolls_back_directories(self):
        s = self.session(); ref = s.prepare(self.source, "time.clock")
        with patch("awqati.nvda_adapter.sound_staging.os.rename", side_effect=OSError("disk full")):
            with self.assertRaises(OSError): s.begin_commit([ref.value])
        self.assertFalse(self.files.sound_root.exists())

    def test_selection_changes_never_delete_final_files(self):
        s = self.session(); ref = s.prepare(self.source, "time.clock")
        s.complete(s.begin_commit([ref.value]), [])
        self.files.cleanup_unreferenced_managed(set())
        self.assertTrue((self.root / ref.value).exists())

    def test_missing_corrupt_and_legacy_are_safe(self):
        self.assertIsNone(self.files.custom_path("sounds/time/clock/missing.wav"))
        self.assertIsNone(self.files.custom_path("sounds/clock/old.wav"))
        s = self.session(); ref = s.prepare(self.source, "time.clock"); s.complete(s.begin_commit([ref.value]))
        (self.root / ref.value).write_bytes(b"invalid")
        self.assertEqual(self.files.enumerate("time.clock"), ())
        self.assertFalse(self.files.enumerate("time.clock", include_unavailable=True)[-1].available)
        with self.assertRaises(ValueError): self.session().prepare(self.root / ref.value, "time.clock")

    def test_redirected_root_is_rejected(self):
        outside = self.base / "elsewhere"; outside.mkdir()
        self.root.mkdir(parents=True)
        original_resolve = Path.resolve
        def redirected(path, *args, **kwargs):
            return outside if path == self.files.sound_root else original_resolve(path, *args, **kwargs)
        with patch("pathlib.Path.resolve", redirected):
            with self.assertRaises(ValueError): safe_reference_path(self.root, "sounds/time/clock/a.wav")
            with self.assertRaises(ValueError): self.session().prepare(self.source, "time.clock")
        self.assertFalse(list(outside.iterdir()))

    def test_resources_missing_do_not_require_files_or_directories(self):
        for resource in RESOURCES:
            self.assertIsNone(self.files.bundled_path(resource))
        for kind in AlertEventType: self.assertIsNone(self.files.default_path(kind))
        self.assertFalse(self.root.exists())

    def test_wav_mp3_new_references_play_and_stop_using_existing_engine(self):
        for source in (self.source, ROOT / "tests/fixtures/audio_mp3/cbr.mp3", ROOT / "tests/fixtures/audio_mp3/stereo.MP3"):
            with self.subTest(source=source.name):
                s = self.session(); ref = s.prepare(source, "time.clock"); s.complete(s.begin_commit([ref.value]))
                entered, release, done = threading.Event(), threading.Event(), threading.Event()
                class Player:
                    def feed(self, data): entered.set(); release.wait(3)
                    def idle(self): pass
                    def stop(self): release.set()
                    def close(self): pass
                output = []; service = AudioService(self.files, player_factory=lambda *args: Player(), dispatch=lambda f,*a:f(*a))
                event = AlertEvent("e", AlertEventType.CLOCK, Instant(datetime.now(timezone.utc)), action=AlertAction.SOUND, sound_ref=ref.value)
                self.assertTrue(service.play(event, lambda: None, lambda result:(output.append(result), done.set())))
                self.assertTrue(entered.wait(4)); AudioService.stop_current_audio()
                self.assertTrue(done.wait(4)); self.assertTrue(output[0].cancelled)
                service.close()

    def test_countdown_duration_limit_and_shared_filter(self):
        s = self.session()
        with self.assertRaises(ValueError): s.prepare(ROOT / "tests/fixtures/audio_mp3/long.mp3", "time.countdown")
        ref = s.prepare(ROOT / "tests/fixtures/audio_mp3/long.mp3", "time.clock", language="en")
        s.complete(s.begin_commit([ref.value]))
        self.assertTrue(self.files.enumerate("time.clock"))
        self.assertEqual(self.files.enumerate("time.countdown"), ())


class MigrationTests(unittest.TestCase):
    def test_all_43_settings_outputs_roundtrip_current_contexts_and_retire_old_only(self):
        def visit(value, path=""):
            if isinstance(value, dict):
                if set(value) == {"action", "sound"}:
                    yield path, value
                else:
                    for key, child in value.items():
                        yield from visit(child, path + "." + key if path else key)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            repo = JsonSettingsRepository(path)
            raw = _encode(default_settings()); count = 0
            for name, output in visit(raw):
                scope = context(settings_context(name + ".sound"))
                output["sound"] = {"value": "sounds/" + scope.directory + "/en/اختبار.MP3"}
                count += 1
            self.assertEqual(count, 43)
            path.write_text(json.dumps(raw), "utf8")
            loaded = repo.load(); self.assertEqual(_encode(loaded), raw)
            repo.save(loaded); self.assertEqual(repo.load(), loaded)
            for name, output in visit(raw):
                output["sound"] = {"value": "sounds/alerts/old.wav"}
            raw["schemaVersion"] = 2
            path.write_text(json.dumps(raw), "utf8"); before = path.read_bytes()
            recovered = _encode(repo.load())
            for name, output in visit(raw): output["sound"] = None
            raw["schemaVersion"] = 3
            self.assertEqual(recovered, raw)
            self.assertEqual(path.read_bytes(), before)

    def test_settings_v2_only_retires_sound_and_never_writes_on_load(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); repo = JsonSettingsRepository(root / "settings.json")
            original = default_settings(); original.prayer.events[next(iter(original.prayer.events))].pre_alert_minutes = 17
            raw = _encode(original); raw["schemaVersion"] = 2
            raw["clock"]["alert"] = {"action": "sound", "sound": {"value": "sounds/clock/old.mp3"}}
            (root / "settings.json").write_text(json.dumps(raw), "utf8"); before = repo._path.read_bytes()
            loaded = repo.load(); self.assertIsNone(loaded.clock.alert.sound)
            self.assertEqual(loaded.clock.alert.action, AlertAction.SOUND)
            self.assertEqual(loaded.prayer, original.prayer)
            self.assertEqual(repo._path.read_bytes(), before); self.assertFalse((root / "sounds").exists())
            repo.save(loaded); self.assertEqual(repo.load(), loaded)
            self.assertEqual(json.loads(repo._path.read_text("utf8"))["schemaVersion"], 3)

    def test_new_builtin_user_shared_roundtrip_and_wrong_scope_rejected(self):
        from awqati.domain.sound_layout import DEFAULTS
        with tempfile.TemporaryDirectory() as temp:
            repo = JsonSettingsRepository(Path(temp)/'settings.json')
            s = default_settings()
            for ref in ('builtin:'+DEFAULTS['time.clock']['en'], 'sounds/v2/time/clock/en/تسجيل.MP3', 'sounds/v2/time/clock/ar/a.wav'):
                s.clock.alert.sound = SoundReference(ref)
                repo.save(s)
                self.assertEqual(repo.load(), s)
            for ref in ('sounds/shared/alerts/a.wav','sounds/v2/prayers/fajr/adhan/en/a.wav','builtin:clock.chime'):
                s.clock.alert.sound = SoundReference(ref)
                with self.assertRaises(ValueError): validate_settings(s)

    def test_old_alarm_retains_all_other_fields_and_state(self):
        from dataclasses import asdict
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "personal_alarms.json"; alarm = PersonalAlarm.create("Arabic منبه", 7, 23, (0, 3), action=AlertAction.SOUND)
            row = asdict(alarm); row["action"] = "sound"; row["sound_ref"] = "sounds/alarms/old.wav"
            raw = {"version": 1, "alarms": [row], "state": {"reserved": "unchanged"}}
            path.write_text(json.dumps(raw), "utf8"); before = path.read_bytes()
            repo = AlarmRepository(path); alarms, state = repo.load()
            self.assertEqual(alarms[alarm.alarm_id], alarm); self.assertEqual(state, raw["state"])
            self.assertFalse(repo.read_only); self.assertEqual(path.read_bytes(), before)
            repo.save(alarms, state); self.assertEqual(json.loads(path.read_text("utf8"))["version"], 2)

    def test_invalid_sound_alone_does_not_drop_alarm_or_timer(self):
        from dataclasses import asdict
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); alarm = PersonalAlarm.create("a", 3, 4, (), action=AlertAction.SOUND)
            row = asdict(alarm); row["action"] = "sound"; row["sound_ref"] = "../../bad.wav"
            path = root / "personal_alarms.json"; path.write_text(json.dumps({"version": 1, "alarms": [row], "state": {}}), "utf8")
            self.assertEqual(AlarmRepository(path).load()[0][alarm.alarm_id], alarm)
            timer = Countdown.create("t", 77, ticking=True)
            definition = asdict(timer); definition["action"] = timer.action.value; definition["sound_ref"] = "sounds/timers/old.wav"
            runtime = dict(state="paused", ack=False, attempt=0, remaining=123456, deadline=None, finished=None, next=None, cycle="a"*32)
            raw = {"version": 1, "timers": [{"definition": definition, "runtime": runtime}]}
            class Repository:
                def load(self): return deepcopy(raw)
                def save(self, value): self.saved = value
            repo = Repository(); service = CountdownService(lambda:0, lambda:0, repo)
            self.assertEqual(service.definitions[timer.timer_id], timer); self.assertEqual(service.rows[timer.timer_id], runtime)
            service._commit(service.definitions, service.rows)
            self.assertEqual(repo.saved["version"], 2)

    def test_builtin_and_shared_valid_for_alarm_and_timer(self):
        from awqati.domain.sound_layout import DEFAULTS
        for factory, identity in ((lambda r:PersonalAlarm.create('a',3,4,(),sound_ref=r),'personal.alarms'),
                                  (lambda r:Countdown.create('t',2,sound_ref=r),'time.countdown')):
            for reference in ('builtin:'+DEFAULTS[identity]['en'], f'sounds/{CONTEXTS[identity].directory}/en/ملف.mp3'):
                self.assertEqual(factory(reference).sound_ref, reference)
            for reference in ('sounds/shared/alerts/ملف.mp3','builtin:alarm.ring','builtin:countdown.finished'):
                with self.assertRaises(ValueError): factory(reference)


if __name__ == "__main__": unittest.main()
