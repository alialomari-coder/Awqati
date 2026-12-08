"""One persistent low-priority worker and WavePlayer for all ticking requests.

The two tiny WAVs are cached once. A single pending slot replaces older work;
there is no per-click thread, disk access or backlog. Only the main NVDA
thread requests/cancels sound; the worker never touches timer state or wx.
"""
from pathlib import Path
import threading
from ..infrastructure.audio_files import open_audio, validate_audio
from ..domain.sound_layout import RESOURCES
from weakref import WeakSet


class TickingAudio:
    _instances = WeakSet()
    def __init__(self, folder, player_factory, diagnostic=lambda error: None, *, resource_resolver=None):
        self.folder, self.factory, self.diagnostic = Path(folder), player_factory, diagnostic
        self.resource_resolver = resource_resolver
        self.condition = threading.Condition()
        self.thread, self.player, self.request = None, None, None
        self.closed, self.generation = False, 0
        self._instances.add(self)
        self.playing = False

    def play(self, index):
        with self.condition:
            if self.closed:
                return
            self.request = (index, self.generation)
            if self.thread is None:
                self.thread = threading.Thread(target=self._run, name="AwqatiClockTicking", daemon=True)
                self.thread.start()
            self.condition.notify()

    def cancel(self):
        with self.condition:
            self.generation += 1
            active = self.playing or self.request is not None
            self.request = None
            player = self.player if active else None
        if player:
            try:
                player.stop()
            except Exception as error:
                self.diagnostic(error)

    def close(self):
        with self.condition:
            self.closed = True
            self.condition.notify()
        self.cancel()  # No join on NVDA's main thread.

    def _run(self):
        player = None
        try:
            clips = []
            params = None
            for identity in ("countdown.tick", "countdown.tock"):
                resource = RESOURCES[identity]
                path = self.resource_resolver(identity) if self.resource_resolver else self.folder / Path(resource.provisional_path).name if resource.provisional_path else None
                if path is None:
                    raise FileNotFoundError("ticking resource unavailable")
                validate_audio(path, max_seconds=2)
                with open_audio(path) as source:
                    current = (source.getnchannels(), source.getsampwidth(), source.getframerate())
                    if params is not None and current != params:
                        raise ValueError("tick WAV formats differ")
                    params = current
                    if player is None:
                        player = self.factory(source)
                    clips.append(source.readframes(source.getnframes()))
            with self.condition:
                if self.closed:
                    return
                self.player = player
            while True:
                with self.condition:
                    self.condition.wait_for(lambda: self.closed or self.request is not None)
                    if self.closed:
                        return
                    index, generation = self.request
                    self.request = None
                    self.playing = True
                try:
                    if generation != self.generation:
                        continue
                    player.feed(clips[index])
                    if generation != self.generation:
                        player.stop()
                    else:
                        player.idle()
                finally:
                    with self.condition:
                        self.playing = False
        except Exception as error:
            self.diagnostic(error)
        finally:
            if player:
                try:
                    player.close()
                except Exception as error:
                    self.diagnostic(error)
            with self.condition:
                self.player, self.request, self.playing = None, None, False
                # Fail quietly for this session, without repeated worker creation.
                self.closed = True
