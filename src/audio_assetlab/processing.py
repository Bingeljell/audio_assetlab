"""Manifest-driven PCM post-processing."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from audio_assetlab.audio import db_to_amplitude, peak


@dataclass
class AudioBuffer:
    """Interleaved floating-point PCM data."""

    samples: list[float]
    sample_rate: int
    channels: int

    @property
    def frame_count(self) -> int:
        return len(self.samples) // self.channels

    @property
    def duration(self) -> float:
        return self.frame_count / self.sample_rate


def _trim_silence(buffer: AudioBuffer, threshold_db: float) -> AudioBuffer:
    threshold = db_to_amplitude(threshold_db)
    first = 0
    last = buffer.frame_count

    while first < last:
        offset = first * buffer.channels
        frame = buffer.samples[offset : offset + buffer.channels]
        if max(abs(sample) for sample in frame) >= threshold:
            break
        first += 1
    while last > first:
        offset = (last - 1) * buffer.channels
        frame = buffer.samples[offset : offset + buffer.channels]
        if max(abs(sample) for sample in frame) >= threshold:
            break
        last -= 1

    if first == last:
        raise ValueError("trim_silence removed the entire audio buffer")
    start = first * buffer.channels
    end = last * buffer.channels
    return AudioBuffer(buffer.samples[start:end], buffer.sample_rate, buffer.channels)


def _crop(
    buffer: AudioBuffer,
    start_seconds: float,
    duration_seconds: float,
) -> AudioBuffer:
    if start_seconds < 0:
        raise ValueError("crop start_seconds must be at least 0")
    if duration_seconds <= 0:
        raise ValueError("crop duration_seconds must be greater than 0")
    start_frame = round(start_seconds * buffer.sample_rate)
    frame_count = round(duration_seconds * buffer.sample_rate)
    end_frame = start_frame + frame_count
    if start_frame >= buffer.frame_count or end_frame > buffer.frame_count:
        raise ValueError("crop range exceeds the available audio duration")
    start = start_frame * buffer.channels
    end = end_frame * buffer.channels
    return AudioBuffer(
        buffer.samples[start:end],
        buffer.sample_rate,
        buffer.channels,
    )


def _fade(buffer: AudioBuffer, in_ms: float, out_ms: float) -> AudioBuffer:
    samples = list(buffer.samples)
    fade_in = min(buffer.frame_count, round(in_ms * buffer.sample_rate / 1000.0))
    fade_out = min(buffer.frame_count, round(out_ms * buffer.sample_rate / 1000.0))
    for frame_index in range(fade_in):
        gain = frame_index / max(1, fade_in)
        offset = frame_index * buffer.channels
        for channel in range(buffer.channels):
            samples[offset + channel] *= gain
    for relative_index in range(fade_out):
        frame_index = buffer.frame_count - fade_out + relative_index
        gain = 1.0 - relative_index / max(1, fade_out)
        offset = frame_index * buffer.channels
        for channel in range(buffer.channels):
            samples[offset + channel] *= gain
    return AudioBuffer(samples, buffer.sample_rate, buffer.channels)


def _mono(buffer: AudioBuffer) -> AudioBuffer:
    if buffer.channels == 1:
        return buffer
    samples = []
    for offset in range(0, len(buffer.samples), buffer.channels):
        frame = buffer.samples[offset : offset + buffer.channels]
        samples.append(sum(frame) / len(frame))
    return AudioBuffer(samples, buffer.sample_rate, 1)


def _peak_normalize(buffer: AudioBuffer, peak_db: float) -> AudioBuffer:
    current_peak = peak(buffer.samples)
    if current_peak == 0:
        return buffer
    gain = db_to_amplitude(peak_db) / current_peak
    return AudioBuffer(
        [sample * gain for sample in buffer.samples],
        buffer.sample_rate,
        buffer.channels,
    )


def _loop_crossfade(buffer: AudioBuffer, crossfade_ms: float) -> AudioBuffer:
    crossfade_frames = round(crossfade_ms * buffer.sample_rate / 1000.0)
    if crossfade_frames <= 0:
        return buffer
    if crossfade_frames * 2 >= buffer.frame_count:
        raise ValueError("loop crossfade must be shorter than half the audio")

    head_end = crossfade_frames * buffer.channels
    tail_start = len(buffer.samples) - head_end
    head = buffer.samples[:head_end]
    middle = buffer.samples[head_end:tail_start]
    tail = buffer.samples[tail_start:]
    crossfade: list[float] = []

    for frame_index in range(crossfade_frames):
        progress = frame_index / max(1, crossfade_frames - 1)
        tail_gain = math.cos(progress * math.pi / 2.0)
        head_gain = math.sin(progress * math.pi / 2.0)
        offset = frame_index * buffer.channels
        for channel in range(buffer.channels):
            crossfade.append(
                tail[offset + channel] * tail_gain
                + head[offset + channel] * head_gain
            )

    # Rotating the overlap to the start preserves the original timeline at the
    # new loop boundary while removing the duplicated crossfade interval.
    return AudioBuffer(crossfade + middle, buffer.sample_rate, buffer.channels)


def apply_postprocess(
    buffer: AudioBuffer,
    operations: list[dict[str, Any]],
) -> AudioBuffer:
    """Apply ordered manifest post-processing operations."""
    result = buffer
    for operation in operations:
        op = operation["op"]
        if op == "trim_silence":
            result = _trim_silence(result, float(operation.get("threshold_db", -50)))
        elif op == "crop":
            result = _crop(
                result,
                float(operation["start_seconds"]),
                float(operation["duration_seconds"]),
            )
        elif op == "fade":
            result = _fade(
                result,
                float(operation.get("in_ms", 0)),
                float(operation.get("out_ms", 0)),
            )
        elif op == "mono":
            result = _mono(result)
        elif op == "peak_normalize":
            result = _peak_normalize(result, float(operation.get("peak_db", -1)))
        elif op == "loop":
            result = _loop_crossfade(
                result, float(operation.get("crossfade_ms", 0))
            )
        else:
            raise ValueError(f"unsupported post-processing operation: {op}")
    return result
