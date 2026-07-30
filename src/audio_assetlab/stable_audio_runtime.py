"""Isolated Stable Audio 3 MLX runtime adapter."""

from __future__ import annotations

import os
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audio_assetlab.manifest import (
    STABLE_AUDIO_MEDIUM_ENGINE,
    STABLE_AUDIO_MUSIC_ENGINE,
    STABLE_AUDIO_SFX_ENGINE,
)

ENGINE = STABLE_AUDIO_SFX_ENGINE
MODEL_ID = "stabilityai/stable-audio-3-small-sfx"
MUSIC_MODEL_ID = "stabilityai/stable-audio-3-small-music"
MEDIUM_MODEL_ID = "stabilityai/stable-audio-3-medium"
OPTIMIZED_MODEL_ID = "stabilityai/stable-audio-3-optimized"
SOURCE_URL = "https://github.com/Stability-AI/stable-audio-3.git"
SOURCE_REVISION = "124e8a799f57a1f665495ecb72e547d0a62867f1"
WEIGHTS_REVISION = "08c64b96b1e59942aade69759f60fb88c58c90c4"
MEDIUM_WEIGHTS_REVISION = "06debc30bee4d94aa6a93e5f100d73245c02e5b0"
TEXT_ENCODER_WEIGHTS_REVISION = WEIGHTS_REVISION
STABILITY_LICENSE = "Stability AI Community License"
TEXT_ENCODER_LICENSE = "Gemma Terms of Use"
TEXT_ENCODER_WEIGHTS = ("models/mlx/t5gemma_f16.npz",)


@dataclass(frozen=True)
class EngineConfig:
    """Pinned model and runtime arguments for one Stable Audio engine."""

    engine: str
    model_id: str
    dit: str
    decoder: str
    diffusion_weight: str
    decoder_weight: str
    weights_revision: str

    @property
    def required_weights(self) -> tuple[str, ...]:
        return (
            *TEXT_ENCODER_WEIGHTS,
            self.decoder_weight,
            self.diffusion_weight,
        )

    @property
    def model_weights(self) -> tuple[str, ...]:
        return (self.decoder_weight, self.diffusion_weight)


ENGINE_CONFIGS = {
    STABLE_AUDIO_SFX_ENGINE: EngineConfig(
        engine=STABLE_AUDIO_SFX_ENGINE,
        model_id=MODEL_ID,
        dit="sm-sfx",
        decoder="same-s",
        diffusion_weight="models/mlx/dit_sm-sfx_f16.npz",
        decoder_weight="models/mlx/same_s_decoder_f32.npz",
        weights_revision=WEIGHTS_REVISION,
    ),
    STABLE_AUDIO_MUSIC_ENGINE: EngineConfig(
        engine=STABLE_AUDIO_MUSIC_ENGINE,
        model_id=MUSIC_MODEL_ID,
        dit="sm-music",
        decoder="same-s",
        diffusion_weight="models/mlx/dit_sm-music_f16.npz",
        decoder_weight="models/mlx/same_s_decoder_f32.npz",
        weights_revision=WEIGHTS_REVISION,
    ),
    STABLE_AUDIO_MEDIUM_ENGINE: EngineConfig(
        engine=STABLE_AUDIO_MEDIUM_ENGINE,
        model_id=MEDIUM_MODEL_ID,
        dit="medium",
        decoder="same-l",
        diffusion_weight="models/mlx/dit_medium_f16.npz",
        decoder_weight="models/mlx/same_l_decoder_f32.npz",
        weights_revision=MEDIUM_WEIGHTS_REVISION,
    ),
}
REQUIRED_WEIGHTS = ENGINE_CONFIGS[STABLE_AUDIO_SFX_ENGINE].required_weights


class StableAudioRuntimeError(RuntimeError):
    """Raised when the isolated model runtime is unavailable or fails."""


@dataclass(frozen=True)
class RuntimeStatus:
    """Installation status for one engine in the isolated Stable Audio runtime."""

    engine: str
    path: Path
    source_present: bool
    source_revision: str | None
    source_revision_matches: bool
    environment_present: bool
    missing_weights: tuple[str, ...]
    weights_revision: str | None
    expected_weights_revision: str
    text_encoder_weights_revision: str | None

    @property
    def ready(self) -> bool:
        return (
            self.source_present
            and self.source_revision_matches
            and self.environment_present
            and not self.missing_weights
            and self.weights_revision == self.expected_weights_revision
            and self.text_encoder_weights_revision
            == TEXT_ENCODER_WEIGHTS_REVISION
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "engine": self.engine,
            "ready": self.ready,
            "runtime_path": str(self.path),
            "source": {
                "present": self.source_present,
                "revision": self.source_revision,
                "expected_revision": SOURCE_REVISION,
                "matches": self.source_revision_matches,
            },
            "environment_present": self.environment_present,
            "weights": {
                "model_id": OPTIMIZED_MODEL_ID,
                "revision": self.weights_revision,
                "expected_revision": self.expected_weights_revision,
                "matches": self.weights_revision
                == self.expected_weights_revision,
                "text_encoder_revision": self.text_encoder_weights_revision,
                "expected_text_encoder_revision": TEXT_ENCODER_WEIGHTS_REVISION,
                "text_encoder_matches": self.text_encoder_weights_revision
                == TEXT_ENCODER_WEIGHTS_REVISION,
                "missing": list(self.missing_weights),
            },
            "licenses": {
                "model": STABILITY_LICENSE,
                "text_encoder": TEXT_ENCODER_LICENSE,
            },
        }


def default_runtime_path() -> Path:
    """Resolve the configured or repository-local MLX runtime directory."""
    configured = os.environ.get("AUDIO_ASSETLAB_STABLE_AUDIO_RUNTIME")
    if configured:
        return Path(configured).expanduser()
    repository_root = Path(__file__).resolve().parents[2]
    return repository_root / ".runtimes" / "stable-audio-3" / "optimized" / "mlx"


def _source_revision(runtime_path: Path) -> str | None:
    checkout = runtime_path.parents[1]
    if not (checkout / ".git").exists():
        return None
    result = subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def _weight_revision(
    runtime_path: Path,
    required_weights: tuple[str, ...],
) -> str | None:
    revisions: set[str] = set()
    for relative_path in required_weights:
        path = runtime_path / relative_path
        if not path.exists():
            continue
        candidate_parts = path.readlink().parts if path.is_symlink() else path.parts
        if "snapshots" not in candidate_parts:
            candidate_parts = path.resolve().parts
        if "snapshots" in candidate_parts:
            index = candidate_parts.index("snapshots")
            if index + 1 < len(candidate_parts):
                revisions.add(candidate_parts[index + 1])
    if len(revisions) == 1:
        return revisions.pop()
    return None


def inspect_runtime(
    runtime_path: Path | None = None,
    *,
    engine: str = STABLE_AUDIO_SFX_ENGINE,
) -> RuntimeStatus:
    """Inspect runtime source, environment, and weights without downloading."""
    try:
        config = ENGINE_CONFIGS[engine]
    except KeyError as error:
        raise ValueError(f"unsupported Stable Audio engine: {engine}") from error
    path = (runtime_path or default_runtime_path()).resolve()
    revision = _source_revision(path)
    missing = tuple(
        relative_path
        for relative_path in config.required_weights
        if not (path / relative_path).exists()
    )
    return RuntimeStatus(
        engine=engine,
        path=path,
        source_present=(path / "scripts" / "sa3_mlx.py").is_file(),
        source_revision=revision,
        source_revision_matches=revision == SOURCE_REVISION,
        environment_present=(path / ".venv" / "bin" / "python").is_file(),
        missing_weights=missing,
        weights_revision=_weight_revision(path, config.model_weights),
        expected_weights_revision=config.weights_revision,
        text_encoder_weights_revision=_weight_revision(
            path,
            TEXT_ENCODER_WEIGHTS,
        ),
    )


def require_runtime(
    runtime_path: Path | None = None,
    *,
    engine: str = STABLE_AUDIO_SFX_ENGINE,
) -> RuntimeStatus:
    """Return a ready runtime or raise an actionable error without downloading."""
    status = inspect_runtime(runtime_path, engine=engine)
    if status.ready:
        return status
    problems = []
    if not status.source_present:
        problems.append("official source is missing")
    elif not status.source_revision_matches:
        problems.append(
            f"source revision is {status.source_revision or 'unknown'}; "
            f"expected {SOURCE_REVISION}"
        )
    if not status.environment_present:
        problems.append("isolated Python environment is missing")
    if status.missing_weights:
        problems.append(f"{len(status.missing_weights)} required weight files are missing")
    if (
        status.weights_revision
        and status.weights_revision != status.expected_weights_revision
    ):
        problems.append(
            f"model weights revision is {status.weights_revision}; "
            f"expected {status.expected_weights_revision}"
        )
    if (
        status.text_encoder_weights_revision
        and status.text_encoder_weights_revision
        != TEXT_ENCODER_WEIGHTS_REVISION
    ):
        problems.append(
            "text encoder weights revision is "
            f"{status.text_encoder_weights_revision}; "
            f"expected {TEXT_ENCODER_WEIGHTS_REVISION}"
        )
    detail = "; ".join(problems)
    raise StableAudioRuntimeError(
        f"{engine} runtime is not ready at {status.path}: {detail}. "
        "Run scripts/setup-stable-audio-mlx after reviewing the licenses."
    )


def generate_candidate(
    asset: dict[str, Any],
    seed: int,
    output_path: Path,
    *,
    runtime_path: Path | None = None,
) -> dict[str, Any]:
    """Generate one candidate through the official one-shot MLX subprocess."""
    engine = asset["engine"]
    try:
        config = ENGINE_CONFIGS[engine]
    except KeyError as error:
        raise StableAudioRuntimeError(
            f"unsupported Stable Audio engine: {engine}"
        ) from error
    status = require_runtime(runtime_path, engine=engine)
    params = asset.get("params", {})
    command = [
        str(status.path / ".venv" / "bin" / "python"),
        str(status.path / "scripts" / "sa3_mlx.py"),
        "--dit",
        config.dit,
        "--decoder",
        config.decoder,
        "--prompt",
        asset["prompt"],
        "--seconds",
        str(asset["duration"]),
        "--steps",
        str(params.get("steps", 8)),
        "--seed",
        str(seed),
        "--cfg",
        str(params.get("cfg", 1.0)),
        "--apg",
        str(params.get("apg", 1.0)),
        "--out",
        str(output_path.resolve()),
        "--free-models",
    ]
    if asset.get("negative_prompt"):
        command.extend(["--negative-prompt", asset["negative_prompt"]])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment["HF_HUB_OFFLINE"] = "1"
    environment["HF_HUB_DISABLE_TELEMETRY"] = "1"
    try:
        result = subprocess.run(
            command,
            cwd=status.path,
            env=environment,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip() or error.stdout.strip() or str(error)
        raise StableAudioRuntimeError(
            f"{engine} failed for seed {seed}: {detail}"
        ) from error

    if not output_path.is_file():
        raise StableAudioRuntimeError(
            f"{engine} completed without creating {output_path}"
        )
    with wave.open(str(output_path), "rb") as source:
        sample_rate = source.getframerate()
        channels = source.getnchannels()
        duration = source.getnframes() / sample_rate

    return {
        "sample_rate": sample_rate,
        "channels": "mono" if channels == 1 else "stereo",
        "duration": duration,
        "source_revision": status.source_revision,
        "weights_revision": status.weights_revision,
        "text_encoder_weights_revision": status.text_encoder_weights_revision,
        "model_id": config.model_id,
        "optimized_model_id": OPTIMIZED_MODEL_ID,
        "stdout": result.stdout,
    }
