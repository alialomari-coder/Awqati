"""Focused current contracts plus scheduling/storage/audio regressions.

Never calls the build/cleanup runner or opens the personal NVDA profile.
"""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/sound_final_task4"
packaged = "--package" in sys.argv
runtime = OUT / "package/globalPlugins" if packaged else ROOT / "addon/globalPlugins"
sys.path[:0] = [str(runtime), str(ROOT / "tests"), str(ROOT / ".build-deps"), "C:/NVDA/library.zip"]
import awqati.application, awqati.infrastructure, awqati.nvda_adapter.audio_service

names = ["test_sound_final_integration", "test_prayer_calculator", "test_night_calculations", "test_iqama_at_alert","test_editor_sound_choices", "test_sound_retention", "test_sound_choices", "test_sound_layout", "test_architecture", "test_mp3_audio",
    "test_alert_producers", "test_alert_producer_services", "test_alert_scheduler", "test_alert_daily_renewal",
    "test_task44_presenter", "test_task44_audio_files", "test_task44_adapters", "test_task44_fallback_matrix",
    "test_sound_staging", "test_settings_schema", "test_settings_repository", "test_settings_service",
    "test_settings_reactivation", "test_settings_reorganization", "test_general_policy", "test_personal_alarms",
    "test_countdown", "test_countdown_audio_followup", "test_stopwatch"]
suite = unittest.defaultTestLoader.loadTestsFromNames(names)
label = "packaged-tests" if packaged else "source-tests"
with (OUT / (label + ".log")).open("w", encoding="utf8") as log:
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
modules = {n: str(Path(m.__file__).resolve()) for n,m in sys.modules.items()
           if n.startswith("awqati.") and getattr(m, "__file__", None)}
assert all(Path(p).is_relative_to(runtime.resolve()) for p in modules.values())
summary = dict(tests=result.testsRun, failures=[(str(t),v) for t,v in result.failures],
               errors=[(str(t),v) for t,v in result.errors], skipped=[(str(t),v) for t,v in result.skipped],
               passed=result.wasSuccessful(), runtime=str(runtime), loadedModules=modules)
(OUT / (label + ".json")).write_text(json.dumps(summary,ensure_ascii=False,indent=2), "utf8")
print(json.dumps({k:len(v) if isinstance(v,(dict,list)) else v for k,v in summary.items()}))
raise SystemExit(not result.wasSuccessful())
