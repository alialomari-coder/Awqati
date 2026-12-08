"""Run the historical suite against the approved runtime as a control group."""
from pathlib import Path
import json
import re
import sys
import unittest
import unittest.mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "delivery-local/sound-cleanup"
runtime = OUT / "reference-runtime"
with zipfile.ZipFile(ROOT / "docs/official_sound_library_task1/awqati-8.2.11-dev20261206.1.nvda-addon") as archive:
    archive.extractall(runtime)
sys.path[:0] = [str(runtime / "globalPlugins"), str(ROOT), str(ROOT / "tests"), str(ROOT / ".build-deps")]
import awqati
assert Path(awqati.__file__).is_relative_to(runtime)
suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
with (OUT / "reference-full-tests.log").open("w", encoding="utf8") as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
rows = [(str(test), trace) for test, trace in result.failures + result.errors]
current = (OUT / "full-checks.log").read_text("utf8", errors="replace")
current_ids = set(re.findall(r"^(?:FAIL|ERROR): (.+)$", current, re.M))
reference_ids = {name for name, trace in rows}
# PowerShell's historical console capture replaces Arabic filenames. Compare
# the test method identity independently of that lossy path-only subtest label.
def normalize_test_id(name):
    return re.sub(r" \(path=.*\)$", "", name)

current_normalized = {normalize_test_id(name) for name in current_ids}
reference_normalized = {normalize_test_id(name) for name in reference_ids}
summary = dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
    currentOnlyFailures=sorted(current_ids - reference_ids),
    referenceOnlyFailures=sorted(reference_ids - current_ids),
    currentOnlyNormalizedFailures=sorted(current_normalized - reference_normalized),
    referenceOnlyNormalizedFailures=sorted(reference_normalized - current_normalized),
    failuresAndErrors=rows, runtime=str(runtime),
    note="Historical tests that directly read source paths see the cleaned source; its bytes equal the reference except the retained independent audio_service fix. Imported Awqati modules are pinned to the reference package.")
(OUT / "reference-full-tests.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), "utf8")
print(json.dumps({k: v for k, v in summary.items() if k != "failuresAndErrors"}, ensure_ascii=True))
