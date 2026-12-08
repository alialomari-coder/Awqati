"""Validated WAV storage and resolution outside the NVDA-specific adapter."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path, PurePosixPath
import struct
import wave

from ..domain import AlertEvent, AlertEventType, SoundReference


from ..domain.sound_layout import (
    CONTEXTS, DIRECTORIES, RESOURCES, EXTENSIONS, SoundSource,
    context, event_context, validate_reference, language_code, user_directories, DEFAULTS,
)

# Read-only compatibility names for external callers, never old storage roots.
SOUND_CATEGORIES = DIRECTORIES
LEGACY_SOUND_CATEGORIES = frozenset()
COPY_CHUNK_SIZE = 1024 * 1024


class InvalidWaveFile(ValueError):
	"""The selected file is not a complete supported PCM WAV file."""


@dataclass(frozen=True, slots=True)
class WaveInfo:
	channels: int
	sample_width: int
	frame_rate: int
	frame_count: int


@dataclass(frozen=True, slots=True)
class ResolvedSound:
	path: Path
	source: str


def validate_wav(path: Path) -> WaveInfo:
	"""Validate headers and declared chunk bounds without reading audio payloads."""
	path = Path(path)
	if path.suffix.casefold() != ".wav":
		raise InvalidWaveFile("only WAV sound files are supported")
	try:
		size = path.stat().st_size
		with path.open("rb") as stream:
			header = stream.read(12)
			if len(header) != 12 or header[:4] != b"RIFF" or header[8:] != b"WAVE":
				raise InvalidWaveFile("invalid RIFF/WAVE header")
			declared_size = struct.unpack("<I", header[4:8])[0] + 8
			if declared_size > size:
				raise InvalidWaveFile("truncated RIFF container")
			found_format = found_data = False
			position = 12
			while position + 8 <= declared_size:
				stream.seek(position)
				chunk_header = stream.read(8)
				if len(chunk_header) != 8:
					raise InvalidWaveFile("truncated WAV chunk header")
				chunk_id, chunk_size = chunk_header[:4], struct.unpack("<I", chunk_header[4:])[0]
				chunk_end = position + 8 + chunk_size
				if chunk_end > size or chunk_end > declared_size:
					raise InvalidWaveFile("truncated WAV chunk")
				found_format |= chunk_id == b"fmt "
				found_data |= chunk_id == b"data" and chunk_size > 0
				position = chunk_end + (chunk_size & 1)
			if not found_format or not found_data:
				raise InvalidWaveFile("WAV requires format and non-empty data chunks")
		with wave.open(str(path), "rb") as source:
			info = WaveInfo(source.getnchannels(), source.getsampwidth(),
				source.getframerate(), source.getnframes())
	except InvalidWaveFile:
		raise
	except (OSError, EOFError, wave.Error, struct.error) as error:
		raise InvalidWaveFile("unreadable WAV file") from error
	if info.channels not in (1, 2):
		raise InvalidWaveFile("only mono and stereo WAV files are supported")
	if info.sample_width not in (1, 2, 3, 4) or info.frame_rate <= 0 or info.frame_count <= 0:
		raise InvalidWaveFile("invalid PCM WAV parameters")
	return info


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


def validate_audio(path, *, max_seconds=None):
	if Path(path).suffix.casefold() == ".wav":
		info = validate_wav(path)
		if max_seconds is not None and info.frame_count > info.frame_rate * max_seconds:
			raise ValueError("sound exceeds duration limit")
		return info
	with open_audio(path) as source:
		data = source.readframes(1)
		if not data:
			raise ValueError("empty MP3 audio")
		frames = source.getnframes()
		if max_seconds is not None:
			# MP3 duration metadata can be an estimate, especially for VBR.
			# Count actual decoded frames, stopping as soon as the limit is exceeded.
			frames = 1
			while data := source.readframes(8192):
				frames += len(data) // (source.getnchannels() * source.getsampwidth())
				if frames > source.getframerate() * max_seconds:
					raise ValueError("sound exceeds duration limit")
		return WaveInfo(source.getnchannels(), source.getsampwidth(), source.getframerate(), frames)


def safe_reference_path(root: Path, reference: str, *, allow_legacy: bool = False) -> Path:
    """Resolve only current user references; reject root/junction escapes."""
    if validate_reference(reference) is not SoundSource.USER:
        raise ValueError("not a user sound reference")
    root = Path(root).resolve()
    sound_root = root / "sounds"
    if sound_root.resolve() != sound_root:
        raise ValueError("sound root is redirected")
    path = root.joinpath(*reference.split("/"))
    # Reject redirected directories inside the tree, not just escapes.
    if path.resolve() != path:
        raise ValueError("sound reference is redirected")
    path.relative_to(sound_root)
    return path


def user_data_root(config_path):
    """config_path is NVDA's active globalVars.appArgs.configPath."""
    return Path(config_path) / "awqati"


@dataclass(frozen=True)
class SoundEntry:
    reference: str
    source: SoundSource
    filename: str
    resource_id: str | None = None
    available: bool = True

    def label(self, language="en"):
        return RESOURCES[self.resource_id].label(language) if self.resource_id else self.filename


class SoundFileService:
    """One read-only catalog/resolver; only staging commits create directories."""
    def __init__(self, user_data_root: Path, addon_root: Path, language=None) -> None:
        self.user_data_root = Path(user_data_root).resolve()
        self.addon_root = Path(addon_root)
        self._language = language

    def language(self):
        if self._language is not None:
            return language_code(self._language() if callable(self._language) else self._language)
        try:
            import languageHandler
            return language_code(languageHandler.getLanguage())
        except ImportError:
            return 'en'

    @property
    def sound_root(self):
        return self.user_data_root / "sounds"

    def ensure_sound_directories(self):
        """Deprecated picker compatibility: return a location without creating it."""
        return self.sound_root

    def directory(self, identity, language=None, *, create=False):
        reference = f'sounds/{context(identity).directory}/{language_code(language or self.language())}/probe.wav'
        directory = safe_reference_path(self.user_data_root, reference).parent
        if create:
            directory.mkdir(parents=True, exist_ok=True)
        return directory

    def bundled_path(self, resource_id, *, validate=True):
        resource = RESOURCES.get(resource_id)
        if resource is None or resource.provisional_path is None:
            return None
        root = self.addon_root.resolve()
        path = root / resource.provisional_path
        try:
            path.resolve().relative_to(root)
            if not path.is_file():
                return None
            if validate:
                validate_audio(path)
        except (OSError, ValueError):
            return None
        return path

    def path_for_reference(self, reference, identity=None, *, validate=True):
        kind = validate_reference(reference, identity)
        if kind is SoundSource.NONE:
            return None
        if kind is SoundSource.BUNDLED:
            return self.bundled_path(reference[len("builtin:"):], validate=validate)
        path = safe_reference_path(self.user_data_root, reference)
        if validate:
            scope = context(identity) if identity is not None else None
            validate_audio(path, max_seconds=scope.max_seconds if scope else None)
        return path

    def custom_path(self, reference, identity=None):
        try:
            return self.path_for_reference(reference, identity)
        except (OSError, ValueError):
            return None

    def default_for_context(self, identity, language=None, *, validate=True):
        scope = context(identity)
        preferred = DEFAULTS.get(scope.identity, {}).get(language_code(language or self.language()))
        candidates = tuple(dict.fromkeys((preferred, *scope.resources)))
        for resource in candidates:
            if resource is None:
                continue
            if language_code(language or self.language()) in RESOURCES[resource].languages:
                path = self.bundled_path(resource, validate=validate)
                if path:
                    return path
        return None

    def default_path(self, event_type):
        identity = {AlertEventType.COUNTDOWN: 'time.countdown',
                    AlertEventType.PERSONAL_ALARM: 'personal.alarms',
                    AlertEventType.CLOCK: 'time.clock'}.get(event_type)
        return self.default_for_context(identity) if identity else None

    def resolve(self, event):
        if event.sound_ref:
            try:
                identity = event_context(event)
                selected = self.path_for_reference(event.sound_ref, identity)
                if selected is not None:
                    kind = validate_reference(event.sound_ref)
                    return ResolvedSound(selected, "bundled" if kind is SoundSource.BUNDLED else "custom")
            except (OSError, ValueError):
                pass
        try:
            default = self.default_for_context(event_context(event))
        except ValueError:
            default = None
        return ResolvedSound(default, "default") if default else None

    def enumerate(self, identity, *, include_unavailable=False, language=None):
        """Call on a worker: validates files, never creates folders.

        Missing directories are empty. Permission errors propagate to the UI;
        damaged files are omitted or returned explicitly unavailable.
        """
        scope = context(identity)
        language = language_code(language or self.language())
        entries = []
        for resource_id in scope.resources:
            if language not in RESOURCES[resource_id].languages:
                continue
            # Official payloads are verified at build time; decode only on play.
            available = self.bundled_path(resource_id, validate=False) is not None
            if available or include_unavailable:
                entries.append(SoundEntry("builtin:" + resource_id, SoundSource.BUNDLED,
                                          "", resource_id, available))
        for directory in user_directories(scope, language):
            # Check containment before accessing a directory, including junctions.
            probe = safe_reference_path(self.user_data_root, f"sounds/{directory}/probe.wav")
            folder = probe.parent
            try:
                children = sorted(folder.iterdir(), key=lambda p: (p.name.casefold(), p.name))
            except FileNotFoundError:
                continue
            for path in children:
                if (not path.is_file() or path.suffix.lower() not in EXTENSIONS
                    or path.name.startswith(('.', '~'))
                    or path.stem.casefold().endswith(('.tmp', '.bak', '.backup', '~'))):
                    continue
                try:
                    reference = self.reference_for_existing(path).value
                except ValueError:
                    continue
                available = self.custom_path(reference, identity) is not None
                if available or include_unavailable:
                    entries.append(SoundEntry(reference, SoundSource.USER, path.name, available=available))
        return tuple(entries)

    def cleanup_unreferenced_managed(self, used_references):
        """Compatibility no-op: a selection change never deletes final files."""
        return None

    def is_inside_category(self, path, category):
        try:
            ref = self.reference_for_existing(path).value
            validate_reference(ref)
            return str(PurePosixPath(ref).parent) == "sounds/" + category
        except ValueError:
            return False

    def reference_for_existing(self, path):
        relative = Path(path).absolute().relative_to(self.user_data_root.absolute())
        reference = PurePosixPath(*relative.parts).as_posix()
        safe_reference_path(self.user_data_root, reference)
        return SoundReference(reference)


def atomic_copy(source: Path, target: Path) -> None:
	"""Stream to a sibling temporary file, then atomically replace the target."""
	temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
	try:
		with Path(source).open("rb") as source_file, temporary.open("xb") as target_file:
			while chunk := source_file.read(COPY_CHUNK_SIZE):
				target_file.write(chunk)
			target_file.flush()
			os.fsync(target_file.fileno())
		os.replace(temporary, target)
	finally:
		temporary.unlink(missing_ok=True)
