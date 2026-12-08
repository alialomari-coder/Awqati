"""Settings save-path regressions: additions persist independently of selection."""
import ast
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import shutil
from types import SimpleNamespace
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from test_sound_layout import wav
from awqati.domain import AlertOutputSettings, AlertAction, AlertEventType, Instant, default_settings
from awqati.application.settings_service import SettingsService
from awqati.infrastructure.settings_repository import JsonSettingsRepository
from awqati.infrastructure.audio_files import SoundFileService
from awqati.nvda_adapter.sound_staging import SoundStagingSession, collect_sound_reference_values
from awqati.nvda_adapter.sound_choices import load_choices
from awqati.nvda_adapter.audio_service import AudioService
import awqati.nvda_adapter.sound_staging as staging_module

ROOT = Path(__file__).resolve().parents[1]


def outputs(settings):
    result = {'time.clock': settings.clock.alert}
    for name, event in settings.prayer.events.items():
        key = name.value
        if event.iqama:
            result.update({f'prayer.{key}.before_adhan': event.pre_alert,
                           f'prayer.{key}.adhan': event.at_time_alert,
                           f'prayer.{key}.before_iqama': event.iqama.alert,
                           f'prayer.{key}.iqama': event.iqama.at_time_alert})
        else:
            key = {'lastThird': 'last_third'}.get(key, key)
            result.update({f'event.{key}.before': event.pre_alert,
                           f'event.{key}.at_time': event.at_time_alert,
                           f'event.{key}.after': event.post_alert})
    for key, attr in (('morning','morning'),('evening','evening'),('friday_hour','friday_hour'),('daily_wird','daily_wird')):
        result['reminder.'+key] = getattr(settings.adhkar, attr).alert
    for key, item in settings.adhkar.recurring.items.items():
        result['reminder.recurring.'+key.value] = item.alert
    return result


def panel_harness(root):
    """Execute actual onSave/onDiscard with real draft, staging and JSON storage.

    Only wx messages/controls are doubled; live NVDA tests cover the dialog.
    In package runs, extract methods from that package's settings_panel.py.
    """
    path = Path(staging_module.__file__).with_name('settings_panel.py')
    tree = ast.parse(path.read_text('utf8'))
    cls = next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='AwqatiSettingsPanel')
    methods = [n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in ('onSave','onDiscard')]
    ns = dict(deepcopy=deepcopy, collect_sound_reference_values=collect_sound_reference_values,
              choose_custom_calculation_method=lambda *a:True,
              wx=SimpleNamespace(MessageBox=lambda *a:None, OK=1, ICON_ERROR=2), _=lambda s:s)
    mod = ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),*methods],type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod),str(path),'exec'),ns)
    repo = JsonSettingsRepository(root/'settings.json')
    if not (root/'settings.json').exists():
        repo.save(default_settings())
    settings = SettingsService(repo,SimpleNamespace(now=lambda:Instant(datetime.now(timezone.utc))))
    files = SoundFileService(root,root/'absent-bundle')
    panel = SimpleNamespace(_settings=settings,_draft=settings.open_draft(),
                            _sound_staging=SoundStagingSession(root,files),
                            _validated_candidate=None,
                            _audio=SimpleNamespace(cancel=lambda:None,close=lambda:None))
    panel._candidate_from_controls=lambda:deepcopy(panel._draft.settings)
    panel.onSave=ns['onSave'].__get__(panel)
    panel.onDiscard=ns['onDiscard'].__get__(panel)
    return panel,files,repo


class SoundRetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)

    def sources(self,extension):
        result=[]
        for i in range(3):
            path=self.base/f'تسجيل-{i+1:02d}.{extension}'
            if extension=='wav':wav(path,80+i)
            else:shutil.copyfile(ROOT/'tests/fixtures/audio_mp3/cbr.mp3',path)
            result.append(path)
        return result

    def wait_clean(self,root):
        for _ in range(200):
            if not (root/'.settings-staging').exists():return
            time.sleep(.01)
        self.fail('staging was not removed')

    def references(self,session,identity,files,destination=None):
        return [session.prepare(p,identity,destination=destination) for p in files]

    def offered(self,panel,identity):
        return {c.reference for c in load_choices(panel._sound_staging,identity,None,'en',lambda s:s)}

    def test_three_additions_preview_save_reopen_switch_default_apply_cancel_matrix(self):
        for extension in ('wav','mp3'):
            for shared in (False,True):
                with self.subTest(extension=extension,shared=shared):
                    root=self.base/f'{extension}-{shared}'
                    panel,files,repo=panel_harness(root)
                    refs=self.references(panel._sound_staging,'time.clock',self.sources(extension),
                                         'v2/time/clock' if shared else None)
                    # Real WAV/MP3 decode; fake output device avoids human audio.
                    class Player:
                        def feed(self,data):pass
                        def idle(self):pass
                        def close(self):pass
                    service=AudioService(files,player_factory=lambda *a:Player(),dispatch=lambda f,*a:f(*a))
                    for ref in refs:
                        results=[];done=threading.Event()
                        self.assertTrue(service.play_preview(AlertEventType.CLOCK,panel._sound_staging.resolve(ref),lambda:None,
                            lambda r:(results.append(r),done.set()),strict=True))
                        self.assertTrue(done.wait(5));self.assertTrue(results[0].completed)
                    output=panel._draft.settings.clock.alert;output.action=AlertAction.SOUND;output.sound=refs[1]
                    panel.onSave();panel.onDiscard();self.wait_clean(root)
                    reopened,_,_=panel_harness(root)
                    self.assertEqual(repo.load().clock.alert.sound,refs[1])
                    self.assertTrue({r.value for r in refs}<=self.offered(reopened,'time.clock'))
                    reopened._draft.settings.clock.alert.sound=refs[2];reopened.onSave()
                    self.assertEqual(repo.load().clock.alert.sound,refs[2])
                    reopened._draft.settings.clock.alert.sound=None;reopened.onSave()
                    self.assertIsNone(repo.load().clock.alert.sound)
                    self.assertTrue(all((root/r.value).is_file() for r in refs))
                    new=self.base/f'extra-{extension}.{extension}'
                    shutil.copyfile(self.sources(extension)[0],new)
                    extra=reopened._sound_staging.prepare(new,'time.clock')
                    reopened.onDiscard();self.wait_clean(root)
                    self.assertFalse((root/extra.value).exists())
                    self.assertTrue(all((root/r.value).is_file() for r in refs))

    def test_all_43_outputs_keep_unselected_additions_on_save(self):
        self.check_all_outputs('wav')

    def test_all_43_outputs_keep_unselected_mp3_additions_on_save(self):
        self.check_all_outputs('mp3')

    def check_all_outputs(self,extension):
        root=self.base/('all-'+extension);panel,files,repo=panel_harness(root)
        targets=outputs(panel._draft.settings);self.assertEqual(len(targets),43)
        sources=self.sources(extension);all_refs={}
        for identity,output in targets.items():
            refs=self.references(panel._sound_staging,identity,sources)
            output.action=AlertAction.SOUND;output.sound=refs[1];all_refs[identity]=refs
        self.assertFalse(files.sound_root.exists())
        panel.onSave();panel.onDiscard();self.wait_clean(root)
        reopened,_,_=panel_harness(root)
        for identity,refs in all_refs.items():
            with self.subTest(identity=identity):
                self.assertEqual(outputs(repo.load())[identity].sound,refs[1])
                self.assertTrue({r.value for r in refs}<=self.offered(reopened,identity))
        reopened.onDiscard()

    def test_default_or_disabled_alert_still_saves_successful_additions(self):
        root=self.base/'default';p,files,_=panel_harness(root)
        refs=self.references(p._sound_staging,'time.clock',self.sources('wav'))
        p._draft.settings.clock.alert.sound=None;p._draft.settings.clock.alert.action=AlertAction.SPEECH
        p._draft.settings.clock.automatic_alert_enabled=False
        p.onSave();self.assertTrue(all((root/r.value).exists() for r in refs));p.onDiscard();self.wait_clean(root)

    def test_cancel_before_apply_discards_all_new_additions_and_no_final_dirs(self):
        root=self.base/'cancel';p,files,_=panel_harness(root)
        self.references(p._sound_staging,'time.clock',self.sources('mp3'))
        p.onDiscard();self.wait_clean(root);self.assertFalse(files.sound_root.exists())

    def test_settings_write_failure_rolls_back_all_additions_then_retry_saves_all(self):
        root=self.base/'failure';p,files,repo=panel_harness(root)
        before=repo.load();refs=self.references(p._sound_staging,'time.clock',self.sources('wav'))
        p._draft.settings.clock.alert.sound=refs[1]
        with patch.object(repo,'save',side_effect=OSError('disk full')):
            with self.assertRaises(ValueError):p.onSave()
        self.assertEqual(repo.load(),before);self.assertFalse(files.sound_root.exists())
        self.assertTrue(all(p._sound_staging.resolve(r).is_file() for r in refs))
        p.onSave();self.assertTrue(all((root/r.value).is_file() for r in refs));p.onDiscard();self.wait_clean(root)

    def test_partial_install_failure_rolls_back_earlier_files_and_empty_dirs(self):
        root=self.base/'partial';p,files,repo=panel_harness(root)
        refs=self.references(p._sound_staging,'time.clock',self.sources('wav'))
        p._draft.settings.clock.alert.sound=refs[1];original=staging_module.os.rename;calls=[]
        def fail_second(source,target):
            calls.append(target)
            if len(calls)==2:raise OSError('install failed')
            return original(source,target)
        with patch.object(staging_module.os,'rename',side_effect=fail_second):
            with self.assertRaises(ValueError):p.onSave()
        self.assertFalse(files.sound_root.exists())
        self.assertTrue(all(p._sound_staging.resolve(r).is_file() for r in refs))
        p.onDiscard();self.wait_clean(root)

    def test_conflict_in_unselected_addition_rolls_back_without_overwriting_existing(self):
        root=self.base/'conflict';p,files,repo=panel_harness(root)
        refs=self.references(p._sound_staging,'time.clock',self.sources('wav'))
        p._draft.settings.clock.alert.sound=refs[1]
        conflicting=root/refs[2].value;conflicting.parent.mkdir(parents=True);wav(conflicting,17);before=conflicting.read_bytes()
        with self.assertRaises(ValueError):p.onSave()
        self.assertEqual(conflicting.read_bytes(),before)
        self.assertFalse((root/refs[0].value).exists());self.assertFalse((root/refs[1].value).exists())
        self.assertIsNone(repo.load().clock.alert.sound)
        p.onDiscard();self.wait_clean(root)

    def test_missing_unselected_prepared_file_prevents_partial_save(self):
        root=self.base/'missing';p,files,repo=panel_harness(root)
        refs=self.references(p._sound_staging,'time.clock',self.sources('wav'))
        p._draft.settings.clock.alert.sound=refs[1]
        p._sound_staging.resolve(refs[2]).unlink()
        with self.assertRaises(ValueError):p.onSave()
        self.assertFalse(files.sound_root.exists());self.assertIsNone(repo.load().clock.alert.sound)
        p.onDiscard();self.wait_clean(root)


if __name__=='__main__':unittest.main()
