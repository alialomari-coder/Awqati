"""Run only On This Day regression tests; no network, build or NVDA install."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "addon/globalPlugins"), str(ROOT / ".build-deps")]

if __name__ == "__main__":
    installation = Path(sys.executable).parent
    pth = installation / "python313._pth"
    if pth.exists() and "--worker" not in sys.argv:
        with tempfile.TemporaryDirectory(prefix="awqati-on-this-day-") as temporary:
            target = Path(temporary)
            shutil.copy2(sys.executable, target / "python.exe")
            for dll in installation.glob("*.dll"):
                shutil.copy2(dll, target / dll.name)
            paths = [str((installation / line).resolve()) for line in pth.read_text().splitlines()
                     if line and not line.startswith(("#", "import "))]
            paths += [str(ROOT), str(ROOT / "tests"), str(ROOT / "addon/globalPlugins"), str(ROOT / ".build-deps")]
            (target / pth.name).write_text("\n".join(paths) + "\n")
            raise SystemExit(subprocess.call([str(target / "python.exe"), "-B", str(Path(__file__).resolve()), "--worker"]))
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_on_this_day*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
