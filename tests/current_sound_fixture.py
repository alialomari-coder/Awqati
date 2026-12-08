"""Synthetic WAV transport fixture using the current official default identity.

Tests of chunking/failure handling need small deterministic PCM, not the retired
clock.wav. Only its payload location is replaced, leaving resolver scope,
language and default selection intact. Production metadata is never modified.
"""
from dataclasses import replace
from unittest.mock import patch
from awqati.domain.sound_layout import DEFAULTS
from awqati.infrastructure import audio_files


def default_wav(case, files, identity='time.clock', language='en'):
    key = DEFAULTS[identity][language]
    resources = dict(audio_files.RESOURCES)
    resources[key] = replace(resources[key], provisional_path='sounds/test-default.wav')
    replacement = patch.object(audio_files, 'RESOURCES', resources)
    replacement.start()
    case.addCleanup(replacement.stop)
    return files.addon_root / 'sounds/test-default.wav'
