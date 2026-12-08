"""Bounded, worker-thread MP3 decoding using Windows Media Foundation.

No third-party binaries, temporary PCM files, media windows or subprocesses.
COM objects and MF startup/shutdown belong to the creating worker thread.
"""
from __future__ import annotations

import ctypes as C
from pathlib import Path
from uuid import UUID


def guid(value):
    return (C.c_ubyte * 16).from_buffer_copy(UUID(value).bytes_le)


MAJOR = guid('48eba18e-f8c9-4687-bf11-0a74c9f96a8f')
SUBTYPE = guid('f7e34c9a-42e8-4714-b74b-cb29d72c35e5')
AUDIO = guid('73647561-0000-0010-8000-00aa00389b71')
PCM = guid('00000001-0000-0010-8000-00aa00389b71')
CHANNELS = guid('37e48bf5-645e-4c5b-89de-ada9e29b696a')
RATE = guid('5faeeae7-0290-4c31-9e8a-c534f68d9dba')
BITS = guid('f2deb57f-40fa-4764-aa33-ed4f2d1ff669')
DURATION = guid('6c990d33-bb8e-477a-8598-0d5d96fcd88a')
FIRST_AUDIO = 0xfffffffd


class Variant(C.Structure):
    # PROPVARIANT: header plus 16-byte union on 64-bit, 8-byte on 32-bit.
    _fields_ = [('vt', C.c_ushort), ('reserved', C.c_ushort * 3),
                ('value', C.c_longlong), ('padding', C.c_void_p)]


def checked(hr):
    if hr < 0:
        raise ValueError(f'Media Foundation error 0x{hr & 0xffffffff:08x}')


def call(obj, slot, args=(), types=()):
    table = C.cast(obj, C.POINTER(C.POINTER(C.c_void_p))).contents
    function = C.WINFUNCTYPE(C.c_long, C.c_void_p, *types)(table[slot])
    result = function(obj, *args)
    checked(result)
    return result


def release(obj):
    if obj:
        call(obj, 2)


class Mp3Reader:
    """Wave_read-shaped PCM stream; at most one decoded sample buffered."""
    def __init__(self, path):
        self.reader = C.c_void_p()
        self._com = self._mf = False
        self._pending = b''
        self._eof = False
        self.frames = 0
        try:
            self.ole = C.WinDLL('ole32')
            self.mf = C.WinDLL('mfplat')
            self.rw = C.WinDLL('mfreadwrite')
            self.ole.CoInitializeEx.argtypes = [C.c_void_p, C.c_ulong]
            checked(self.ole.CoInitializeEx(None, 0))
            self._com = True
            self.mf.MFStartup.argtypes = [C.c_ulong, C.c_ulong]
            checked(self.mf.MFStartup(0x20070, 0))
            self._mf = True
            self.rw.MFCreateSourceReaderFromURL.argtypes = [C.c_wchar_p, C.c_void_p, C.POINTER(C.c_void_p)]
            checked(self.rw.MFCreateSourceReaderFromURL(str(Path(path).resolve()), None, C.byref(self.reader)))
            media = C.c_void_p()
            self.mf.MFCreateMediaType.argtypes = [C.POINTER(C.c_void_p)]
            checked(self.mf.MFCreateMediaType(C.byref(media)))
            try:
                for key, value in ((MAJOR, AUDIO), (SUBTYPE, PCM)):
                    call(media, 24, (key, value), (C.c_void_p, C.c_void_p))
                call(self.reader, 7, (FIRST_AUDIO, None, media), (C.c_ulong, C.c_void_p, C.c_void_p))
            finally:
                release(media)
            current = C.c_void_p()
            call(self.reader, 6, (FIRST_AUDIO, C.byref(current)), (C.c_ulong, C.POINTER(C.c_void_p)))
            try:
                values = []
                for key in (CHANNELS, RATE, BITS):
                    value = C.c_ulong()
                    call(current, 7, (key, C.byref(value)), (C.c_void_p, C.POINTER(C.c_ulong)))
                    values.append(value.value)
                self.channels, self.rate, bits = values
                self.width = bits // 8
                if self.channels not in (1, 2) or self.width != 2 or not 8000 <= self.rate <= 192000:
                    raise ValueError('unsupported decoded MP3 format')
            finally:
                release(current)
            duration = Variant()
            try:
                call(self.reader, 12, (0xffffffff, DURATION, C.byref(duration)),
                     (C.c_ulong, C.c_void_p, C.c_void_p))
                if duration.vt in (20, 21):
                    self.frames = duration.value * self.rate // 10000000
            finally:
                self.ole.PropVariantClear(C.byref(duration))
        except Exception:
            self.close()
            raise

    def getnchannels(self): return self.channels
    def getsampwidth(self): return self.width
    def getframerate(self): return self.rate
    def getnframes(self): return self.frames

    def readframes(self, count):
        wanted = count * self.channels * self.width
        output = bytearray()
        empty_samples = 0
        while len(output) < wanted:
            if self._pending:
                take = min(wanted - len(output), len(self._pending))
                output.extend(self._pending[:take])
                self._pending = self._pending[take:]
                continue
            if self._eof:
                break
            flags, stream, timestamp, sample = C.c_ulong(), C.c_ulong(), C.c_longlong(), C.c_void_p()
            call(self.reader, 9, (FIRST_AUDIO, 0, C.byref(stream), C.byref(flags), C.byref(timestamp), C.byref(sample)),
                 (C.c_ulong, C.c_ulong, C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p))
            try:
                if flags.value & (1 | 32):
                    raise ValueError('MP3 decode error or unexpected format change')
                self._eof = bool(flags.value & 2)
                if sample:
                    buffer = C.c_void_p()
                    call(sample, 41, (C.byref(buffer),), (C.c_void_p,))
                    try:
                        data, maximum, size = C.c_void_p(), C.c_ulong(), C.c_ulong()
                        call(buffer, 3, (C.byref(data), C.byref(maximum), C.byref(size)),
                             (C.c_void_p, C.c_void_p, C.c_void_p))
                        try:
                            if size.value > 16 * 1024 * 1024:
                                raise ValueError('oversized decoded sample')
                            self._pending = C.string_at(data, size.value)
                        finally:
                            call(buffer, 4)
                    finally:
                        release(buffer)
                if not self._pending:
                    empty_samples += 1
                    if empty_samples > 100:
                        raise ValueError('MP3 decoder produced no audio')
            finally:
                release(sample)
        return bytes(output)

    def rewind(self):
        position = Variant()
        position.vt = 20  # VT_I8, time in 100-nanosecond units.
        call(self.reader, 8, (guid('00000000-0000-0000-0000-000000000000'), C.byref(position)),
             (C.c_void_p, C.c_void_p))
        self._pending, self._eof = b'', False

    def close(self):
        release(self.reader)
        self.reader = C.c_void_p()
        if self._mf:
            self.mf.MFShutdown()
            self._mf = False
        if self._com:
            self.ole.CoUninitialize()
            self._com = False

    def __enter__(self): return self
    def __exit__(self, *args): self.close()
