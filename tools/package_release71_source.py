"""Create a final source/evidence archive without user profiles or old bundles."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery-local/final-7.1.0'


def main():
    files = [p for p in ROOT.iterdir() if p.is_file() and (
        p.suffix in ('.md', '.tpl') or p.name in (
            'buildVars.py', 'sconstruct', 'requirements-build.txt', 'COPYING.txt', '.gitignore', '.gitattributes'))]
    for directory in ('addon', 'tests', 'tools', 'docs', 'data_sources', 'development_baseline/multipress-audit'):
        files += [p for p in (ROOT / directory).rglob('*') if p.is_file() and
                  '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo') and
                  p.name not in ('source_snapshot.json', 'source_snapshot_completed.json', 'connector_verification.json')]
    inventory = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(files)}
    OUT.mkdir(parents=True, exist_ok=True)
    archive_path = OUT / 'awqati-7.1.0-closure-completed-source-and-evidence.zip'
    with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in inventory:
            archive.write(ROOT / name, name)
        archive.writestr('SOURCE_SHA256SUMS.json', json.dumps(inventory, ensure_ascii=False, indent=2))
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        for name, expected in inventory.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == expected
    result = dict(path=str(archive_path), files=len(inventory), bytes=archive_path.stat().st_size,
                  sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest(), verified=True,
                  excludes=['personal profiles', 'portable NVDA', 'old packages', 'build staging',
                            '.git', 'private signing keys', 'build dependency binaries', 'shared Python runtime'])
    (ROOT / 'docs/release_7_1_0/closure/source_snapshot_completed.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
