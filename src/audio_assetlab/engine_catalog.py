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

ROUTING_GUIDE: tuple[dict[str, Any], ...] = (
    {
        "audio_type": "short_tonal_sfx",
        "label": "short tonal SFX",
        "examples": ["UI confirmation", "clean chime", "victory jingle"],
        "supported": True,
        "manifest_route": {
            "kind": "sfx",
            "engine": "procedural",
            "preset": "victory_jingle",
        },
        "reason": "Deterministic synthesis is reliable for clean musical notes.",
    },
    {
        "audio_type": "short_non_tonal_sfx",
        "label": "short non-tonal SFX",
        "examples": ["impact", "crash", "whoosh", "click", "transition"],
        "supported": True,
        "manifest_route": {
            "kind": "sfx",
            "engine": STABLE_AUDIO_SFX_ENGINE,
            "input": "prompt",
        },
        "reason": "Small-SFX is the prompt-driven sound-design model.",
    },
    {
        "audio_type": "long_sfx_ambience_or_texture",
        "label": "long SFX, ambience, or texture",
        "examples": ["rain ambience", "machine texture", "environmental bed"],
        "supported": True,
        "manifest_route": {
            "kind": "sfx",
            "engine": STABLE_AUDIO_SFX_ENGINE,
            "input": "prompt",
        },
        "reason": "SFX duration does not change the engine; sound character does.",
    },
    {
        "audio_type": "simple_deterministic_music_loop",
        "label": "simple deterministic music loop",
        "examples": ["basic synthesized game loop"],
        "supported": True,
        "manifest_route": {
            "kind": "music",
            "engine": "procedural",
            "preset": "game_loop",
        },
        "reason": "The built-in loop is reproducible and needs no model.",
    },
    {
        "audio_type": "lightweight_music",
        "label": "lightweight music",
        "examples": ["background music", "video bed", "game music"],
        "supported": True,
        "manifest_route": {
            "kind": "music",
            "engine": STABLE_AUDIO_MUSIC_ENGINE,
            "input": "prompt",
        },
        "reason": "Small-Music trades some quality for a smaller model footprint.",
    },
    {
        "audio_type": "quality_music_or_musical_reaction",
        "label": "quality music or musical reaction",
        "examples": ["celebration", "victory reaction", "ad music", "rich music bed"],
        "supported": True,
        "manifest_route": {
            "kind": "music",
            "engine": STABLE_AUDIO_MEDIUM_ENGINE,
            "input": "prompt",
        },
        "reason": "Medium is the preferred model-backed quality route.",
    },
    {
        "audio_type": "speech_or_voice",
        "label": "speech or voice",
        "examples": ["narration", "dialogue", "voice-over"],
        "supported": False,
        "manifest_route": None,
        "reason": "No speech or text-to-speech engine is currently integrated.",
    },
    {
        "audio_type": "external_audio_import",
        "label": "external audio import",
        "examples": ["licensed track", "browser-generated file", "recording"],
        "supported": False,
        "manifest_route": None,
        "reason": "An import engine is planned but not currently implemented.",
    },
    {
        "audio_type": "audio_to_audio_or_inpainting",
        "label": "audio-to-audio or inpainting",
        "examples": ["remix", "extend existing audio", "replace a region"],
        "supported": False,
        "manifest_route": None,
        "reason": "The current model adapters support text-to-audio only.",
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
        "supported_manifest_kinds": ["sfx", "music"],
        "routes": list(ROUTING_GUIDE),
        "engines": list(ENGINE_CATALOG),
    }
