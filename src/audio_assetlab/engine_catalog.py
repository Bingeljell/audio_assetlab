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

AGENT_RULES: dict[str, str] = {
    "music_track": (
        "For a song, score, background track, game track, or video music bed, "
        "use kind=music with stable-audio-3-medium and a prompt. Never assemble "
        "a music track from procedural SFX presets."
    ),
    "procedural": (
        "Procedural presets are fixed deterministic recipes for individual "
        "cues. Use game_loop only when the user explicitly wants a basic "
        "synthetic deterministic loop, not as the default music generator."
    ),
    "short_sfx_prompt": (
        "Start with one short literal sentence naming the sound. Generate at "
        "least three seeds, audition, and add one detail only when correcting "
        "a specific heard failure."
    ),
    "negative_prompt": (
        "Omit negative_prompt at the default cfg=1.0 because the runtime ignores "
        "it. Test negative prompts only at cfg != 1.0 against a seed-matched "
        "no-negative control."
    ),
}

ENGINE_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "engine": "procedural",
        "model_id": None,
        "kinds": ["sfx", "music"],
        "best_for": (
            "Deterministic clean UI tones, short victory jingles, synthetic "
            "impacts and whooshes, and explicitly requested basic game loops."
        ),
        "avoid_for": (
            "Songs, scores, background tracks, video beds, richly arranged "
            "music, or any track assembled from multiple SFX presets."
        ),
        "max_duration_seconds": 600,
        "duration_guidance": (
            "The 600-second ceiling applies only to game_loop. Individual SFX "
            "presets are capped at 10 seconds and are not music building blocks."
        ),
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
        "duration_guidance": (
            "For an intended 1-3 second effect, generate the intended duration "
            "first and increase it only when audition shows an incomplete event."
        ),
        "manifest_input": "prompt; negative_prompt only when cfg != 1.0",
        "prompt_guidance": (
            "Start with one short literal sentence naming the sound, such as "
            "'A smooth airy whoosh sound effect.' Generate at least three seeds "
            "and add one detail only after audition identifies a failure."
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
        "duration_guidance": None,
        "manifest_input": "prompt; negative_prompt only when cfg != 1.0",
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
        "duration_guidance": None,
        "manifest_input": "prompt; negative_prompt only when cfg != 1.0",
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

SHORT_SFX_WORKFLOW: dict[str, Any] = {
    "id": "short_prompt_driven_sfx",
    "scope": (
        "Non-tonal, prompt-driven single events or reactions intended to deliver "
        "in approximately 1 to 4 seconds."
    ),
    "engine": STABLE_AUDIO_SFX_ENGINE,
    "initial_duration_policy": (
        "For an intended 1-3 second effect, generate the intended duration first. "
        "Increase duration only when audition shows the event is incomplete."
    ),
    "validated_initial_duration_range_seconds": [1, 3],
    "conditional_generation_duration_seconds": 4,
    "avoid_as_initial_duration_seconds": 5,
    "recommended_seed_count": 3,
    "prompt_requirements": [
        "Start with one short literal sentence naming the sound.",
        "Do not front-load material, perspective, production adjectives, or exclusions.",
        "Add one detail only after audition identifies a specific failure.",
        "Omit negative_prompt at cfg=1.0 because the runtime ignores it.",
    ],
    "selection_workflow": [
        "Generate at least three seeds at the intended 1-3 second duration.",
        "Audition every candidate; waveform verification cannot detect perceptual echo, repetition, or model garble.",
        "Reject weak seeds rather than trying to repair embedded artifacts.",
        "Change one input at a time: prompt detail, duration, CFG, or negative prompt.",
        "Crop only when a good candidate contains excess context, then fade.",
        "Try four seconds only when the intended duration does not contain a complete event.",
        "Do not use five seconds merely to add context for a short effect; controlled tests produced echo, garble, or repeated events.",
    ],
    "evidence": {
        "tested_durations_seconds": [1, 2, 3, 4, 5],
        "tested_sound_types": [
            "swoosh",
            "celebration with crowd and confetti pop",
            "crowd booing",
            "single mild attack hit",
        ],
        "summary": (
            "A one-sentence swoosh prompt was manually accepted at 1, 2, and 3 "
            "seconds. The earlier multi-sound matrix found 3 seconds broadly "
            "useful, 4 seconds mixed, and 5 seconds prone to artifacts or repetition."
        ),
    },
}

AUTHORING_FAMILIES: tuple[dict[str, Any], ...] = (
    {
        "family": "deterministic_preset",
        "label": "deterministic preset audio",
        "choose_for": (
            "Individual clean UI cues, repeatable synthetic effects, and an "
            "explicitly requested basic deterministic game loop."
        ),
        "manifest_route": {
            "engine": "procedural",
            "input": "preset",
            "kind": "sfx or music, depending on the preset",
        },
        "required_asset_fields": [
            "id",
            "kind",
            "engine",
            "preset",
            "duration",
            "seeds",
        ],
        "engine_options": ["procedural"],
    },
    {
        "family": "prompt_driven_sfx",
        "label": "prompt-driven short/non-tonal SFX",
        "choose_for": (
            "Impacts, crashes, swooshes, crowd reactions, ambience, and textures."
        ),
        "manifest_route": {
            "kind": "sfx",
            "engine": STABLE_AUDIO_SFX_ENGINE,
            "input": "prompt",
        },
        "required_asset_fields": [
            "id",
            "kind",
            "engine",
            "prompt",
            "duration",
            "seeds",
        ],
        "engine_options": [STABLE_AUDIO_SFX_ENGINE],
        "workflow": SHORT_SFX_WORKFLOW["id"],
    },
    {
        "family": "prompt_driven_music",
        "label": "prompt-driven music",
        "choose_for": (
            "Background music, musical reactions, game tracks, and video beds."
        ),
        "manifest_route": {
            "kind": "music",
            "default_engine": STABLE_AUDIO_MEDIUM_ENGINE,
            "lightweight_engine": STABLE_AUDIO_MUSIC_ENGINE,
            "input": "prompt",
        },
        "required_asset_fields": [
            "id",
            "kind",
            "engine",
            "prompt",
            "duration",
            "seeds",
        ],
        "engine_options": [
            STABLE_AUDIO_MEDIUM_ENGINE,
            STABLE_AUDIO_MUSIC_ENGINE,
        ],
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
        "workflow": SHORT_SFX_WORKFLOW["id"],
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
        "label": "explicitly requested basic deterministic music loop",
        "examples": ["basic synthesized game loop explicitly requested by user"],
        "supported": True,
        "manifest_route": {
            "kind": "music",
            "engine": "procedural",
            "preset": "game_loop",
        },
        "reason": (
            "The built-in game_loop is one fixed synthetic recipe, not a general "
            "music generator. Never use it for a normal song, score, or background track."
        ),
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
        "agent_rules": AGENT_RULES,
        "short_clip_workflow": (
            "For a short musical delivery, generate enough context, then put "
            "crop before fade in postprocess."
        ),
        "short_sfx_workflow": SHORT_SFX_WORKFLOW,
        "authoring_families": list(AUTHORING_FAMILIES),
        "supported_manifest_kinds": ["sfx", "music"],
        "routes": list(ROUTING_GUIDE),
        "engines": list(ENGINE_CATALOG),
    }
