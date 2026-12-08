"""Build the cleaned source without inheriting obsolete files from old packages."""
from pathlib import Path
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "delivery-local/sound-cleanup"
VERSION = "8.2.13-dev20261207.1"
REFERENCE = ROOT / "docs/official_sound_library_task1/awqati-8.2.11-dev20261206.1.nvda-addon"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    for path in (ROOT / "addon").rglob("*"):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        name = path.relative_to(ROOT / "addon").as_posix()
        files[name] = path.read_bytes()
        if path.suffix == ".py":
            compile(files[name], name, "exec")
    with zipfile.ZipFile(REFERENCE) as reference:
        for name in ("manifest.ini", "locale/ar/manifest.ini"):
            text = reference.read(name).decode("utf8")
            text = re.sub(r"^version = .*$", "version = " + VERSION, text, flags=re.M)
            files[name] = text.encode("utf8")
        for name in ("COPYING.txt", "DATA_SOURCES.md"):
            files[name] = (ROOT / name).read_bytes()
        expected = {n for n in reference.namelist() if not n.endswith("/")}
        assert set(files) == expected, "Unexpected files relative to the approved package"
        differences = [n for n in files if files[n] != reference.read(n)]
        assert set(differences) == {"manifest.ini",
            "globalPlugins/awqati/nvda_adapter/audio_service.py"}, differences
    catalog = json.loads(files["globalPlugins/awqati/data/sound_catalog.json"])
    assert len(catalog["recordings"]) == 101
    for row in catalog["recordings"]:
        data = files["globalPlugins/awqati/sounds/official/" + row["path"]]
        assert hashlib.sha256(data).hexdigest() == row["sha256"]
    assert sum(n.endswith(".mp3") for n in files) == 101
    assert sum(n.endswith(".wav") for n in files) == 12
    target = OUT / f"awqati-{VERSION}.nvda-addon"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        archive.extractall(OUT / "package")
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    result = dict(version=VERSION, file=str(target), bytes=target.stat().st_size,
        sha256=digest, officialMP3=101, operationalWAV=12,
        differencesFromReference=differences, verified=True)
    (OUT / "package-verification.json").write_text(json.dumps(result, indent=2), "utf8")
    (OUT / "SHA256.txt").write_text(digest + "  " + target.name + "\n", "utf8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
