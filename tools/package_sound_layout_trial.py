"""Build a separate trial overlay; never rebuild or overwrite approved archives."""
from pathlib import Path
from copy import copy
import difflib
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/sound_layout_task1"
BASE = ROOT / "dist/awqati-8.2.7-dev20261201.1.nvda-addon"
VERSION = "8.2.8-dev20261201.1"


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert sha(BASE) == "5f4709cc7e3aa0446bf2aa48de24ad463717e7a5cba1ae25c5eb0302661fc25b"
    baseline = json.loads((OUT / "baseline.json").read_text("utf8"))
    assert all(sha(ROOT / n) == h for n,h in baseline["protected"].items())
    replacements = {}
    with zipfile.ZipFile(BASE) as base:
        for path in (ROOT / "addon/globalPlugins/awqati").rglob("*.py"):
            name = path.relative_to(ROOT / "addon").as_posix()
            compile(path.read_bytes(), name, "exec")
            if name not in base.namelist() or path.read_bytes() != base.read(name):
                replacements[name] = path.read_bytes()
        for name in ("nvda.mo", "calendar_converter.mo"):
            replacements["locale/ar/LC_MESSAGES/" + name] = (OUT / "translation-staging/locale/ar/LC_MESSAGES" / name).read_bytes()
        replacements["locale/ar/LC_MESSAGES/nvda.po"] = (ROOT / "addon/locale/ar/LC_MESSAGES/nvda.po").read_bytes()
        for name, changelog in (("manifest.ini", "Trial: lazy scoped sound layout, stable resource identities and safe selection transition; existing picker UI retained."),
            ("locale/ar/manifest.ini", "تجريبي: تأسيس المجلدات والمراجع الصوتية مع الإنشاء عند الحفظ، والمحافظة على واجهة الاختيار الحالية.")):
            text = base.read(name).decode("utf8")
            text = re.sub(r"^version = .*$", "version = " + VERSION, text, flags=re.M)
            text = re.sub(r"^updateChannel = .*$", "updateChannel = dev", text, flags=re.M)
            text = re.sub(r'changelog = """.*?"""', 'changelog = """' + changelog + '"""', text, flags=re.S)
            replacements[name] = text.encode("utf8")
        target = OUT / f"awqati-{VERSION}.nvda-addon"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for entry in base.infolist():
                archive.writestr(copy(entry), replacements.get(entry.filename, base.read(entry.filename)))
            for name,data in replacements.items():
                if name not in base.namelist(): archive.writestr(name,data)
        with zipfile.ZipFile(target) as archive:
            assert archive.testzip() is None
            for name in archive.namelist():
                if name.endswith(".py"): compile(archive.read(name),name,"exec")
            changed = [n for n in archive.namelist() if n not in base.namelist() or archive.read(n) != base.read(n)]
            assert set(changed) <= set(replacements)
            sounds = [n for n in archive.namelist() if n.endswith((".wav", ".mp3"))]
            assert len(sounds) == 15 and all(archive.read(n) == base.read(n) for n in sounds)
            # Only this task-owned extraction directory is used by the runner.
            archive.extractall(OUT / "package")
    diff = []
    with zipfile.ZipFile(OUT / "source-before.zip") as before:
        for name in sorted(replacements):
            source = ROOT / "addon" / name
            key = "addon/" + name
            if source.suffix not in (".py", ".po") or not source.is_file(): continue
            old = before.read(key).decode("utf8").splitlines(True) if key in before.namelist() else []
            diff.extend(difflib.unified_diff(old, source.read_text("utf8").splitlines(True), fromfile="before/"+key, tofile="after/"+key))
    (OUT / "source-changes.patch").write_text("".join(diff), "utf8")
    info = dict(version=VERSION, package=str(target), bytes=target.stat().st_size, sha256=sha(target),
                baselineSHA256=sha(BASE), changedEntries=changed, provisionalResourcesRetained=15,
                syntheticTestFilesIncluded=False, previousPackagesUnchanged=True, installed=False, published=False)
    (OUT / "package-verification.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), "utf8")
    print(json.dumps(info, ensure_ascii=True))


if __name__ == "__main__": main()
