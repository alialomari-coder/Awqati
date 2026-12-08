"""Real Windows decoder checks; transport fakes are labelled separately."""
from pathlib import Path
import ast
import gc
import shutil
import sys
import tempfile
import threading
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'addon/globalPlugins'))
from awqati.infrastructure.audio_files import open_audio,validate_audio,SoundFileService
from awqati.nvda_adapter.audio_service import AudioService
from awqati.nvda_adapter.sound_staging import SoundStagingSession
from awqati.domain import SoundReference,default_settings
from awqati.infrastructure import JsonSettingsRepository
ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests/fixtures/audio_mp3'

class RealDecoderTests(unittest.TestCase):
 def test_cbr_vbr_stereo_and_rewind(self):
  for name,channels in [('cbr.mp3',1),('vbr.mp3',1),('stereo.MP3',2)]:
   with self.subTest(name=name),open_audio(FIX/name) as s:
    self.assertEqual(s.getnchannels(),channels);self.assertEqual(s.getsampwidth(),2)
    first=s.readframes(1024);self.assertEqual(len(first),1024*2*channels)
    total=len(first)
    while data:=s.readframes(8192):total+=len(data)
    self.assertGreater(total,s.getframerate()*2*channels)
    s.rewind();self.assertEqual(first,s.readframes(1024))
 def test_long_open_and_first_chunk_bounded(self):
  start=time.monotonic()
  with open_audio(FIX/'long.mp3') as s:
   self.assertGreater(s.getnframes()/s.getframerate(),120)
   self.assertEqual(len(s.readframes(1024)),2048)
   self.assertLessEqual(len(s._pending),16*1024*1024)
  self.assertLess(time.monotonic()-start,3)
 def test_bad_empty_missing_and_renamed_files(self):
  with tempfile.TemporaryDirectory() as t:
   for name,data in [('bad.mp3',b'not audio'),('empty.mp3',b''),('renamed.wav',(FIX/'cbr.mp3').read_bytes())]:
    p=Path(t)/name;p.write_bytes(data)
    with self.assertRaises((ValueError,OSError)):validate_audio(p)
   with self.assertRaises((ValueError,OSError)):validate_audio(Path(t)/'absent.mp3')
 def test_repeated_decoder_cleanup_releases_file(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'clip.mp3';shutil.copyfile(FIX/'vbr.mp3',p)
   for i in range(20):
    with open_audio(p) as s:self.assertTrue(s.readframes(100))
   p.unlink();self.assertFalse(p.exists())
 def test_timer_duration_uses_decoded_frames(self):
  self.assertGreater(validate_audio(FIX/'vbr.mp3',max_seconds=30).frame_count,1000)
  with self.assertRaises(ValueError):validate_audio(FIX/'long.mp3',max_seconds=30)

class StorageTests(unittest.TestCase):
 def test_missing_and_corrupt_custom_mp3_use_existing_clock_default(self):
  from datetime import datetime,timezone
  from awqati.domain import AlertEvent,AlertEventType,AlertAction,Instant
  with tempfile.TemporaryDirectory() as t:
   files=SoundFileService(Path(t),ROOT/'addon/globalPlugins/awqati')
   p=files.sound_root/'time/clock/bad.mp3';p.parent.mkdir(parents=True);p.write_bytes(b'bad')
   for ref in ('sounds/time/clock/bad.mp3','sounds/time/clock/missing.mp3'):
    event=AlertEvent('mp3-fallback',AlertEventType.CLOCK,Instant(datetime.now(timezone.utc)),action=AlertAction.SOUND,sound_ref=ref)
    self.assertEqual(files.resolve(event).source,'default')
 def test_import_commit_save_reload_and_cancel_all_categories(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);files=SoundFileService(root,ROOT/'addon/globalPlugins/awqati')
   staging=SoundStagingSession(root,files)
   refs=[]
   for category in ('prayer.fajr.before_adhan','time.clock','reminder.morning','personal.alarms','time.countdown'):
    ref=staging.prepare(FIX/'vbr.mp3',category);refs.append(ref.value)
    self.assertEqual(staging.resolve(ref).suffix,'.mp3')
   commit=staging.begin_commit(refs);staging.complete(commit)
   self.assertTrue(all(files.custom_path(r) for r in refs))
   s=default_settings();s.clock.alert.sound=SoundReference(refs[1])
   repo=JsonSettingsRepository(root/'settings.json');repo.save(s)
   self.assertEqual(repo.load().clock.alert.sound.value,refs[1])
   cancelled=SoundStagingSession(root,files);ref=cancelled.prepare(FIX/'cbr.mp3','prayer.fajr.before_adhan')
   cancelled.discard();self.assertFalse((root/ref.value).exists())
 def test_cleanup_mp3_preserves_manual_and_used(self):
  with tempfile.TemporaryDirectory() as t:
   files=SoundFileService(Path(t),Path());folder=files.sound_root/'time/clock';folder.mkdir(parents=True)
   for name in ('manual.mp3','awqati-managed-used.mp3','awqati-managed-old.mp3'):(folder/name).write_bytes(b'a')
   files.cleanup_unreferenced_managed({'sounds/time/clock/awqati-managed-used.mp3'})
   self.assertTrue((folder/'manual.mp3').exists());self.assertTrue((folder/'awqati-managed-used.mp3').exists())
   self.assertTrue((folder/'awqati-managed-old.mp3').exists())

class TransportTests(unittest.TestCase):
 """Real decode with fake output, not proof of actual NVDA output."""
 def test_stop_wav_and_mp3_then_restart(self):
  for path in [ROOT/'addon/globalPlugins/awqati/sounds/timers/tick.wav',FIX/'cbr.mp3',FIX/'vbr.mp3']:
   with self.subTest(path=path):
    entered,release,done=threading.Event(),threading.Event(),threading.Event();results=[]
    class Player:
     stopped=closed=False
     def feed(p,data):entered.set();release.wait(3)
     def idle(p):pass
     def stop(p):p.stopped=True;release.set()
     def close(p):p.closed=True
    player=Player();service=AudioService(SoundFileService(Path(),Path()),player_factory=lambda *a:player,dispatch=lambda f,*a:f(*a))
    self.assertTrue(service.play_path(path,lambda:None,lambda r:(results.append(r),done.set())))
    self.assertTrue(entered.wait(3));AudioService.stop_current_audio();self.assertTrue(player.stopped)
    self.assertTrue(done.wait(3));self.assertTrue(results[-1].cancelled);self.assertTrue(player.closed)
    done.clear();self.assertTrue(service.play_path(FIX/'vbr.mp3',lambda:None,lambda r:(results.append(r),done.set())))
    self.assertTrue(done.wait(3));self.assertTrue(results[-1].completed)
    service.close()
 def test_stop_idle_is_silent_and_does_not_change_settings(self):
  before=default_settings();AudioService.stop_current_audio();AudioService.stop_current_audio()
  self.assertEqual(before,default_settings())
 def test_stop_during_resolution_never_feeds(self):
  gate,entered,done=threading.Event(),threading.Event(),threading.Event();result=[]
  service=AudioService(SoundFileService(Path(),Path()),player_factory=lambda *a:self.fail('no player expected'),dispatch=lambda f,*a:f(*a))
  def resolver():entered.set();gate.wait(3);return FIX/'cbr.mp3'
  service._start(resolver,lambda:self.fail('no start expected'),lambda r:(result.append(r),done.set()))
  self.assertTrue(entered.wait(2));service.cancel();gate.set();self.assertTrue(done.wait(3));self.assertTrue(result[0].cancelled)
 def test_script_has_no_default_gesture_or_speech_cancellation(self):
  tree=ast.parse((ROOT/'addon/globalPlugins/awqati/nvda_adapter/plugin.py').read_text('utf8'))
  method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='script_stopCurrentAudio')
  self.assertNotIn('gesture=',ast.unparse(method.decorator_list[0]));self.assertIn('category=CATEGORY',ast.unparse(method.decorator_list[0]))
  self.assertNotIn('speech',ast.unparse(method));self.assertIn('stop_current_audio',ast.unparse(method))
 def test_decider_changes_only_stop_command_not_other_gestures(self):
  from types import SimpleNamespace
  tree=ast.parse((ROOT/'addon/globalPlugins/awqati/nvda_adapter/plugin.py').read_text('utf8'))
  method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_preserve_speech_for_audio_stop')
  namespace={};exec(compile(ast.Module(body=[method],type_ignores=[]),'decider','exec'),namespace)
  script=object();plugin=SimpleNamespace(_terminated=False,script_stopCurrentAudio=script)
  for command,modifier,terminated,expected in [(script,False,False,None),(object(),False,False,'cancel'),(script,True,False,'cancel'),(script,False,True,'cancel')]:
   plugin._terminated=terminated;gesture=SimpleNamespace(script=command,isModifier=modifier,speechEffectWhenExecuted='cancel')
   self.assertTrue(namespace[method.name](plugin,gesture));self.assertEqual(gesture.speechEffectWhenExecuted,expected)
 def test_mp3_alarm_loops_for_existing_duration(self):
  from datetime import datetime,timezone
  from awqati.domain import AlertEvent,AlertEventType,AlertAction,Instant
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);folder=root/'sounds/v2/personal/alarms/en';folder.mkdir(parents=True);shutil.copyfile(FIX/'cbr.mp3',folder/'loop.mp3')
   chunks=[];done=threading.Event();results=[]
   class Player:
    def feed(p,data):chunks.append(len(data))
    def idle(p):pass
    def stop(p):pass
    def close(p):pass
   service=AudioService(SoundFileService(root,ROOT/'addon/globalPlugins/awqati'),player_factory=lambda *a:Player(),dispatch=lambda f,*a:f(*a))
   event=AlertEvent('mp3-loop',AlertEventType.PERSONAL_ALARM,Instant(datetime.now(timezone.utc)),action=AlertAction.SOUND,sound_ref='sounds/v2/personal/alarms/en/loop.mp3',metadata={'duration':7,'name':'loop'})
   self.assertTrue(service.play(event,lambda:None,lambda r:(results.append(r),done.set())))
   self.assertTrue(done.wait(4));self.assertTrue(results[0].completed);self.assertEqual(sum(chunks),44100*2*7)

if __name__=='__main__':unittest.main()
