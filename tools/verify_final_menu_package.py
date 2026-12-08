"""Audit the frozen candidate against exact .6 bytes and package policy."""
from pathlib import Path, PurePosixPath
import ast
import gettext
import hashlib
import io
import json
import zipfile
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'delivery-local/weather-menu-fallback-20261122/awqati-8.2.3-dev20261122.6.nvda-addon'
PACKAGE=ROOT/'dist/awqati-8.2.3.nvda-addon'
OUT=ROOT/'reports/menu-final'
def main():
    allowed_code={'globalPlugins/awqati/application/on_this_day_presentation.py',
        'globalPlugins/awqati/nvda_adapter/clock_tools_menu.py','globalPlugins/awqati/nvda_adapter/plugin.py'}
    allowed=allowed_code | {'manifest.ini','locale/ar/manifest.ini',
        'locale/ar/LC_MESSAGES/nvda.po','locale/ar/LC_MESSAGES/nvda.mo',
        'locale/ar/LC_MESSAGES/calendar_converter.mo',
        'doc/ar/readme.md','doc/ar/readme.html','doc/en/readme.md','doc/en/readme.html'}
    with zipfile.ZipFile(BASE) as old,zipfile.ZipFile(PACKAGE) as new:
        assert new.testzip() is None
        assert set(old.namelist())==set(new.namelist())
        changed=[n for n in old.namelist() if old.read(n)!=new.read(n)]
        assert set(changed)<=allowed,changed
        for name in new.namelist():
            assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
            assert '__pycache__' not in name and not name.endswith(('.pyc','.pyo','.pem'))
            if name.endswith('.py'):compile(new.read(name),name,'exec')
        script_maps=[]
        for archive in (old,new):
            tree=ast.parse(archive.read('globalPlugins/awqati/nvda_adapter/plugin.py'))
            script_maps.append({n.name:ast.dump(n) for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name.startswith('script_')})
        assert script_maps[0]==script_maps[1]
        # The converter MO may be recompiled by SCons; every translation must match.
        converters=[gettext.GNUTranslations(io.BytesIO(z.read('locale/ar/LC_MESSAGES/calendar_converter.mo')))._catalog for z in (old,new)]
        assert {k:v for k,v in converters[0].items() if k}=={k:v for k,v in converters[1].items() if k}
        manifest=new.read('manifest.ini').decode('utf8')
        for line in ('version = 8.2.3','minimumNVDAVersion = 2026.1.0','lastTestedNVDAVersion = 2026.3.1','updateChannel = stable'):
            assert line in manifest,line
        result=dict(version='8.2.3',candidate=True,package=str(PACKAGE),
            sha256=hashlib.sha256(PACKAGE.read_bytes()).hexdigest(),bytes=PACKAGE.stat().st_size,
            baselineSHA256=hashlib.sha256(BASE.read_bytes()).hexdigest(),entries=len(new.namelist()),
            changedEntries=changed,unchangedEntries=len(new.namelist())-len(changed),
            unchangedAllScripts=len(script_maps[0]),unchangedAllCalculationsDataClockAlarmAndWeatherCode=True,
            converterTranslationsIdentical=True,archiveCRCAndPathsValid=True,allPythonCompiled=True,
            installedInOwnerProfile=False,published=False)
    (OUT/'package-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    (ROOT/'dist'/ (PACKAGE.name+'.sha256')).write_text(result['sha256']+'  '+PACKAGE.name+'\n','utf8')
    print(json.dumps(result,ensure_ascii=True,indent=2))
if __name__=='__main__':main()
