"""Dropdown scope and transactional regressions for all 43 settings outputs."""
from pathlib import Path
import ast
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from test_sound_layout import wav
from awqati.domain.sound_layout import CONTEXTS
from awqati.nvda_adapter.sound_choices import load_choices
from awqati.nvda_adapter.sound_staging import SoundStagingSession, SoundNameConflict
from awqati.infrastructure.audio_files import SoundFileService

TARGETS = tuple(k for k in CONTEXTS if k not in ('time.countdown', 'personal.alarms'))


class SoundChoiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.files = SoundFileService(self.root/'user', self.root/'bundled', language='en')
        self.staging = SoundStagingSession(self.files.user_data_root, self.files)

    def choices(self, identity, selected=None, language='en'):
        return load_choices(self.staging, identity, selected, language, lambda s:s)

    def test_all_43_empty_contexts_do_not_create_folders(self):
        self.assertEqual(len(TARGETS), 43)
        for identity in TARGETS:
            with self.subTest(identity=identity):
                choices = self.choices(identity)
                self.assertEqual(len(choices), 1)
                self.assertIsNone(choices[0].reference)
                self.assertFalse(choices[0].available)
        self.assertFalse(self.files.user_data_root.exists())

    def test_all_scopes_order_and_isolation(self):
        directories = {d for c in CONTEXTS.values() for d in c.directories}
        for directory in directories:
            folder = self.files.sound_root/directory/'en'
            folder.mkdir(parents=True)
            wav(folder/'عربي same.WAV')
            wav(folder/'z.mp3.wav')
            (folder/'broken.wav').write_bytes(b'bad audio')
            wav(folder/'.temporary.wav'); wav(folder/'old.bak.wav')
        for identity in TARGETS:
            with self.subTest(identity=identity):
                scope = CONTEXTS[identity]
                allowed = [d for d in scope.directories if not (identity.endswith('.adhan') and d=='shared/alerts')]
                choices = self.choices(identity)
                self.assertIsNone(choices[0].reference)
                expected = [f'sounds/{d}/en/{n}' for d in allowed for n in ('z.mp3.wav','عربي same.WAV')]
                self.assertEqual([c.reference for c in choices[1:]], expected)
                self.assertEqual(len({c.label for c in choices}), len(choices))
                self.assertTrue(all(c.available for c in choices[1:]))

    def test_saved_legacy_shared_adhan_selection_is_preserved(self):
        folder = self.files.sound_root/'shared/alerts'
        folder.mkdir(parents=True)
        wav(folder/'old.wav')
        ref = 'sounds/shared/alerts/old.wav'
        self.assertNotIn(ref, [c.reference for c in self.choices('prayer.fajr.adhan',ref)])
        self.assertEqual((folder/'old.wav').read_bytes()[:4], b'RIFF')
        self.assertTrue((folder/'old.wav').is_file())

    def test_missing_or_corrupt_saved_choice_is_retained_unavailable(self):
        for identity in TARGETS:
            reference=f'sounds/{CONTEXTS[identity].directory}/en/مفقود.mp3'
            choices=self.choices(identity,reference)
            self.assertEqual(choices[-1].reference,reference)
            self.assertFalse(choices[-1].available)
            self.assertIn('Unavailable:',choices[-1].label)

    def test_draft_reuse_conflict_commit_rollback_and_keep_final(self):
        source=self.root/'صوت طويل English.wav';wav(source)
        for identity in TARGETS:
            with self.subTest(identity=identity):
                reference=self.staging.prepare(source,identity)
                self.assertFalse(self.files.sound_root.exists())
                self.assertIn(reference.value,[c.reference for c in self.choices(identity)])
        reference=self.staging.prepare(source,'time.clock')
        count=len(self.staging.pending_entries('time.clock'))
        self.assertEqual(self.staging.prepare(source,'time.clock'),reference)
        self.assertEqual(len(self.staging.pending_entries('time.clock')),count)
        wav(source,42)
        with self.assertRaises(SoundNameConflict):self.staging.prepare(source,'time.clock')
        commit=self.staging.begin_commit({reference.value})
        self.assertTrue(self.files.custom_path(reference.value))
        self.staging.rollback(commit)
        self.assertFalse(self.files.sound_root.exists())
        commit=self.staging.begin_commit({reference.value});self.staging.complete(commit)
        self.assertIn(reference.value,[c.reference for c in self.choices('time.clock')])
        self.files.cleanup_unreferenced_managed(set())
        self.assertTrue(self.files.custom_path(reference.value))

    def test_shared_draft_visible_only_in_allowed_contexts(self):
        source = self.root/'a.wav'
        wav(source)
        ref = self.staging.prepare(source,'reminder.morning',language='en')
        for identity in TARGETS:
            self.assertEqual(ref.value in [c.reference for c in self.choices(identity)], identity=='reminder.morning')
        self.assertNotIn(ref.value, [c.reference for c in self.choices('reminder.morning',language='ar')])
        self.assertFalse(self.files.sound_root.exists())

    def test_explicit_shared_destination_is_honored_for_existing_private_file(self):
        source = self.root/'a.wav'
        wav(source)
        before = source.read_bytes()
        for destination in ('shared/adhkar','shared/alerts','v2/reminders/evening'):
            with self.assertRaises(ValueError):
                self.staging.prepare(source,'reminder.morning',destination=destination)
        self.assertEqual(source.read_bytes(),before)
        self.assertFalse(self.files.sound_root.exists())

    def test_failed_catalog_still_offers_default_and_preserves_saved_choice(self):
        ref='sounds/v2/time/clock/en/missing.mp3'
        with patch.object(self.files,'enumerate',side_effect=PermissionError):
            choices=load_choices(self.staging,'time.clock',ref,'en',lambda s:s,scan=False)
        self.assertIsNone(choices[0].reference)
        self.assertEqual(choices[-1].reference,ref)
        self.assertFalse(choices[-1].available)
        self.assertFalse(self.files.user_data_root.exists())

    def test_async_add_completion_does_not_steal_focus_from_other_settings(self):
        path=Path(__file__).resolve().parents[1]/'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py'
        tree=ast.parse(path.read_text('utf8'))
        editor=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='AlertOutputEditor')
        method=next(n for n in editor.body if isinstance(n,ast.FunctionDef) and n.name=='_finish_choose')
        focused=[];external=object()
        namespace={'SoundNameConflict':SoundNameConflict,'wx':SimpleNamespace(Window=SimpleNamespace(FindFocus=lambda:external))}
        module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),method],type_ignores=[])
        exec(compile(ast.fix_missing_locations(module),str(path),'exec'),namespace)
        panel=SimpleNamespace(IsDescendant=lambda focus:False)
        instance=SimpleNamespace(sound_staging=SimpleNamespace(finish_preparation=lambda:None),
            sound_panel=panel,_refresh_choices=lambda:None,_update_buttons=lambda:None,
            choose=SimpleNamespace(SetFocus=lambda:focused.append(True)))
        namespace['_finish_choose'](instance,None,None)
        self.assertEqual(focused,[])
        panel.IsDescendant=lambda focus:True
        namespace['_finish_choose'](instance,None,None)
        self.assertEqual(focused,[True])

    def test_bundled_identity_translated_user_filename_never_translated(self):
        from awqati.domain.sound_layout import RESOURCES
        import shutil
        bundle = self.files.addon_root
        current = Path(__import__('awqati.domain.sound_layout',fromlist=['__file__']).__file__).parents[1]
        for identity in CONTEXTS['time.clock'].resources:
            relative = RESOURCES[identity].provisional_path
            target = bundle/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(current/relative,target)
        source = self.root/'clock.wav'
        wav(source)
        for language in ('ar','en'):
            ref = self.staging.prepare(source,'time.clock',language=language)
            choices = self.choices('time.clock',language=language)
            self.assertTrue(choices[0].available)
            self.assertEqual(next(c for c in choices if c.reference==ref.value).label,'clock.wav')
            for c in choices[1:]:
                if c.reference.startswith('builtin:'):
                    self.assertEqual(c.label,RESOURCES[c.reference[8:]].label(language))

    def test_long_arabic_english_windows_filename_roundtrip(self):
        name='تسجيل_English_'*10+'.WAV'
        source=self.root/name;wav(source)
        ref=self.staging.prepare(source,'time.clock')
        self.assertEqual(Path(ref.value).name,name)
        self.assertIn(name,[c.label for c in self.choices('time.clock')])
        commit=self.staging.begin_commit({ref.value});self.staging.complete(commit)
        self.assertEqual(self.files.path_for_reference(ref.value).read_bytes(),source.read_bytes())

    def test_strict_preview_never_falls_back_after_file_disappears(self):
        import threading
        from awqati.nvda_adapter.audio_service import AudioService
        from awqati.domain import AlertEventType
        done=threading.Event();results=[]
        service=AudioService(self.files,dispatch=lambda fn,*a:fn(*a),diagnostic=lambda e:None)
        with patch.object(self.files,'default_path',side_effect=AssertionError('unexpected fallback')):
            self.assertTrue(service.play_preview(AlertEventType.CLOCK,self.root/'gone.wav',lambda:None,lambda r:(results.append(r),done.set()),strict=True))
            self.assertTrue(done.wait(3))
        self.assertIsInstance(results[0].error,ValueError)
        self.assertFalse(results[0].started)


if __name__=='__main__':unittest.main()
