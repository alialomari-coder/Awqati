"""Freeze 8.2.3-only unrounded evidence, then compare 8.2.4 in a second process.

Capture imports no candidate calculator. Both engines are loaded from separately
extracted, SHA-256-pinned distribution archives. Instrumentation observes floats
and inputs to rounding while preserving each engine's original rounding result.
"""
from __future__ import annotations

import argparse
from collections import Counter, OrderedDict
import csv
from contextlib import ExitStack
from dataclasses import fields
from datetime import date, datetime, timedelta
from enum import Enum
import gzip
import hashlib
import importlib
import importlib.util
import itertools
import json
from pathlib import Path
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'docs/prayer_angles/stable_reference'
STABLE_SHA256='a8d6021679d80ab16138358129d986489c78a1c344c0c68cdd0fab7dc3a0eac8'
TEST_DATE=date(2026,11,30)
SIX=('fajr','sunrise','dhuhr','asr','maghrib','isha')
EIGHT=(*SIX,'midnight','last_third_start')


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def save_json(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf-8')


def plain(value):
    if isinstance(value,Enum):return value.value
    if isinstance(value,dict) or hasattr(value,'items'):return {str(plain(k)):plain(v) for k,v in value.items()}
    return value


def prepare_archive(package,alias,expected):
    assert digest(package)==expected,'Archive fingerprint changed'
    destination=EVIDENCE/alias
    marker=destination/'archive.sha256'
    if marker.exists():
        assert marker.read_text('ascii')==expected
    else:
        destination.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(package) as archive:
            assert archive.testzip() is None
            for name in archive.namelist():
                if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Unsafe archive member')
            archive.extractall(destination)
        marker.write_text(expected,'ascii')
    # Check the extracted Python/data against the actual pinned archive every run.
    with zipfile.ZipFile(package) as archive:
        for name in archive.namelist():
            if name.startswith('globalPlugins/awqati/'):
                assert (destination/name).read_bytes()==archive.read(name),name
    directory=destination/'globalPlugins/awqati'
    spec=importlib.util.spec_from_file_location(alias,directory/'__init__.py',submodule_search_locations=[str(directory)])
    module=importlib.util.module_from_spec(spec);sys.modules[alias]=module;spec.loader.exec_module(module)
    return directory


class Engine:
    def __init__(self,alias):
        self.domain=importlib.import_module(alias+'.domain')
        domain=self.domain
        application=importlib.import_module(alias+'.application')
        infrastructure=importlib.import_module(alias+'.infrastructure')
        self.prayer_module=importlib.import_module(alias+'.domain.prayer')
        class Observer(domain.PrayerCalculator):
            def reset(self):
                self.frames=[];self.raw=None;self.before_rounding=[]
            def _calculate_hours(self,*args):
                values=super()._calculate_hours(*args)
                self.frames.append({p.value:None if v is None else float(v).hex() for p,v in values.items()})
                self.raw=values
                return values
            def _round_minute(self,value):
                self.before_rounding.append(value.isoformat(timespec='microseconds'))
                return super()._round_minute(value)
        self.observer=Observer()
        self.methods=infrastructure.BundledCalculationMethodRepository()
        self.zones=infrastructure.BundledTimezoneProvider()
        self.lunar=infrastructure.UmmAlQuraProvider()
        self.service=application.PrayerService(self.methods,self.zones,calculator=self.observer,lunar_calendar=self.lunar)
        self.without_calendar=application.PrayerService(self.methods,self.zones,calculator=self.observer)
        self.cache=OrderedDict()
        self.calls=0

    def day(self,config,day):
        key=(json.dumps(config,sort_keys=True,separators=(',',':')),day.isoformat())
        if key in self.cache:
            self.cache.move_to_end(key);return self.cache[key]
        self.calls+=1
        d=self.domain
        mode=config.get('ramadan','calendar')
        request=dict(local_date=day,latitude=config['latitude'],longitude=config['longitude'],
            timezone_id=config['timezone'],country_code=config['country'],
            calculation_method=d.CalculationMethod(config['method']),asr_method=d.AsrMethod(config['asr']),
            high_latitude_rule=d.HighLatitudeRule(config['highLatitude']),
            corrections=d.PrayerCorrections(**config.get('corrections',{})),
            is_ramadan=None if mode in ('calendar','missing') else mode)
        # Explicit None is equivalent to both UI choices 'According to method'.
        if 'fajr_angle_override' in d.PrayerCalculationRequest.__dataclass_fields__:
            request.update(fajr_angle_override=None,isha_angle_override=None)
        self.observer.reset()
        result=None
        try:
            service=self.without_calendar if mode=='missing' else self.service
            result=service.calculate(d.PrayerCalculationRequest(**request))
            observation=dict(times={p:getattr(result,p).isoformat() for p in SIX},
                beforeRounding=dict(zip(SIX,self.observer.before_rounding)),
                metadata={f.name:plain(getattr(result.metadata,f.name)) for f in fields(result.metadata)})
        except (ValueError,TypeError) as error:
            observation=dict(error=type(error).__name__,message=str(error),
                partialBeforeRounding=self.observer.before_rounding)
        observation['rawInitialFrames']=self.observer.frames
        observation['rawFinalHours']={p.value:None if v is None else float(v).hex()
            for p,v in (self.observer.raw or {}).items()}
        value=observation,result
        self.cache[key]=value
        while len(self.cache)>16:self.cache.popitem(last=False)
        return value

    def observe(self,config,day):
        today,result=self.day(config,day)
        tomorrow,next_result=self.day(config,day+timedelta(days=1))
        output=dict(today=today,tomorrow=tomorrow)
        if result is not None and next_result is not None:
            try:
                # Actual old application semantics: night divisions use the six
                # already-rounded times. Observe their results without rounding.
                completed=self.domain.complete_prayer_times(result,next_result.fajr)
                output['eightEvents']={p:getattr(completed,p).isoformat(timespec='microseconds') for p in EIGHT}
                # Supplementary exact night calculation using unrounded endpoints;
                # do not mislabel it as the application's existing pipeline.
                night=self.domain.calculate_night_times(datetime.fromisoformat(today['beforeRounding']['maghrib']),
                    datetime.fromisoformat(tomorrow['beforeRounding']['fajr']))
                output['nightFromUnroundedEndpoints']=dict(midnight=night.midnight.isoformat(timespec='microseconds'),
                    last_third_start=night.last_third_start.isoformat(timespec='microseconds'))
            except ValueError as error:output['nightError']=dict(error=type(error).__name__,message=str(error))
        return output


def config(city,**changes):
    value=dict(latitude=city['lat'],longitude=city['lon'],timezone=city['tz'],country=city.get('country','SA'),
        method='AUTO',asr='STANDARD',highLatitude='AUTO',corrections={p:0 for p in SIX},ramadan='calendar')
    value.update(changes)
    return value


def cities(directory):
    metadata=json.loads((directory/'data/locations/metadata.json').read_text('utf-8'))
    for entry in metadata['countries']:
        country=entry['code']
        data=json.loads(gzip.decompress((directory/'data/locations/countries'/f'{country}.json.gz').read_bytes()))
        for city in data['cities']:yield dict(city,country=country)


def scenarios(directory,engine):
    dammam=next(c for c in cities(directory) if c['country']=='SA' and c['i']=='110336')
    # Complete 365-day cross product for Dammam: every method, Asr and high rule.
    for method in engine.domain.CalculationMethod:
        for asr in engine.domain.AsrMethod:
            for high in engine.domain.HighLatitudeRule:
                settings=config(dammam,method=method.value,asr=asr.value,highLatitude=high.value)
                for offset in range(365):
                    yield 'dammam365',dammam['i'],settings,TEST_DATE+timedelta(days=offset)
    # Exhaustive city inventory, including small settlements: every supported
    # record, using its actual default country method, with the following dawn.
    for city in cities(directory):
        yield 'allCities',city['country']+':'+city['i'],config(city),TEST_DATE
    # All IANA zones, including those without a bundled city, at test coordinates.
    for zone in engine.zones.timezone_ids():
        yield 'allTimezones',zone,config(dammam,timezone=zone),TEST_DATE
    # Every method/rule/Asr at polar/equator/date-line/southern test coordinates.
    coordinates=((90,0),(-90,0),(0,0),(69.6492,18.9553),(-69.6492,18.9553),
        (48.5,0),(-48.5,0),(0,180),(0,-180),(51.5074,-0.1278),
        (40.7128,-74.006),(-33.8688,151.2093))
    days=(date(2026,1,15),date(2026,3,8),date(2026,3,29),date(2026,6,21),
        date(2026,9,22),date(2026,10,25),date(2026,11,1),date(2026,12,31))
    for index,(lat,lon) in enumerate(coordinates):
        for method in engine.domain.CalculationMethod:
            for asr in engine.domain.AsrMethod:
                for high in engine.domain.HighLatitudeRule:
                    for day in days:
                        yield 'special',str(index),config(dammam,latitude=lat,longitude=lon,
                            method=method.value,asr=asr.value,highLatitude=high.value),day
    for method in engine.domain.CalculationMethod:
        for mode in (False,True,'missing'):
            for correction in (-30,30):
                yield 'ramadanCorrections',method.value,config(dammam,method=method.value,
                    ramadan=mode,corrections={p:correction for p in SIX}),date(2027,2,15)


def write_csvs(records):
    mapping={'fajr':'الفجر','sunrise':'الشروق','dhuhr':'الظهر','asr':'العصر','maghrib':'المغرب',
        'isha':'العشاء','midnight':'منتصف الليل','last_third_start':'بداية الثلث الأخير'}
    names=['التاريخ','المدينة','خط العرض','خط الطول','المنطقة الزمنية','طريقة الحساب المختارة',
        'طريقة الحساب الفعلية','طريقة العصر','معالجة خطوط العرض العليا','زاوية الفجر','زاوية العشاء',
        'التصحيحات بالدقائق','تصحيح منتصف الليل بالدقائق','تصحيح الثلث الأخير بالدقائق',
        'رمضان','مدة العشاء بالدقائق',*mapping.values(),'فجر الغد']
    defaults=[];all_methods=[];raw=[]
    for record in records:
        request=record['request'];settings=request['settings'];day=date.fromisoformat(request['date'])
        if not TEST_DATE<day<=TEST_DATE+timedelta(days=30):continue
        if settings['asr']!='STANDARD' or settings['highLatitude']!='AUTO':continue
        observation=record['reference'];today=observation['today'];meta=today['metadata']
        row={'التاريخ':day.isoformat(),'المدينة':'الدمام','خط العرض':settings['latitude'],
            'خط الطول':settings['longitude'],'المنطقة الزمنية':settings['timezone'],
            'طريقة الحساب المختارة':settings['method'],'طريقة الحساب الفعلية':meta['effective_method'],
            'طريقة العصر':settings['asr'],'معالجة خطوط العرض العليا':settings['highLatitude'],
            'زاوية الفجر':'حسب طريقة الحساب','زاوية العشاء':'حسب طريقة الحساب',
            'التصحيحات بالدقائق':json.dumps(settings['corrections'],ensure_ascii=False,sort_keys=True),
            'تصحيح منتصف الليل بالدقائق':0,'تصحيح الثلث الأخير بالدقائق':0,
            'رمضان':meta['is_ramadan'],'مدة العشاء بالدقائق':meta['isha_interval_minutes'],
            'فجر الغد':observation['tomorrow']['times']['fajr']}
        row.update({label:datetime.fromisoformat(observation['eightEvents'][p]).strftime('%H:%M') for p,label in mapping.items()})
        all_methods.append(row)
        if settings['method']=='AUTO':
            defaults.append(row)
            raw.append({'date':day.isoformat(),**{f'{p}_before_rounding':today['beforeRounding'][p] for p in SIX},
                **{f'{p}_hours_hex':today['rawFinalHours'][p] for p in SIX},
                'midnight_actual':observation['eightEvents']['midnight'],
                'last_third_actual':observation['eightEvents']['last_third_start'],
                'next_fajr_before_rounding':observation['tomorrow']['beforeRounding']['fajr']})
    assert len(defaults)==30 and len(all_methods)==600
    for filename,rows,columns in (('dammam_next_30_days_8.2.3.csv',defaults,names),
        ('dammam_next_30_days_all_methods_8.2.3.csv',all_methods,names),
        ('dammam_next_30_days_unrounded_8.2.3.csv',raw,list(raw[0]))):
        with (EVIDENCE/filename).open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader();writer.writerows(rows)


def capture():
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    target=EVIDENCE/'stable_8.2.3_unrounded.jsonl.gz'
    if target.exists():raise RuntimeError('Frozen reference exists; refusing to replace it')
    package=ROOT/'dist/awqati-8.2.3.nvda-addon'
    directory=prepare_archive(package,'stable823',STABLE_SHA256)
    engine=Engine('stable823')
    counts=Counter();errors=Counter();csv_records=[];total=0;started=time.monotonic()
    partial=target.with_suffix('.partial.gz')
    with gzip.open(partial,'wt',encoding='utf-8',compresslevel=3) as stream:
        for group,identity,settings,day in scenarios(directory,engine):
            observation=engine.observe(settings,day)
            record=dict(group=group,identity=identity,request=dict(date=day.isoformat(),settings=settings),reference=observation)
            stream.write(json.dumps(record,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n')
            counts[group]+=1;total+=1
            if 'error' in observation['today']:errors[observation['today']['error']]+=1
            if group=='dammam365' and day<=TEST_DATE+timedelta(days=30):csv_records.append(record)
            if total%2000==0:
                progress=dict(phase='capture',records=total,groups=dict(counts),engineCalls=engine.calls,
                    seconds=round(time.monotonic()-started,1))
                save_json(EVIDENCE/'progress.json',progress)
                print(json.dumps(progress),flush=True)
    partial.replace(target)
    write_csvs(csv_records)
    manifest=dict(stablePackage=str(package),stablePackageSha256=STABLE_SHA256,source='stable823 only; candidate never imported',
        testDate=TEST_DATE.isoformat(),yearStart=TEST_DATE.isoformat(),yearEnd=(TEST_DATE+timedelta(days=364)).isoformat(),
        csvStart=(TEST_DATE+timedelta(days=1)).isoformat(),csvEnd=(TEST_DATE+timedelta(days=30)).isoformat(),
        groups=dict(counts),records=total,engineCalls=engine.calls,originalErrors=dict(errors),
        reference=str(target),referenceSha256=digest(target),seconds=round(time.monotonic()-started,3),
        csvFiles={p.name:dict(rows=30 if 'all_methods' not in p.name else 600,sha256=digest(p)) for p in EVIDENCE.glob('*.csv')})
    save_json(EVIDENCE/'reference_manifest.json',manifest)
    print(json.dumps(manifest,indent=2),flush=True)


def export_csv():
    """Re-export only frozen stable results; no calculation engine is imported."""
    manifest_path=EVIDENCE/'reference_manifest.json'
    manifest=json.loads(manifest_path.read_text('utf-8'))
    assert digest(manifest['reference'])==manifest['referenceSha256']
    records=[]
    with gzip.open(manifest['reference'],'rt',encoding='utf-8') as stream:
        for line in stream:
            record=json.loads(line)
            if record['group']!='dammam365':break
            if record['request']['date']<=(TEST_DATE+timedelta(days=30)).isoformat():records.append(record)
    write_csvs(records)
    manifest['csvFiles']={p.name:dict(rows=600 if 'all_methods' in p.name else 30,sha256=digest(p)) for p in EVIDENCE.glob('*.csv')}
    save_json(manifest_path,manifest)
    print(json.dumps(manifest['csvFiles'],indent=2),flush=True)


def first_differences(old,new,path=''):
    if type(old)!=type(new):return [dict(path=path,old=old,new=new)]
    if isinstance(old,dict):
        result=[]
        for key in sorted(set(old)|set(new)):
            if key not in old or key not in new:result.append(dict(path=path+'.'+key,old=old.get(key),new=new.get(key)))
            else:result.extend(first_differences(old[key],new[key],path+'.'+key))
        return result
    if old!=new:return [dict(path=path,old=old,new=new)]
    return []


def capture_transitions():
    """Append separate immutable evidence for actual DST and skipped civil dates."""
    manifest_path=EVIDENCE/'reference_manifest.json'
    manifest=json.loads(manifest_path.read_text('utf-8'))
    target=EVIDENCE/'stable_8.2.3_timezone_transitions.jsonl.gz'
    if target.exists():raise RuntimeError('Transition reference already frozen')
    prepare_archive(ROOT/'dist/awqati-8.2.3.nvda-addon','stable823',STABLE_SHA256)
    engine=Engine('stable823');started=time.monotonic();total=0
    fixtures=(
        (40.7128,-74.006,'America/New_York','US',
            ('2026-03-07','2026-03-08','2026-03-09','2026-10-31','2026-11-01','2026-11-02',
             '2027-03-13','2027-03-14','2027-03-15','2027-11-06','2027-11-07','2027-11-08')),
        (51.5074,-0.1278,'Europe/London','GB',
            ('2026-03-28','2026-03-29','2026-03-30','2026-10-24','2026-10-25','2026-10-26',
             '2027-03-27','2027-03-28','2027-03-29','2027-10-30','2027-10-31','2027-11-01')),
        (-33.8688,151.2093,'Australia/Sydney','AU',
            ('2026-04-04','2026-04-05','2026-04-06','2026-10-03','2026-10-04','2026-10-05',
             '2027-04-03','2027-04-04','2027-04-05','2027-10-02','2027-10-03','2027-10-04')),
        (23.1136,-82.3666,'America/Havana','CU',
            ('2026-03-07','2026-03-08','2026-03-09','2026-10-31','2026-11-01','2026-11-02',
             '2027-03-13','2027-03-14','2027-03-15','2027-11-06','2027-11-07','2027-11-08')),
        (-33.4489,-70.6693,'America/Santiago','CL',
            ('2026-04-04','2026-04-05','2026-04-06','2026-09-05','2026-09-06','2026-09-07',
             '2027-04-03','2027-04-04','2027-04-05','2027-09-04','2027-09-05','2027-09-06')),
        (-13.8333,-171.75,'Pacific/Apia','WS',
            ('2011-12-28','2011-12-29','2011-12-30','2011-12-31','2012-01-01','2012-01-02',
             '2026-12-29','2026-12-30','2026-12-31','2027-01-01','2027-01-02','2027-01-03')),
    )
    with gzip.open(target,'wt',encoding='utf-8',compresslevel=3) as stream:
        for lat,lon,zone,country,days in fixtures:
            city=dict(lat=lat,lon=lon,tz=zone,country=country)
            for method in engine.domain.CalculationMethod:
                for asr in engine.domain.AsrMethod:
                    for high in engine.domain.HighLatitudeRule:
                        settings=config(city,method=method.value,asr=asr.value,highLatitude=high.value)
                        for text in days:
                            observation=engine.observe(settings,date.fromisoformat(text))
                            stream.write(json.dumps(dict(group='timezoneTransitions',identity=zone,
                                request=dict(date=text,settings=settings),reference=observation),
                                ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n')
                            total+=1
    supplement=dict(reference=str(target),referenceSha256=digest(target),records=total,
        engineCalls=engine.calls,seconds=round(time.monotonic()-started,3),
        source='separate stable823-only process; no candidate import')
    manifest.setdefault('supplements',[]).append(supplement)
    manifest.setdefault('primaryRecords',manifest['records'])
    manifest['records']+=total
    manifest['groups']['timezoneTransitions']=total
    save_json(manifest_path,manifest)
    print(json.dumps(supplement,indent=2),flush=True)


def compare():
    manifest=json.loads((EVIDENCE/'reference_manifest.json').read_text('utf-8'))
    target=Path(manifest['reference'])
    assert digest(target)==manifest['referenceSha256']
    targets=[target]
    for supplement in manifest.get('supplements',[]):
        path=Path(supplement['reference'])
        assert digest(path)==supplement['referenceSha256']
        targets.append(path)
    receipt=json.loads((EVIDENCE.parent/'verification_artifact.json').read_text('utf-8'))
    directory=prepare_archive(Path(receipt['package']),'candidate824',receipt['sha256'])
    engine=Engine('candidate824')
    # Fail immediately if the candidate even calls its customization resolver.
    def forbidden(*args,**kwargs):raise AssertionError('Disabled overrides reached customization resolver')
    engine.prayer_module.effective_method_definition=forbidden
    with zipfile.ZipFile(manifest['stablePackage']) as old,zipfile.ZipFile(receipt['package']) as new:
        city_paths=[n for n in new.namelist() if n.startswith('globalPlugins/awqati/data/locations/')]
        assert all(old.read(n)==new.read(n) for n in city_paths),'City inventories differ; expand frozen inputs before claiming coverage'
    counts=Counter();mismatches=0;total=0;started=time.monotonic()
    mismatch_path=EVIDENCE/'mismatches.jsonl'
    with ExitStack() as stack,mismatch_path.open('w',encoding='utf-8') as differences:
        streams=[stack.enter_context(gzip.open(path,'rt',encoding='utf-8')) for path in targets]
        for line in itertools.chain.from_iterable(streams):
            record=json.loads(line);request=record['request']
            current=engine.observe(request['settings'],date.fromisoformat(request['date']))
            if current!=record['reference']:
                mismatches+=1
                differences.write(json.dumps(dict(group=record['group'],identity=record['identity'],request=request,
                    differences=first_differences(record['reference'],current)),ensure_ascii=True)+'\n')
            total+=1;counts[record['group']]+=1
            if total%2000==0:
                progress=dict(phase='compare',records=total,mismatches=mismatches,
                    groups=dict(counts),seconds=round(time.monotonic()-started,1))
                save_json(EVIDENCE/'progress.json',progress);print(json.dumps(progress),flush=True)
    result=dict(passed=mismatches==0 and counts==manifest['groups'],records=total,groups=dict(counts),
        mismatches=mismatches,absoluteTolerance=0,relativeTolerance=0,
        rawComparison='exact float.hex() equality; no epsilon, rounding or formatted-time-only comparison',
        candidatePackage=receipt['package'],candidateSha256=receipt['sha256'],stableSha256=STABLE_SHA256,
        referenceSha256=manifest['referenceSha256'],engineCalls=engine.calls,seconds=round(time.monotonic()-started,3),
        customizationResolverCalled=False,cityInventoriesIdentical=True,
        includes=['initial raw hours','final raw hours','six datetimes before rounding',
            'six original rounded results','next-day Fajr','actual eight-event night pipeline',
            'supplementary night from unrounded endpoints','metadata','original errors'])
    save_json(EVIDENCE/'comparison_summary.json',result)
    print(json.dumps(result,indent=2),flush=True)
    if not result['passed']:raise SystemExit(1)


def audit_coverage():
    """Check identities/dates against the stable inventory, not counts alone."""
    manifest=json.loads((EVIDENCE/'reference_manifest.json').read_text('utf-8'))
    stable=EVIDENCE/'stable823/globalPlugins/awqati'
    expected_cities={c['country']+':'+c['i']:(c['lat'],c['lon'],c['tz'],c['country']) for c in cities(stable)}
    expected_zones=set(json.loads((stable/'data/timezones/metadata.json').read_text('utf-8'))['zones'])
    methods={m['code'] for m in json.loads((stable/'data/calculation_methods/methods.json').read_text('utf-8'))['methods']}|{'AUTO'}
    dates={(TEST_DATE+timedelta(days=i)).isoformat() for i in range(365)}
    seen_cities=set();seen_zones=set();years={};errors=Counter();groups=Counter();context=Counter()
    raw_components=0;unrounded_instants=0;night_pairs=0
    refs=[dict(reference=manifest['reference'],referenceSha256=manifest['referenceSha256']),*manifest.get('supplements',[])]
    for reference in refs:
        assert digest(reference['reference'])==reference['referenceSha256']
        with gzip.open(reference['reference'],'rt',encoding='utf-8') as stream:
            for line in stream:
                record=json.loads(line);group=record['group'];request=record['request'];settings=request['settings']
                groups[group]+=1
                if group=='dammam365':
                    key=(settings['method'],settings['asr'],settings['highLatitude'])
                    actual=years.setdefault(key,set())
                    assert request['date'] not in actual
                    actual.add(request['date'])
                elif group=='allCities':
                    identity=record['identity'];assert identity not in seen_cities
                    self_location=tuple(settings[k] for k in ('latitude','longitude','timezone','country'))
                    assert self_location==expected_cities[identity]
                    seen_cities.add(identity)
                elif group=='allTimezones':seen_zones.add(record['identity'])
                observation=record['reference']
                for day in ('today','tomorrow'):
                    value=observation[day]
                    if 'error' in value:errors[value['error']]+=1
                    else:
                        context[str(value['metadata']['is_ramadan'])]+=1
                        unrounded_instants+=len(value['beforeRounding'])
                    for raw in value['rawFinalHours'].values():
                        if raw is not None:
                            assert float.fromhex(raw).hex()==raw
                            raw_components+=1
                if 'eightEvents' in observation:night_pairs+=1
    assert seen_cities==set(expected_cities)
    assert seen_zones==expected_zones
    assert len(years)==20*2*5 and all(value==dates for value in years.values())
    assert {key[0] for key in years}==methods
    assert groups==manifest['groups']
    result=dict(passed=True,records=sum(groups.values()),groups=dict(groups),
        uniqueCities=len(seen_cities),uniqueTimezones=len(seen_zones),dammamCombinations=len(years),
        daysPerCombination=365,methods=sorted(methods),asr=['STANDARD','HANAFI'],
        highLatitude=['AUTO','ANGLE_BASED','ONE_SEVENTH','NIGHT_MIDDLE','NEAREST_LATITUDE'],
        missingOrDuplicateAnnualDates=0,cityCoordinatesAndTimezonesVerified=True,
        rawFinalFloatComponents=raw_components,unroundedInstants=unrounded_instants,
        eightEventRecords=night_pairs,originalErrorsAcrossTodayAndTomorrow=dict(errors),
        ramadanContextsAcrossTodayAndTomorrow=dict(context),
        note='Errors and repeated next days are counted per scenario; all preserved, never suppressed')
    save_json(EVIDENCE/'coverage_audit.json',result)
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('capture','capture-transitions','export-csv','compare','audit'))
    args=parser.parse_args()
    if args.action=='capture':capture()
    elif args.action=='capture-transitions':capture_transitions()
    elif args.action=='export-csv':export_csv()
    elif args.action=='audit':audit_coverage()
    else:compare()
