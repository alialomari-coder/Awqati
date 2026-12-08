"""Independent JPL DE441 twilight audit; development only, never packaged.

Observe the production rounding input. JPL airless topocentric elevations at
three nearby instants independently locate the solar-centre crossing. A quadratic
interpolation avoids treating the production time as the reference answer.
"""
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from dataclasses import replace
import csv, io, json, sys, math, hashlib, importlib.util, time
import urllib.request, urllib.parse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/final-review'
PACKAGED='--package' in sys.argv
sys.path[:0] = [str(OUT/'candidate/globalPlugins' if PACKAGED else ROOT/'addon/globalPlugins')]
from awqati.domain import PrayerCalculator, PrayerCalculationRequest, CalculationMethod, AsrMethod, HighLatitudeRule
from awqati.application import PrayerService
from awqati.infrastructure import BundledCalculationMethodRepository, BundledTimezoneProvider

class Observer(PrayerCalculator):
    def _round_minute(self, value):
        self.raw.append(value)
        return super()._round_minute(value)

SITES = [('Dammam',26.4207,50.0888,'Asia/Riyadh'),('Riyadh',24.7136,46.6753,'Asia/Riyadh'),
    ('Makkah',21.4225,39.8262,'Asia/Riyadh'),('Madinah',24.4672,39.6111,'Asia/Riyadh'),
    ('New York',40.7128,-74.006,'America/New_York'),('Sydney',-33.8688,151.2093,'Australia/Sydney'),
    ('London',51.5074,-.1278,'Europe/London')]
DATES = ['2024-02-29','2025-12-31','2026-01-01','2026-01-31','2026-03-20',
         '2026-03-29','2026-06-20','2026-06-21','2026-06-22','2026-09-23','2026-10-25','2026-12-21']

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    obs=Observer(); methods=BundledCalculationMethodRepository(); zones=BundledTimezoneProvider()
    service=PrayerService(methods,zones,calculator=obs)
    records=[]; comparisons=[]; sensitivity=[]; history=[]
    # Separately load the preserved pre-angle module, without candidate imports.
    oldpath=ROOT/'docs/prayer_angles/before/addon/globalPlugins/awqati/domain/prayer.py'
    spec=importlib.util.spec_from_file_location('pre_angles_audit',oldpath)
    old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
    class OldObserver(old.PrayerCalculator):
        def _round_minute(self,value):
            self.raw.append(value);return super()._round_minute(value)
    previous=OldObserver()
    started=time.perf_counter()
    for city,lat,lon,zone in SITES:
        site_records=[]; times=[]
        for text in DATES:
            for method in (CalculationMethod.MWL,CalculationMethod.MAKKAH):
                req=PrayerCalculationRequest(date.fromisoformat(text),lat,lon,zone,method,AsrMethod.STANDARD,HighLatitudeRule.AUTO,is_ramadan=False)
                obs.raw=[]; result=service.calculate(req); raw=list(obs.raw)
                oldreq=old.PrayerCalculationRequest(req.local_date,lat,lon,zone,old.CalculationMethod(method.value),old.AsrMethod.STANDARD,old.HighLatitudeRule.AUTO,is_ramadan=False)
                definition=methods.get_method(method)
                olddef=old.CalculationMethodDefinition(**{f:getattr(definition,f) for f in definition.__dataclass_fields__ if f!='code'},code=old.CalculationMethod(method.value))
                previous.raw=[]; previous.calculate(oldreq,olddef,zones.get_timezone(zone),effective_method=old.CalculationMethod(method.value))
                history.append(dict(city=city,date=text,method=method.value,equal=previous.raw==raw))
                for idx,name,angle in ((0,'fajr',definition.fajr_angle),(1,'sunrise',.833),(4,'maghrib',.833),(5,'isha',definition.isha_angle)):
                    row=dict(city=city,latitude=lat,longitude=lon,zone=zone,date=text,method=method.value,event=name,angle=angle,
                        raw=raw[idx].isoformat(),display=getattr(result,name).isoformat(),fallback=result.metadata.effective_high_latitude_rule is not None)
                    records.append(row)
                    if angle is None or row['fallback']:continue
                    site_records.append(row)
                    times.extend(raw[idx].astimezone(timezone.utc)+timedelta(seconds=s) for s in (-120,0,120))
                if method==CalculationMethod.MWL and result.metadata.effective_high_latitude_rule is None:
                    for angle in (10,15,18,18.5,19,22):
                        obs.raw=[];changed=service.calculate(replace(req,fajr_angle_override=angle));a=list(obs.raw)
                        obs.raw=[];changed=service.calculate(replace(req,isha_angle_override=angle));b=list(obs.raw)
                        sensitivity.append(dict(city=city,date=text,angle=angle,fajr=a[0].isoformat(),isha=b[5].isoformat(),
                            independentFajr=a[5]==raw[5],independentIsha=b[0]==raw[0]))
        params=dict(format='text',COMMAND="'10'",EPHEM_TYPE="'OBSERVER'",CENTER="'coord@399'",COORD_TYPE="'GEODETIC'",
            SITE_COORD=f"'{lon},{lat},0'",TLIST="'"+','.join(f'{t.timestamp()/86400+2440587.5:.9f}' for t in times)+"'",
            QUANTITIES="'4'",CSV_FORMAT="'YES'",CAL_FORMAT="'JD'",TIME_DIGITS="'FRACSEC'",ANG_FORMAT="'DEG'",APPARENT="'AIRLESS'",EXTRA_PREC="'YES'")
        path=OUT/(city.replace(' ','_')+'-jpl.txt');url='https://ssd.jpl.nasa.gov/api/horizons.api?'+urllib.parse.urlencode(params)
        if '--fetch' in sys.argv:
            chunks=[];requests=[]
            for start in range(0,len(times),60):
                subset=times[start:start+60]
                query=dict(params,TLIST="'"+','.join(f'{t.timestamp()/86400+2440587.5:.9f}' for t in subset)+"'")
                url='https://ssd.jpl.nasa.gov/api/horizons.api?'+urllib.parse.urlencode(query)
                payload=urllib.request.urlopen(url,timeout=55).read().decode('utf8')
                assert '$$SOE' in payload,payload[:1000]
                chunks.append(payload);requests.append(url)
            data=('$$SOE'+''.join(p.split('$$SOE')[1].split('$$EOE')[0] for p in chunks)+'$$EOE').encode('utf8')
            path.write_bytes(data)
            (path.with_suffix('.request.json')).write_text(json.dumps(dict(urls=requests,sha256=hashlib.sha256(data).hexdigest(),responses=chunks),indent=2),'utf8')
        receipt=json.loads(path.with_suffix('.request.json').read_text('utf8'))
        assert hashlib.sha256(path.read_bytes()).hexdigest()==receipt['sha256']
        data=path.read_text('utf8');assert '$$SOE' in data,data[:300]
        rows=[r for r in csv.reader(io.StringIO(data.split('$$SOE')[1].split('$$EOE')[0])) if r and r[0].strip()]
        assert len(rows)==len(times),(len(rows),len(times))
        for i,row in enumerate(site_records):
            # Horizons sorts each TLIST response chronologically. Join by JD,
            # never assume returned row order equals request order.
            samples=[]
            for moment in times[i*3:i*3+3]:
                jd=moment.timestamp()/86400+2440587.5
                match=min(rows,key=lambda r:abs(float(r[0])-jd))
                assert abs(float(match[0])-jd)*86400<.001
                samples.append(match)
            y0,ym,y1=[float(r[4])+row['angle'] for r in samples]
            assert y0*y1<0,(row,samples)
            lo,hi=-1.,1.
            for _ in range(45):
                mid=(lo+hi)/2;y=ym+(y1-y0)*mid/2+(y1+y0-2*ym)*mid*mid/2
                if y*y0>0:lo=mid
                else:hi=mid
            delta=(lo+hi)*60
            ref=datetime.fromisoformat(row['raw'])+timedelta(seconds=delta)
            row.update(reference=ref.isoformat(),differenceSeconds=-delta)
            comparisons.append(row)
        print(city,len(site_records),'JPL crossings',flush=True)
    # Fixed Isha intervals are compared to JPL sunset plus the specified
    # interval, not to a fictitious Isha solar angle.
    intervals=[]
    for row in records:
        if row['event']!='isha' or row['angle'] is not None or row['fallback']:continue
        sunset=next(r for r in records if all(r[k]==row[k] for k in ('city','date','method')) and r['event']=='maghrib')
        ref=datetime.fromisoformat(sunset['reference'])+timedelta(minutes=90)
        row.update(reference=ref.isoformat(),differenceSeconds=(datetime.fromisoformat(row['raw'])-ref).total_seconds(),referenceKind='JPL sunset + 90 minutes')
        intervals.append(row)
    suffix='-package' if PACKAGED else ''
    (OUT/('prayer-comparisons'+suffix+'.json')).write_text(json.dumps(records,ensure_ascii=False,indent=2),'utf8')
    (OUT/('prayer-sensitivity'+suffix+'.json')).write_text(json.dumps(sensitivity,indent=2),'utf8')
    monotonic=all(a['fajr']>b['fajr'] and a['isha']<b['isha'] for a,b in zip(sensitivity,sensitivity[1:]) if a['city']==b['city'] and a['date']==b['date'])
    summary=dict(historyCases=len(history),historyMismatches=sum(not r['equal'] for r in history),referenceCrossings=len(comparisons),
        maxRawDifferenceSeconds=max(abs(r['differenceSeconds']) for r in comparisons),sensitivityCases=len(sensitivity),
        derivedIshaIntervalComparisons=len(intervals),independentAngles=all(r['independentFajr'] and r['independentIsha'] for r in sensitivity),monotonic=monotonic,seconds=time.perf_counter()-started)
    (OUT/('prayer-summary'+suffix+'.json')).write_text(json.dumps(summary,indent=2),'utf8');print(summary)
    assert summary['historyMismatches']==0 and summary['independentAngles'] and monotonic
    # One-minute time resolution requires an independent error below half a minute.
    assert summary['maxRawDifferenceSeconds']<30

if __name__=='__main__':main()
