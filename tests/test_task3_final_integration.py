"""Task three: real settings -> events -> producers -> scheduler, simulated time."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'addon/globalPlugins'), str(ROOT)]
from awqati.application import (SettingsService, PrayerService, PrayerClockRebuildSource,
    AlertScheduler, AlertCoordinator)
from awqati.domain import (default_settings, Instant, Location, LocationKind,
    StoredLocation, CalculationMethod)
from awqati.infrastructure import (JsonSettingsRepository, BundledTimezoneProvider,
    BundledCalculationMethodRepository)


class FinalIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'settings.json'
        self.repo = JsonSettingsRepository(self.path)
        settings = default_settings()
        settings.location = StoredLocation(LocationKind.CUSTOM,
            Location('fixture', 'Test Riyadh', 24.6877, 46.7219, 'Asia/Riyadh'))
        settings.prayer.calculation_method = CalculationMethod.MWL
        settings.clock.automatic_alert_enabled = True
        settings.adhkar.morning.enabled = True
        settings.adhkar.evening.enabled = True
        settings.adhkar.friday_hour.enabled = True
        self.repo.save(settings)
        # Friday midnight in Riyadh: includes the previous night's boundaries.
        self.instant = Instant(datetime(2026, 1, 15, 21, tzinfo=timezone.utc))
        self.service = SettingsService(self.repo, self)
        zones = BundledTimezoneProvider()
        self.source = PrayerClockRebuildSource.from_services(
            lambda: self.service.runtime_settings,
            PrayerService(BundledCalculationMethodRepository(), zones), zones)
        self.scheduler = AlertScheduler(self.now, lambda: self.service.runtime_settings)
        self.coordinator = AlertCoordinator(self.scheduler, self.service.events, self.source)
        self.addCleanup(self.coordinator.close)
        self.scheduler.rebuild(self.source(self.instant, 'startup', None), self.instant)

    def now(self):
        return self.instant

    def queue(self):
        return dict(self.scheduler._events)

    def assert_fresh_unique_queue(self):
        actual = tuple(self.queue().values())
        expected = self.source(self.instant, 'verification', None)
        self.assertEqual({e.event_id: e for e in actual}, {e.event_id: e for e in expected})
        self.assertEqual(len(actual), len({e.dedup_key for e in actual}))
        self.assertTrue(all(e.scheduled_at.value >= self.instant.value for e in actual))

    def test_angle_apply_clear_replaces_all_events_and_never_duplicates(self):
        baseline = self.queue()
        self.assert_fresh_unique_queue()
        for fajr, isha in ((14.5, None), (None, 14.5), (14.5, 14.5), (None, None)):
            draft = self.service.open_draft()
            draft.settings.prayer.fajr_angle_override = fajr
            draft.settings.prayer.isha_angle_override = isha
            self.service.apply(draft)
            self.assert_fresh_unique_queue()
            current = self.queue()
            if fajr is not None:
                for name in ('fajr', 'midnight', 'lastThird'):
                    old = {e.event_type: e.scheduled_at for e in baseline.values()
                        if e.metadata.get('event_name') == name}
                    new = {e.event_type: e.scheduled_at for e in current.values()
                        if e.metadata.get('event_name') == name}
                    self.assertTrue(old and new, name)
                    self.assertNotEqual(old, new, name)
            if isha is not None:
                old = {e.event_type: e.scheduled_at for e in baseline.values()
                    if e.metadata.get('event_name') == 'isha'}
                new = {e.event_type: e.scheduled_at for e in current.values()
                    if e.metadata.get('event_name') == 'isha'}
                self.assertTrue(old and new)
                self.assertNotEqual(old, new)
            saved = self.path.read_bytes()
            pending = self.service.open_draft()
            pending.settings.prayer.fajr_angle_override = 19.25
            # Cancel means dropping the draft, without SettingsService.apply.
            del pending
            self.assertEqual(self.queue(), current)
            self.assertEqual(self.path.read_bytes(), saved)
            self.service.apply(self.service.open_draft())
            self.assertEqual(self.queue(), current)
        self.assertEqual(self.queue(), baseline)

    def test_old_deadlines_do_not_fire_and_new_deadline_is_delivered_once(self):
        baseline = self.queue()
        draft = self.service.open_draft()
        draft.settings.prayer.fajr_angle_override = 14.5
        draft.settings.prayer.isha_angle_override = 14.5
        self.service.apply(draft)
        current = self.queue()
        moved = [old for old in baseline.values() if old.metadata.get('event_name') == 'fajr'
            and not any(e.dedup_key == old.dedup_key and e.scheduled_at == old.scheduled_at
                for e in current.values())]
        self.assertTrue(moved)
        for old in sorted(moved, key=lambda e: e.scheduled_at.value):
            self.instant = old.scheduled_at
            due = self.scheduler.due(self.instant)
            self.assertFalse(any(e.dedup_key == old.dedup_key and e.scheduled_at == old.scheduled_at for e in due))
        # Fresh scheduler simulates reaching a new deadline without moving time backwards.
        self.instant = min((e.scheduled_at for e in current.values()
            if e.metadata.get('event_name') == 'fajr'), key=lambda v: v.value)
        scheduler = AlertScheduler(self.now, lambda: self.service.runtime_settings)
        self.addCleanup(scheduler.shutdown)
        scheduler.schedule_many(current.values())
        delivered = []
        while (event := scheduler.claim_for_presentation(self.instant)) is not None:
            delivered.append(event.dedup_key)
            scheduler.complete(event.event_id, now=self.instant)
        self.assertTrue(delivered)
        self.assertEqual(len(delivered), len(set(delivered)))
        self.assertEqual(scheduler.schedule_many(e for e in current.values() if e.dedup_key in delivered), 0)
        self.assertIsNone(scheduler.claim_for_presentation(self.instant))

    def test_genuine_824_repository_roundtrip_preserves_entire_settings_graph(self):
        old = ROOT / 'docs/prayer_angles/package/addon/globalPlugins'
        self.assertTrue((old / 'awqati/infrastructure/settings_repository.py').is_file())
        for fajr, isha in ((None, None), (18.1234567890123, None), (None, 17.75), (18.25, 17.5)):
            # Each case is a fresh forward upgrade. Reusing a schema-3 file
            # would ask the old schema-2 writer to perform a downgrade.
            path=self.path.with_name(f'from824-{fajr}-{isha}.json')
            repository=JsonSettingsRepository(path)
            code = '''import sys,json
sys.path.insert(0,sys.argv[1])
from pathlib import Path
from awqati.domain import default_settings, PrayerEventName
from awqati.infrastructure import JsonSettingsRepository
s=default_settings()
s.prayer.fajr_angle_override=json.loads(sys.argv[3]);s.prayer.isha_angle_override=json.loads(sys.argv[4])
s.prayer.corrections_minutes[PrayerEventName.FAJR]=3
s.clock.presentations[next(iter(s.clock.presentations))].speak_seconds=True
s.calendar.hijri_adjustment_days=1
s.weather.forecast_days=5 if hasattr(s.weather,'forecast_days') else None
JsonSettingsRepository(Path(sys.argv[2])).save(s)
'''.replace("s.weather.forecast_days=5 if hasattr(s.weather,'forecast_days') else None\n", '')
            subprocess.run([sys.executable, '-c', code, str(old), str(path), json.dumps(fajr), json.dumps(isha)], check=True, capture_output=True)
            before = path.read_bytes()
            expected = repository.load()
            restarted = SettingsService(repository, self)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(restarted.runtime_settings, expected)
            restarted.apply(restarted.open_draft())
            self.assertEqual(repository.load(), expected)
            self.assertEqual((expected.prayer.fajr_angle_override, expected.prayer.isha_angle_override), (fajr, isha))


if __name__ == '__main__':
    unittest.main()
