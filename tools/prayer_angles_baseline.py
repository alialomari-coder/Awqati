"""Capture the unmodified local calculator, not a Git approximation of it."""
from pathlib import Path
import dataclasses
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'addon/globalPlugins'))
from awqati.domain import AsrMethod, CalculationMethod, HighLatitudeRule, PrayerCalculationRequest, PrayerName
from awqati.application import PrayerService
from awqati.infrastructure import BundledCalculationMethodRepository, BundledTimezoneProvider

EVIDENCE = ROOT/'docs/prayer_angles'
CITIES = [(24.6877,46.7219,'Asia/Riyadh','SA'),(21.4225,39.8262,'Asia/Riyadh','SA'),
 (26.4344,50.1033,'Asia/Riyadh','SA'),(30.0444,31.2357,'Africa/Cairo','EG'),
 (51.5074,-0.1278,'Europe/London','GB'),(69.6492,18.9553,'Europe/Oslo','NO'),
 (-6.2088,106.8456,'Asia/Jakarta','ID'),(40.7128,-74.006,'America/New_York','US')]

def requests():
    for method in CalculationMethod:
        for lat,lon,zone,country in CITIES:
            for month,day,ramadan in ((1,15,False),(3,5,True),(6,21,False),(9,22,False),(12,21,False)):
                for rule in HighLatitudeRule:
                    yield PrayerCalculationRequest(date(2026,month,day),lat,lon,zone,method,
                        AsrMethod.STANDARD,rule,country_code=country,is_ramadan=ramadan)

def signature(result):
    return dict(times={p.value:getattr(result,p.value).isoformat() for p in PrayerName},
        metadata={f.name: (dict(v) if hasattr(v,'items') else getattr(v,'value',v))
            for f in dataclasses.fields(result.metadata) for v in [getattr(result.metadata,f.name)]})

def main():
    if (EVIDENCE/'baseline.json').exists(): raise RuntimeError('Baseline already frozen')
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    status = subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True)
    (EVIDENCE/'git_before.txt').write_text(status,'utf-8')
    hashes={}
    for path in list((ROOT/'addon').rglob('*'))+[ROOT/'buildVars.py']:
        if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc':
            relative=path.relative_to(ROOT)
            target=EVIDENCE/'before'/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(path,target)
            hashes[str(relative)]=hashlib.sha256(path.read_bytes()).hexdigest()
    service=PrayerService(BundledCalculationMethodRepository(),BundledTimezoneProvider())
    results=[]
    for request in requests():
        try: results.append(signature(service.calculate(request)))
        except ValueError as error: results.append(dict(error=type(error).__name__,message=str(error)))
    (EVIDENCE/'baseline.json').write_text(json.dumps(results,indent=2),'utf-8')
    (EVIDENCE/'source_before.json').write_text(json.dumps(dict(hashes=hashes,
        head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        cases=len(results)),indent=2),'utf-8')
    print('Frozen baseline cases:',len(results))

if __name__=='__main__': main()
