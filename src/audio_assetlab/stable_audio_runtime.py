"""Isolated Stable Audio 3 Small-SFX MLX runtime adapter."""

from __future__ import annotations

import os
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ENGINE = "stable-audio-3-small-sfx"
MODEL_ID = "stabilityai/stable-audio-3-small-sfx"
OPTIMIZED_MODEL_ID = "stabilityai/stable-audio-3-optimized"
SOURCE_URL = "https://github.com/Stability-AI/stable-audio-3.git"
SOURCE_REVISION = "124e8a799f57a1f665495ecb72e547d0a62867f1"
WEIGHTS_REVISION = "08c64b96b1e59942aade69759f60fb88c58c90c4"
STABILITY_LICENSE = "Stability AI Community License"
TEXT_ENCODER_LICENSE = "Gemma Terms of Use"
REQUIRED_WEIGHTS = (
    "models/mlx/t5gemma_f16.npz",
    "models/mlx/dit_sm-sfx_f16.npz",
    "models/mlx/same_s_decoder_f32.npz",
)


class StableAudioRuntimeError(RuntimeError):
    """Raised when the isolated model runtime is unavailable or fails."""


@dataclass(frozen=True)
class RuntimeStatus:
    """Installation status for the isolated Small-SFX runtime."""

    path: Path
    source_present: bool
    source_revision: str | None
    source_revision_matches: bool
    environment_present: bool
    missing_weights: tuple[str, ...]
    weights_revision: str | None

    @property
    def ready(self) -> bool:
        return (
            self.source_present
            and self.source_revision_matches
            and self.environment_present
            and not self.missing_weights
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "engine": ENGINE,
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
                "expected_revision": WEIGHTS_REVISION,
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


def _weight_revision(runtime_path: Path) -> str | None:
    revisions: set[str] = set()
    for relative_path in REQUIRED_WEIGHTS:
        path = runtime_path / relative_path
        if not path.exists():
            continue
        resolved_parts = path.resolve().parts
        if "snapshots" in resolved_parts:
            index = resolved_parts.index("snapshots")
            if index + 1 < len(resolved_parts):
                revisions.add(resolved_parts[index + 1])
    if len(revisions) == 1:
        return revisions.pop()
    return None


def inspect_runtime(runtime_path: Path | None = None) -> RuntimeStatus:
    """Inspect runtime source, environment, and weights without downloading."""
    path = (runtime_path or default_runtime_path()).resolve()
    revision = _source_revision(path)
    missing = tuple(
        relative_path
        for relative_path in REQUIRED_WEIGHTS
        if not (path / relative_path).exists()
    )
    return RuntimeStatus(
        path=path,
        source_present=(path / "scripts" / "sa3_mlx.py").is_file(),
        source_revision=revision,
        source_revision_matches=revision == SOURCE_REVISION,
        environment_present=(path / ".venv" / "bin" / "python").is_file(),
        missing_weights=missing,
        weights_revision=_weight_revision(path),
    )


def require_runtime(runtime_path: Path | None = None) -> RuntimeStatus:
    """Return a ready runtime or raise an actionable error without downloading."""
    status = inspect_runtime(runtime_path)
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
    detail = "; ".join(problems)
    raise StableAudioRuntimeError(
        f"{ENGINE} runtime is not ready at {status.path}: {detail}. "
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
    status = require_runtime(runtime_path)
    params = asset.get("params", {})
    command = [
        str(status.path / ".venv" / "bin" / "python"),
        str(status.path / "scripts" / "sa3_mlx.py"),
        "--dit",
        "sm-sfx",
        "--decoder",
        "same-s",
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
            f"{ENGINE} failed for seed {seed}: {detail}"
        ) from error

    if not output_path.is_file():
        raise StableAudioRuntimeError(
            f"{ENGINE} completed without creating {output_path}"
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
        "model_id": MODEL_ID,
        "optimized_model_id": OPTIMIZED_MODEL_ID,
        "stdout": result.stdout,
    }
