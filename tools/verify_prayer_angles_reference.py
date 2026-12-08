"""Independent unmodified LGPL PrayTimes 2.3 angle calculation comparison.

The downloaded file retains its own attribution and is never packaged. Its
interval implementation uses subtraction, so interval correctness is checked
against the documented positive 90/120-minute rule in the production tests.
"""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import sys
from datetime import date, datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'addon/globalPlugins'))
from awqati.application import PrayerService
from awqati.domain import AsrMethod, CalculationMethod, HighLatitudeRule, PrayerCalculationRequest
from awqati.infrastructure import BundledCalculationMethodRepository, BundledTimezoneProvider

def main():
    evidence=ROOT/'docs/prayer_angles'
    source=evidence/'praytimes_reference.py'
    spec=importlib.util.spec_from_file_location('independent_praytimes',source)
    ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    service=PrayerService(BundledCalculationMethodRepository(),BundledTimezoneProvider())
    cases=[]
    for city,lat,lon,zone in [('Riyadh',24.6877,46.7219,'Asia/Riyadh'),
        ('Makkah',21.4225,39.8262,'Asia/Riyadh'),('Cairo',30.0444,31.2357,'Africa/Cairo'),
        ('London',51.5074,-0.1278,'Europe/London'),('Jakarta',-6.2088,106.8456,'Asia/Jakarta'),
        ('New York',40.7128,-74.006,'America/New_York')]:
        for month,day in ((1,15),(3,5),(6,21),(9,22)):
            for angle in (10,15,18.25,19.5,22):
                for rule,high in ((HighLatitudeRule.ANGLE_BASED,'AngleBased'),
                    (HighLatitudeRule.ONE_SEVENTH,'OneSeventh'),(HighLatitudeRule.NIGHT_MIDDLE,'NightMiddle')):
                    calendar=date(2026,month,day)
                    calculator=ref.PrayTimes()
                    calculator.settings=copy.deepcopy(calculator.settings)
                    calculator.offset=copy.deepcopy(calculator.offset)
                    calculator.numIterations=2
                    calculator.adjust(dict(fajr=angle,isha=angle,maghrib='0 min',dhuhr='0 min',
                        asr='Standard',highLats=high))
                    expected=calculator.getTimes(calendar,(lat,lon),0,format='Float')
                    actual=service.calculate(PrayerCalculationRequest(calendar,lat,lon,zone,
                        CalculationMethod.MWL,AsrMethod.STANDARD,rule,
                        fajr_angle_override=angle,isha_angle_override=angle))
                    errors={}
                    for name in ('fajr','isha'):
                        utc=getattr(actual,name).astimezone(timezone.utc)
                        hours=(utc-datetime.combine(calendar,datetime.min.time(),timezone.utc)).total_seconds()/3600
                        errors[name]=round(abs((hours-expected[name]+12)%24-12)*60,6)
                    cases.append(dict(city=city,date=str(calendar),angle=angle,rule=rule.value,
                        differencesMinutes=errors))
    result=dict(source='https://github.com/abodehq/Pray-Times/blob/master/Code/v2/python/praytimes.py',
        gitBlob='ce20d8c41d1d1891f82c3d3ba76e1066e3f85178',
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),cases=len(cases),
        maxDifferenceMinutes=max(v for c in cases for v in c['differencesMinutes'].values()),
        toleranceMinutes=0.51,passed=all(v<=0.51 for c in cases for v in c['differencesMinutes'].values()),
        details=cases)
    (evidence/'independent_reference.json').write_text(json.dumps(result,indent=2),'utf-8')
    print({k:v for k,v in result.items() if k!='details'})
    assert result['passed']

if __name__=='__main__':main()
