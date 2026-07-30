"""Small, dependency-free PCM audio helpers."""

from __future__ import annotations

import math
import wave
from array import array
from pathlib import Path
from typing import Iterable

PCM_24_MAX = (1 << 23) - 1


def clamp(sample: float) -> float:
    """Clamp a floating-point sample to the normalized PCM range."""
    return max(-1.0, min(1.0, sample))


def peak(samples: Iterable[float]) -> float:
    """Return the largest absolute sample value."""
    return max((abs(sample) for sample in samples), default=0.0)


def db_to_amplitude(db: float) -> float:
    """Convert decibels full scale to a linear amplitude."""
    return math.pow(10.0, db / 20.0)


def write_pcm24_wav(
    path: Path,
    samples: list[float],
    sample_rate: int,
    channels: str = "mono",
) -> None:
    """Write normalized mono samples as mono or duplicated-stereo 24-bit PCM."""
    channel_count = 1 if channels == "mono" else 2
    path.parent.mkdir(parents=True, exist_ok=True)

    encoded = bytearray()
    for sample in samples:
        value = round(clamp(sample) * PCM_24_MAX)
        if value < 0:
            value += 1 << 24
        packed = bytes((value & 0xFF, (value >> 8) & 0xFF, (value >> 16) & 0xFF))
        encoded.extend(packed * channel_count)

    with wave.open(str(path), "wb") as output:
        output.setnchannels(channel_count)
        output.setsampwidth(3)
        output.setframerate(sample_rate)
        output.writeframes(encoded)


def write_interleaved_pcm24_wav(
    path: Path,
    samples: list[float],
    sample_rate: int,
    channels: int,
) -> None:
    """Write already-interleaved normalized samples as 24-bit PCM WAV."""
    if channels not in {1, 2}:
        raise ValueError(f"unsupported channel count: {channels}")
    if len(samples) % channels:
        raise ValueError("interleaved sample count is not divisible by channels")
    path.parent.mkdir(parents=True, exist_ok=True)

    encoded = bytearray()
    for sample in samples:
        value = round(clamp(sample) * PCM_24_MAX)
        if value < 0:
            value += 1 << 24
        encoded.extend(
            (value & 0xFF, (value >> 8) & 0xFF, (value >> 16) & 0xFF)
        )

    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(3)
        output.setframerate(sample_rate)
        output.writeframes(encoded)


def read_pcm_wav(path: Path) -> tuple[list[float], int, int]:
    """Read 16-, 24-, or 32-bit integer PCM WAV into interleaved floats."""
    with wave.open(str(path), "rb") as source:
        channels = source.getnchannels()
        sample_width = source.getsampwidth()
        sample_rate = source.getframerate()
        frame_count = source.getnframes()
        compression = source.getcomptype()
        raw = source.readframes(frame_count)

    if compression != "NONE":
        raise ValueError(f"unsupported WAV compression: {compression}")
    if sample_width not in {2, 3, 4}:
        raise ValueError(f"unsupported PCM sample width: {sample_width}")

    samples: list[float] = []
    if sample_width == 2:
        values = array("h")
        values.frombytes(raw)
        samples = [value / 32768.0 for value in values]
    elif sample_width == 3:
        for offset in range(0, len(raw), 3):
            value = raw[offset] | (raw[offset + 1] << 8) | (raw[offset + 2] << 16)
            if value & 0x800000:
                value -= 1 << 24
            samples.append(value / float(1 << 23))
    else:
        values = array("i")
        values.frombytes(raw)
        samples = [value / float(1 << 31) for value in values]

    return samples, sample_rate, channels
