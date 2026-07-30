"""Deterministic procedural audio synthesis."""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from typing import Any

TAU = math.tau


def _envelope(
    position: float,
    duration: float,
    attack: float,
    release: float,
) -> float:
    attack_level = min(1.0, position / max(attack, 1e-9))
    release_level = min(1.0, (duration - position) / max(release, 1e-9))
    return max(0.0, min(attack_level, release_level))


def _waveform(kind: str, phase: float) -> float:
    cycle = (phase / TAU) % 1.0
    if kind == "square":
        return 1.0 if cycle < 0.5 else -1.0
    if kind == "triangle":
        return 1.0 - 4.0 * abs(cycle - 0.5)
    if kind == "saw":
        return 2.0 * cycle - 1.0
    return math.sin(phase)


def _beep(
    asset: dict[str, Any], sample_rate: int, rng: random.Random
) -> list[float]:
    del rng
    duration = float(asset["duration"])
    params = asset.get("params", {})
    frequency = float(params.get("frequency_hz", 880.0))
    waveform = str(params.get("waveform", "sine"))
    samples = []
    for index in range(round(duration * sample_rate)):
        time = index / sample_rate
        envelope = _envelope(time, duration, 0.008, min(0.05, duration * 0.3))
        samples.append(0.58 * envelope * _waveform(waveform, TAU * frequency * time))
    return samples


def _error_buzz(
    asset: dict[str, Any], sample_rate: int, rng: random.Random
) -> list[float]:
    duration = float(asset["duration"])
    params = asset.get("params", {})
    frequency = float(params.get("frequency_hz", 118.0))
    detune = 1.012 + rng.uniform(-0.002, 0.002)
    samples = []
    for index in range(round(duration * sample_rate)):
        time = index / sample_rate
        envelope = _envelope(time, duration, 0.004, min(0.06, duration * 0.3))
        pulse = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(TAU * 11.0 * time))
        carrier = 0.62 * _waveform("square", TAU * frequency * time)
        carrier += 0.38 * _waveform("saw", TAU * frequency * detune * time)
        samples.append(0.42 * envelope * pulse * carrier)
    return samples


def _success(
    asset: dict[str, Any], sample_rate: int, rng: random.Random
) -> list[float]:
    duration = float(asset["duration"])
    params = asset.get("params", {})
    root = float(params.get("frequency_hz", 523.251))
    frequencies = (root, root * 1.25, root * 1.5, root * 2.0)
    note_duration = duration / len(frequencies)
    shimmer = rng.uniform(0.995, 1.005)
    samples = []
    for index in range(round(duration * sample_rate)):
        time = index / sample_rate
        note_index = min(int(time / note_duration), len(frequencies) - 1)
        local_time = time - note_index * note_duration
        frequency = frequencies[note_index]
        envelope = _envelope(
            local_time,
            note_duration,
            min(0.006, note_duration * 0.15),
            min(0.08, note_duration * 0.5),
        )
        tone = math.sin(TAU * frequency * local_time)
        tone += 0.24 * math.sin(TAU * frequency * 2.0 * shimmer * local_time)
        samples.append(0.48 * envelope * tone)
    return samples


def _ball_impact(
    asset: dict[str, Any], sample_rate: int, rng: random.Random
) -> list[float]:
    duration = float(asset["duration"])
    params = asset.get("params", {})
    material = str(params.get("material", "wood"))
    intensity = float(params.get("intensity", 0.5))
    material_modes = {
        "wood": (190.0, 410.0, 720.0, 16.0),
        "metal": (520.0, 1210.0, 2440.0, 5.0),
        "glass": (890.0, 1760.0, 3290.0, 7.0),
        "rubber": (92.0, 175.0, 310.0, 25.0),
    }
    base_modes = material_modes[material]
    modes = [
        frequency * rng.uniform(0.94, 1.06)
        for frequency in base_modes[:3]
    ]
    decay = base_modes[3] * rng.uniform(0.88, 1.12)
    noise_state = 0.0
    samples = []
    for index in range(round(duration * sample_rate)):
        time = index / sample_rate
        transient = rng.uniform(-1.0, 1.0) * math.exp(-time * 145.0)
        noise_state = 0.72 * noise_state + 0.28 * transient
        resonance = 0.0
        for mode_index, frequency in enumerate(modes):
            phase = mode_index * 0.73
            resonance += (
                math.sin(TAU * frequency * time + phase)
                * math.exp(-time * decay * (1.0 + mode_index * 0.28))
                / (mode_index + 1)
            )
        level = 0.35 + 0.55 * intensity
        samples.append(level * (0.58 * resonance + 0.42 * noise_state))
    return samples


def _whoosh(
    asset: dict[str, Any], sample_rate: int, rng: random.Random
) -> list[float]:
    duration = float(asset["duration"])
    params = asset.get("params", {})
    brightness = float(params.get("brightness", 0.55))
    lowpass = 0.0
    previous = 0.0
    samples = []
    sample_count = round(duration * sample_rate)
    for index in range(sample_count):
        time = index / sample_rate
        progress = index / max(1, sample_count - 1)
        shape = math.sin(math.pi * progress) ** 1.35
        noise = rng.uniform(-1.0, 1.0)
        cutoff = 180.0 + (2200.0 + 6800.0 * brightness) * progress
        coefficient = 1.0 - math.exp(-TAU * cutoff / sample_rate)
        lowpass += coefficient * (noise - lowpass)
        high_component = noise - previous
        previous = noise
        tonal = math.sin(TAU * (110.0 + 540.0 * progress**2) * time)
        samples.append(shape * (0.52 * lowpass + 0.13 * high_component + 0.16 * tonal))
    return samples


NOTE_OFFSETS = {
    "C": -9,
    "C#": -8,
    "D": -7,
    "D#": -6,
    "E": -5,
    "F": -4,
    "F#": -3,
    "G": -2,
    "G#": -1,
    "A": 0,
    "A#": 1,
    "B": 2,
}


def _note_frequency(note: str) -> float:
    name = note[:-1]
    octave = int(note[-1])
    semitones = NOTE_OFFSETS[name] + (octave - 4) * 12
    return 440.0 * math.pow(2.0, semitones / 12.0)


def _victory_jingle(
    asset: dict[str, Any], sample_rate: int, rng: random.Random
) -> list[float]:
    """Synthesize a clean ascending major jingle with a resolved final chord."""
    duration = float(asset["duration"])
    params = asset.get("params", {})
    root = _note_frequency(str(params.get("root_note", "C5")))
    tone = str(params.get("tone", "bell"))
    brightness = float(params.get("brightness", 0.55))

    timbres = {
        "bell": (
            ((1.0, 1.0), (2.0, 0.18), (3.01, 0.09), (4.2, 0.045)),
            4.2,
        ),
        "marimba": (
            ((1.0, 1.0), (4.0, 0.12), (10.0, 0.025)),
            8.5,
        ),
        "arcade": (
            ((1.0, 1.0), (2.0, 0.14), (3.0, 0.055)),
            5.8,
        ),
    }
    partials, decay_rate = timbres[tone]
    starts = (0.0, 0.18, 0.36, 0.56)
    intervals = (0, 4, 7, 12)
    events: list[tuple[float, float, float, float]] = []
    for event_index, (start_fraction, semitones) in enumerate(
        zip(starts, intervals, strict=True)
    ):
        start = duration * start_fraction
        life = duration * (0.38 if event_index < 3 else 0.44)
        frequency = root * math.pow(2.0, semitones / 12.0)
        detune = math.pow(2.0, rng.uniform(-1.5, 1.5) / 1200.0)
        events.append((start, life, frequency * detune, 1.0))

    # A quiet major triad beneath the octave gives the last note a resolved,
    # celebratory ending without requiring a generated musical phrase.
    final_start = duration * starts[-1]
    final_life = duration - final_start
    for semitones, level in ((4, 0.28), (7, 0.24)):
        frequency = root * math.pow(2.0, semitones / 12.0)
        events.append((final_start, final_life, frequency, level))

    samples: list[float] = []
    for index in range(round(duration * sample_rate)):
        time = index / sample_rate
        value = 0.0
        for start, life, frequency, level in events:
            local_time = time - start
            if local_time < 0 or local_time >= life:
                continue
            attack = min(0.004, life * 0.08)
            release = min(0.08, life * 0.3)
            envelope = _envelope(local_time, life, attack, release)
            envelope *= math.exp(-decay_rate * local_time / max(duration, 1e-9))
            voice = 0.0
            for partial_index, (ratio, amplitude) in enumerate(partials):
                high_mix = 1.0 if partial_index == 0 else 0.25 + 0.75 * brightness
                partial_decay = math.exp(
                    -partial_index * 1.8 * local_time / max(duration, 1e-9)
                )
                voice += (
                    amplitude
                    * high_mix
                    * partial_decay
                    * math.sin(TAU * frequency * ratio * local_time)
                )
            value += level * envelope * voice
        samples.append(value)

    highest = max((abs(sample) for sample in samples), default=0.0)
    if highest > 0:
        gain = 0.72 / highest
        samples = [sample * gain for sample in samples]
    return samples


def _game_loop(
    asset: dict[str, Any], sample_rate: int, rng: random.Random
) -> list[float]:
    duration = float(asset["duration"])
    params = asset.get("params", {})
    bpm = float(params.get("bpm", 120.0))
    root = _note_frequency(str(params.get("root_note", "C4")))
    beat_duration = 60.0 / bpm
    scale = (1.0, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2.0)
    pattern = [rng.randrange(len(scale)) for _ in range(16)]
    samples = []
    sample_count = round(duration * sample_rate)

    for index in range(sample_count):
        time = index / sample_rate
        beat_position = time / beat_duration
        step = int(beat_position * 2.0) % len(pattern)
        step_time = (beat_position * 2.0) % 1.0 * beat_duration / 2.0
        melody_frequency = root * scale[pattern[step]]
        melody_envelope = math.exp(-step_time * 7.5)
        melody = melody_envelope * (
            math.sin(TAU * melody_frequency * time)
            + 0.22 * math.sin(TAU * melody_frequency * 2.0 * time)
        )

        beat_phase = beat_position % 1.0
        kick_frequency = 48.0 + 70.0 * math.exp(-beat_phase * 24.0)
        kick = (
            math.sin(TAU * kick_frequency * time)
            * math.exp(-beat_phase * 12.0)
            * (1.0 if int(beat_position) % 4 in {0, 2} else 0.45)
        )

        eighth_phase = (beat_position * 2.0) % 1.0
        hat_noise = rng.uniform(-1.0, 1.0)
        hat = hat_noise * math.exp(-eighth_phase * 28.0)
        bass_frequency = root / 2.0 * (1.0 if int(beat_position / 4) % 2 == 0 else 0.75)
        bass = math.sin(TAU * bass_frequency * time) * 0.7

        samples.append(0.25 * melody + 0.3 * kick + 0.055 * hat + 0.17 * bass)

    return samples


GENERATORS: dict[
    str, Callable[[dict[str, Any], int, random.Random], list[float]]
] = {
    "ball_impact": _ball_impact,
    "beep": _beep,
    "error_buzz": _error_buzz,
    "success": _success,
    "victory_jingle": _victory_jingle,
    "whoosh": _whoosh,
    "game_loop": _game_loop,
}


def synthesize(asset: dict[str, Any], sample_rate: int, seed: int) -> list[float]:
    """Synthesize one deterministic mono candidate."""
    generator = GENERATORS[asset["preset"]]
    return generator(asset, sample_rate, random.Random(seed))
