from pathlib import Path
import hashlib,json,zipfile
R=Path.cwd(); O=R/'docs/mp3_audio_trial'
paths=['infrastructure/audio_files.py','infrastructure/mp3_reader.py','nvda_adapter/audio_service.py','nvda_adapter/sound_staging.py','nvda_adapter/settings_panel.py','nvda_adapter/alarm_dialogs.py','nvda_adapter/countdown_dialog.py','nvda_adapter/plugin.py','nvda_adapter/ticking_audio.py']
base=R/'addon/globalPlugins/awqati'
for n in paths:
 p=base/n
 if p.exists() and n!='infrastructure/mp3_reader.py':
  q=O/'before'/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
protected={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (R/'dist').glob('*.nvda-addon')}
trial=R/'docs/iqama_alert_trial/awqati-8.2.6-dev20261201.1.nvda-addon'
protected[str(trial.relative_to(R))]=hashlib.sha256(trial.read_bytes()).hexdigest()
(O/'protected.json').write_text(json.dumps(protected,indent=2),'utf8')
p=base/'infrastructure/audio_files.py';s=p.read_text('utf8'); point=s.index('\ndef safe_reference_path')
s=s[:point]+'''
def open_audio(path):
	"""Open a local PCM WAV or incrementally decoded MP3 on a worker thread."""
	path = Path(path)
	if path.suffix.casefold() == ".wav":
		validate_wav(path)
		return wave.open(str(path), "rb")
	if path.suffix.casefold() == ".mp3":
		from .mp3_reader import Mp3Reader
		return Mp3Reader(path)
	raise ValueError("only WAV and MP3 files are supported")


def validate_audio(path):
	if Path(path).suffix.casefold() == ".wav":
		return validate_wav(path)
	with open_audio(path) as source:
		if not source.readframes(1):
			raise ValueError("empty MP3 audio")
		return WaveInfo(source.getnchannels(), source.getsampwidth(), source.getframerate(), source.getnframes())

''' + s[point:]
# Keep validate_wav strictly WAV for existing callers and tests.
start=s.index('class SoundFileService:');s=s[:start]+s[start:].replace('validate_wav(', 'validate_audio(')
s=s.replace('directory.glob("awqati-managed-*.wav")','directory.glob("awqati-managed-*")').replace('if path.resolve() not in used:', 'if path.suffix.casefold() in (".wav", ".mp3") and path.resolve() not in used:')
p.write_text(s,'utf8')
p=base/'nvda_adapter/sound_staging.py';s=p.read_text('utf8').replace('validate_wav','validate_audio').replace('f"{uuid4().hex}.wav"','f"{uuid4().hex}{Path(source).suffix.lower()}"').replace('{Path(source).stem}.wav','{Path(source).stem}{Path(source).suffix.lower()}');p.write_text(s,'utf8')
p=base/'nvda_adapter/audio_service.py';s=p.read_text('utf8').replace('SoundFileService, validate_wav','SoundFileService, validate_audio, open_audio').replace('validate_wav(custom_path)','validate_audio(custom_path)').replace('\t\t\tvalidate_wav(path)\n\t\t\twith wave.open(str(path), "rb") as source:','\t\t\tif cancelled_event.is_set():\n\t\t\t\treturn\n\t\t\twith open_audio(path) as source:')
s=s.replace('\t@property\n\tdef busy', '''	@classmethod
	def stop_current_audio(cls):
		"""Stop only Awqati files; do not cancel speech or future alerts."""
		for instance in tuple(cls._instances):
			instance.cancel()
		from .ticking_audio import TickingAudio
		for instance in tuple(TickingAudio._instances):
			instance.cancel()

	@property
	def busy''')
# Empty loop files must not spin forever after decoder rewind.
s=s.replace('\t\t\t\t\t\tsource.rewind()  # Same open WAV and WavePlayer; no idle at seam.\n\t\t\t\t\t\tcontinue','\t\t\t\t\t\tsource.rewind()\n\t\t\t\t\t\tdata = source.readframes(count)\n\t\t\t\t\t\tif not data:\n\t\t\t\t\t\t\traise ValueError("empty audio loop")')
p.write_text(s,'utf8')
p=base/'nvda_adapter/ticking_audio.py';s=p.read_text('utf8').replace('import wave','import wave\nfrom weakref import WeakSet').replace('class TickingAudio:\n','class TickingAudio:\n    _instances = WeakSet()\n').replace('self.closed, self.generation = False, 0','self.closed, self.generation = False, 0\n        self._instances.add(self)');p.write_text(s,'utf8')
p=base/'nvda_adapter/plugin.py';s=p.read_text('utf8');pos=s.index('\t@scriptHandler.script(description=_("Open Awqati settings.")');s=s[:pos]+'''	@scriptHandler.script(description=_("Stop current audio"), category=CATEGORY)
	def script_stopCurrentAudio(self, gesture):
		from .audio_service import AudioService
		AudioService.stop_current_audio()

'''+s[pos:];p.write_text(s,'utf8')
replacements={
 'Choose a WAV sound file':'Choose a WAV or MP3 sound file',
 'Wave audio files (*.wav)|*.wav':'Audio files (*.wav;*.mp3)|*.wav;*.mp3|WAV (*.wav)|*.wav|MP3 (*.mp3)|*.mp3',
 'WAV (*.wav)|*.wav':'Audio files (*.wav;*.mp3)|*.wav;*.mp3',
 'Only WAV sound files are supported.':'Only WAV and MP3 sound files are supported.',
 'an accessible WAV file.':'an accessible WAV or MP3 file.',
 'a valid PCM WAV file.':'a valid WAV or MP3 file.',
 'Custom WAV sound':'Custom audio file', 'Choose WAV file':'Choose WAV or MP3 file',
 'Choose a valid readable PCM WAV file of at most 30 seconds.':'Choose a valid readable WAV or MP3 file of at most 30 seconds.'}
for n in ['settings_panel','alarm_dialogs','countdown_dialog']:
 p=base/f'nvda_adapter/{n}.py';s=p.read_text('utf8')
 for a,b in replacements.items():s=s.replace(a,b)
 s=s.replace('source.suffix.casefold() != ".wav"','source.suffix.casefold() not in (".wav", ".mp3")')
 if n=='countdown_dialog':
  s=s.replace('validate_wav','validate_audio').replace('uuid4().hex + ".wav"','uuid4().hex + source.suffix.lower()')
 p.write_text(s,'utf8')
(O/'modified-runtime.json').write_text(json.dumps(paths,indent=2),'utf8')
print('Updated',len(paths),'runtime files; preserved baseline hashes.')
