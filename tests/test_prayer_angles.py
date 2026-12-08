"""Task two regression, independent overrides, persistence and request wiring."""
from dataclasses import replace
from datetime import date, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'addon/globalPlugins'),str(ROOT)]
from awqati.domain import (AsrMethod, CalculationMethod, HighLatitudeRule, PrayerCalculationRequest,
    PrayerName, PrayerCorrections, default_settings, validate_settings, complete_prayer_times)
from awqati.domain.prayer import PRAYER_ANGLE_CHOICES, effective_method_definition
from awqati.application import PrayerService
from awqati.infrastructure import BundledCalculationMethodRepository, BundledTimezoneProvider, JsonSettingsRepository
from awqati.infrastructure.settings_repository import _encode, InvalidSettingsDataError, SettingsWriteError
from tools.prayer_angles_baseline import requests, signature


class PrayerAnglesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.methods=BundledCalculationMethodRepository()
        cls.service=PrayerService(cls.methods,BundledTimezoneProvider())

    def request(self, **kwargs):
        base=PrayerCalculationRequest(date(2026,1,15),24.6877,46.7219,'Asia/Riyadh',
            CalculationMethod.MAKKAH,AsrMethod.STANDARD,HighLatitudeRule.AUTO,is_ramadan=False)
        return replace(base,**kwargs)

    def test_frozen_previous_engine_4000_cases_exact(self):
        previous=json.loads((ROOT/'docs/prayer_angles/baseline.json').read_text('utf-8'))
        current=[]
        for request in requests():
            try: current.append(signature(self.service.calculate(request)))
            except ValueError as error: current.append(dict(error=type(error).__name__,message=str(error)))
        self.assertEqual(current,previous)
        self.assertEqual(len(current),4000)

    def test_four_states_for_every_method_and_no_shared_mutation(self):
        for code in CalculationMethod:
            request=self.request(calculation_method=code,country_code='SA')
            original=self.service.calculate(request)
            definition=None if code is CalculationMethod.AUTO else self.methods.get_method(code)
            for fajr,isha in ((14.5,None),(None,14.5),(14.5,14.5)):
                result=self.service.calculate(replace(request,fajr_angle_override=fajr,isha_angle_override=isha))
                for prayer in PrayerName:
                    if (prayer is PrayerName.FAJR and fajr is not None) or (prayer is PrayerName.ISHA and isha is not None):
                        self.assertNotEqual(getattr(result,prayer.value),getattr(original,prayer.value),(code,prayer))
                    else: self.assertEqual(getattr(result,prayer.value),getattr(original,prayer.value))
            self.assertEqual(signature(self.service.calculate(request)),signature(original))
            if definition is not None: self.assertIs(self.methods.get_method(code),definition)

    def test_disabled_overrides_bypass_resolver_and_preserve_definition_identity(self):
        from awqati.domain import PrayerCalculator
        calculator=PrayerCalculator()
        original=calculator._calculate_hours
        seen=[]
        def capture(*args):
            seen.append(args[-1])
            return original(*args)
        definition=self.methods.get_method(CalculationMethod.MAKKAH)
        with patch('awqati.domain.prayer.effective_method_definition',side_effect=AssertionError('must bypass')):
            with patch.object(calculator,'_calculate_hours',side_effect=capture):
                service=PrayerService(self.methods,BundledTimezoneProvider(),calculator=calculator)
                service.calculate(self.request())
        self.assertTrue(seen)
        self.assertTrue(all(value is definition for value in seen))

    def test_original_arithmetic_methods_unchanged(self):
        import ast
        relative='addon/globalPlugins/awqati/domain/prayer.py'
        before=ast.parse((ROOT/'docs/prayer_angles/before'/relative).read_text('utf-8'))
        after=ast.parse((ROOT/relative).read_text('utf-8'))
        def methods(tree):
            cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PrayerCalculator')
            return {n.name:n for n in cls.body if isinstance(n,ast.FunctionDef)}
        old,new=methods(before),methods(after)
        self.assertEqual(set(old),set(new))
        for name,node in new.items():
            if name=='_round_minute':
                # Final audit fix: only the rounding clock changes to UTC.
                # Keep a strict AST pin; DST behavior has separate regressions.
                expected=ast.parse('''@staticmethod
def _round_minute(value: datetime) -> datetime:
    rounded = (value.astimezone(_UTC) + timedelta(seconds=30)).replace(second=0, microsecond=0)
    return rounded.astimezone(value.tzinfo)
''').body[0]
                self.assertEqual(ast.dump(node),ast.dump(expected),name)
                continue
            if name=='calculate':
                # Only the explicit non-null override branch precedes the old body.
                branch=node.body.pop(1)
                self.assertIsInstance(branch,ast.If)
                self.assertIn('effective_method_definition',ast.unparse(branch))
            self.assertEqual(ast.dump(node),ast.dump(old[name]),name)

    def test_eight_events_and_next_day_against_frozen_original_engine(self):
        import dataclasses
        import hashlib
        from enum import Enum
        from awqati.domain import PrayerCalculator
        path=ROOT/'docs/prayer_angles/before/addon/globalPlugins/awqati/domain/prayer.py'
        pinned=json.loads((ROOT/'docs/prayer_angles/source_before.json').read_text('utf-8'))['hashes']
        relative=str(path.relative_to(ROOT/'docs/prayer_angles/before'))
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),pinned[relative])
        spec=importlib.util.spec_from_file_location('prayer_engine_before_angles',path)
        old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
        def original(request):
            args={}
            for field in dataclasses.fields(old.PrayerCalculationRequest):
                value=getattr(request,field.name)
                if isinstance(value,Enum):value=getattr(old,type(value).__name__)(value.value)
                if field.name=='corrections':value=old.PrayerCorrections(**dict(value.as_mapping()))
                args[field.name]=value
            effective=request.calculation_method
            if effective is CalculationMethod.AUTO:effective=self.methods.country_resolver.resolve(request.country_code)
            definition=self.methods.get_method(effective)
            args_def={f.name:getattr(definition,f.name) for f in dataclasses.fields(definition)}
            args_def['code']=old.CalculationMethod(effective.value)
            return old.PrayerCalculator().calculate(old.PrayerCalculationRequest(**args),
                old.CalculationMethodDefinition(**args_def),BundledTimezoneProvider().get_timezone(request.timezone_id),
                effective_method=old.CalculationMethod(effective.value))
        for request in requests():
            tomorrow=replace(request,local_date=request.local_date+timedelta(days=1))
            try:
                before=complete_prayer_times(original(request),original(tomorrow).fajr)
            except ValueError as expected:
                with self.assertRaises(ValueError) as actual:
                    complete_prayer_times(self.service.calculate(request),self.service.calculate(tomorrow).fajr)
                self.assertEqual(type(expected).__name__,type(actual.exception).__name__)
                self.assertEqual(str(expected),str(actual.exception))
                continue
            after=complete_prayer_times(self.service.calculate(request),self.service.calculate(tomorrow).fajr)
            self.assertEqual([(e.name,e.occurs_at.isoformat()) for e in before.events],
                [(e.name,e.occurs_at.isoformat()) for e in after.events])

    def test_interval_and_ramadan_replaced_then_restored(self):
        for code in (CalculationMethod.MAKKAH,CalculationMethod.GULF,CalculationMethod.QATAR,CalculationMethod.PORTUGAL):
            for ramadan in (False,True):
                r=self.request(calculation_method=code,is_ramadan=ramadan)
                before=self.service.calculate(r)
                result=self.service.calculate(replace(r,isha_angle_override=17.5,is_ramadan=None))
                self.assertIsNone(result.metadata.isha_interval_minutes)
                self.assertNotEqual(result.isha,before.isha)
                self.assertEqual(signature(self.service.calculate(r)),signature(before))

    def test_custom_isha_does_not_require_lunar_provider(self):
        self.service.calculate(self.request(isha_angle_override=18,is_ramadan=None))
        lunar=unittest.mock.Mock()
        lunar.from_gregorian.side_effect=RuntimeError('unavailable')
        service=PrayerService(self.methods,BundledTimezoneProvider(),lunar_calendar=lunar)
        service.calculate(self.request(isha_angle_override=18,is_ramadan=None))
        lunar.from_gregorian.assert_not_called()

    def test_effective_angles_drive_all_high_latitude_rules_and_polar_fallback(self):
        for latitude in (51.5074,69.6492,-69.6492):
            for rule in HighLatitudeRule:
                r=self.request(local_date=date(2026,6,21),latitude=latitude,longitude=18.9553,
                    timezone_id='Europe/Oslo',high_latitude_rule=rule,
                    fajr_angle_override=13.5,isha_angle_override=16.5)
                result=self.service.calculate(r)
                # Compare to explicit immutable definition without request overrides.
                definition=effective_method_definition(self.methods.get_method(CalculationMethod.MAKKAH),r)
                plain=replace(r,fajr_angle_override=None,isha_angle_override=None)
                from awqati.domain import PrayerCalculator
                expected=PrayerCalculator().calculate(plain,definition,
                    BundledTimezoneProvider().get_timezone(r.timezone_id),effective_method=CalculationMethod.MAKKAH)
                self.assertEqual(signature(result),signature(expected))

    def test_corrections_still_last_and_independent(self):
        r=self.request(fajr_angle_override=18.25,isha_angle_override=17.75)
        before=self.service.calculate(r)
        after=self.service.calculate(replace(r,corrections=PrayerCorrections(fajr=3,isha=-2)))
        self.assertEqual(after.fajr-before.fajr,timedelta(minutes=3))
        self.assertEqual(after.isha-before.isha,timedelta(minutes=-2))

    def test_invalid_values_rejected_at_both_boundaries(self):
        for value in (True,False,'18',float('nan'),float('inf'),0,-1,30,31,[],{}):
            for field in ('fajr_angle_override','isha_angle_override'):
                with self.assertRaises(ValueError): self.request(**{field:value})
                settings=default_settings();setattr(settings.prayer,field,value)
                with self.assertRaises(ValueError):validate_settings(settings)

    def test_engine_limits_and_decimal_precision(self):
        for value in (0.01,10,18.25,18.1234567890123,22,29.99):
            result=self.service.calculate(self.request(fajr_angle_override=value,isha_angle_override=value))
            self.assertIsNotNone(result.fajr)
            with tempfile.TemporaryDirectory() as tmp:
                repo=JsonSettingsRepository(Path(tmp)/'settings.json')
                settings=default_settings();settings.prayer.fajr_angle_override=value
                settings.prayer.isha_angle_override=value;repo.save(settings)
                self.assertEqual(repo.load(),settings)

    def test_explicit_angle_equal_to_method_remains_distinct_from_default(self):
        default=self.request()
        explicit=replace(default,fajr_angle_override=18.5)
        self.assertEqual(signature(self.service.calculate(default)),signature(self.service.calculate(explicit)))
        with tempfile.TemporaryDirectory() as tmp:
            repo=JsonSettingsRepository(Path(tmp)/'settings.json');settings=default_settings()
            settings.prayer.fajr_angle_override=18.5;repo.save(settings)
            self.assertEqual(repo.load().prayer.fajr_angle_override,18.5)
            settings.prayer.calculation_method=CalculationMethod.FRANCE;repo.save(settings)
            self.assertEqual(repo.load().prayer.fajr_angle_override,18.5)
            settings.prayer.fajr_angle_override=None;repo.save(settings)
            self.assertIsNone(repo.load().prayer.fajr_angle_override)

    def test_additive_schema_read_does_not_rewrite_and_save_is_atomic(self):
        for schema in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'settings.json';repo=JsonSettingsRepository(path)
                old=_encode(default_settings());old['schemaVersion']=schema
                if schema==1:del old['weather']
                del old['prayer']['fajrAngleOverride'];del old['prayer']['ishaAngleOverride']
                original=json.dumps(old).encode();path.write_bytes(original)
                loaded=repo.load();self.assertIsNone(loaded.prayer.fajr_angle_override)
                self.assertIsNone(loaded.prayer.isha_angle_override);self.assertEqual(path.read_bytes(),original)
                loaded.prayer.fajr_angle_override=18.25
                with patch('awqati.infrastructure.settings_repository.os.replace',side_effect=OSError('test failure')):
                    with self.assertRaises(SettingsWriteError):repo.save(loaded)
                self.assertEqual(path.read_bytes(),original)
                repo.save(loaded);self.assertEqual(repo.load(),loaded)
                if schema==1:self.assertEqual(path.with_name('settings.json.schema1.bak').read_bytes(),original)

    def test_invalid_saved_override_does_not_reset_or_overwrite_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'settings.json';data=_encode(default_settings())
            data['prayer']['ishaAngleOverride']='bad';path.write_text(json.dumps(data),'utf-8')
            original=path.read_bytes()
            with self.assertRaises(InvalidSettingsDataError):JsonSettingsRepository(path).load()
            self.assertEqual(path.read_bytes(),original)

    def test_all_bundled_angles_are_in_short_native_choice_range(self):
        self.assertEqual(len(PRAYER_ANGLE_CHOICES),25)
        for code in tuple(CalculationMethod)[1:]:
            definition=self.methods.get_method(code)
            self.assertIn(definition.fajr_angle,PRAYER_ANGLE_CHOICES)
            if definition.isha_angle is not None:self.assertIn(definition.isha_angle,PRAYER_ANGLE_CHOICES)

    def test_next_day_fajr_updates_both_night_boundaries(self):
        r=self.request(local_date=date(2026,3,10))
        old=self.service.calculate(r);next_old=self.service.calculate(replace(r,local_date=r.local_date+timedelta(days=1)))
        new=self.service.calculate(replace(r,fajr_angle_override=14))
        next_new=self.service.calculate(replace(r,local_date=r.local_date+timedelta(days=1),fajr_angle_override=14))
        before=complete_prayer_times(old,next_old.fajr);after=complete_prayer_times(new,next_new.fajr)
        for name in ('midnight','lastThird'):
            a=next(e.occurs_at for e in before.events if e.name.value==name)
            b=next(e.occurs_at for e in after.events if e.name.value==name)
            self.assertGreater(b,a)

    def test_every_production_request_site_passes_both_settings(self):
        import ast
        found=0
        for path in (ROOT/'addon/globalPlugins/awqati').rglob('*.py'):
            tree=ast.parse(path.read_text('utf-8'))
            for node in ast.walk(tree):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='PrayerCalculationRequest':
                    found+=1
                    self.assertTrue({'fajr_angle_override','isha_angle_override'} <= {k.arg for k in node.keywords},str(path))
        self.assertEqual(found,4)

    def test_alert_rebuild_discards_previous_angles_including_next_fajr(self):
        from datetime import timezone
        from awqati.domain import Instant, Location, StoredLocation, LocationKind
        from awqati.application.prayer_clock_rebuild_source import _PreparedAlertData
        settings=default_settings()
        settings.location=StoredLocation(LocationKind.CUSTOM,
            Location('angle-test','Test Riyadh',24.6877,46.7219,'Asia/Riyadh'))
        settings.prayer.calculation_method=CalculationMethod.MWL
        data=_PreparedAlertData(lambda:settings,self.service,BundledTimezoneProvider())
        start=Instant(datetime(2026,1,15,tzinfo=timezone.utc))
        end=Instant(datetime(2026,1,16,tzinfo=timezone.utc))
        data.prepare(start,end,None)
        previous_days=data._days
        previous_events=data.timeline(start,end)
        settings.prayer.fajr_angle_override=14.5;settings.prayer.isha_angle_override=14.5
        data.prepare(start,end,None)
        self.assertIsNot(data._days,previous_days)
        for day,old in previous_days.items():
            new=data._days[day]
            self.assertNotEqual(old.fajr,new.fajr)
            self.assertNotEqual(old.isha,new.isha)
            for name in ('sunrise','dhuhr','asr','maghrib'):self.assertEqual(getattr(old,name),getattr(new,name))
        self.assertNotEqual(previous_events,data.timeline(start,end))
        settings.prayer.fajr_angle_override=None;settings.prayer.isha_angle_override=None
        data.prepare(start,end,None)
        self.assertEqual(previous_days,data._days)
        self.assertEqual(previous_events,data.timeline(start,end))

    def test_apply_and_clear_overrides_rebuild_all_dependent_scopes(self):
        from copy import deepcopy
        from datetime import timezone
        from types import SimpleNamespace
        from awqati.application import AlertScheduler, AlertCoordinator, SettingsService
        from awqati.domain import Instant
        class Repository:
            def __init__(self):
                self.value=default_settings()
                self.value.clock.automatic_alert_enabled=True
                self.value.adhkar.morning.enabled=True
                self.value.adhkar.evening.enabled=True
                self.value.adhkar.friday_hour.enabled=True
            def load(self):return deepcopy(self.value)
            def save(self,value):self.value=deepcopy(value)
        clock=SimpleNamespace(now=lambda:Instant(datetime(2026,1,15,tzinfo=timezone.utc)))
        service=SettingsService(Repository(),clock)
        scheduler=AlertScheduler(clock,lambda:service.runtime_settings)
        calls=[]
        coordinator=AlertCoordinator(scheduler,service.events,lambda now,reason,scope:(calls.append(scope) or ()))
        expected={'prayer','clock','adhkar.morning','adhkar.evening','adhkar.friday'}
        for field in ('fajr_angle_override','isha_angle_override'):
            for value in (18.5,None):
                calls.clear();draft=service.open_draft();setattr(draft.settings.prayer,field,value)
                service.apply(draft)
                self.assertEqual(set(calls),expected)
        calls.clear();service.apply(service.open_draft())
        self.assertEqual(calls,[])
        coordinator.close()

if __name__=='__main__':unittest.main()
