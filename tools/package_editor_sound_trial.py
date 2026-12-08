"""Build a separate trial overlay; never rebuild or overwrite approved archives."""
from pathlib import Path
from copy import copy
import difflib
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/personal_timer_sound_choices_task3"
BASE = ROOT / "docs/sound_choices_retention_fix/awqati-8.2.9-dev20261201.2.nvda-addon"
VERSION = "8.2.10-dev20261201.1"


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert sha(BASE) == "03899424d2d332ad402591a01f41fa93365175e7926810ac2fb4c401d8da01d5"
    replacements = {}
    with zipfile.ZipFile(BASE) as base:
        for path in (ROOT / "addon/globalPlugins/awqati").rglob("*.py"):
            name = path.relative_to(ROOT / "addon").as_posix()
            compile(path.read_bytes(), name, "exec")
            if name not in base.namelist() or path.read_bytes() != base.read(name):
                replacements[name] = path.read_bytes()
        for ext in ('po', 'mo'):
            name = 'locale/ar/LC_MESSAGES/nvda.' + ext
            replacements[name] = (ROOT / 'addon' / name).read_bytes()
        for lang in ('ar', 'en'):
            for ext in ('md','html'):
                name = f'doc/{lang}/readme.{ext}'
                replacements[name] = (ROOT / 'addon' / name).read_bytes()
        for name, changelog in (("manifest.ini", "Trial: personal alarms and countdown timers use shared sound dropdowns and retain every successful addition on confirmation."),
            ("locale/ar/manifest.ini", "تجريبي: قوائم أصوات للمنبهات والمؤقتات مع حفظ كل الإضافات الناجحة واستقلال التخصيصات والتراجع الآمن.")):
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
    with zipfile.ZipFile(BASE) as before:
        for name, data in sorted(replacements.items()):
            if not name.endswith(('.py','.po','.md','.html')): continue
            old = before.read(name).decode('utf8').replace('\r\n','\n').splitlines(True) if name in before.namelist() else []
            diff.extend(difflib.unified_diff(old,data.decode('utf8').replace('\r\n','\n').splitlines(True),fromfile='8.2.9-dev.1/'+name,tofile='8.2.9-dev.2/'+name))
    (OUT / 'source-changes.patch').write_text(''.join(diff),'utf8')
    info = dict(version=VERSION, package=str(target), bytes=target.stat().st_size, sha256=sha(target),
                baselineSHA256=sha(BASE), changedEntries=changed, provisionalResourcesRetained=15,
                syntheticTestFilesIncluded=False, previousPackagesUnchanged=True, installed=False, published=False)
    (OUT / "package-verification.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), "utf8")
    print(json.dumps(info, ensure_ascii=True))


if __name__ == "__main__": main()
