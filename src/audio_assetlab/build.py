"""End-to-end build orchestration."""

from __future__ import annotations

import shutil
import subprocess
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audio_assetlab.audio import read_pcm_wav, write_interleaved_pcm24_wav
from audio_assetlab.generate import generate_candidates
from audio_assetlab.processing import AudioBuffer, apply_postprocess
from audio_assetlab.provenance import write_provenance


@dataclass(frozen=True)
class BuiltAsset:
    """One selected, processed, exported asset variant."""

    asset_id: str
    seed: int
    variant: int
    master_path: Path
    export_paths: tuple[Path, ...]
    provenance_path: Path


class BuildOutputExistsError(FileExistsError):
    """Raised when a build would replace output without explicit permission."""


class ExportToolError(RuntimeError):
    """Raised when FFmpeg is unavailable or fails."""


def find_ffmpeg() -> str:
    """Resolve the FFmpeg executable, preferring the documented Homebrew path."""
    documented = Path("/opt/homebrew/bin/ffmpeg")
    if documented.is_file():
        return str(documented)
    resolved = shutil.which("ffmpeg")
    if resolved:
        return resolved
    raise ExportToolError("FFmpeg was not found; install it before exporting OGG or MP3")


def _available_encoders(ffmpeg: str) -> set[str]:
    try:
        result = subprocess.run(
            [ffmpeg, "-hide_banner", "-encoders"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise ExportToolError(f"could not inspect FFmpeg encoders: {error}") from error
    encoders = set()
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[0].startswith("A"):
            encoders.add(fields[1])
    return encoders


def _codec_args(
    export_format: str,
    encoders: set[str],
) -> list[str]:
    if export_format == "wav":
        return []
    if export_format == "ogg":
        if "libvorbis" in encoders:
            return ["-codec:a", "libvorbis", "-q:a", "5"]
        if "libopus" in encoders:
            return ["-codec:a", "libopus", "-b:a", "128k"]
        if "opus" in encoders:
            return ["-codec:a", "opus", "-strict", "experimental", "-b:a", "128k"]
        raise ExportToolError(
            "requested OGG export, but FFmpeg has no Vorbis or Opus encoder"
        )
    if export_format == "mp3":
        if "libmp3lame" in encoders:
            return ["-codec:a", "libmp3lame", "-b:a", "192k"]
        raise ExportToolError(
            "requested MP3 export, but FFmpeg has no libmp3lame encoder"
        )
    raise ExportToolError(f"unsupported export format: {export_format}")


def _export_master(
    master_path: Path,
    export_path: Path,
    ffmpeg: str,
    encoders: set[str],
) -> None:
    export_path.parent.mkdir(parents=True, exist_ok=True)
    if export_path.suffix == ".wav":
        shutil.copy2(master_path, export_path)
        return

    codec_args = _codec_args(export_path.suffix.removeprefix("."), encoders)
    try:
        subprocess.run(
            [
                ffmpeg,
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-i",
                str(master_path),
                *codec_args,
                str(export_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip() or str(error)
        raise ExportToolError(f"FFmpeg export failed for {export_path}: {detail}") from error


def _read_candidate_for_mastering(
    candidate_path: Path,
    *,
    candidate_sample_rate: int,
    candidate_channels: str,
    target_sample_rate: int,
    target_channels: str,
    ffmpeg: str,
) -> tuple[list[float], int, int]:
    target_channel_count = 1 if target_channels == "mono" else 2
    if (
        candidate_sample_rate == target_sample_rate
        and candidate_channels == target_channels
    ):
        return read_pcm_wav(candidate_path)

    try:
        result = subprocess.run(
            [
                ffmpeg,
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(candidate_path),
                "-f",
                "f32le",
                "-codec:a",
                "pcm_f32le",
                "-ar",
                str(target_sample_rate),
                "-ac",
                str(target_channel_count),
                "-",
            ],
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode(errors="replace").strip() or str(error)
        raise ExportToolError(
            f"FFmpeg mastering conversion failed for {candidate_path}: {detail}"
        ) from error

    samples = array("f")
    samples.frombytes(result.stdout)
    return list(samples), target_sample_rate, target_channel_count


def _paths_for_build(
    manifest: dict[str, Any],
    workspace: Path,
    target: Path | None,
) -> list[Path]:
    defaults = manifest.get("defaults", {})
    formats = defaults.get("exports", ["wav"])
    project = manifest["project"]
    planned: list[Path] = []
    for asset in manifest["assets"]:
        for variant in range(1, asset.get("variants_to_keep", 1) + 1):
            stem = f"{asset['id']}__v{variant:02d}"
            planned.append(
                workspace / "library" / "masters" / project / asset["id"] / f"{stem}.wav"
            )
            planned.append(
                workspace
                / "library"
                / "provenance"
                / project
                / asset["id"]
                / f"{stem}.json"
            )
            for export_format in formats:
                relative = Path(project) / asset["id"] / f"{stem}.{export_format}"
                planned.append(workspace / "exports" / relative)
                if target:
                    planned.append(target / relative)
    for asset in manifest["assets"]:
        for seed in asset["seeds"]:
            planned.append(
                workspace
                / "library"
                / "candidates"
                / project
                / asset["id"]
                / f"{asset['id']}__seed-{seed}.wav"
            )
    return planned


def build_manifest(
    manifest: dict[str, Any],
    manifest_path: Path,
    workspace: Path,
    *,
    target: Path | None = None,
    force: bool = False,
) -> list[BuiltAsset]:
    """Generate, process, export, and record selected manifest variants."""
    planned_paths = _paths_for_build(manifest, workspace, target)
    if not force:
        existing = [path for path in planned_paths if path.exists()]
        if existing:
            paths = "\n".join(f"  {path}" for path in existing)
            raise BuildOutputExistsError(
                f"build would overwrite existing files:\n{paths}\n"
                "pass --force to replace them explicitly"
            )

    defaults = manifest.get("defaults", {})
    export_formats = defaults.get("exports", ["wav"])
    target_sample_rate = int(defaults.get("sample_rate", 48000))
    target_channels = str(defaults.get("channels", "mono"))
    project = manifest["project"]
    ffmpeg = find_ffmpeg()
    encoders = _available_encoders(ffmpeg)
    # Resolve every requested codec before candidate generation or file writes.
    for export_format in export_formats:
        _codec_args(export_format, encoders)

    candidate_root = workspace / "library" / "candidates"
    generated = generate_candidates(manifest, candidate_root, force=force)
    candidates_by_key = {
        (candidate.asset_id, candidate.seed): candidate for candidate in generated
    }
    built: list[BuiltAsset] = []

    for asset in manifest["assets"]:
        selected_seeds = asset["seeds"][: asset.get("variants_to_keep", 1)]
        for variant, seed in enumerate(selected_seeds, start=1):
            candidate = candidates_by_key[(asset["id"], seed)]
            samples, sample_rate, channels = _read_candidate_for_mastering(
                candidate.path,
                candidate_sample_rate=candidate.sample_rate,
                candidate_channels=candidate.channels,
                target_sample_rate=target_sample_rate,
                target_channels=target_channels,
                ffmpeg=ffmpeg,
            )
            processed = apply_postprocess(
                AudioBuffer(samples, sample_rate, channels),
                asset.get("postprocess", []),
            )
            stem = f"{asset['id']}__v{variant:02d}"
            master_path = (
                workspace
                / "library"
                / "masters"
                / project
                / asset["id"]
                / f"{stem}.wav"
            )
            write_interleaved_pcm24_wav(
                master_path,
                processed.samples,
                processed.sample_rate,
                processed.channels,
            )

            export_paths = []
            for export_format in export_formats:
                export_path = (
                    workspace
                    / "exports"
                    / project
                    / asset["id"]
                    / f"{stem}.{export_format}"
                )
                _export_master(master_path, export_path, ffmpeg, encoders)
                export_paths.append(export_path)
                if target:
                    target_path = (
                        target / project / asset["id"] / f"{stem}.{export_format}"
                    )
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(export_path, target_path)

            provenance_path = (
                workspace
                / "library"
                / "provenance"
                / project
                / asset["id"]
                / f"{stem}.json"
            )
            write_provenance(
                provenance_path,
                manifest_path=manifest_path,
                asset=asset,
                seed=seed,
                variant=variant,
                candidate_path=candidate.path,
                master_path=master_path,
                export_paths=export_paths,
                sample_rate=processed.sample_rate,
                channels=processed.channels,
                actual_duration=processed.duration,
                ffmpeg=ffmpeg,
                engine_metadata=candidate.engine_metadata,
            )
            built.append(
                BuiltAsset(
                    asset_id=asset["id"],
                    seed=seed,
                    variant=variant,
                    master_path=master_path,
                    export_paths=tuple(export_paths),
                    provenance_path=provenance_path,
                )
            )
    return built
