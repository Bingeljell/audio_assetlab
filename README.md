<p align="center">
  <img
    src="docs/assets/audio-asset-lab-cover.jpg"
    alt="Audio Asset Lab — reproducible audio for games, video, and the web"
    width="100%"
  >
</p>

# Audio Asset Lab

Audio Asset Lab is a local, manifest-driven pipeline for creating reproducible
sound effects and music for games, videos, advertisements, and web projects.
It turns a versionable YAML brief into generated candidates, mastered audio,
delivery exports, and provenance.

Consumer projects receive ordinary WAV, OGG, or MP3 files. They do not need
this repository, its Python environment, or any model runtime.

> [!NOTE]
> The project is usable but still early. The manifest and CLI are the stable
> interface; engines and presets will continue to improve as they are tested on
> real assets.

## Why use it?

- **One manifest for the complete job.** Describe generation, seeded variants,
  selection count, post-processing, and export formats in YAML.
- **Reproducible by design.** Candidates are seed-addressed, and provenance
  records prompts, model revisions, processing, licenses, paths, and hashes.
- **Safe project boundaries.** Model weights and runtimes stay local and out of
  Git; target repositories receive only delivery audio.
- **Agent-friendly discovery.** `engine list --json`, `--format`, and
  `--schema` expose model routing and the manifest contract without requiring
  source-code inspection.
- **Explicit output control.** Builds refuse to overwrite existing assets
  unless `--force` is deliberately supplied.

## What can it make today?

| Engine | Best for | Runtime |
| --- | --- | --- |
| `procedural` | Individual clean UI cues, deterministic synthetic effects, and explicitly requested basic loops | Included; deterministic and weight-free |
| `stable-audio-3-small-sfx` | Short or long prompt-driven non-tonal crashes, impacts, transitions, textures, and ambience | Optional Apple Silicon MLX runtime |
| `stable-audio-3-small-music` | Game background music, longer victory cues, and video music beds | Optional Apple Silicon MLX runtime |
| `stable-audio-3-medium` | Higher-quality music and celebratory reactions | Optional Apple Silicon MLX runtime |

Short tonal reactions are a known boundary for the model-backed engines. Use
the procedural `victory_jingle` or `success` preset for a clean short cue. For a
short excerpt of generated music, create 10–15 seconds of musical context, then
apply `crop` before `fade` in the manifest. Stable Audio 3 Medium is the
preferred model-backed route when musical quality matters; Small-Music remains
the lighter option.

The current manifest routes only `sfx` and `music`. Speech/voice generation,
external-audio import, audio-to-audio, and inpainting are not yet supported.
Run `audio-lab engine list --json` for exact `kind` + `engine` routes.

Agents should think in three manifest-authoring families: deterministic preset
audio writes `engine: procedural` plus `preset`; prompt-driven non-tonal SFX
writes `kind: sfx`, `engine: stable-audio-3-small-sfx`, and `prompt`; music
writes `kind: music`, `engine: stable-audio-3-medium`, and `prompt`, using
Small-Music only when its lighter runtime is preferred.

If the user asks for a song, score, background track, game track, or video
music bed, use a prompt-driven music engine. Procedural presets are fixed
recipes for individual cues; never assemble a music track from SFX presets.
The procedural `game_loop` is only for an explicitly requested basic synthetic
deterministic loop, not the default route for music.

For prompt-driven short non-tonal SFX, start with one short literal sentence,
at least 3 seeds, and the intended duration when it is 1–3 seconds. Audition
before adding detail, then change one input at a time. The simple prompt
`A smooth airy whoosh sound effect.` produced accepted 1-, 2-, and 3-second
candidates where longer specifications failed. Omit `negative_prompt` at
`cfg: 1.0` because the runtime ignores it. Use 4 seconds only when the intended
duration does not contain a complete event; do not default to 5 seconds.

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- FFmpeg for OGG and MP3 delivery exports
- Apple Silicon only for the optional Stable Audio MLX engines

LM Studio and Ollama are not required. They may eventually help author
manifests, but they are not audio-generation runtimes.

## Quick start

The procedural engine requires no model download:

```console
git clone https://github.com/Bingeljell/audio_assetlab.git
cd audio_assetlab
uv sync

uv run audio-lab --help
uv run audio-lab engine list
uv run audio-lab engine list --json
uv run audio-lab --format
uv run audio-lab --schema
```

Build and verify the included proof pack in an isolated workspace:

```console
BUILD_ROOT="$(mktemp -d)"

uv run audio-lab validate examples/procedural-pack.yaml
uv run audio-lab build examples/procedural-pack.yaml \
  --workspace "$BUILD_ROOT"
uv run audio-lab verify examples/procedural-pack.yaml \
  --workspace "$BUILD_ROOT"
```

The build creates:

```text
$BUILD_ROOT/
├── library/
│   ├── candidates/   # complete seeded generations
│   ├── masters/      # selected, processed lossless WAV files
│   └── provenance/   # reproducibility and licensing records
└── exports/          # consumer-ready WAV, OGG, or MP3 files
```

## Write a manifest

This minimal manifest creates a clean deterministic victory cue:

```yaml
version: 1
project: puzzle-game

defaults:
  sample_rate: 48000
  channels: mono
  master_format: wav
  exports: [wav, ogg]

assets:
  - id: victory
    kind: sfx
    engine: procedural
    preset: victory_jingle
    duration: 1.4
    seeds: [9501, 9502, 9503]
    variants_to_keep: 2
    license: NOASSERTION
    params:
      root_note: C5
      tone: marimba
      brightness: 0.55
    postprocess:
      - op: fade
        in_ms: 5
        out_ms: 100
      - op: peak_normalize
        peak_db: -2
```

Start with the complete commented template rather than memorizing the format:

```console
uv run audio-lab engine list --json
uv run audio-lab --format > my-audio.yaml
uv run audio-lab validate my-audio.yaml
uv run audio-lab build my-audio.yaml
uv run audio-lab verify my-audio.yaml
```

See [the manifest reference](docs/manifest-format.md) for all fields,
procedural parameters, model controls, and post-processing operations.
Engine selection is explicit in each asset; it is not inferred from duration.

## Use it from another repository

You do not need to install `audio-lab` globally. From a game, website, or video
repository, point `uv` at this project and keep the manifest with the consumer:

```console
uv run --project ~/projects/audio_assetlab \
  audio-lab build audio/manifests/ballsort.yaml \
  --workspace /tmp/ballsort-audio-build \
  --target public/audio
```

This keeps the versionable brief in the consumer repository, the full build
workspace outside it, and only delivery files under `public/audio`.

## Optional model setup

Readiness checks do not load a model or download anything:

```console
uv run audio-lab engine status stable-audio-3-small-sfx
uv run audio-lab engine status stable-audio-3-small-music
uv run audio-lab engine status stable-audio-3-medium
```

After reviewing and accepting the upstream terms, install one engine or all
three:

```console
scripts/setup-stable-audio-mlx --download-sfx \
  --accept-stability-license --accept-gemma-terms

scripts/setup-stable-audio-mlx --download-music \
  --accept-stability-license --accept-gemma-terms

scripts/setup-stable-audio-mlx --download-medium \
  --accept-stability-license --accept-gemma-terms

# Or install all three models and their shared components:
scripts/setup-stable-audio-mlx --download-all \
  --accept-stability-license --accept-gemma-terms
```

The complete three-engine text-to-audio setup is approximately 7.3 GB. Weights,
caches, and the isolated runtime are ignored by Git. Normal validation and
builds never download missing weights.

The model source and weights have licenses separate from this repository.
Review the
[engine and licensing notes](docs/product-use-cases.md#licensing-boundary)
before generating assets for public or commercial use.

## Build lifecycle

```text
YAML manifest
    ↓ validate
seeded candidates
    ↓ select + ordered post-processing
lossless WAV masters
    ↓ export
WAV / OGG / MP3 delivery assets
    ↓ record
provenance + hashes + optional target copy
```

`generate` stops after candidate creation. `build` runs the full lifecycle.
`verify` checks output existence, readability, duration, sample rate, clipping,
hashes, and provenance consistency.

## Documentation

- [Manifest format](docs/manifest-format.md) — YAML contract and processing
  operations
- [Architecture](docs/architecture.md) — boundaries, storage, and safety model
- [Product use cases](docs/product-use-cases.md) — engine selection and
  licensing policy
- [Stable Audio integration](docs/stable-audio-sfx.md) — audited MLX runtime
  and model limitations
- [Stable Audio 3 Medium](docs/stable-audio-medium.md) — quality route,
  controlled evaluation, and output-safety guidance
- [Changelog](docs/changelog.md) — unreleased and historical changes
- [Contributing](CONTRIBUTING.md) — development workflow and project safeguards

## Development

```console
uv sync
uv run python -m unittest discover -v
```

Generated candidates, model weights, local runtimes, virtual environments, and
caches must remain outside Git. Small intentional proof fixtures are the only
exception.

## License

The repository is public, but a source-code license has not yet been selected.
Until a `LICENSE` file is added, normal copyright restrictions apply. Model
weights and generated assets have separate licensing considerations described
in the documentation above.
