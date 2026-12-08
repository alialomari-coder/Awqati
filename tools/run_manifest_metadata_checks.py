"""Validate only Manifest metadata and its translations; never build a package."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / ".build-deps")]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    installation = Path(sys.executable).parent
    pth = installation / "python313._pth"
    if pth.exists() and "--worker" not in sys.argv:
        with tempfile.TemporaryDirectory(prefix="awqati-metadata-python-") as temporary:
            target = Path(temporary)
            shutil.copy2(sys.executable, target / "python.exe")
            for dll in installation.glob("*.dll"):
                shutil.copy2(dll, target / dll.name)
            paths = [str((installation / line).resolve()) for line in pth.read_text().splitlines()
                     if line and not line.startswith(("#", "import "))]
            paths += [str(ROOT), str(ROOT / "tests"), str(ROOT / ".build-deps")]
            (target / pth.name).write_text("\n".join(paths) + "\n")
            raise SystemExit(subprocess.call([str(target / "python.exe"), "-B", str(Path(__file__).resolve()),
                                             "--worker", *sys.argv[1:]]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--nvda-library", type=Path, default=Path("C:/NVDA/library.zip"),
                        help="Local NVDA Python library containing the ConfigObj manifest parser")
    parser.add_argument("--output-dir", type=Path, help="Optional isolated directory for metadata evidence")
    args = parser.parse_args()
    if not args.nvda_library.is_file():
        parser.error("Provide --nvda-library with the installed NVDA library.zip path.")
    sys.path.append(str(args.nvda_library.resolve()))
    suite = unittest.defaultTestLoader.loadTestsFromNames([
        "test_manifest_metadata_822.ManifestMetadataTests",
        "test_release_package.ReleaseMetadataTests.test_release_metadata_has_no_placeholders",
    ])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.wasSuccessful() and args.output_dir is not None:
        from tools.build_translations import build_manifest_metadata
        staging = args.output_dir.resolve()
        staging.mkdir(parents=True, exist_ok=True)
        build_manifest_metadata(staging, pot_path=staging / "messages.pot")
        print(f"Generated metadata only: {staging}")
    raise SystemExit(not result.wasSuccessful())
