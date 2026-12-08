"""Three-report menu regression and exact .5 preservation outside the fallback."""
import ast
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, call
import zipfile

import test_weather_menu_822 as menu_harness

ROOT = Path(__file__).resolve().parents[1]


class ThreeReportMenuTests(unittest.TestCase):
    def test_menu_keeps_each_report_independent_and_deferred_in_both_languages(self):
        # This is a dispatch regression, deliberately NOT a native-popup acceptance test.
        for language, labels in (
            ('ar', ('الحالة الجوية الحالية', 'توقعات اليوم', 'توقعات الأيام القادمة')),
            ('en', ('Current weather', "Today's forecast", 'Coming days forecast'))):
            harness = menu_harness.WeatherMenuTests()
            control = harness.control(enabled=True, language=language)
            self.assertEqual(list(labels), [i.label for i in control.weather_menu.items])
            control.select = Mock()
            for index, report in enumerate(('current', 'today', 'future')):
                count = control.select.call_count
                control.weather_menu.bindings[index](None)
                self.assertEqual(count, control.select.call_count)
                fn, args = harness.queued.pop(); fn(*args)
                self.assertEqual(call(report, text=True, menu=True), control.select.call_args)
            control.close()
            self.assertEqual([], harness.tools.items)

    def test_settings_and_shortcut_refresh_routes_are_retained(self):
        harness = menu_harness.WeatherMenuTests()
        control = harness.control(language='ar')
        control.select = Mock()
        control.refresh_now()
        control.select.assert_called_once_with('current', force=True)
        control.close()
        harness.test_gestures_keep_their_original_routes_and_termination_guard()

    def test_new_archive_preserves_everything_except_menu_registration_and_version(self):
        base = ROOT / 'delivery-local/alarm-weather-fix-20261122/awqati-8.2.3-dev20261122.5.nvda-addon'
        target = ROOT / 'delivery-local/weather-menu-fallback-20261122/awqati-8.2.3-dev20261122.6.nvda-addon'
        entry = 'globalPlugins/awqati/nvda_adapter/weather_control.py'
        with zipfile.ZipFile(base) as old, zipfile.ZipFile(target) as new:
            self.assertEqual(old.namelist(), new.namelist())
            self.assertEqual({'manifest.ini', entry}, {n for n in old.namelist() if old.read(n) != new.read(n)})
            before, after = ast.parse(old.read(entry)), ast.parse(new.read(entry))
            actions = next(n for n in ast.walk(before) if isinstance(n, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == 'actions' for t in n.targets))
            self.assertEqual('تحديث معلومات الطقس الآن', actions.value.elts.pop().elts[0].value)
            self.assertEqual(ast.dump(before), ast.dump(after))
            self.assertIn(b'version = 8.2.3-dev20261122.6', new.read('manifest.ini'))
