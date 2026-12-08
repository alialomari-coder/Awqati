"""Regression coverage for retained recurrence choices and strict manual refresh."""
from dataclasses import asdict, replace
from datetime import timedelta
import ast
import gettext
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
import zipfile
from unittest.mock import Mock

from test_personal_alarms import PersonalAlarm, PersonalAlarmService, Instant
from awqati.domain.personal_alarms import validate_alarm_fields
from awqati.infrastructure.alarm_repository import AlarmRepository
from test_weather import ServiceTests, WeatherError, CacheEntry
from test_weather_menu_822 import WeatherMenuTests

ROOT = Path(__file__).resolve().parents[1]


class ScopeTests(unittest.TestCase):
    def test_all_existing_commands_gestures_and_unrelated_package_files_are_unchanged(self):
        from artifact_under_test import package_path
        base = ROOT / 'delivery-local/weather-menu-visible-20261122/awqati-8.2.3-dev20261122.4.nvda-addon'
        # This is the historical .4 -> .5 scope receipt. The current candidate
        # has its own strict .6 preservation contract in test_final_menu.
        with zipfile.ZipFile(base) as old, zipfile.ZipFile(ROOT / 'delivery-local/alarm-weather-fix-20261122/awqati-8.2.3-dev20261122.5.nvda-addon') as new:
            allowed = {'manifest.ini', 'locale/ar/LC_MESSAGES/nvda.po', 'locale/ar/LC_MESSAGES/nvda.mo'}
            allowed.update('globalPlugins/awqati/' + n for n in ('domain/personal_alarms.py',
                'infrastructure/alarm_repository.py', 'application/weather_service.py',
                'nvda_adapter/alarm_dialogs.py', 'nvda_adapter/weather_control.py', 'nvda_adapter/plugin.py'))
            self.assertEqual(old.namelist(), new.namelist())
            self.assertEqual(allowed, {n for n in old.namelist() if old.read(n) != new.read(n)})
            name = 'globalPlugins/awqati/nvda_adapter/plugin.py'
            methods = lambda data: {n.name: ast.dump(n) for n in ast.walk(ast.parse(data))
                if isinstance(n, ast.FunctionDef) and n.name != 'script_weatherRefresh'}
            self.assertEqual(methods(old.read(name)), methods(new.read(name)))
            # The complete settings button and report formatter remain byte-exact.
            for name in ('nvda_adapter/weather_settings.py', 'application/weather_formatters.py',
                    'application/personal_alarms.py'):
                self.assertEqual(old.read('globalPlugins/awqati/' + name), new.read('globalPlugins/awqati/' + name))


class SavedDaysTests(unittest.TestCase):
    def test_old_records_and_saved_choices_survive_disk_restart(self):
        for language in ('ar', 'en'):
            for days in ((), (0, 2, 6)):
                with self.subTest(language=language, days=days), tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / 'alarms.json'
                    alarm = PersonalAlarm.create('تنبيه' if language == 'ar' else 'Alarm', 9, 15, days)
                    row = asdict(alarm)
                    del row['saved_weekdays']
                    row['action'] = alarm.action.value
                    path.write_text(json.dumps(dict(version=1, alarms=[row], state={})), 'utf8')
                    repo = AlarmRepository(path)
                    alarms, state = repo.load()
                    self.assertFalse(repo.read_only)
                    loaded = alarms[alarm.alarm_id]
                    self.assertEqual(days, loaded.saved_weekdays)
                    off = replace(loaded, weekdays=(), saved_weekdays=(0, 2, 6))
                    repo.save({off.alarm_id: off}, state)
                    recovered = AlarmRepository(path).load()[0][off.alarm_id]
                    self.assertEqual((), recovered.weekdays)
                    self.assertEqual((0, 2, 6), recovered.saved_weekdays)
                    on = replace(recovered, weekdays=recovered.saved_weekdays)
                    self.assertEqual((0, 2, 6), on.weekdays)

    def test_repeat_requires_days_only_when_enabled(self):
        self.assertIsNone(validate_alarm_fields('0', '0', (), False))
        self.assertEqual('days', validate_alarm_fields('0', '0', (), True))
        self.assertIsNone(validate_alarm_fields('0', '0', (2,), True))
        self.assertEqual('time', validate_alarm_fields('', '', (), True))

    def test_saved_choices_are_validated(self):
        for days in ((True,), (7,), (1, 1), [1]):
            with self.subTest(days=days), self.assertRaises(ValueError):
                PersonalAlarm.create('Alarm', 9, 0, (), saved_weekdays=days)

    def test_contextual_day_names_and_checkbox_translation(self):
        tree = ast.parse((ROOT / 'addon/globalPlugins/awqati/nvda_adapter/alarm_dialogs.py').read_text('utf8'))
        scope = dict(_=lambda s: s)
        nodes = [n for n in tree.body if isinstance(n, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == 'REPEAT_DAY_NAMES_AR' for t in n.targets)]
        nodes += [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'repeat_day_names']
        scope['DAY_NAMES'] = ('Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday')
        for lang in ('ar', 'en'):
            scope['languageHandler'] = SimpleNamespace(getLanguage=lambda: lang)
            exec(compile(ast.Module(body=nodes, type_ignores=[]), 'days', 'exec'), scope)
            self.assertEqual(('أحد', 'اثنين', 'ثلاثاء', 'أربعاء', 'خميس', 'جمعة', 'سبت')
                if lang == 'ar' else scope['DAY_NAMES'], scope['repeat_day_names']())
        catalog = gettext.GNUTranslations(io.BytesIO((ROOT / 'addon/locale/ar/LC_MESSAGES/nvda.mo').read_bytes()))
        self.assertEqual('تكرار التنبيه', catalog.gettext('Repeat alarm'))


class StrictRefreshTests(ServiceTests):
    def test_cooldown_is_failure_even_with_fresh_cache(self):
        self.service.refresh(); self.finish()
        self.request(force=True)
        self.assertIsNone(self.events[-1][0])
        self.assertEqual('unavailable', self.events[-1][1])

    def test_failure_never_returns_old_data_but_normal_reports_keep_stale_fallback(self):
        self.service.refresh(); self.finish()
        self.tick = 61
        self.provider.fetch = Mock(side_effect=WeatherError('network'))
        self.request(force=True); self.finish()
        self.assertEqual((None, 'network', False), self.events[-1])
        self.request()
        self.assertIsNotNone(self.events[-1][0])

    def test_success_fetches_and_current_report_is_available(self):
        self.service.refresh(); self.finish()
        old = self.service.cache
        self.tick = 61
        self.request(force=True)
        self.assertEqual('wait', self.events[-1])
        self.finish()
        self.assertIsNot(old, self.service.cache)
        self.assertEqual((self.service.cache.data, None, False), self.events[-1])

    def test_air_failure_does_not_mask_weather_failure_or_success(self):
        self.settings.current['us_aqi'] = True
        self.service.configure(self.settings, self.service.location)
        self.provider.fetch_air = Mock(side_effect=WeatherError('network'))
        self.request(force=True); self.finish()
        self.assertIsNotNone(self.events[-1][0])
        self.tick = 1000
        self.provider.fetch = Mock(side_effect=WeatherError('rate', 600))
        self.request(force=True); self.finish()
        self.assertEqual((None, 'rate', False), self.events[-1])


class RefreshRoutesTests(WeatherMenuTests):
    def test_three_routes_use_current_report_in_both_languages(self):
        plugin_tree = ast.parse((ROOT / 'addon/globalPlugins/awqati/nvda_adapter/plugin.py').read_text('utf8'))
        panel_tree = ast.parse((ROOT / 'addon/globalPlugins/awqati/nvda_adapter/weather_settings.py').read_text('utf8'))
        script = next(n for n in ast.walk(plugin_tree) if isinstance(n, ast.FunctionDef) and n.name == 'script_weatherRefresh')
        self.assertFalse(any(k.arg == 'gesture' for d in script.decorator_list for k in d.keywords))
        script.decorator_list = []
        panel = next(n for n in panel_tree.body if isinstance(n, ast.ClassDef) and n.name == 'WeatherSettingsPanel')
        refresh = next(n for n in panel.body if isinstance(n, ast.FunctionDef) and n.name == 'refresh_now')
        scope = {}
        exec(compile(ast.Module(body=[script, refresh], type_ignores=[]), 'routes', 'exec'), scope)
        for language in ('ar', 'en'):
            for route in ('shortcut', 'settings'):
                control = self.control(enabled=True, language=language)
                control.last_report = 'future'
                control.select = Mock()
                if route == 'shortcut': scope['script_weatherRefresh'](SimpleNamespace(_weather=control, _terminated=False), None)
                elif route == 'settings': scope['refresh_now'](SimpleNamespace(control=control), None)
                control.select.assert_called_once_with('current', force=True)
                control.close()

    def test_wait_is_announced_exactly_once_before_success_or_error(self):
        for language in ('ar', 'en'):
            for failure in (True, False):
                control = self.control(language=language)
                data = object()
                def request(report, ready, waiting, force):
                    self.assertEqual('current', report)
                    self.assertTrue(force)
                    waiting()
                    ready(None if failure else data, 'network' if failure else None, False)
                self.service.request.side_effect = request
                formatter = Mock()
                formatter.format.return_value = 'fresh current report'
                formatter.tr.return_value = 'missing'
                control.formatter = lambda: formatter
                control.location_name = lambda: 'Riyadh'
                control.refresh_now()
                spoken = [c.args[0] for c in control.speak.call_args_list]
                self.assertEqual('يُرجى الانتظار' if language == 'ar' else 'Please wait', spoken[0])
                self.assertEqual(2, len(spoken))
                self.assertEqual(not failure, spoken[-1] == 'fresh current report')
                control.close()
