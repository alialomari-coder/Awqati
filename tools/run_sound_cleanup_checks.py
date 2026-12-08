"""Reuse approved checks, directing all new evidence to the local cleanup delivery."""
from pathlib import Path
import sys
import unittest.mock  # Load the complete test library before NVDA's trimmed library.zip.

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "delivery-local/sound-cleanup"
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / ".build-deps"),
    str(ROOT / "tests"), "C:/NVDA/library.zip"]
mode = "native" if "--native" in sys.argv else "official"
script = ROOT / "tools" / ("run_official_sound_nvda_checks.py" if mode == "native" else "run_official_sound_tests.py")
code = script.read_text("utf8")
code = code.replace("ROOT=Path(__file__).resolve().parents[1]", "ROOT=Path(" + repr(str(ROOT)) + ")")
code = code.replace("OUT=ROOT/'docs/official_sound_library_task1'", "OUT=ROOT/'delivery-local/sound-cleanup'")
code = code.replace("awqati-8.2.11-dev20261206.1.nvda-addon", "awqati-8.2.13-dev20261207.1.nvda-addon")
scope = {"__file__": str(script), "__name__": "__main__"}
if mode == "native":
    # Preserve the exact effective runner so the native evidence can be reproduced.
    (OUT / "effective-native-runner.py").write_text(code, "utf8")
exec(compile(code, str(script), "exec"), scope)
