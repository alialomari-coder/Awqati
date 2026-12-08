"""Repeatable audit groups; full historical discovery remains separately reported."""
from pathlib import Path
import sys, os, json, time, unittest, unittest.mock

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('AWQATI_REVIEW_OUTPUT', ROOT/'reports/final-review'))
GROUPS={
 'astronomy': ['test_final_prayer_rounding','test_prayer_calculator','test_prayer_reference_samples','test_calculation_methods',
  'test_prayer_angles','test_prayer_angles_guard','test_prayer_angles_stable_reference','test_night_calculations',
  'test_prayer_state','test_prayer_state_duration_formatter','test_qibla','test_astronomy','test_astronomy_service',
  'test_solar_transit','test_seasonal_daylight','test_sun_distance','test_lunar_horizon','test_lunar_horizon_presentation',
  'test_lunar_transit','test_lunar_distance','test_lunar_phases','test_arabian_calendar','test_arabian_calendar_failures',
  'test_arabian_calendar_formatters','test_historical_calendars','test_historical_conversion'],
 'integration':['test_alert_producers','test_alert_producer_services','test_alert_scheduler','test_alert_daily_renewal',
  'test_adhkar_integration','test_adhkar_membership','test_adhkar_producers','test_clock_service','test_clock_formatters',
  'test_settings_repository','test_settings_schema','test_settings_service','test_settings_reactivation',
  'test_general_policy','test_personal_alarms','test_countdown','test_stopwatch','test_iqama_at_alert',
  'test_timezone_fallback','test_timezones','test_location_service','test_calendar_providers','test_calendar_service'],
 'sounds':['test_unified_sounds','test_sound_label_display','test_mp3_audio','test_official_sound_catalog','test_architecture'],
 'services':['test_weather','test_weather_801','test_weather_802','test_weather_821','test_on_this_day',
  'test_on_this_day_822','test_on_this_day_final','test_on_this_day_presentation','test_daily_info_service',
  'test_daily_info_formatters','test_world_clock','test_world_clock_updates','test_world_clock_source_gate',
  'test_data_integrity','test_calendar_data','test_locations'],
}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    group=sys.argv[1]; package='--package' in sys.argv
    runtime=ROOT/'reports/final-review/candidate/globalPlugins' if package else ROOT/'addon/globalPlugins'
    sys.path[:0]=[str(runtime),str(ROOT/'tests'),str(ROOT),str(ROOT/'.build-deps'),str(ROOT/'development_baseline/settings-test-deps')]
    sys.path.append('C:/NVDA/library.zip')
    import awqati.application, awqati.infrastructure
    os.environ['PYTHONPATH']=os.pathsep.join(sys.path[:5])
    for key in list(os.environ):
        if key=='GIT_CONFIG_COUNT' or key.startswith(('GIT_CONFIG_KEY_','GIT_CONFIG_VALUE_')):os.environ.pop(key)
    target=ROOT/'delivery-local/final-review/awqati-8.2.14.nvda-addon'
    if target.exists():os.environ['AWQATI_TEST_PACKAGE']=str(target)
    label=group+('-package' if package else '-source');started=time.perf_counter()
    with (OUT/(label+'.log')).open('w',encoding='utf8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(GROUPS[group]))
    modules={n:str(Path(m.__file__).resolve()) for n,m in sys.modules.items() if n.startswith('awqati.') and getattr(m,'__file__',None)}
    summary=dict(tests=result.testsRun,failures=[(str(t),v) for t,v in result.failures],errors=[(str(t),v) for t,v in result.errors],
        skipped=[(str(t),v) for t,v in result.skipped],seconds=time.perf_counter()-started,passed=result.wasSuccessful(),
        runtime=str(runtime),allModulesFromExpectedRuntime=all(Path(p).is_relative_to(runtime.resolve()) for p in modules.values()),modules=modules)
    (OUT/(label+'.json')).write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
    print(label,result.testsRun,len(result.failures),len(result.errors),summary['allModulesFromExpectedRuntime'],flush=True)
    return not result.wasSuccessful()

if __name__=='__main__':raise SystemExit(main())
