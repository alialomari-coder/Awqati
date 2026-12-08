"""Targeted 8.5.0 checks and exact source/package comparison, no publication."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/release-8.5.0'
sys.path[:0] = [str(ROOT),str(ROOT/'tests'),str(ROOT/'.build-deps')]

MODULES = ('test_release_package','test_manifest_metadata_822','test_final_help',
           'test_ui_translation','test_mp3_audio','test_sound_final_integration',
           'test_unified_sounds','test_sound_label_display')

def check():
    package=ROOT/'dist/awqati-8.5.0.nvda-addon'
    env=os.environ.copy();env['AWQATI_TEST_PACKAGE']=str(package)
    output=OUT/'checks';output.mkdir(parents=True,exist_ok=True)
    env['AWQATI_SUITE_OUTPUT']=str(output)
    results=[]
    for module in MODULES:
        if '--audit-only' not in sys.argv:
            p=subprocess.run([sys.executable,str(ROOT/'tools/final_isolated_suite.py'),'--child',module],cwd=ROOT,env=env,capture_output=True,text=True)
            (output/(module+'-process.log')).write_text(p.stdout+p.stderr,'utf8')
        result=json.loads((output/(module+'.json')).read_text('utf8')) if (output/(module+'.json')).exists() else {'passed':False,'error':p.stderr}
        results.append(result)
        print(module,result.get('tests'),result.get('passed'),flush=True)
    summary={'tests':sum(r.get('tests',0) for r in results),'passed':all(r['passed'] for r in results),
             'failures':sum(len(r.get('failures',[])) for r in results),'errors':sum(len(r.get('errors',[])) for r in results),
             'skipped':sum(len(r.get('skipped',[])) for r in results)}
    (OUT/'test-summary.json').write_text(json.dumps(summary,indent=2),'utf8')
    with zipfile.ZipFile(package) as z:
        if z.testzip() is not None:raise AssertionError('ZIP CRC failure')
        expected=set();mismatches=[]
        for path in (ROOT/'addon').rglob('*'):
            if not path.is_file() or '__pycache__' in path.parts or path.suffix in ('.pyc','.pyo'):continue
            name=path.relative_to(ROOT/'addon').as_posix();expected.add(name)
            if z.read(name)!=path.read_bytes():mismatches.append(name)
        expected.update(('manifest.ini','locale/ar/manifest.ini','COPYING.txt','DATA_SOURCES.md','changelog.md'))
        for name in ('COPYING.txt','DATA_SOURCES.md','changelog.md'):
            if z.read(name)!=(ROOT/name).read_bytes():mismatches.append(name)
        if set(z.namelist())!=expected:raise AssertionError({'extra':list(set(z.namelist())-expected),'missing':list(expected-set(z.namelist()))})
        if mismatches:raise AssertionError(mismatches)
        python_files=[n for n in z.namelist() if n.endswith('.py')]
        for name in python_files:compile(z.read(name),name,'exec')
        prior=ROOT/'delivery-local/final-review/awqati-8.2.14.nvda-addon'
        with zipfile.ZipFile(prior) as old:
            changed=[n for n in z.namelist() if n in old.namelist() and z.read(n)!=old.read(n)]
            runtime=[n for n in changed if n.startswith('globalPlugins/')]
            if runtime:raise AssertionError('Runtime changed: '+str(runtime))
        record={'path':str(package),'bytes':package.stat().st_size,'sha256':hashlib.sha256(package.read_bytes()).hexdigest(),
                'entries':len(z.namelist()),'sourceMatches':True,'zipCRC':True,'changedFrom8214':changed,'runtimeUnchanged':True,
                'previousPackageSHA256':hashlib.sha256(prior.read_bytes()).hexdigest(),
                'pythonModulesCompiled':len(python_files),'addedEntries':sorted(set(z.namelist())-set(old.namelist()))}
    (OUT/'package-verification.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),'utf8')
    print(summary,flush=True)
    if not summary['passed'] or summary['skipped']:raise SystemExit(1)

if __name__=='__main__':check()
