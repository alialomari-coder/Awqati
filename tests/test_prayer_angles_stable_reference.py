"""Immutable stable-release evidence and the owner's manual comparison CSVs."""
from collections import Counter
import csv
from datetime import date, datetime, timedelta
import gzip
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'addon/globalPlugins'),str(ROOT)]
from tools.prayer_angles_stable_reference import EVIDENCE, Engine, STABLE_SHA256, TEST_DATE, digest


class StablePrayerReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((EVIDENCE/'reference_manifest.json').read_text('utf-8'))
        cls.comparison=json.loads((EVIDENCE/'comparison_summary.json').read_text('utf-8'))

    def test_reference_and_candidate_archives_are_pinned_and_independent(self):
        self.assertEqual(self.manifest['stablePackageSha256'],STABLE_SHA256)
        self.assertEqual(digest(self.manifest['stablePackage']),STABLE_SHA256)
        self.assertEqual(digest(self.manifest['reference']),self.manifest['referenceSha256'])
        for supplement in self.manifest['supplements']:
            self.assertEqual(digest(supplement['reference']),supplement['referenceSha256'])
        receipt=json.loads((EVIDENCE.parent/'verification_artifact.json').read_text('utf-8'))
        self.assertEqual(self.comparison['candidateSha256'],receipt['sha256'])
        self.assertEqual(digest(receipt['package']),receipt['sha256'])
        self.assertNotEqual(receipt['sha256'],STABLE_SHA256)

    def test_exhaustive_declared_dimensions_and_zero_tolerance(self):
        groups=self.comparison['groups']
        self.assertEqual(groups['dammam365'],365*20*2*5)
        self.assertEqual(groups['allCities'],235760)
        self.assertGreater(groups['allTimezones'],500)
        self.assertEqual(groups['special'],12*20*2*5*8)
        self.assertEqual(groups['ramadanCorrections'],20*3*2)
        self.assertEqual(groups['timezoneTransitions'],6*12*20*2*5)
        self.assertEqual(self.comparison['records'],sum(groups.values()))
        self.assertEqual(self.comparison['mismatches'],0)
        self.assertEqual(self.comparison['absoluteTolerance'],0)
        self.assertEqual(self.comparison['relativeTolerance'],0)
        self.assertFalse(self.comparison['customizationResolverCalled'])
        self.assertTrue(self.comparison['cityInventoriesIdentical'])
        self.assertTrue(self.comparison['passed'])
        self.assertEqual((EVIDENCE/'mismatches.jsonl').read_bytes(),b'')

    def test_inventory_and_every_annual_date_were_audited(self):
        audit=json.loads((EVIDENCE/'coverage_audit.json').read_text('utf-8'))
        self.assertTrue(audit['passed'])
        self.assertEqual(audit['uniqueCities'],235760)
        self.assertEqual(audit['uniqueTimezones'],598)
        self.assertEqual(audit['dammamCombinations'],200)
        self.assertEqual(audit['daysPerCombination'],365)
        self.assertEqual(audit['missingOrDuplicateAnnualDates'],0)
        self.assertTrue(audit['cityCoordinatesAndTimezonesVerified'])
        self.assertGreater(audit['rawFinalFloatComponents'],4_000_000)
        self.assertGreater(audit['unroundedInstants'],4_000_000)

    def test_reference_contains_internal_floats_not_only_display_strings(self):
        with gzip.open(self.manifest['reference'],'rt',encoding='utf-8') as stream:
            record=json.loads(next(stream))
        observation=record['reference']
        for day in ('today','tomorrow'):
            for value in observation[day]['rawFinalHours'].values():
                self.assertEqual(float.fromhex(value).hex(),value)
            self.assertEqual(len(observation[day]['beforeRounding']),6)
            self.assertTrue(any(datetime.fromisoformat(v).microsecond for v in observation[day]['beforeRounding'].values()))
        self.assertEqual(len(observation['eightEvents']),8)
        self.assertIn('nightFromUnroundedEndpoints',observation)

    def test_manual_csv_has_thirty_consecutive_days_and_explicit_settings(self):
        path=EVIDENCE/'dammam_next_30_days_8.2.3.csv'
        with path.open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
        self.assertEqual(len(rows),30)
        self.assertEqual([r['التاريخ'] for r in rows],[(TEST_DATE+timedelta(days=i)).isoformat() for i in range(1,31)])
        for row in rows:
            self.assertEqual(row['طريقة الحساب المختارة'],'AUTO')
            self.assertEqual(row['طريقة الحساب الفعلية'],'MAKKAH')
            self.assertEqual(row['المنطقة الزمنية'],'Asia/Riyadh')
            self.assertEqual(row['زاوية الفجر'],'حسب طريقة الحساب')
            self.assertEqual(row['زاوية العشاء'],'حسب طريقة الحساب')
            self.assertTrue(all(v==0 for v in json.loads(row['التصحيحات بالدقائق']).values()))
            self.assertEqual(row['تصحيح منتصف الليل بالدقائق'],'0')
            self.assertEqual(row['تصحيح الثلث الأخير بالدقائق'],'0')
        for name,record in self.manifest['csvFiles'].items():
            self.assertEqual(digest(EVIDENCE/name),record['sha256'])

    def test_all_six_hundred_manual_rows_equal_candidate_eight_events(self):
        from awqati.domain import CalculationMethod
        engine=Engine('awqati')
        mapping={'fajr':'الفجر','sunrise':'الشروق','dhuhr':'الظهر','asr':'العصر','maghrib':'المغرب',
            'isha':'العشاء','midnight':'منتصف الليل','last_third_start':'بداية الثلث الأخير'}
        with (EVIDENCE/'dammam_next_30_days_all_methods_8.2.3.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream))
        self.assertEqual(len(rows),600)
        self.assertEqual(Counter(r['طريقة الحساب المختارة'] for r in rows),{m.value:30 for m in CalculationMethod})
        for row in rows:
            config=dict(latitude=float(row['خط العرض']),longitude=float(row['خط الطول']),
                timezone=row['المنطقة الزمنية'],country='SA',method=row['طريقة الحساب المختارة'],
                asr=row['طريقة العصر'],highLatitude=row['معالجة خطوط العرض العليا'],
                corrections=json.loads(row['التصحيحات بالدقائق']),ramadan='calendar')
            observation=engine.observe(config,date.fromisoformat(row['التاريخ']))
            for key,label in mapping.items():
                self.assertEqual(datetime.fromisoformat(observation['eightEvents'][key]).strftime('%H:%M'),row[label])
            self.assertEqual(observation['tomorrow']['times']['fajr'],row['فجر الغد'])

    def test_manual_raw_csv_matches_all_internal_candidate_bits(self):
        engine=Engine('awqati')
        with (EVIDENCE/'dammam_next_30_days_unrounded_8.2.3.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream))
        self.assertEqual(len(rows),30)
        config=dict(latitude=26.43442,longitude=50.10326,timezone='Asia/Riyadh',country='SA',
            method='AUTO',asr='STANDARD',highLatitude='AUTO',corrections={p:0 for p in ('fajr','sunrise','dhuhr','asr','maghrib','isha')},
            ramadan='calendar')
        for row in rows:
            observation=engine.observe(config,date.fromisoformat(row['date']))
            for p,v in observation['today']['rawFinalHours'].items():self.assertEqual(v,row[p+'_hours_hex'])
            for p,v in observation['today']['beforeRounding'].items():self.assertEqual(v,row[p+'_before_rounding'])

if __name__=='__main__':unittest.main()
