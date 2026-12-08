"""Extend the approved native scenarios with exact display-name assertions."""
from pathlib import Path
# This probe is copied beside its base by the runner. Keep the original probe
# separate so the earlier delivery's executable evidence is preserved.
code=Path(__file__).with_name('unifiedSoundBase.txt').read_text('utf8')
anchor="            self.require(actual==expected,'native choices '+identity)"
extra='''
            by_ref={c.reference:c for c in editor._choices}
            for recording in layout.RECORDINGS:
                ref='builtin:'+recording['id']
                if ref not in expected:continue
                self.require(by_ref[ref].label==layout.RESOURCES[recording['id']].label(language),'exact short native name '+identity+' '+ref)
            self.require(len({c.label.casefold() for c in editor._choices})==len(editor._choices),'unique displayed names '+identity)
'''
assert code.count(anchor)==1
code=code.replace(anchor,anchor+extra)
anchor="        self.require(seen==[str(files.directory('personal.alarms',language))],'editor dialog functional language folder')"
extra='''
        yield from self.wait(lambda:any(c.reference==sound_picker.selected for c in sound_picker.choices))
        self.require(next(c.label for c in sound_picker.choices if c.reference==sound_picker.selected)=='personal sample.mp3','editor imported name has no suffix')
'''
assert code.count(anchor)==1
code=code.replace(anchor,anchor+extra)
exec(compile(code,str(Path(__file__).with_name('unifiedSoundBase.txt')),'exec'),globals())
