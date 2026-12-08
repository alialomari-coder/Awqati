"""Run every test module in its own process; retain all failures unfiltered."""
from pathlib import Path
import concurrent.futures, subprocess, sys, os, json, time
ROOT=Path(__file__).resolve().parents[1];OUT=Path(os.environ.get('AWQATI_SUITE_OUTPUT', ROOT/'reports/final-review/isolated-suite'))

def child(module):
    import unittest,unittest.mock
    sys.path[:0]=[str(ROOT/'addon/globalPlugins'),str(ROOT/'tests'),str(ROOT),str(ROOT/'.build-deps'),str(ROOT/'development_baseline/settings-test-deps')]
    sys.path.append('C:/NVDA/library.zip')
    import awqati.application, awqati.infrastructure
    started=time.perf_counter()
    with (OUT/(module+'.log')).open('w',encoding='utf8') as log:
        r=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName(module))
    d=dict(module=module,tests=r.testsRun,failures=[(str(t),v) for t,v in r.failures],errors=[(str(t),v) for t,v in r.errors],
        skipped=[(str(t),v) for t,v in r.skipped],passed=r.wasSuccessful(),seconds=time.perf_counter()-started)
    (OUT/(module+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
    return not r.wasSuccessful()

def run(module):
    # A crashed child must never inherit a successful result from a previous run.
    (OUT/(module+'.json')).unlink(missing_ok=True)
    with (OUT/(module+'-process.log')).open('w',encoding='utf8') as log:
        try:
            p=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--child',module],cwd=ROOT,stdout=log,stderr=log,timeout=180)
            return dict(module=module,exitCode=p.returncode)
        except subprocess.TimeoutExpired:return dict(module=module,timeout=True)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    os.environ['AWQATI_TEST_PACKAGE']=str(ROOT/'delivery-local/final-review/awqati-8.2.14.nvda-addon')
    os.environ['PYTHONPATH']=os.pathsep.join([str(ROOT/'addon/globalPlugins'),str(ROOT/'tests'),str(ROOT/'.build-deps'),str(ROOT/'development_baseline/settings-test-deps'),str(ROOT)])
    for k in list(os.environ):
        if k=='GIT_CONFIG_COUNT' or k.startswith(('GIT_CONFIG_KEY_','GIT_CONFIG_VALUE_')):os.environ.pop(k)
    modules=[p.stem for p in sorted((ROOT/'tests').glob('test_*.py'))]
    if '--modules' in sys.argv:
        selected=set(sys.argv[sys.argv.index('--modules')+1].split(','))
        assert selected <= set(modules), selected-set(modules)
        modules=[m for m in modules if m in selected]
    results=[];started=time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(run,modules):
            results.append(result)
            if len(results)%20==0:print('completed',len(results),'of',len(modules),flush=True)
    details=[json.loads((OUT/(m+'.json')).read_text('utf8')) for m in modules if (OUT/(m+'.json')).exists()]
    summary=dict(modules=len(modules),results=results,tests=sum(d['tests'] for d in details),
        failureRecords=sum(len(d['failures']) for d in details),errorRecords=sum(len(d['errors']) for d in details),
        skipped=sum(len(d['skipped']) for d in details),passingModules=[d['module'] for d in details if d['passed']],
        failingModules=[d['module'] for d in details if not d['passed']],
        missingResults=[m for m in modules if not (OUT/(m+'.json')).exists()],
        failedTestMethods=len({name.split(')')[0] for d in details for kind in ('failures','errors') for name,_ in d[kind]}),
        failedMethodExecutions=len({(d['module'],name.split(')')[0]) for d in details for kind in ('failures','errors') for name,_ in d[kind]}),
        seconds=time.perf_counter()-started)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2),'utf8');print({k:v for k,v in summary.items() if k not in ('results','passingModules','failingModules')})
    return bool(summary['missingResults'] or summary['failingModules'] or any(r.get('exitCode') != 0 for r in results))

if __name__=='__main__':
    if '--child' in sys.argv:raise SystemExit(child(sys.argv[-1]))
    raise SystemExit(main())
