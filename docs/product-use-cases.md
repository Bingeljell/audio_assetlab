# Product use cases and audio roadmap

## Why this lab exists

Audio Asset Lab should produce ordinary audio files that can move from a
personal prototype into a public or commercial project without replacing the
generation pipeline. Model runtimes remain local to this repository; consumer
projects receive only mastered WAV files and delivery exports.

The current target projects are:

1. A free, publicly available ball-sort game that needs interface and gameplay
   sound effects plus looping background music.
2. Short HyperFrames product videos that need music beds and sound design for
   social posts, with a possible later move into paid advertising.

Although the first versions may be non-commercial, model integrations must be
licensed for the intended eventual commercial use. A non-commercial model must
not be introduced as a silent fallback.

## Engine strategy

| Need | Preferred engine | Output |
| --- | --- | --- |
| Clean tonal UI and victory notifications | `procedural` | Deterministic `beep`, `success`, or `victory_jingle` cue |
| Prompt-driven non-tonal SFX and video sound design | `stable-audio-3-small-sfx` | Impacts, crashes, whooshes, textures, ambience |
| Lightweight game background music and video beds | `stable-audio-3-small-music` | Up to 120 seconds, stereo |
| Higher-quality music and celebratory reactions | `stable-audio-3-medium` | Improved musical structure and phrasing, up to 380 seconds |
| Audio made in a browser or obtained elsewhere | Future `import` engine | Normalized, mastered, licensed asset |

Procedural presets are fixed recipes for individual cues. They must not be
combined as a substitute for a song, score, background track, game track, or
video music bed. Use a prompt-driven music engine for those requests. Select
the procedural `game_loop` only when the user explicitly wants its basic
deterministic synthetic-loop character.

Stable Audio 3 Small-SFX and Small-Music use the same T5Gemma text encoder and
SAME-S decoder. Installing both therefore requires two task-specific diffusion
weights but only one copy of the shared components:

| Component | Approximate size |
| --- | ---: |
| Shared T5Gemma text encoder | 567 MB |
| Shared SAME-S decoder | 218 MB |
| Small-SFX diffusion transformer | 919 MB |
| Small-Music diffusion transformer | 919 MB |
| Small engines combined | 2.6 GB |
| Medium diffusion transformer | 2.9 GB |
| Medium SAME-L decoder | 1.7 GB |
| All text-to-audio engines combined | Approximately 7.3 GB |

MusicGen is intentionally unsupported because its non-commercial weight
license is unsuitable for assets that may later promote paid products.

Short generated victory stings are not reliable with either Small-SFX or
Small-Music. For a deterministic sub-two-second flourish, use the procedural
`victory_jingle` preset, with `success` as the simpler notification option.
Stable Audio 3 Medium produced useful celebratory reactions at 5, 10, and 15
seconds in the controlled test recorded in `docs/stable-audio-medium.md`.
Medium is therefore the preferred model-backed engine for this use case, while
remaining subject to prompt and seed variation.

For a short reaction derived from that longer cue, generate 10–15 seconds and
declare a `crop` followed by a `fade` in the project manifest. Audio Asset Lab
retains the complete candidate while the master and consumer export contain
only the selected range; provenance records both operations.

## Licensing boundary

Stable Audio 3 weights are governed by the Stability AI Community License.
Stability AI currently permits commercial use for individuals and
organizations below USD $1 million in aggregate annual revenue, subject to the
license terms and commercial registration requirement. An Enterprise license
is required after crossing that threshold.

T5Gemma is governed by the Gemma Terms of Use. Every generated asset must retain
the model identifiers, resolved revisions, prompts, seeds, processing history,
and applicable licenses in provenance.

The setup command, rather than a normal build, is responsible for displaying
the applicable terms and requiring explicit acknowledgement before downloading
weights. License terms must be reviewed again before adopting a new model or
using existing assets under materially changed circumstances.

Sources:

- <https://stability.ai/license>
- <https://huggingface.co/stabilityai/stable-audio-3-small-sfx>
- <https://huggingface.co/stabilityai/stable-audio-3-small-music>
- <https://huggingface.co/stabilityai/stable-audio-3-medium>
- <https://ai.google.dev/gemma/terms>

This is an engineering policy, not legal advice.

## Ball-sort workflow

1. Describe each SFX and background track in a project manifest.
2. Generate several seeded candidates.
3. Listen and choose the best variants.
4. Preserve lossless WAV masters and apply explicit normalization, fades, and
   loop crossfades where appropriate.
5. Export compact OGG or MP3 delivery files into the game repository.
6. Keep reproducibility and license provenance in Audio Asset Lab.

Model-generated music is not guaranteed to loop seamlessly. A background track
should be auditioned at its loop boundary after crossfading.

## HyperFrames workflow

1. Describe the video's mood, pacing, instrumentation, duration, and intended
   use in a manifest.
2. Generate and select a music bed plus any required transition or accent SFX.
3. Preserve the WAV masters and export WAV or MP3 files into the HyperFrames
   project.
4. Perform final timing and mixing with narration inside the video workflow.

No model runtime belongs in the HyperFrames project. The eventual `import`
engine should also allow externally generated or licensed audio to use the same
mastering, export, verification, and provenance workflow.

## Delivery sequence

1. Maintain the validated Small-SFX, Small-Music, and Medium routes.
2. Add real ball-sort and product-video project manifests as needs arise.
3. Add an explicit external-audio import engine.
4. Evaluate other local or hosted engines only when a real asset demonstrates
   that the current engines are insufficient.

## Runtime setup

Readiness checks do not load models or download files:

```console
uv run audio-lab engine status stable-audio-3-small-sfx
uv run audio-lab engine status stable-audio-3-small-music
uv run audio-lab engine status stable-audio-3-medium
```

After reviewing the upstream terms, the isolated runtime can be installed for
one engine or all engines:

```console
scripts/setup-stable-audio-mlx --download-sfx \
  --accept-stability-license --accept-gemma-terms

scripts/setup-stable-audio-mlx --download-music \
  --accept-stability-license --accept-gemma-terms

scripts/setup-stable-audio-mlx --download-medium \
  --accept-stability-license --accept-gemma-terms

scripts/setup-stable-audio-mlx --download-all \
  --accept-stability-license --accept-gemma-terms
```

These are explicit setup actions. Normal validation, generation, and build
commands never download missing model weights.
