"""Load and validate Audio Asset Lab manifests."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
STABLE_AUDIO_SFX_ENGINE = "stable-audio-3-small-sfx"
STABLE_AUDIO_MUSIC_ENGINE = "stable-audio-3-small-music"
STABLE_AUDIO_MEDIUM_ENGINE = "stable-audio-3-medium"
STABLE_AUDIO_ENGINES = {
    STABLE_AUDIO_SFX_ENGINE,
    STABLE_AUDIO_MUSIC_ENGINE,
    STABLE_AUDIO_MEDIUM_ENGINE,
}
STABLE_AUDIO_KINDS = {
    STABLE_AUDIO_SFX_ENGINE: "sfx",
    STABLE_AUDIO_MUSIC_ENGINE: "music",
    STABLE_AUDIO_MEDIUM_ENGINE: "music",
}
STABLE_AUDIO_MAX_DURATIONS = {
    STABLE_AUDIO_SFX_ENGINE: 120,
    STABLE_AUDIO_MUSIC_ENGINE: 120,
    STABLE_AUDIO_MEDIUM_ENGINE: 380,
}
ENGINES = {"procedural", *STABLE_AUDIO_ENGINES}
ROOT_KEYS = {"version", "project", "defaults", "assets"}
DEFAULT_KEYS = {"sample_rate", "channels", "master_format", "exports"}
ASSET_KEYS = {
    "id",
    "kind",
    "engine",
    "preset",
    "duration",
    "seeds",
    "variants_to_keep",
    "params",
    "prompt",
    "negative_prompt",
    "license",
    "postprocess",
}
PRESETS = {
    "ball_impact",
    "beep",
    "error_buzz",
    "success",
    "victory_jingle",
    "whoosh",
    "game_loop",
}
PRESET_KINDS = {
    "ball_impact": "sfx",
    "beep": "sfx",
    "error_buzz": "sfx",
    "success": "sfx",
    "victory_jingle": "sfx",
    "whoosh": "sfx",
    "game_loop": "music",
}
PROCEDURAL_PRESET_MAX_DURATIONS = {
    "ball_impact": 10,
    "beep": 10,
    "error_buzz": 10,
    "success": 10,
    "victory_jingle": 10,
    "whoosh": 10,
    "game_loop": 600,
}
POSTPROCESS_KEYS = {
    "trim_silence": {"op", "threshold_db"},
    "crop": {"op", "start_seconds", "duration_seconds"},
    "fade": {"op", "in_ms", "out_ms"},
    "mono": {"op"},
    "peak_normalize": {"op", "peak_db"},
    "loop": {"op", "crossfade_ms"},
}
PARAM_KEYS = {
    "ball_impact": {"material", "intensity"},
    "beep": {"frequency_hz", "waveform"},
    "error_buzz": {"frequency_hz"},
    "success": {"frequency_hz"},
    "victory_jingle": {"root_note", "tone", "brightness"},
    "whoosh": {"brightness"},
    "game_loop": {"bpm", "root_note"},
}
STABLE_AUDIO_PARAM_KEYS = {"steps", "cfg", "apg"}


@dataclass(frozen=True)
class ValidationIssue:
    """A manifest problem at a dotted data path."""

    path: str
    message: str


class ManifestValidationError(ValueError):
    """Raised when a manifest cannot be loaded or validated."""

    def __init__(self, issues: list[ValidationIssue]):
        self.issues = issues
        super().__init__("; ".join(f"{issue.path}: {issue.message}" for issue in issues))


def _mapping(value: Any) -> bool:
    return isinstance(value, dict)


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _unknown_keys(
    value: dict[str, Any],
    allowed: set[str],
    path: str,
    issues: list[ValidationIssue],
) -> None:
    for key in sorted(set(value) - allowed):
        issues.append(ValidationIssue(f"{path}.{key}", "unknown field"))


def _validate_defaults(value: Any, issues: list[ValidationIssue]) -> None:
    path = "defaults"
    if not _mapping(value):
        issues.append(ValidationIssue(path, "must be an object"))
        return
    _unknown_keys(value, DEFAULT_KEYS, path, issues)

    sample_rate = value.get("sample_rate", 48000)
    if not isinstance(sample_rate, int) or isinstance(sample_rate, bool):
        issues.append(ValidationIssue(f"{path}.sample_rate", "must be an integer"))
    elif not 8000 <= sample_rate <= 192000:
        issues.append(
            ValidationIssue(f"{path}.sample_rate", "must be between 8000 and 192000")
        )

    if value.get("channels", "mono") not in {"mono", "stereo"}:
        issues.append(ValidationIssue(f"{path}.channels", "must be mono or stereo"))
    if value.get("master_format", "wav") != "wav":
        issues.append(ValidationIssue(f"{path}.master_format", "must be wav"))

    exports = value.get("exports", ["wav"])
    if not isinstance(exports, list) or not exports:
        issues.append(ValidationIssue(f"{path}.exports", "must be a non-empty list"))
    elif any(item not in {"wav", "ogg", "mp3"} for item in exports):
        issues.append(
            ValidationIssue(
                f"{path}.exports", "items must be chosen from wav, ogg, and mp3"
            )
        )
    elif len(exports) != len(set(exports)):
        issues.append(ValidationIssue(f"{path}.exports", "items must be unique"))


def _validate_postprocess(
    value: Any,
    path: str,
    duration: Any,
    issues: list[ValidationIssue],
) -> None:
    if not isinstance(value, list):
        issues.append(ValidationIssue(path, "must be a list"))
        return

    for index, operation in enumerate(value):
        op_path = f"{path}[{index}]"
        if not _mapping(operation):
            issues.append(ValidationIssue(op_path, "must be an object"))
            continue
        op = operation.get("op")
        if op not in POSTPROCESS_KEYS:
            supported = ", ".join(sorted(POSTPROCESS_KEYS))
            issues.append(
                ValidationIssue(f"{op_path}.op", f"must be one of: {supported}")
            )
            continue
        _unknown_keys(operation, POSTPROCESS_KEYS[op], op_path, issues)

        numeric_fields = {
            "threshold_db": (-120, 0),
            "start_seconds": (0, 600),
            "duration_seconds": (0, 600),
            "in_ms": (0, 60000),
            "out_ms": (0, 60000),
            "peak_db": (-60, 0),
            "crossfade_ms": (0, 60000),
        }
        for key, (minimum, maximum) in numeric_fields.items():
            if key not in operation:
                continue
            setting = operation[key]
            if not _number(setting):
                issues.append(ValidationIssue(f"{op_path}.{key}", "must be a number"))
            elif not minimum <= setting <= maximum:
                issues.append(
                    ValidationIssue(
                        f"{op_path}.{key}",
                        f"must be between {minimum} and {maximum}",
                    )
                )

        if op == "crop":
            for required in ("start_seconds", "duration_seconds"):
                if required not in operation:
                    issues.append(
                        ValidationIssue(f"{op_path}.{required}", "is required")
                    )
            start_seconds = operation.get("start_seconds")
            crop_duration = operation.get("duration_seconds")
            if _number(crop_duration) and crop_duration <= 0:
                issues.append(
                    ValidationIssue(
                        f"{op_path}.duration_seconds",
                        "must be greater than 0",
                    )
                )
            if (
                _number(start_seconds)
                and _number(crop_duration)
                and _number(duration)
                and start_seconds >= 0
                and crop_duration > 0
                and start_seconds + crop_duration > duration
            ):
                issues.append(
                    ValidationIssue(
                        f"{op_path}.duration_seconds",
                        "crop range must fit inside the generated duration",
                    )
                )

        if op == "loop" and _number(duration):
            crossfade_ms = operation.get("crossfade_ms", 0)
            if _number(crossfade_ms) and crossfade_ms >= duration * 1000:
                issues.append(
                    ValidationIssue(
                        f"{op_path}.crossfade_ms",
                        "must be shorter than the asset duration",
                    )
                )


def _validate_asset(
    asset: Any,
    index: int,
    seen_ids: set[str],
    issues: list[ValidationIssue],
) -> None:
    path = f"assets[{index}]"
    if not _mapping(asset):
        issues.append(ValidationIssue(path, "must be an object"))
        return
    _unknown_keys(asset, ASSET_KEYS, path, issues)

    for required in ("id", "kind", "engine", "duration", "seeds"):
        if required not in asset:
            issues.append(ValidationIssue(f"{path}.{required}", "is required"))

    asset_id = asset.get("id")
    if not isinstance(asset_id, str) or not IDENTIFIER.fullmatch(asset_id):
        issues.append(
            ValidationIssue(
                f"{path}.id",
                "must use lowercase letters, numbers, underscores, or hyphens",
            )
        )
    elif asset_id in seen_ids:
        issues.append(ValidationIssue(f"{path}.id", "must be unique"))
    else:
        seen_ids.add(asset_id)

    if asset.get("kind") not in {"sfx", "music"}:
        issues.append(ValidationIssue(f"{path}.kind", "must be sfx or music"))

    engine = asset.get("engine")
    if engine not in ENGINES:
        issues.append(
            ValidationIssue(
                f"{path}.engine",
                f"must be one of: {', '.join(sorted(ENGINES))}",
            )
        )

    preset = asset.get("preset")
    if engine == "procedural" and preset not in PRESETS:
        issues.append(
            ValidationIssue(
                f"{path}.preset",
                f"must be one of: {', '.join(sorted(PRESETS))}",
            )
        )
    elif engine == "procedural" and preset in PRESET_KINDS:
        required_kind = PRESET_KINDS[preset]
        if asset.get("kind") != required_kind:
            issues.append(
                ValidationIssue(
                    f"{path}.kind",
                    f"must be {required_kind} for procedural preset {preset}",
                )
            )
        if "prompt" in asset:
            issues.append(
                ValidationIssue(
                    f"{path}.prompt",
                    "is not supported by procedural presets",
                )
            )
        if "negative_prompt" in asset:
            issues.append(
                ValidationIssue(
                    f"{path}.negative_prompt",
                    "is not supported by procedural presets",
                )
            )
    elif engine in STABLE_AUDIO_ENGINES and "preset" in asset:
        issues.append(
            ValidationIssue(
                f"{path}.preset",
                f"is not supported by {engine}; use prompt instead",
            )
        )

    if engine in STABLE_AUDIO_ENGINES:
        required_kind = STABLE_AUDIO_KINDS[engine]
        if asset.get("kind") != required_kind:
            issues.append(
                ValidationIssue(
                    f"{path}.kind",
                    f"must be {required_kind} for {engine}",
                )
            )
        prompt = asset.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            issues.append(
                ValidationIssue(
                    f"{path}.prompt",
                    f"is required for {engine}",
                )
            )

    duration = asset.get("duration")
    if not _number(duration):
        issues.append(ValidationIssue(f"{path}.duration", "must be a number"))
    elif engine in STABLE_AUDIO_ENGINES:
        maximum = STABLE_AUDIO_MAX_DURATIONS[engine]
        if not 0 < duration <= maximum:
            issues.append(
                ValidationIssue(
                    f"{path}.duration",
                    f"must be greater than 0 and at most {maximum} for {engine}",
                )
            )
    elif engine not in STABLE_AUDIO_ENGINES and not 0 < duration <= 600:
        issues.append(
            ValidationIssue(f"{path}.duration", "must be greater than 0 and at most 600")
        )
    elif engine == "procedural" and preset in PROCEDURAL_PRESET_MAX_DURATIONS:
        maximum = PROCEDURAL_PRESET_MAX_DURATIONS[preset]
        if duration > maximum:
            issues.append(
                ValidationIssue(
                    f"{path}.duration",
                    f"must be at most {maximum} seconds for procedural preset {preset}",
                )
            )

    seeds = asset.get("seeds")
    if not isinstance(seeds, list) or not seeds:
        issues.append(ValidationIssue(f"{path}.seeds", "must be a non-empty list"))
        seed_count = 0
    else:
        seed_count = len(seeds)
        for seed_index, seed in enumerate(seeds):
            if not isinstance(seed, int) or isinstance(seed, bool):
                issues.append(
                    ValidationIssue(
                        f"{path}.seeds[{seed_index}]", "must be an integer"
                    )
                )

    variants = asset.get("variants_to_keep", 1)
    if not isinstance(variants, int) or isinstance(variants, bool):
        issues.append(ValidationIssue(f"{path}.variants_to_keep", "must be an integer"))
    elif variants < 1:
        issues.append(
            ValidationIssue(f"{path}.variants_to_keep", "must be at least 1")
        )
    elif seed_count and variants > seed_count:
        issues.append(
            ValidationIssue(
                f"{path}.variants_to_keep",
                "cannot exceed the number of seeds",
            )
        )

    if "params" in asset:
        params = asset["params"]
        params_path = f"{path}.params"
        if not _mapping(params):
            issues.append(ValidationIssue(params_path, "must be an object"))
        elif engine == "procedural" and preset in PARAM_KEYS:
            _unknown_keys(params, PARAM_KEYS[preset], params_path, issues)
            _validate_procedural_params(preset, params, params_path, issues)
        elif engine in STABLE_AUDIO_ENGINES:
            _unknown_keys(params, STABLE_AUDIO_PARAM_KEYS, params_path, issues)
            _validate_stable_audio_params(params, params_path, issues)
    for prompt_field in ("prompt", "negative_prompt"):
        if prompt_field in asset and not isinstance(asset[prompt_field], str):
            issues.append(ValidationIssue(f"{path}.{prompt_field}", "must be a string"))
    negative_prompt = asset.get("negative_prompt")
    params = asset.get("params", {})
    if (
        engine in STABLE_AUDIO_ENGINES
        and isinstance(negative_prompt, str)
        and _mapping(params)
        and params.get("cfg", 1.0) == 1.0
    ):
        issues.append(
            ValidationIssue(
                f"{path}.negative_prompt",
                "is ignored when params.cfg is 1.0; remove it or use cfg != 1.0 for a controlled comparison",
            )
        )
    if "license" in asset and (
        not isinstance(asset["license"], str) or not asset["license"].strip()
    ):
        issues.append(
            ValidationIssue(f"{path}.license", "must be a non-empty string")
        )
    if "postprocess" in asset:
        _validate_postprocess(
            asset["postprocess"], f"{path}.postprocess", duration, issues
        )


def _bounded_param(
    params: dict[str, Any],
    key: str,
    minimum: float,
    maximum: float,
    path: str,
    issues: list[ValidationIssue],
) -> None:
    if key not in params:
        return
    value = params[key]
    if not _number(value):
        issues.append(ValidationIssue(f"{path}.{key}", "must be a number"))
    elif not minimum <= value <= maximum:
        issues.append(
            ValidationIssue(
                f"{path}.{key}", f"must be between {minimum} and {maximum}"
            )
        )


def _validate_procedural_params(
    preset: str,
    params: dict[str, Any],
    path: str,
    issues: list[ValidationIssue],
) -> None:
    if preset == "ball_impact":
        if params.get("material", "wood") not in {"wood", "metal", "glass", "rubber"}:
            issues.append(
                ValidationIssue(
                    f"{path}.material", "must be wood, metal, glass, or rubber"
                )
            )
        _bounded_param(params, "intensity", 0, 1, path, issues)
    elif preset == "beep":
        if params.get("waveform", "sine") not in {"sine", "square", "triangle"}:
            issues.append(
                ValidationIssue(
                    f"{path}.waveform", "must be sine, square, or triangle"
                )
            )
        _bounded_param(params, "frequency_hz", 20, 20000, path, issues)
    elif preset in {"error_buzz", "success"}:
        _bounded_param(params, "frequency_hz", 20, 20000, path, issues)
    elif preset == "victory_jingle":
        tone = params.get("tone", "bell")
        if tone not in {"bell", "marimba", "arcade"}:
            issues.append(
                ValidationIssue(
                    f"{path}.tone", "must be bell, marimba, or arcade"
                )
            )
        root_note = params.get("root_note", "C5")
        if not isinstance(root_note, str) or not re.fullmatch(
            r"[A-G](?:#)?[0-8]", root_note
        ):
            issues.append(
                ValidationIssue(
                    f"{path}.root_note", "must be a note such as C5 or F#4"
                )
            )
        _bounded_param(params, "brightness", 0, 1, path, issues)
    elif preset == "whoosh":
        _bounded_param(params, "brightness", 0, 1, path, issues)
    elif preset == "game_loop":
        _bounded_param(params, "bpm", 40, 240, path, issues)
        root_note = params.get("root_note", "C4")
        if not isinstance(root_note, str) or not re.fullmatch(r"[A-G](?:#)?[0-8]", root_note):
            issues.append(
                ValidationIssue(
                    f"{path}.root_note", "must be a note such as C4 or F#3"
                )
            )


def _validate_stable_audio_params(
    params: dict[str, Any],
    path: str,
    issues: list[ValidationIssue],
) -> None:
    if "steps" in params:
        steps = params["steps"]
        if not isinstance(steps, int) or isinstance(steps, bool):
            issues.append(ValidationIssue(f"{path}.steps", "must be an integer"))
        elif not 1 <= steps <= 16:
            issues.append(
                ValidationIssue(f"{path}.steps", "must be between 1 and 16")
            )
    _bounded_param(params, "cfg", 0, 10, path, issues)
    _bounded_param(params, "apg", 0, 1, path, issues)


def validate_manifest(data: Any) -> dict[str, Any]:
    """Validate parsed manifest data and return it when valid."""
    issues: list[ValidationIssue] = []
    if not _mapping(data):
        raise ManifestValidationError(
            [ValidationIssue("$", "manifest root must be an object")]
        )

    _unknown_keys(data, ROOT_KEYS, "$", issues)
    for required in ("version", "project", "assets"):
        if required not in data:
            issues.append(ValidationIssue(required, "is required"))

    if data.get("version") != 1:
        issues.append(ValidationIssue("version", "must be 1"))

    project = data.get("project")
    if not isinstance(project, str) or not IDENTIFIER.fullmatch(project):
        issues.append(
            ValidationIssue(
                "project",
                "must use lowercase letters, numbers, underscores, or hyphens",
            )
        )

    if "defaults" in data:
        _validate_defaults(data["defaults"], issues)

    assets = data.get("assets")
    if not isinstance(assets, list) or not assets:
        issues.append(ValidationIssue("assets", "must be a non-empty list"))
    else:
        seen_ids: set[str] = set()
        for index, asset in enumerate(assets):
            _validate_asset(asset, index, seen_ids, issues)

    if issues:
        raise ManifestValidationError(issues)
    return data


def load_manifest(path: Path) -> dict[str, Any]:
    """Load and validate a YAML manifest from disk."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ManifestValidationError(
            [ValidationIssue("$", f"could not read file: {error}")]
        ) from error

    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        location = (
            f"line {mark.line + 1}, column {mark.column + 1}" if mark else "YAML"
        )
        problem = getattr(error, "problem", None) or str(error)
        raise ManifestValidationError(
            [ValidationIssue("$", f"{location}: {problem}")]
        ) from error

    return validate_manifest(data)
