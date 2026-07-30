"""Candidate-generation orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audio_assetlab.audio import write_pcm24_wav
from audio_assetlab.generators.procedural import synthesize
from audio_assetlab.stable_audio_runtime import (
    ENGINE_CONFIGS as STABLE_AUDIO_ENGINES,
    generate_candidate as generate_stable_audio_candidate,
)


@dataclass(frozen=True)
class GeneratedCandidate:
    """A generated candidate and its identifying inputs."""

    asset_id: str
    seed: int
    path: Path
    sample_rate: int
    channels: str
    duration: float
    engine_metadata: dict[str, Any]


class OutputExistsError(FileExistsError):
    """Raised when generation would overwrite an existing candidate."""


def generate_candidates(
    manifest: dict[str, Any],
    output_root: Path,
    *,
    force: bool = False,
) -> list[GeneratedCandidate]:
    """Generate every seeded manifest candidate as 24-bit PCM WAV."""
    defaults = manifest.get("defaults", {})
    sample_rate = int(defaults.get("sample_rate", 48000))
    channels = str(defaults.get("channels", "mono"))
    project_root = output_root / manifest["project"]
    candidates: list[GeneratedCandidate] = []

    planned_paths = [
        project_root / asset["id"] / f"{asset['id']}__seed-{seed}.wav"
        for asset in manifest["assets"]
        for seed in asset["seeds"]
    ]
    if not force:
        existing = [path for path in planned_paths if path.exists()]
        if existing:
            paths = "\n".join(f"  {path}" for path in existing)
            raise OutputExistsError(
                f"generation would overwrite existing files:\n{paths}\n"
                "pass --force to replace them explicitly"
            )

    for asset in manifest["assets"]:
        for seed in asset["seeds"]:
            path = project_root / asset["id"] / f"{asset['id']}__seed-{seed}.wav"
            if asset["engine"] == "procedural":
                samples = synthesize(asset, sample_rate, seed)
                write_pcm24_wav(path, samples, sample_rate, channels)
                candidate_sample_rate = sample_rate
                candidate_channels = channels
                candidate_duration = len(samples) / sample_rate
                engine_metadata: dict[str, Any] = {}
            elif asset["engine"] in STABLE_AUDIO_ENGINES:
                engine_metadata = generate_stable_audio_candidate(asset, seed, path)
                candidate_sample_rate = int(engine_metadata["sample_rate"])
                candidate_channels = str(engine_metadata["channels"])
                candidate_duration = float(engine_metadata["duration"])
            else:
                raise ValueError(f"unsupported engine: {asset['engine']}")
            candidates.append(
                GeneratedCandidate(
                    asset_id=asset["id"],
                    seed=seed,
                    path=path,
                    sample_rate=candidate_sample_rate,
                    channels=candidate_channels,
                    duration=candidate_duration,
                    engine_metadata=engine_metadata,
                )
            )

    return candidates
