"""Editor transaction integration using real repositories and deployed save code."""
import ast
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import shutil
import tempfile
import unittest
from unittest.mock import patch

from test_sound_layout import wav
from awqati.domain import Instant
from awqati.domain.personal_alarms import PersonalAlarm
from awqati.domain.countdown import Countdown
from awqati.application.personal_alarms import PersonalAlarmService
from awqati.application.countdown import CountdownService
from awqati.infrastructure.alarm_repository import AlarmRepository
from awqati.infrastructure.stopwatch import StopwatchRepository
from awqati.infrastructure.audio_files import SoundFileService
from awqati.nvda_adapter.sound_staging import SoundStagingSession, SoundNameConflict
from awqati.nvda_adapter.sound_choices import load_choices
import awqati.nvda_adapter.sound_staging as staging_module

ROOT = Path(__file__).resolve().parents[1]


def transaction(editor, service, item, timer=False):
    """Run the actual commit/rollback block from the selected runtime's editor."""
    name = 'countdown_dialog.py' if timer else 'alarm_dialogs.py'
    tree = ast.parse(Path(staging_module.__file__).with_name(name).read_text('utf8'))
    if timer:
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'operation' and 'begin_commit' in ast.unparse(n))
        body = fn.body[:3]  # begin_commit, try/rollback, complete
        ns = dict(dialog=SimpleNamespace(staging=editor, result=item), self=SimpleNamespace(control=SimpleNamespace(service=service)))
    else:
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'AlarmEditor')
        fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'save')
        block = next(n for n in fn.body if isinstance(n, ast.Try) and any(isinstance(v,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='commit' for t in v.targets) for v in n.body))
        body = [block, next(n for n in fn.body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='complete')]
        # Preserve rollback; surface the editor's error as an exception for tests.
        ns = dict(commit=None, alarm=item, self=SimpleNamespace(staging=editor, sound_ref=item.sound_ref, runtime=SimpleNamespace(alarms=service), name=None,
            error=lambda *a: (_ for _ in ()).throw(OSError('editor save failed'))), _=lambda x:x)
    ast.fix_missing_locations(tree)
    # Return statements inside the extracted error handler need function scope.
    function = ast.FunctionDef(name='run', args=ast.arguments(posonlyargs=[],args=[],kwonlyargs=[],kw_defaults=[],defaults=[]), body=body, decorator_list=[])
    mod=ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[]))
    exec(compile(mod,name,'exec'),ns)
    ns['run']()


class EditorSoundTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.files=SoundFileService(self.root/'user',self.root/'bundle', language='ar')

    def service(self,timer):
        if timer:
            return CountdownService(lambda:1000000000,lambda:1800000000,StopwatchRepository(self.files.user_data_root/'countdowns.json'))
        return PersonalAlarmService(AlarmRepository(self.files.user_data_root/'alarms.json'),lambda:timezone.utc,lambda:Instant(datetime(2026,12,1,8,tzinfo=timezone.utc)))

    def stage(self):
        s=SoundStagingSession(self.files.user_data_root,self.files);self.addCleanup(s.discard);return s

    def item(self,timer,name,ref):
        return Countdown.create(name,60,sound_ref=ref,saved=True) if timer else PersonalAlarm.create(name,9,15,(0,2),sound_ref=ref)

    def refs(self,staging,identity,ext):
        refs=[]
        for i,name in enumerate(('أول recording','second','اسم طويل '+('long '*25))):
            path=self.root/(name+'.'+ext)
            if ext=='wav':wav(path,80+i)
            else:shutil.copyfile(ROOT/'tests/fixtures/audio_mp3/cbr.mp3',path)
            refs.append(staging.prepare(path,identity).value)
        return refs

    def test_three_additions_reopen_reuse_independence_and_default(self):
        for timer in (False,True):
            for ext in ('wav','mp3'):
                with self.subTest(timer=timer,ext=ext):
                    self.files=SoundFileService(self.root/f'user-{timer}-{ext}',self.root/'bundle', language='ar')
                    scope='time.countdown' if timer else 'personal.alarms'
                    stage=self.stage();refs=self.refs(stage,scope,ext);service=self.service(timer)
                    first=self.item(timer,'first '+ext,refs[1]);transaction(stage,service,first,timer)
                    reopened=self.stage();choices=load_choices(reopened,scope,refs[1],'ar',lambda s:s)
                    self.assertTrue(set(refs)<={c.reference for c in choices})
                    second=self.item(timer,'second '+ext,refs[1]);transaction(reopened,service,second,timer)
                    files_before=set(self.files.sound_root.rglob('*'))
                    changed=replace(first,sound_ref=refs[2]);transaction(self.stage(),service,changed,timer)
                    key='timer_id' if timer else 'alarm_id';records=service.definitions if timer else service.alarms
                    self.assertEqual(records[getattr(second,key)].sound_ref,refs[1])
                    transaction(self.stage(),service,replace(changed,sound_ref=None),timer)
                    self.assertEqual(set(self.files.sound_root.rglob('*')),files_before)
                    restored=self.service(timer);records=restored.definitions if timer else restored.alarms
                    self.assertIsNone(records[getattr(first,key)].sound_ref)
                    self.assertEqual(records[getattr(second,key)],second)

    def test_save_failure_and_retry_roll_back_every_addition(self):
        for timer in (False,True):
            with self.subTest(timer=timer):
                self.files=SoundFileService(self.root/f'rollback-{timer}',self.root/'bundle', language='ar')
                scope='time.countdown' if timer else 'personal.alarms'
                stage=self.stage();refs=self.refs(stage,scope,'wav');service=self.service(timer)
                item=self.item(timer,'test',refs[1])
                with patch.object(service.repository,'save',side_effect=OSError('full')):
                    with self.assertRaises(OSError):transaction(stage,service,item,timer)
                self.assertFalse(self.files.sound_root.exists())
                self.assertFalse(service.definitions if timer else service.alarms)
                transaction(stage,service,item,timer)
                self.assertTrue(all(stage.resolve(__import__('awqati.domain',fromlist=['SoundReference']).SoundReference(ref)).exists() for ref in refs))

    def test_copy_failure_missing_corrupt_conflicts_and_duration(self):
        for identity in ('personal.alarms','time.countdown'):
            stage=self.stage();source=self.root/'valid.wav';wav(source)
            original_open=Path.open
            def failing_open(path,*args,**kwargs):
                if args and args[0]=='xb':raise OSError('copy failure')
                return original_open(path,*args,**kwargs)
            with patch.object(Path,'open',failing_open):
                with self.assertRaises(OSError):stage.prepare(source,identity)
            with self.assertRaises((OSError,ValueError)):stage.prepare(self.root/'missing.mp3',identity)
            broken=self.root/'broken.wav';broken.write_bytes(b'bad')
            with self.assertRaises(ValueError):stage.prepare(broken,identity)
            ref=stage.prepare(source,identity)
            wav(source,90)
            with self.assertRaises(SoundNameConflict):stage.prepare(source,identity)
            stage.resolve(ref).unlink()
            with self.assertRaises(FileNotFoundError):stage.begin_commit([],include_all_prepared=True)
        long=self.root/'long.wav'
        import wave
        with wave.open(str(long),'wb') as f:
            f.setnchannels(1);f.setsampwidth(1);f.setframerate(8000);f.writeframes(b'\x80'*(8000*31))
        with self.assertRaises(ValueError):self.stage().prepare(long,'time.countdown')
        self.stage().prepare(long,'personal.alarms')
