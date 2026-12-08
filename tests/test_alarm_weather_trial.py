"""One-time alarm persistence and deferred weather commands regression tests."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

from test_personal_alarms import AlarmsTests, PersonalAlarmService, Instant
from awqati.infrastructure.alarm_repository import AlarmRepository
from test_weather_menu_822 import WeatherMenuTests, Menu


class OnceTests(AlarmsTests):
    def test_today_tomorrow_and_exact_minute(self):
        for hour, minute, day in ((9, 0, 1), (7, 59, 2), (8, 0, 2)):
            alarm = self.alarm(weekdays=(), hour=hour, minute=minute)
            self.assertEqual((day, hour, minute), tuple(getattr(self.service.next_run(alarm, self.now).value, f)
                for f in ('day', 'hour', 'minute')))

    def test_runtime_now_provider_and_failed_save(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        self.service.now_provider = SimpleNamespace(now=lambda: self.now)
        alarm = self.alarm(weekdays=(), hour=9)
        due = self.service.next_run(alarm, self.now)
        with patch.object(self.repo, 'save', side_effect=OSError('full')):
            with self.assertRaises(OSError):
                self.service.put(replace(alarm, hour=10))
        self.assertEqual(due, self.service.next_run(alarm, self.now))

    def test_real_disk_restart_keeps_due_and_claim_disables_but_retains(self):
        for name in ('منبه لمرة واحدة', 'One time alarm'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                self.repo = AlarmRepository(Path(folder) / 'alarms.json')
                self.service = PersonalAlarmService(self.repo, lambda: self.zone, lambda: self.now)
                alarm = self.alarm(name=name, weekdays=(), hour=9)
                due = self.service.next_run(alarm, self.now)
                self.now = Instant(due.value + timedelta(minutes=1))
                restarted = PersonalAlarmService(self.repo, lambda: self.zone, lambda: self.now)
                event = restarted.events(self.now, include_recent=True)[0]
                self.assertEqual(due, event.scheduled_at)
                restarted.claimed(event)
                restarted.finish(event, 'completed')
                again = PersonalAlarmService(self.repo, lambda: self.zone, lambda: self.now)
                self.assertFalse(again.alarms[alarm.alarm_id].enabled)
                self.assertFalse(again.events(self.now, include_recent=True))

    def test_name_edit_preserves_due_time_edit_rearms_and_enable_all_rearms(self):
        alarm = self.alarm(weekdays=(), hour=9)
        due = self.service.next_run(alarm, self.now)
        self.now = Instant(self.now.value + timedelta(minutes=1))
        renamed = replace(alarm, name='changed')
        self.service.put(renamed)
        self.assertEqual(due, self.service.next_run(renamed, self.now))
        changed = replace(renamed, hour=7)
        self.service.put(changed)
        self.assertEqual(2, self.service.next_run(changed, self.now).value.day)
        self.service.enable_all(False)
        self.now = Instant(self.now.value + timedelta(days=3))
        self.service.enable_all(True)
        self.assertEqual(5, self.service.next_run(self.service.alarms[alarm.alarm_id], self.now).value.day)

    def test_once_snooze_survives_restart_then_stays_disabled(self):
        alarm = self.alarm(weekdays=(), hour=9)
        event = self.service.events(self.now)[0]
        self.now = event.scheduled_at
        self.service.claimed(event)
        self.assertTrue(self.service.snooze(self.now))
        self.service.finish(event, 'snoozed')
        restarted = PersonalAlarmService(self.repo, lambda: self.zone, lambda: self.now)
        event = restarted.events(self.now)[0]
        self.assertTrue(event.metadata['snooze'])
        restarted.claimed(event)
        restarted.finish(event, 'completed')
        self.assertFalse(restarted.events(self.now, include_recent=True))

    def test_missed_once_never_moves_to_tomorrow_and_discard_disables(self):
        alarm = self.alarm(weekdays=(), hour=9)
        self.now = Instant(self.now.value + timedelta(days=4))
        self.assertIsNone(self.service.next_run(alarm, self.now))
        event = self.service.events(self.now, include_recent=True)[0]
        self.assertEqual(1, event.scheduled_at.value.day)
        self.service.discarded(event, 'expired')
        self.assertFalse(self.service.alarms[alarm.alarm_id].enabled)


class DeferredWeatherTests(WeatherMenuTests):
    def test_shared_menu_keeps_clock_and_dispatches_after_event_in_both_languages(self):
        for language in ('ar', 'en'):
            control = self.control(language=language)
            shared = Menu()
            clock = shared.AppendSubMenu(Menu(), 'Clock Tools')
            control._install_menu(shared)
            self.assertEqual(2, len(shared.items))
            messages = []
            control.select = lambda *args, **kw: messages.append((args, kw))
            control.weather_menu.bindings[0](None)
            self.assertFalse(messages)
            fn, args = self.queued.pop()
            fn(*args)
            self.assertEqual([(('current',), {'text': True, 'menu': True})], messages)
            control.close()
            self.assertEqual([clock], shared.items)

    def test_pending_callback_is_harmless_after_shutdown(self):
        control = self.control(enabled=True)
        messages = []
        control.select = lambda *args: messages.append(args)
        control.weather_menu.bindings[0](None)
        fn, args = self.queued.pop()
        control.close()
        fn(*args)
        self.assertFalse(messages)


class MenuTextTests(unittest.TestCase):
    def test_menu_lines_and_spoken_reports_match_trial_two(self):
        import types
        import zipfile
        from test_weather import NOW, ZONES, LOCATION, fixture
        from awqati.domain.weather import WeatherSettings
        from awqati.infrastructure.weather_provider import parse_weather
        from awqati.application.weather_formatters import WeatherFormatter
        root = Path(__file__).resolve().parents[1]
        previous = types.ModuleType('awqati.application._previous_weather_formatter')
        with zipfile.ZipFile(root / 'delivery-local/time-tools-correction-20261122/awqati-8.2.3-dev20261122.2.nvda-addon') as archive:
            exec(compile(archive.read('globalPlugins/awqati/application/weather_formatters.py'), 'baseline formatter', 'exec'), previous.__dict__)
        zone = ZONES.get_timezone(LOCATION.timezone_id)
        data = parse_weather(fixture(), zone)
        for language in ('ar', 'en'):
            for detail in ('brief', 'detailed'):
                settings = WeatherSettings(detail=detail, hourly_periods=True)
                current = WeatherFormatter(settings, language, zone, NOW)
                old = previous.WeatherFormatter(settings, language, zone, NOW)
                for report in ('current', 'today', 'future'):
                    for copyable in (False, True):
                        self.assertEqual(old.format(data, report, 'Riyadh', copyable=copyable),
                                         current.format(data, report, 'Riyadh', copyable=copyable))
                    text = current.menu_text(data, report, 'Riyadh')
                    self.assertGreater(len(text.splitlines()), 6)
                    self.assertIn('CC BY 4.0', text)
                    self.assertNotIn('، ', text)
                    self.assertNotIn(', ', text)
                    self.assertIn(current.quantity(22, 'temperature'), current.menu_text(data, 'current', 'Riyadh'))
