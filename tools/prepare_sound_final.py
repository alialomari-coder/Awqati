"""Metadata-only final trial and composed, isolated integration probes."""
from pathlib import Path
from copy import copy
import ast, hashlib, json, re, zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/sound_final_task4'
VERSION = '8.2.10-dev20261202.1'
BASE = ROOT / 'docs/personal_timer_sound_choices_task3/awqati-8.2.10-dev20261201.1.nvda-addon'

def main():
    OUT.mkdir(exist_ok=True)
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == '51b80f9349b243129f174cd377ae6aefa260c665b50e1f3654998a0463a840cb'
    target = OUT / f'awqati-{VERSION}.nvda-addon'
    with zipfile.ZipFile(BASE) as before, zipfile.ZipFile(target, 'w') as after:
        for entry in before.infolist():
            data = before.read(entry.filename)
            if entry.filename in ('manifest.ini', 'locale/ar/manifest.ini'):
                data = re.sub(rb'^version = .*$', ('version = ' + VERSION).encode(), data, flags=re.M)
            after.writestr(copy(entry), data)
    with zipfile.ZipFile(BASE) as before, zipfile.ZipFile(target) as after:
        assert after.testzip() is None
        changed = [n for n in after.namelist() if before.read(n) != after.read(n)]
        assert sorted(changed) == ['manifest.ini']  # Localized manifest has no version field.
        sources = list((ROOT/'addon/globalPlugins/awqati').rglob('*.py'))
        assert all(p.read_bytes() == after.read(p.relative_to(ROOT/'addon').as_posix()) for p in sources)
        for n in after.namelist():
            if n.endswith('.py'): compile(after.read(n), n, 'exec')
        after.extractall(OUT/'package')
        info = dict(version=VERSION, baselineSHA256=hashlib.sha256(BASE.read_bytes()).hexdigest(),
            sha256=hashlib.sha256(target.read_bytes()).hexdigest(), bytes=target.stat().st_size,
            changedEntries=changed, sourcePythonFilesMatching=len(sources),
            unchangedPayloadEntries=len(after.namelist())-len(changed),
            bundledAudioFiles=len([n for n in after.namelist() if n.endswith(('.wav','.mp3'))]))
    (OUT/'package-verification.json').write_text(json.dumps(info, indent=2), 'utf8')
    runner = (ROOT/'tools/run_editor_sound_checks.py').read_text('utf8')
    runner = runner.replace('docs/personal_timer_sound_choices_task3','docs/sound_final_task4')
    runner = runner.replace('names = [', 'names = ["test_sound_final_integration", "test_prayer_calculator", "test_night_calculations", "test_iqama_at_alert",')
    runner = runner.replace('"test_mp3_audio", "test_iqama_at_alert",', '"test_mp3_audio",')
    (ROOT/'tools/run_sound_final_checks.py').write_text(runner,'utf8')
    # Reuse reviewed scenarios in one NVDA process: settings -> editor integration.
    probe = (ROOT/'tools/editor_sound_nvda_probe.py').read_text('utf8')
    previous = (ROOT/'tools/sound_retention_nvda_probe.py').read_text('utf8')
    tree = ast.parse(previous)
    methods = [ast.get_source_segment(previous,n) for c in tree.body if isinstance(c,ast.ClassDef)
        for n in c.body if isinstance(n,ast.FunctionDef) and n.name in ('layout_scenarios','dropdown_scenarios')]
    insert = '\n'.join(' '+m for m in methods) + '\n'
    probe = probe.replace(' def editor_scenarios(self):', insert+' def editor_scenarios(self):')
    probe = probe.replace('  yield from self.editor_scenarios()',
        '  yield from self.layout_scenarios()\n  yield from self.dropdown_scenarios()\n  yield from self.editor_scenarios()')
    probe = probe.replace("   self.require(not files.sound_root.exists(),'startup creates no user sound folders')", "   self.require(files.sound_root.exists(),'settings and editors share the same established sound root')")
    compile(probe,'sound_final_nvda_probe.py','exec')
    (ROOT/'tools/sound_final_nvda_probe.py').write_text(probe,'utf8')
    live = (ROOT/'tools/run_editor_sound_nvda_checks.py').read_text('utf8')
    live = live.replace('docs/personal_timer_sound_choices_task3','docs/sound_final_task4').replace('8.2.10-dev20261201.1',VERSION)
    live = live.replace('editor_sound_nvda_probe.py','sound_final_nvda_probe.py').replace('timeout_ms=60000','timeout_ms=110000')
    (ROOT/'tools/run_sound_final_nvda_checks.py').write_text(live,'utf8')
    print(json.dumps(info))

if __name__ == '__main__': main()
