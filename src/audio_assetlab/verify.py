"""Verification of built audio and provenance."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audio_assetlab.audio import peak, read_pcm_wav
from audio_assetlab.provenance import sha256_file


@dataclass(frozen=True)
class VerificationIssue:
    """A verification failure associated with an output path."""

    path: str
    message: str


def _probe_export(path: Path, ffprobe: str) -> dict[str, Any]:
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "stream=codec_name,sample_rate,channels:format=duration",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def verify_workspace(
    manifest: dict[str, Any],
    workspace: Path,
    *,
    ffprobe: str = "/opt/homebrew/bin/ffprobe",
) -> list[VerificationIssue]:
    """Verify expected masters, exports, and provenance for a manifest."""
    issues: list[VerificationIssue] = []
    defaults = manifest.get("defaults", {})
    expected_rate = int(defaults.get("sample_rate", 48000))
    export_formats = defaults.get("exports", ["wav"])
    project = manifest["project"]

    for asset in manifest["assets"]:
        selected_seeds = asset["seeds"][: asset.get("variants_to_keep", 1)]
        for variant, seed in enumerate(selected_seeds, start=1):
            stem = f"{asset['id']}__v{variant:02d}"
            master = (
                workspace
                / "library"
                / "masters"
                / project
                / asset["id"]
                / f"{stem}.wav"
            )
            provenance = (
                workspace
                / "library"
                / "provenance"
                / project
                / asset["id"]
                / f"{stem}.json"
            )
            export_paths = [
                workspace
                / "exports"
                / project
                / asset["id"]
                / f"{stem}.{export_format}"
                for export_format in export_formats
            ]

            if not master.is_file():
                issues.append(VerificationIssue(str(master), "master is missing"))
                continue
            try:
                samples, sample_rate, channels = read_pcm_wav(master)
            except (OSError, ValueError) as error:
                issues.append(
                    VerificationIssue(str(master), f"master is unreadable: {error}")
                )
                continue
            frame_count = len(samples) // channels
            duration = frame_count / sample_rate
            if sample_rate != expected_rate:
                issues.append(
                    VerificationIssue(
                        str(master),
                        f"sample rate is {sample_rate}; expected {expected_rate}",
                    )
                )
            if duration <= 0:
                issues.append(VerificationIssue(str(master), "duration must be positive"))
            if duration > float(asset["duration"]) + 1 / sample_rate:
                issues.append(
                    VerificationIssue(
                        str(master),
                        f"duration {duration:.6f}s exceeds requested duration",
                    )
                )
            master_peak = peak(samples)
            if master_peak == 0:
                issues.append(VerificationIssue(str(master), "audio is silent"))
            if master_peak >= 1.0:
                issues.append(
                    VerificationIssue(str(master), "audio reaches or exceeds full scale")
                )

            for export_path in export_paths:
                if not export_path.is_file():
                    issues.append(
                        VerificationIssue(str(export_path), "export is missing")
                    )
                    continue
                if export_path.stat().st_size == 0:
                    issues.append(
                        VerificationIssue(str(export_path), "export is empty")
                    )
                    continue
                try:
                    probe = _probe_export(export_path, ffprobe)
                    streams = probe.get("streams", [])
                    export_duration = float(probe.get("format", {}).get("duration", 0))
                    if not streams:
                        raise ValueError("no audio stream")
                    if export_duration <= 0:
                        raise ValueError("duration is not positive")
                except (
                    OSError,
                    ValueError,
                    json.JSONDecodeError,
                    subprocess.CalledProcessError,
                ) as error:
                    issues.append(
                        VerificationIssue(
                            str(export_path), f"export is unreadable: {error}"
                        )
                    )

            if not provenance.is_file():
                issues.append(
                    VerificationIssue(str(provenance), "provenance is missing")
                )
                continue
            try:
                record = json.loads(provenance.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                issues.append(
                    VerificationIssue(
                        str(provenance), f"provenance is unreadable: {error}"
                    )
                )
                continue

            expected_fields = {
                "asset_id": asset["id"],
                "variant": variant,
            }
            for key, expected in expected_fields.items():
                if record.get(key) != expected:
                    issues.append(
                        VerificationIssue(
                            str(provenance),
                            f"{key} is {record.get(key)!r}; expected {expected!r}",
                        )
                    )
            if record.get("generation", {}).get("seed") != seed:
                issues.append(
                    VerificationIssue(str(provenance), f"seed does not match {seed}")
                )
            recorded_master_hash = (
                record.get("outputs", {}).get("master", {}).get("sha256")
            )
            if recorded_master_hash != sha256_file(master):
                issues.append(
                    VerificationIssue(
                        str(provenance), "recorded master hash does not match"
                    )
                )
            recorded_exports = record.get("outputs", {}).get("exports", [])
            recorded_by_path = {
                Path(item.get("path", "")).name: item.get("sha256")
                for item in recorded_exports
            }
            for export_path in export_paths:
                if export_path.is_file() and recorded_by_path.get(
                    export_path.name
                ) != sha256_file(export_path):
                    issues.append(
                        VerificationIssue(
                            str(provenance),
                            f"recorded hash does not match {export_path.name}",
                        )
                    )
    return issues
