"""Focused opt-in at-Iqama regressions, using the existing alert fixtures."""
import ast
from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import tempfile
import unittest

from test_alert_producers import Fixture, RebuildIntegrationTests, Clock, instant, N, T
from test_task44_presenter import FakeOutput
from awqati.application import AlertPresenter, AlertScheduler, OutputResult, SettingsService
from awqati.application.alert_formatters import format_prayer_alert
from awqati.domain import AlertAction as A, SoundReference, default_settings, validate_settings
from awqati.domain.alerts import utc
from awqati.domain.prayer_timeline import PRAYER_EVENT_NAMES
from awqati.infrastructure import JsonSettingsRepository, InvalidSettingsDataError
from awqati.infrastructure.settings_repository import _encode
from awqati.nvda_adapter.settings_sections import focus_target_for_path
from awqati.nvda_adapter.sound_staging import collect_sound_reference_values

ROOT = Path(__file__).resolve().parents[1]


class IqamaProducerTests(Fixture, unittest.TestCase):
    def test_default_silent_and_independent(self):
        self.assertEqual(self.of_type(T.IQAMA_TIME), [])
        outputs = [self.settings.prayer.events[n].iqama.at_time_alert for n in PRAYER_EVENT_NAMES]
        self.assertEqual(len({id(o) for o in outputs}), 5)
        self.assertTrue(all(o.action is A.SILENT and o.sound is None for o in outputs))

    def test_five_prayers_four_actions_and_bilingual_messages(self):
        before = self.of_type(T.IQAMA_PRE_ALERT)
        for name in PRAYER_EVENT_NAMES:
            for action in (A.SILENT, A.SPEECH, A.SOUND, A.SOUND_AND_SPEECH):
                with self.subTest(prayer=name, action=action):
                    output = self.settings.prayer.events[name].iqama.at_time_alert
                    output.action = action
                    output.sound = SoundReference('sounds/shared/alerts/iqama.wav')
                    events = self.of_type(T.IQAMA_TIME)
                    self.assertEqual(len(events), int(action is not A.SILENT))
                    if events:
                        e = events[0]
                        self.assertIs(e.action, action)
                        self.assertEqual(e.sound_ref, output.sound.value)
                        self.assertEqual(e.metadata['event_name'], name.value)
                        self.assertEqual(e.reference_at, e.scheduled_at)
                        self.assertEqual(utc(e.scheduled_at) - utc(e.metadata['prayer_at']),
                            timedelta(minutes=self.settings.prayer.events[name].iqama.delay_minutes))
                        self.assertEqual(e.metadata['reference_kind'], 'userEstimatedIqama')
                        self.assertIn('إقامة', format_prayer_alert(e, 'ar'))
                        self.assertIn('Iqama', format_prayer_alert(e, 'en'))
                    self.assertEqual(self.of_type(T.IQAMA_PRE_ALERT), before)
                    output.action = A.SILENT

    def test_zero_delay_and_zero_pre_minutes(self):
        for name in PRAYER_EVENT_NAMES:
            rule = self.settings.prayer.events[name].iqama
            rule.at_time_alert.action = A.SPEECH
            rule.alert_before_minutes = 0
        self.assertEqual(len(self.of_type(T.IQAMA_TIME)), 5)
        self.assertEqual(self.of_type(T.IQAMA_PRE_ALERT), [])
        for name in PRAYER_EVENT_NAMES:
            self.settings.prayer.events[name].iqama.delay_minutes = 0
        self.assertEqual(self.of_type(T.IQAMA_TIME), [])

    def test_output_presenter_all_actions_each_prayer(self):
        for name in PRAYER_EVENT_NAMES:
            output = self.settings.prayer.events[name].iqama.at_time_alert
            for action in (A.SPEECH, A.SOUND, A.SOUND_AND_SPEECH):
                with self.subTest(prayer=name, action=action):
                    output.action = action
                    e = next(e for e in self.of_type(T.IQAMA_TIME) if e.metadata['event_name'] == name.value)
                    scheduler = AlertScheduler(Clock(e.scheduled_at))
                    audio, speech = FakeOutput(), FakeOutput()
                    presenter = AlertPresenter(scheduler, audio, speech)
                    scheduler.schedule(e)
                    self.assertTrue(presenter.present_next())
                    if action in (A.SOUND, A.SOUND_AND_SPEECH):
                        self.assertEqual(len(audio.calls), 1)
                        self.assertEqual(speech.calls, [])
                        audio.started(); audio.finished(OutputResult(True, True))
                    self.assertEqual(len(speech.calls), int(action is not A.SOUND))
                    if speech.calls:
                        speech.started(); speech.finished(OutputResult(True, True))
                    self.assertFalse(presenter.present_next())
                    self.assertIsNone(scheduler.current)
            output.action = A.SILENT


class IqamaPersistenceTests(unittest.TestCase):
    def test_existing_settings_preserved_and_default_silent(self):
        settings = default_settings()
        for n in PRAYER_EVENT_NAMES:
            settings.prayer.events[n].iqama.alert.sound = SoundReference(f'sounds/v2/prayers/{n.value}/before_iqama/en/{n.value}.wav')
        old = _encode(settings)
        for event in old['prayer']['events'].values():
            if event['iqama']: del event['iqama']['atTimeAlert']
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'settings.json'; path.write_text(json.dumps(old), 'utf8')
            repo = JsonSettingsRepository(path)
            loaded = repo.load()
            self.assertEqual(loaded, settings)
            self.assertEqual(json.loads(path.read_text('utf8')), old)
            repo.save(loaded)
            self.assertEqual(repo.load(), settings)

    def test_save_cancel_restart_and_sound_references(self):
        with tempfile.TemporaryDirectory() as d:
            repo = JsonSettingsRepository(Path(d)/'settings.json')
            service = SettingsService(repo, Clock(instant()))
            draft = service.open_draft()
            for index, n in enumerate(sorted(PRAYER_EVENT_NAMES, key=lambda n:n.value)):
                o = draft.settings.prayer.events[n].iqama.at_time_alert
                o.action = (A.SILENT, A.SPEECH, A.SOUND, A.SOUND_AND_SPEECH)[index % 4]
                o.sound = SoundReference(f'sounds/v2/prayers/{n.value}/iqama/en/at-{n.value}.wav')
            saved = deepcopy(draft.settings)
            service.apply(draft)
            self.assertEqual(SettingsService(repo, Clock(instant())).runtime_settings, saved)
            self.assertTrue({f'sounds/v2/prayers/{n.value}/iqama/en/at-{n.value}.wav' for n in PRAYER_EVENT_NAMES}
                <= collect_sound_reference_values(saved))
            cancelled = service.open_draft()
            cancelled.settings.prayer.events[N.FAJR].iqama.at_time_alert.action = A.SOUND
            cancelled.settings.prayer.events[N.FAJR].iqama.at_time_alert.sound = None
            cancelled.discard()
            self.assertEqual(service.runtime_settings, saved)
            self.assertEqual(repo.load(), saved)

    def test_invalid_new_action_rejected(self):
        data = _encode(default_settings())
        data['prayer']['events']['fajr']['iqama']['atTimeAlert']['action'] = 'invalid'
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'settings.json';p.write_text(json.dumps(data), 'utf8')
            with self.assertRaises(InvalidSettingsDataError): JsonSettingsRepository(p).load()

    def test_ui_reuses_editor_after_pre_controls_and_focus_mapping(self):
        source = (ROOT/'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py').read_text('utf8')
        tree = ast.parse(source)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name) and node.func.id == 'AlertOutputEditor']
        at = next(c for c in calls if 'Alert action at Iqama:' in ast.unparse(c))
        pre = next(c for c in calls if 'Alert action before Iqama:' in ast.unparse(c))
        self.assertGreater(at.lineno, pre.lineno)
        self.assertIn('PRAYER_ACTIONS', ast.unparse(at))
        self.assertIn('event_settings.iqama.at_time_alert', ast.unparse(at))
        previous = ast.parse((ROOT/'docs/iqama_alert_trial/before/addon/globalPlugins/awqati/nvda_adapter/settings_panel.py').read_text('utf8'))
        preserved = deepcopy(tree)
        render = next(n for n in ast.walk(preserved) if isinstance(n, ast.FunctionDef) and n.name == '_render_prayer_event')
        branch = next(n for n in ast.walk(render) if isinstance(n, ast.If) and 'event_settings.iqama is not None' == ast.unparse(n.test))
        addition = branch.body.pop()
        self.assertIn('Alert action at Iqama:', ast.unparse(addition))
        # MP3 extends the shared audio editor, independently of prayer layout.
        # Preserve the entire settings panel after removing the Iqama addition.
        panel = lambda t: next(n for n in t.body if isinstance(n, ast.ClassDef) and n.name == 'AwqatiSettingsPanel')
        # Compare the UI construction and keyboard ordering while allowing
        # the new directory identities and profile-root helper.
        def labels(t):
            return [n.value for n in ast.walk(panel(t)) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and (n.value.endswith(":") or n.value.endswith("?"))]
        self.assertEqual(labels(preserved), labels(previous))
        for n in PRAYER_EVENT_NAMES:
            for field in ('action', 'sound'):
                target = focus_target_for_path(f'prayer.events.{n.value}.iqama.atTimeAlert.{field}')
                self.assertIn('iqamaAt', repr(target))


class IqamaReschedulingTests(RebuildIntegrationTests):
    # Inherit the existing coordinator regressions and exercise the new output.
    def at_events(self):
        return [e for e in self.scheduler._events.values() if e.event_type is T.IQAMA_TIME]

    def enable(self):
        self.apply(lambda s: [setattr(s.prayer.events[n].iqama.at_time_alert, 'action', A.SPEECH)
            for n in PRAYER_EVENT_NAMES])

    def test_reschedule_delay_timeline_and_disable_without_stale_events(self):
        self.enable()
        self.assertEqual(len(self.at_events()), 5)
        self.apply(lambda s: setattr(s.prayer.events[N.FAJR].iqama, 'delay_minutes', 40))
        self.assertEqual([e.scheduled_at for e in self.at_events() if e.metadata['event_name']=='fajr'], [instant(5,40)])
        self.references = tuple(type(e)(e.name, e.occurs_at + timedelta(minutes=2)) for e in self.references)
        self.apply(lambda s: s.prayer.corrections_minutes.__setitem__(N.FAJR, 2))
        self.assertEqual([e.scheduled_at for e in self.at_events() if e.metadata['event_name']=='fajr'], [instant(5,42)])
        self.assertEqual(len(self.at_events()), 5)
        self.apply(lambda s: setattr(s.prayer.events[N.FAJR].iqama, 'delay_minutes', 0))
        self.assertEqual(len(self.at_events()), 4)
        self.apply(lambda s: [setattr(s.prayer.events[n].iqama.at_time_alert, 'action', A.SILENT) for n in PRAYER_EVENT_NAMES])
        self.assertEqual(self.at_events(), [])

    def test_dedup_after_presentation_and_repeated_rebuild(self):
        self.enable()
        e = next(e for e in self.at_events() if e.metadata['event_name']=='fajr')
        self.clock.value = e.scheduled_at
        # Remove unrelated alerts to isolate presentation at this instant.
        self.scheduler.rebuild([e], self.clock.now())
        self.assertEqual(self.scheduler.claim_for_presentation(), e)
        self.scheduler.mark_presented(e.event_id)
        self.scheduler.complete(e.event_id)
        for delay in (30, 35, 30):
            self.apply(lambda s: setattr(s.prayer.events[N.FAJR].iqama, 'delay_minutes', delay))
            self.assertFalse(any(x.dedup_key==e.dedup_key for x in self.at_events()))

    def test_general_prayer_mute_and_quiet_hours(self):
        self.enable()
        self.apply(lambda s: setattr(s.general, 'all_automatic_alerts_enabled', False))
        self.assertEqual(self.at_events(), [])
        self.apply(lambda s: setattr(s.general, 'all_automatic_alerts_enabled', True))
        self.apply(lambda s: setattr(s.prayer, 'alerts_enabled', False))
        self.assertEqual(self.at_events(), [])
        self.apply(lambda s: setattr(s.prayer, 'alerts_enabled', True))
        for applies in (False, True):
            self.apply(lambda s: (setattr(s.general.quiet_hours, 'enabled', True),
                setattr(s.general.quiet_hours, 'apply_to_prayer_alerts', applies)))
            e = next(e for e in self.at_events() if e.metadata['event_name']=='fajr')
            self.assertEqual(self.scheduler._quiet(e, e.scheduled_at), applies)


if __name__ == '__main__': unittest.main()
