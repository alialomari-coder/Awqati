"""Read-only dropdown model over the shared sound catalog and draft staging.

Call load_choices on a worker. No choice index is persisted.
"""
from dataclasses import dataclass
from collections import Counter
from pathlib import PurePosixPath

from ..domain.sound_layout import context, SoundSource, user_directories, RESOURCES, language_code, RECORDING_METADATA, loaded_reference
from ..infrastructure.audio_files import SoundEntry, validate_audio


@dataclass(frozen=True)
class SoundChoice:
    reference: str | None
    label: str
    available: bool


def _display_labels(entries, language, _):
    """Use catalog names verbatim; qualify only actual collisions in this list.

    Keep source/category metadata intact. Reserve original names too, so a
    generated qualifier can never shadow another recording's original name.
    The caller's stable order makes duplicate numbering reproducible.
    """
    names = {entry.reference: entry.label(language) for entry in entries}
    counts = Counter(name.casefold() for name in names.values())
    reserved = {name.casefold() for name in names.values()}
    used = set()
    labels = {}
    for entry in entries:
        name = names[entry.reference]
        label = name
        if counts[name.casefold()] > 1:
            source = _('Bundled sound') if entry.source is SoundSource.BUNDLED else _('This event')
            qualifier = name + ' — ' + source
            label = qualifier
            number = 2
            while label.casefold() in used or label.casefold() in reserved:
                label = qualifier + ' ' + str(number)
                number += 1
        labels[entry.reference] = label
        used.add(label.casefold())
    return labels


def load_choices(staging, identity, selected, language, _, *, scan=True):
    scope = context(identity)
    selected = loaded_reference(selected, identity)
    catalog = staging.files.enumerate(identity, language=language) if scan else ()
    entries = {e.reference: e for e in catalog}
    for reference, path in staging.pending_entries(identity):
        if str(PurePosixPath(reference).parent).removeprefix('sounds/') not in user_directories(scope, language):
            continue
        try:
            validate_audio(path, max_seconds=scope.max_seconds)
        except (OSError, ValueError):
            continue
        entries[reference] = SoundEntry(reference, SoundSource.USER, path.name)
    def order(entry):
        if entry.source is SoundSource.BUNDLED:
            return (0, RECORDING_METADATA[entry.resource_id]['order'], entry.resource_id)
        directory = str(PurePosixPath(entry.reference).parent).removeprefix('sounds/')
        return (1, user_directories(scope, language).index(directory), entry.filename.casefold(), entry.filename)
    ordered = sorted(entries.values(), key=order)
    display_labels = _display_labels(ordered, language, _)
    default_path = staging.files.default_for_context(identity, language, validate=False)
    default_resource = next((r for r in scope.resources if staging.files.bundled_path(r, validate=False) == default_path), None) if default_path else None
    default = (_('Automatic default — currently: {name}').format(name=display_labels.get(
                   'builtin:' + default_resource, RESOURCES[default_resource].label(language)))
               if default_resource else _('No default recording available'))
    result = [SoundChoice(None, default, default_path is not None)]
    for entry in ordered:
        result.append(SoundChoice(entry.reference, display_labels[entry.reference], True))
    if selected is not None and selected not in entries:
        if selected.startswith('builtin:') and selected[8:] in RESOURCES and language_code(language) not in RESOURCES[selected[8:]].languages:
            return tuple(result)
        label = PurePosixPath(selected).name
        if selected.startswith('builtin:'):
            resource = RESOURCES.get(selected[8:])
            label = resource.label(language) if resource else label
        result.append(SoundChoice(selected, _('Unavailable: {name}').format(name=label), False))
    return tuple(result)
