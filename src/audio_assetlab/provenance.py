"""Provenance records for generated audio assets."""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from audio_assetlab import __version__
from audio_assetlab.stable_audio_runtime import (
    ENGINE_CONFIGS as STABLE_AUDIO_ENGINES,
    OPTIMIZED_MODEL_ID,
    STABILITY_LICENSE,
    TEXT_ENCODER_LICENSE,
)


def sha256_file(path: Path) -> str:
    """Calculate a file's SHA-256 digest."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ffmpeg_version(ffmpeg: str) -> str | None:
    """Return FFmpeg's first version line when available."""
    try:
        result = subprocess.run(
            [ffmpeg, "-version"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.splitlines()[0] if result.stdout else None


def portable_path(path: Path) -> str:
    """Prefer a current-workspace-relative path while preserving external paths."""
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(resolved)


def write_provenance(
    path: Path,
    *,
    manifest_path: Path,
    asset: dict[str, Any],
    seed: int,
    variant: int,
    candidate_path: Path,
    master_path: Path,
    export_paths: list[Path],
    sample_rate: int,
    channels: int,
    actual_duration: float,
    ffmpeg: str,
    engine_metadata: dict[str, Any] | None = None,
) -> None:
    """Write one JSON provenance record."""
    engine_metadata = engine_metadata or {}
    is_stable_audio = asset["engine"] in STABLE_AUDIO_ENGINES
    stable_audio_model = (
        STABLE_AUDIO_ENGINES[asset["engine"]].model_id
        if is_stable_audio
        else None
    )
    generator = {
        "engine": asset["engine"],
        "preset": asset.get("preset"),
        "audio_assetlab_version": __version__,
        "model": (
            engine_metadata.get("model_id", stable_audio_model)
            if is_stable_audio
            else None
        ),
        "optimized_model": OPTIMIZED_MODEL_ID if is_stable_audio else None,
        "model_revision": (
            engine_metadata.get("weights_revision") if is_stable_audio else None
        ),
        "text_encoder_revision": (
            engine_metadata.get("text_encoder_weights_revision")
            if is_stable_audio
            else None
        ),
        "runtime_source_revision": (
            engine_metadata.get("source_revision") if is_stable_audio else None
        ),
    }
    licenses = {
        "code": "NOASSERTION",
        "model": STABILITY_LICENSE if is_stable_audio else "not applicable",
        "text_encoder": TEXT_ENCODER_LICENSE if is_stable_audio else "not applicable",
        "asset": asset.get("license", "NOASSERTION"),
    }
    record = {
        "schema_version": 1,
        "asset_id": asset["id"],
        "kind": asset["kind"],
        "variant": variant,
        "generator": generator,
        "generation": {
            "prompt": asset.get("prompt"),
            "negative_prompt": asset.get("negative_prompt"),
            "seed": seed,
            "requested_duration_seconds": asset["duration"],
            "actual_duration_seconds": round(actual_duration, 9),
            "generated_at": datetime.now(UTC).isoformat(),
            "parameters": asset.get("params", {}),
        },
        "postprocess": asset.get("postprocess", []),
        "audio": {
            "sample_rate": sample_rate,
            "channels": channels,
            "master_encoding": "24-bit PCM WAV",
        },
        "source": {
            "manifest_path": portable_path(manifest_path),
            "manifest_sha256": sha256_file(manifest_path),
            "candidate_path": portable_path(candidate_path),
            "candidate_sha256": sha256_file(candidate_path),
        },
        "outputs": {
            "master": {
                "path": portable_path(master_path),
                "sha256": sha256_file(master_path),
            },
            "exports": [
                {
                    "path": portable_path(export_path),
                    "sha256": sha256_file(export_path),
                }
                for export_path in export_paths
            ],
        },
        "licenses": licenses,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "ffmpeg": ffmpeg_version(ffmpeg),
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
