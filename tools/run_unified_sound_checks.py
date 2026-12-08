"""Current-library checks plus scheduling, settings and decoder regressions."""
from pathlib import Path
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery-local/sound-unified'
packaged='--package' in sys.argv
runtime=OUT/'package/globalPlugins' if packaged else ROOT/'addon/globalPlugins'
sys.path[:0]=[str(runtime),str(ROOT/'tests'),str(ROOT/'.build-deps'),'C:/NVDA/library.zip']
# Historical tests insert the source tree. Pin package imports before discovery.
import awqati.application, awqati.infrastructure, awqati.nvda_adapter.audio_service
names=['test_unified_sounds','test_official_sound_catalog','test_alert_producers','test_alert_producer_services',
    'test_alert_scheduler','test_alert_daily_renewal','test_settings_repository','test_settings_schema',
    'test_settings_service','test_personal_alarms','test_countdown','test_mp3_audio',
    'test_prayer_calculator','test_night_calculations','test_iqama_at_alert','test_architecture']
label='packaged' if packaged else 'source'
if '--focus' in sys.argv:
    names=['test_unified_sounds']
    label+='-unified'
with (OUT/(label+'-tests.log')).open('w',encoding='utf8') as stream:
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
modules={name:str(Path(module.__file__).resolve()) for name,module in sys.modules.items()
    if name.startswith('awqati.') and getattr(module,'__file__',None)}
assert all(Path(path).is_relative_to(runtime.resolve()) for path in modules.values())
summary=dict(tests=result.testsRun,passed=result.wasSuccessful(),runtime=str(runtime),
    failures=[(str(t),v) for t,v in result.failures],errors=[(str(t),v) for t,v in result.errors],
    skipped=[(str(t),v) for t,v in result.skipped],loadedModules=modules)
(OUT/(label+'-tests.json')).write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({k:len(v) if isinstance(v,(list,dict)) else v for k,v in summary.items()}))
raise SystemExit(not result.wasSuccessful())
