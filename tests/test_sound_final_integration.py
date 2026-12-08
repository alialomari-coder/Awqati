"""Cross-component shared selections with real settings/alarm/timer stores."""
from pathlib import Path
import tempfile, unittest
from test_sound_layout import wav
from test_sound_retention import panel_harness, outputs
from test_editor_sound_choices import EditorSoundTests, transaction
from awqati.domain import SoundReference
from awqati.domain.sound_layout import CONTEXTS
from awqati.nvda_adapter.sound_choices import load_choices
from awqati.nvda_adapter.sound_staging import SoundStagingSession

class FinalSoundIntegration(unittest.TestCase):
    def test_settings_alarm_timer_reuse_one_shared_file_and_preserve_independence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); panel,files,repo=panel_harness(root/'user')
            self.addCleanup(panel.onDiscard)
            source=root/'اسم المستخدم clock.WAV';wav(source)
            settings_refs={}
            for identity,output in outputs(panel._draft.settings).items():
                ref=panel._sound_staging.prepare(source,identity,language='en')
                output.sound=ref;settings_refs[identity]=ref
            panel.onSave()
            helper=EditorSoundTests();helper.root=root;helper.files=files
            items=[]
            for timer in (False,True):
                scope='time.countdown' if timer else 'personal.alarms'
                stage=SoundStagingSession(files.user_data_root,files);self.addCleanup(stage.discard)
                ref=stage.prepare(source,scope,language='en')
                choices=load_choices(stage,scope,ref.value,'en',lambda x:x)
                self.assertEqual(next(c.label for c in choices if c.reference==ref.value),source.name)
                service=helper.service(timer);item=helper.item(timer,'independent',ref.value)
                transaction(stage,service,item,timer);items.append((service,item,timer))
            before={p.relative_to(files.sound_root):p.read_bytes() for p in files.sound_root.rglob('*') if p.is_file()}
            self.assertEqual(len(before),45)
            panel._draft.settings.clock.alert.sound=None;panel.onSave()
            panel._draft.settings.adhkar.morning.alert.sound=None;panel.onDiscard()
            saved=repo.load();self.assertIsNone(saved.clock.alert.sound)
            self.assertEqual(saved.adhkar.morning.alert.sound,settings_refs['reminder.morning'])
            for service,item,timer in items:
                records=service.definitions if timer else service.alarms
                self.assertEqual(records[item.timer_id if timer else item.alarm_id],item)
            self.assertEqual(before,{p.relative_to(files.sound_root):p.read_bytes() for p in files.sound_root.rglob('*') if p.is_file()})

    def test_user_filenames_unchanged_in_both_languages_across_all_contexts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);panel,files,_=panel_harness(root/'user');self.addCleanup(panel.onDiscard)
            source=root/'تنبيه المستخدم Clock.MP3.wav';wav(source)
            for identity in CONTEXTS:
                for language in ('ar','en'):
                    ref=panel._sound_staging.prepare(source,identity,language=language)
                    selected=next(c for c in load_choices(panel._sound_staging,identity,ref.value,language,lambda x:x) if c.reference==ref.value)
                    self.assertEqual(selected.label,source.name,identity)
            self.assertFalse(files.sound_root.exists())
