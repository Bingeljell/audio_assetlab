"""Agent-discoverable generator selection guidance."""

from __future__ import annotations

from typing import Any

from audio_assetlab.manifest import (
    PRESETS,
    STABLE_AUDIO_MEDIUM_ENGINE,
    STABLE_AUDIO_MUSIC_ENGINE,
    STABLE_AUDIO_SFX_ENGINE,
)
from audio_assetlab.stable_audio_runtime import (
    MEDIUM_MODEL_ID,
    MODEL_ID,
    MUSIC_MODEL_ID,
    STABILITY_LICENSE,
    TEXT_ENCODER_LICENSE,
)

ENGINE_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "engine": "procedural",
        "model_id": None,
        "kinds": ["sfx", "music"],
        "best_for": (
            "Deterministic clean UI tones, short victory jingles, synthetic "
            "impacts and whooshes, and simple game loops."
        ),
        "avoid_for": (
            "Realistic prompt-driven sound design or richly arranged music."
        ),
        "max_duration_seconds": 600,
        "manifest_input": "preset plus optional preset-specific params",
        "prompt_guidance": None,
        "presets": sorted(PRESETS),
        "default_params": {},
        "runtime": "built in; no model weights",
        "setup": None,
        "licenses": [],
    },
    {
        "engine": STABLE_AUDIO_SFX_ENGINE,
        "model_id": MODEL_ID,
        "kinds": ["sfx"],
        "best_for": (
            "Prompt-driven non-tonal effects: crashes, impacts, whooshes, "
            "textures, ambience, and environmental sound."
        ),
        "avoid_for": (
            "Clean musical notes, UI chimes, or short tonal victory jingles."
        ),
        "max_duration_seconds": 120,
        "manifest_input": "prompt plus optional negative_prompt",
        "prompt_guidance": (
            "Describe one event, source material, impact or motion, acoustic "
            "character, recording perspective, and isolation. Put music, "
            "speech, ambience, or unwanted textures in negative_prompt."
        ),
        "presets": [],
        "default_params": {"steps": 8, "cfg": 1.0, "apg": 1.0},
        "runtime": "optional isolated Apple Silicon MLX runtime",
        "setup": "--download-sfx",
        "licenses": [STABILITY_LICENSE, TEXT_ENCODER_LICENSE],
    },
    {
        "engine": STABLE_AUDIO_MUSIC_ENGINE,
        "model_id": MUSIC_MODEL_ID,
        "kinds": ["music"],
        "best_for": (
            "Lightweight background music, game loops, and video music beds "
            "when the smaller model footprint matters."
        ),
        "avoid_for": (
            "Clean sub-two-second UI tones or the highest-quality musical result."
        ),
        "max_duration_seconds": 120,
        "manifest_input": "prompt plus optional negative_prompt",
        "prompt_guidance": (
            "Describe mood, instrumentation, tempo or energy, structure, "
            "intended use, and whether vocals are allowed. Request enough "
            "musical context before cropping a short delivery."
        ),
        "presets": [],
        "default_params": {"steps": 8, "cfg": 1.0, "apg": 1.0},
        "runtime": "optional isolated Apple Silicon MLX runtime",
        "setup": "--download-music",
        "licenses": [STABILITY_LICENSE, TEXT_ENCODER_LICENSE],
    },
    {
        "engine": STABLE_AUDIO_MEDIUM_ENGINE,
        "model_id": MEDIUM_MODEL_ID,
        "kinds": ["music"],
        "best_for": (
            "Preferred higher-quality music, celebratory reactions, game "
            "background tracks, and product-video music."
        ),
        "avoid_for": (
            "Deterministic UI tones or non-tonal sound effects; use procedural "
            "or Small-SFX instead."
        ),
        "max_duration_seconds": 380,
        "manifest_input": "prompt plus optional negative_prompt",
        "prompt_guidance": (
            "Describe mood, instrumentation, energy, structure, intended use, "
            "and timing behavior such as an immediate hook or no slow intro. "
            "State no vocals or speech when required."
        ),
        "presets": [],
        "default_params": {"steps": 8, "cfg": 1.0, "apg": 1.0},
        "runtime": "optional isolated Apple Silicon MLX runtime; larger weights",
        "setup": "--download-medium",
        "licenses": [STABILITY_LICENSE, TEXT_ENCODER_LICENSE],
    },
)


def engine_catalog_payload() -> dict[str, Any]:
    """Return the stable machine-readable engine selection contract."""
    return {
        "selection_mode": "explicit_manifest",
        "automatic_selection": False,
        "selection_field": "assets[].engine",
        "duration_behavior": (
            "duration validates the selected engine and controls generation; "
            "it never chooses an engine"
        ),
        "short_clip_workflow": (
            "For a short musical delivery, generate enough context, then put "
            "crop before fade in postprocess."
        ),
        "engines": list(ENGINE_CATALOG),
    }
