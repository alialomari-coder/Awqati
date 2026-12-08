"""NVDA WAV/MP3 playback adapter with bounded streaming on a worker."""

from __future__ import annotations

from pathlib import Path
import threading
from weakref import WeakSet
from typing import Callable

from ..application.alert_presenter import OutputResult
from ..domain import AlertEvent, AlertEventType
from ..infrastructure.audio_files import SoundFileService, validate_audio, open_audio


class AudioService:
	"""Resolve and stream audio without blocking NVDA's main thread."""
	_instances = WeakSet()
	_playback_lock = threading.Lock()

	def __init__(self, files: SoundFileService, *, player_factory=None,
			dispatch: Callable[..., None] | None = None, frames_per_chunk: int = 32768,
			diagnostic: Callable[[Exception], None] | None = None, on_fallback=None) -> None:
		self.files = files
		self._player_factory = player_factory
		self._dispatch = dispatch
		self._frames_per_chunk = frames_per_chunk
		self._diagnostic = diagnostic or self._default_diagnostic
		self._lock = threading.RLock()
		self._cancelled = threading.Event()
		self._player = None
		self._generation = 0
		self._busy = False
		self._fallback_notified = set()
		self._on_fallback = on_fallback or (lambda: None)
		self._is_preview = False
		self._instances.add(self)

	@classmethod
	def cancel_previews(cls):
		"""Automatic presentation has precedence over all Awqati preview windows."""
		for instance in tuple(cls._instances):
			if instance._is_preview:
				instance.cancel()

	@classmethod
	def stop_current_audio(cls):
		"""Stop only Awqati files; do not cancel speech or future alerts."""
		for instance in tuple(cls._instances):
			instance.cancel()
		from .ticking_audio import TickingAudio
		for instance in tuple(TickingAudio._instances):
			instance.cancel()

	@property
	def busy(self) -> bool:
		with self._lock:
			return self._busy

	def play(self, event: AlertEvent, on_started: Callable[[], None],
			on_finished: Callable[[OutputResult], None]) -> bool:
		def resolve_event() -> Path:
			resolved = self.files.resolve(event)
			if resolved is None:
				raise FileNotFoundError("no valid custom or bundled sound is available")
			if event.event_type is AlertEventType.PERSONAL_ALARM and event.sound_ref and resolved.source == "default" and event.sound_ref not in self._fallback_notified:
				self._fallback_notified.add(event.sound_ref)
				self._diagnostic(ValueError("Personal alarm selection unavailable; using the default resource"))
				self._call(self._on_fallback)
			return resolved.path
		return self._start(resolve_event, on_started, on_finished, loop_seconds=event.metadata.get("duration") if event.event_type is AlertEventType.PERSONAL_ALARM else None)

	def play_preview(self, event_type: AlertEventType, custom_path: Path | None,
			on_started: Callable[[], None], on_finished: Callable[[OutputResult], None], *, strict=False, identity=None) -> bool:
		if any(instance.busy and not instance._is_preview for instance in tuple(self._instances)):
			return False
		for instance in tuple(self._instances):
			if instance is not self and instance._is_preview:
				instance.cancel()
		def resolve_preview() -> Path:
			if custom_path is not None:
				try:
					validate_audio(custom_path)
					return custom_path
				except (OSError, ValueError):
					if strict:
						raise
					pass
			default = self.files.default_for_context(identity) if identity else self.files.default_path(event_type)
			if default is None:
				raise FileNotFoundError("no valid preview sound is available")
			return default
		return self._start(resolve_preview, on_started, on_finished, preview=True)

	def play_path(self, path: Path, on_started: Callable[[], None],
			on_finished: Callable[[OutputResult], None]) -> bool:
		return self._start(lambda: Path(path), on_started, on_finished)

	def _start(self, resolver, on_started, on_finished, loop_seconds=None, preview=False) -> bool:
		with self._lock:
			if self._busy:
				return False
			self._busy = True
			self._is_preview = preview
			self._generation += 1
			generation = self._generation
			self._cancelled = threading.Event()
		try:
			threading.Thread(target=self._play_worker,
				args=(resolver, generation, self._cancelled, on_started, on_finished, loop_seconds),
				name="AwqatiAudioPlayback", daemon=True).start()
		except Exception:
			with self._lock:
				self._busy = False
			raise
		return True

	def _play_worker(self, resolver, generation: int, cancelled_event, on_started, on_finished, loop_seconds=None) -> None:
		started = completed = False
		error: Exception | None = None
		player = None
		acquired = False
		try:
			while not cancelled_event.is_set():
				if self._playback_lock.acquire(timeout=0.05):
					acquired = True
					break
			if not acquired:
				return
			path = resolver()
			if cancelled_event.is_set():
				return
			with open_audio(path) as source:
				player = self._make_player(source)
				with self._lock:
					if generation != self._generation or cancelled_event.is_set():
						return
					self._player = player
				remaining = int(source.getframerate() * loop_seconds) if loop_seconds is not None else None
				while not cancelled_event.is_set():
					if remaining is not None and remaining <= 0:
						break
					count = min(self._frames_per_chunk, remaining) if remaining is not None else self._frames_per_chunk
					data = source.readframes(count)
					if not data:
						if remaining is None:
							break
						source.rewind()
						data = source.readframes(count)
						if not data:
							raise ValueError("empty audio loop")
					if remaining is not None:
						remaining -= len(data) // (source.getnchannels() * source.getsampwidth())
					if cancelled_event.is_set():
						break
					player.feed(data)
					if cancelled_event.is_set():
						player.stop()
						break
					if not started:
						started = True
						self._call(on_started)
				if not cancelled_event.is_set():
					player.idle()
					completed = True
		except Exception as caught:
			error = caught
			self._diagnostic(caught)
		finally:
			cancelled = cancelled_event.is_set()
			if player is not None:
				try: player.close()
				except Exception: pass
			if acquired:
				self._playback_lock.release()
			with self._lock:
				if generation == self._generation:
					self._player = None
					self._busy = False
			self._call(on_finished, OutputResult(started, completed, cancelled, error))

	def _make_player(self, source):
		if self._player_factory is not None:
			return self._player_factory(source.getnchannels(), source.getframerate(), source.getsampwidth() * 8)
		import config
		import nvwave
		# NVDA 2026.1 publishes the instance before open() returns, while its
		# main-thread idle checker may already be running. Supply idle defaults
		# before __init__ exposes it. Keep NVDA's class and shared timers intact.
		player = nvwave.WavePlayer.__new__(nvwave.WavePlayer)
		player._lastActiveTime = None
		player._isPaused = False
		nvwave.WavePlayer.__init__(player, channels=source.getnchannels(), samplesPerSec=source.getframerate(),
			bitsPerSample=source.getsampwidth() * 8, outputDevice=config.conf["audio"]["outputDevice"],
			wantDucking=False, purpose=nvwave.AudioPurpose.SOUNDS)
		return player

	def _call(self, callback, *args) -> None:
		if self._dispatch is not None:
			self._dispatch(callback, *args)
			return
		try:
			import wx
			wx.CallAfter(callback, *args)
		except ImportError:
			callback(*args)

	@staticmethod
	def _default_diagnostic(error: Exception) -> None:
		try:
			from logHandler import log
			log.debugWarning(f"Awqati audio output unavailable: {error}")
		except ImportError:
			pass

	def cancel(self) -> None:
		with self._lock:
			self._cancelled.set()
			player = self._player
			self._generation += 1
			self._player = None
			self._busy = False
		if player is not None:
			try: player.stop()
			except Exception: pass

	close = cancel
