"""Absolute-time minute rounding must preserve DST folds and valid civil time."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'addon/globalPlugins'))
from awqati.domain import PrayerCalculator
from awqati.infrastructure import BundledTimezoneProvider

class FinalRoundingTests(unittest.TestCase):
    def test_repeated_hour_preserves_absolute_instant_and_fold(self):
        zone=BundledTimezoneProvider().get_timezone('Europe/London')
        for utc,expected in (
            ('2026-10-25T01:30:45+00:00','2026-10-25T01:31:00+00:00'),
            ('2026-10-25T00:59:45+00:00','2026-10-25T01:00:00+00:00'),
            ('2026-03-29T00:59:45+00:00','2026-03-29T01:00:00+00:00')):
            with self.subTest(utc=utc):
                value=datetime.fromisoformat(utc).astimezone(zone)
                result=PrayerCalculator._round_minute(value)
                self.assertEqual(result.astimezone(timezone.utc),datetime.fromisoformat(expected))
                canonical=result.astimezone(timezone.utc).astimezone(zone)
                self.assertEqual(result.isoformat(),canonical.isoformat())
                self.assertEqual(result.fold,canonical.fold)

    def test_all_seconds_at_both_transition_boundaries(self):
        zone=BundledTimezoneProvider().get_timezone('Europe/London')
        for origin in (datetime(2026,3,29,0,58,tzinfo=timezone.utc),datetime(2026,10,25,0,58,tzinfo=timezone.utc)):
            for second in range(3720):
                instant=origin+timedelta(seconds=second,microseconds=750000)
                result=PrayerCalculator._round_minute(instant.astimezone(zone))
                expected=(instant+timedelta(seconds=30)).replace(second=0,microsecond=0)
                self.assertEqual(result.astimezone(timezone.utc),expected)
                self.assertLessEqual(abs((result.astimezone(timezone.utc)-instant).total_seconds()),30)

    def test_fixed_offset_policy_and_midnight_are_unchanged(self):
        zone=timezone(timedelta(hours=3))
        for second in (0,29,30,59):
            value=datetime(2026,12,31,23,59,second,tzinfo=zone)
            expected=(value+timedelta(seconds=30)).replace(second=0,microsecond=0)
            self.assertEqual(PrayerCalculator._round_minute(value),expected)

if __name__=='__main__':unittest.main()
