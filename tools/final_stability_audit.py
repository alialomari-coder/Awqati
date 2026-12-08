"""Bounded simulated longevity and calculation performance; no live-time claims."""
from pathlib import Path
from datetime import date,timedelta
import sys,json,time,tracemalloc,gc,statistics
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/final-review'
sys.path.insert(0,str(OUT/'candidate/globalPlugins'))
from awqati.application import PrayerService
from awqati.domain import PrayerCalculationRequest,CalculationMethod,AsrMethod,HighLatitudeRule,PrayerName
from awqati.infrastructure import BundledCalculationMethodRepository,BundledTimezoneProvider

def main():
    service=PrayerService(BundledCalculationMethodRepository(),BundledTimezoneProvider())
    days=[date(2024,1,1)+timedelta(days=n) for n in range(366)]
    requests=[PrayerCalculationRequest(d,26.4207,50.0888,'Asia/Riyadh',method,AsrMethod.STANDARD,HighLatitudeRule.AUTO,is_ramadan=False)
        for method in CalculationMethod if method is not CalculationMethod.AUTO for d in days]
    elapsed=[];started=time.perf_counter();largest=0;previous={};ordered=0
    for request in requests:
        t=time.perf_counter();result=service.calculate(request);elapsed.append(time.perf_counter()-t)
        events=[getattr(result,p.value) for p in PrayerName]
        assert all(a<b for a,b in zip(events,events[1:]));ordered+=1
        key=request.calculation_method
        if key in previous:
            for name in ('fajr','isha'):
                delta=abs((getattr(result,name)-getattr(previous[key],name)-timedelta(days=1)).total_seconds())
                largest=max(largest,delta);assert delta<=5*60
        previous[key]=result
    tracemalloc.start();growth=[];durations=[]
    for repeat in range(6):
        t=time.perf_counter()
        for request in requests[:1000]:service.calculate(request)
        gc.collect();growth.append(tracemalloc.get_traced_memory()[0]);durations.append(time.perf_counter()-t)
    memory_current,memory_peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    data=dict(runtime='packaged',orderedDays=ordered,methods=19,leapYear=2024,largestDailyFajrIshaChangeSeconds=largest,
        calculationMedianMilliseconds=statistics.median(elapsed)*1000,calculationMaxMilliseconds=max(elapsed)*1000,
        repeatedCalculations=6000,retainedBytesAfterEachBatch=growth,retainedGrowthBytes=growth[-1]-growth[0],
        tracedPeakBytes=memory_peak,seconds=time.perf_counter()-started,realTimeSoak=False,
        scope='Pure calculation workload and Python retained allocation only; not NVDA CPU/RSS or days-long live alert delivery.')
    (OUT/'stability-performance.json').write_text(json.dumps(data,indent=2),'utf8');print(json.dumps(data,indent=2))

if __name__=='__main__':main()
