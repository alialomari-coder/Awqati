"""Transactional staging for sound files selected from the settings UI."""

from __future__ import annotations

from dataclasses import fields, is_dataclass
import os
from pathlib import Path, PurePosixPath
import shutil
import threading
from typing import Iterable, Mapping
from uuid import uuid4

from ..domain import SoundReference
from ..infrastructure.audio_files import SoundFileService, validate_audio, safe_reference_path
from ..domain.sound_layout import context, validate_reference, valid_filename, user_directories, language_code


_COPY_CHUNK_SIZE = 1024 * 1024


class SoundPreparationCancelled(RuntimeError):
	"""The settings session closed while a sound was being prepared."""


class SoundCommit:
	"""Reversible moves performed immediately before settings persistence."""

	def __init__(self) -> None:
		self.moves: list[tuple[Path, Path]] = []
		self.created_directories: list[Path] = []


def collect_sound_reference_values(value: object) -> set[str]:
	"""Collect sound references from the language-neutral settings graph."""
	result: set[str] = set()

	def visit(item: object) -> None:
		if isinstance(item, SoundReference):
			result.add(item.value)
		elif is_dataclass(item) and not isinstance(item, type):
			for field in fields(item):
				visit(getattr(item, field.name))
		elif isinstance(item, Mapping):
			for child in item.values():
				visit(child)
		elif isinstance(item, (list, tuple, set, frozenset)):
			for child in item:
				visit(child)

	visit(value)
	return result


class SoundStagingSession:
	"""Own temporary files until the surrounding settings draft is committed."""

	def __init__(self, root: Path, file_service: SoundFileService | None = None) -> None:
		self.root = Path(root).resolve()
		self.files = file_service or SoundFileService(self.root, Path())
		self._lock = threading.RLock()
		self._io_lock = threading.Lock()
		self._closed = threading.Event()
		self._pending = 0
		self._staged: dict[str, Path] = {}
		self._staging_dir = self._new_staging_dir()

	def _new_staging_dir(self) -> Path:
		return self.root / ".settings-staging" / uuid4().hex

	@property
	def has_pending_work(self) -> bool:
		with self._lock:
			return self._pending > 0

	def begin_preparation(self) -> bool:
		with self._lock:
			if self._closed.is_set():
				return False
			self._pending += 1
			return True

	def finish_preparation(self) -> None:
		with self._lock:
			self._pending = max(0, self._pending - 1)

	def prepare(self, source: Path, identity: str, *, destination: str | None = None, language: str | None = None) -> SoundReference:
		"""Validate an explicitly classified import; never migrate old folders."""
		scope = context(identity)
		directory = destination or scope.directory
		if directory not in (*scope.directories, *user_directories(scope)):
			raise ValueError("destination outside sound context")
		if directory in scope.directories:
			directory += '/' + language_code(language or self.files.language())
		source = Path(source)
		if not valid_filename(source.name):
			raise ValueError("invalid Windows filename")
		validate_audio(source, max_seconds=scope.max_seconds if scope else None)
		if self._closed.is_set():
			raise SoundPreparationCancelled()
		with self._io_lock:
			if self._closed.is_set():
				raise SoundPreparationCancelled()
			# Reuse an existing scoped/shared file without copying it.
			try:
				reference = self.files.reference_for_existing(source)
				validate_reference(reference.value, scope.identity if scope else None)
				if str(PurePosixPath(reference.value).parent) == "sounds/" + directory:
					return reference
			except ValueError:
				pass
			reference = SoundReference(PurePosixPath("sounds", directory, source.name).as_posix())
			target = safe_reference_path(self.root, reference.value)
			if target.exists():
				if not target.is_file() or not same_content(source, target):
					raise SoundNameConflict(source.name, target)
				return reference
			staging_dir = self._staging_dir / directory
			staging_dir.mkdir(parents=True, exist_ok=True)
			temporary = staging_dir / uuid4().hex
			try:
				with source.open("rb") as src, temporary.open("xb") as dst:
					while chunk := src.read(_COPY_CHUNK_SIZE):
						if self._closed.is_set():
							raise SoundPreparationCancelled()
						dst.write(chunk)
				# Keep the real name and extension even in staging.
				staged = staging_dir / source.name
				if staged.exists() and not same_content(temporary, staged):
					raise SoundNameConflict(source.name, staged)
				os.replace(temporary, staged)
				validate_audio(staged, max_seconds=scope.max_seconds if scope else None)
				if self._closed.is_set():
					raise SoundPreparationCancelled()
				with self._lock:
					self._staged[reference.value] = staged
				return reference
			finally:
				temporary.unlink(missing_ok=True)
				if self._closed.is_set():
					self._remove_tree(self._staging_dir)

	def resolve(self, reference: SoundReference) -> Path:
		with self._lock:
			staged = self._staged.get(reference.value)
		if staged is not None and staged.is_file():
			return staged
		from ..infrastructure.audio_files import safe_reference_path
		return self.files.path_for_reference(reference.value, validate=False)

	def pending_entries(self, identity):
		"""Snapshot draft entries for one context; never create directories."""
		with self._lock:
			items = tuple(self._staged.items())
		result = []
		for reference, path in items:
			try:
				validate_reference(reference, identity)
			except ValueError:
				continue
			result.append((reference, path))
		return tuple(result)

	def begin_commit(self, used_references: Iterable[str], *, include_all_prepared: bool = False) -> SoundCommit:
		"""Install a reversible batch immediately before settings persistence.

		Settings dropdowns own a library of additions, independent of the
		selected alert reference. Other existing picker callers retain their
		referenced-only policy unless they explicitly opt into this batch mode.
		"""
		if self.has_pending_work:
			raise RuntimeError("sound preparation is still running")
		commit = SoundCommit()
		used = set(used_references)
		with self._io_lock:
			try:
				for reference, staged in tuple(self._staged.items()):
					if not include_all_prepared and reference not in used:
						continue
					if not staged.is_file():
						if include_all_prepared:
							raise FileNotFoundError("prepared sound is missing: " + reference)
						continue
					target = safe_reference_path(self.root, reference)
					if target.exists():
						if not target.is_file() or not same_content(staged, target):
							raise SoundNameConflict(target.name, target)
						continue
					missing: list[Path] = []
					parent = target.parent
					while parent != self.root and not parent.exists():
						missing.append(parent)
						parent = parent.parent
					commit.created_directories.extend(reversed(missing))
					target.parent.mkdir(parents=True, exist_ok=True)
					# Windows rename is atomic and refuses an existing destination,
					# including on portable/FAT volumes without hard-link support.
					try:
						os.rename(staged, target) if os.name == "nt" else os.link(staged, target)
					except FileExistsError:
						if not same_content(staged, target):
							raise SoundNameConflict(target.name, target)
						continue
					if os.name != "nt":
						staged.unlink()
					commit.moves.append((staged, target))
				return commit
			except Exception:
				self._rollback_locked(commit)
				raise

	def rollback(self, commit: SoundCommit) -> None:
		with self._io_lock:
			self._rollback_locked(commit)

	def _rollback_locked(self, commit: SoundCommit) -> None:
		for staged, target in reversed(commit.moves):
			if target.is_file():
				staged.parent.mkdir(parents=True, exist_ok=True)
				os.replace(target, staged)
		for directory in reversed(commit.created_directories):
			try:
				directory.rmdir()
			except OSError:
				pass

	def complete(self, commit: SoundCommit, used_references: Iterable[str] | None = None) -> None:
		"""Accept a batch and remove staging only; never delete final files."""
		del commit
		old_staging = self._rotate_staging()
		self._cleanup_later(old_staging)

	def discard(self) -> None:
		"""Cancel the session without making the UI wait for file deletion."""
		self._closed.set()
		old_staging = self._rotate_staging()
		self._cleanup_later(old_staging)

	def _rotate_staging(self) -> Path:
		with self._lock:
			old_staging = self._staging_dir
			self._staging_dir = self._new_staging_dir()
			self._staged = {}
			return old_staging

	def _cleanup_later(self, path: Path, used_references: set[str] | None = None) -> None:
		threading.Thread(
			target=self._cleanup_worker,
			args=(path, used_references),
			name="AwqatiSoundCleanup",
			daemon=True,
		).start()

	def _cleanup_worker(self, path: Path, used_references: set[str] | None) -> None:
		with self._io_lock:
			self._remove_tree(path)

	def _remove_tree(self, path: Path) -> None:
		shutil.rmtree(path, ignore_errors=True)
		try:
			path.parent.rmdir()
		except OSError:
			pass


class SoundNameConflict(ValueError):
    """Structured conflict for the current picker and the future dropdown."""
    code = "soundNameConflict"
    def __init__(self, filename, target):
        self.filename, self.target = filename, Path(target)
        super().__init__("A different sound already has this filename: " + filename)


def same_content(left, right):
    if left.stat().st_size != right.stat().st_size:
        return False
    with left.open("rb") as a, right.open("rb") as b:
        while True:
            first, second = a.read(_COPY_CHUNK_SIZE), b.read(_COPY_CHUNK_SIZE)
            if first != second:
                return False
            if not first:
                return True
