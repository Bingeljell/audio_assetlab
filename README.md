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

## Choose the engine from the intended result

Choose the sound category first. Duration does not select an engine.

| You need | Use | Do not use |
| --- | --- | --- |
| A clean UI beep, success tone, victory jingle, or other individual deterministic cue | `engine: procedural` with the matching preset | A music model for a note that must be exact |
| A non-tonal whoosh, impact, crash, texture, ambience, or environmental sound | `kind: sfx` + `engine: stable-audio-3-small-sfx` + `prompt` | Medium or Small-Music |
| A song, score, background track, game track, video bed, or other normal music | `kind: music` + `engine: stable-audio-3-medium` + `prompt` | A collection of procedural SFX presets |
| Music where a smaller runtime matters more than maximum quality | `kind: music` + `engine: stable-audio-3-small-music` + `prompt` | Small-SFX |
| A deliberately basic deterministic synthesized game loop | `kind: music` + `engine: procedural` + `preset: game_loop` | `game_loop` as the default for ordinary music |

> [!IMPORTANT]
> Procedural presets are fixed recipes for individual cues. Never assemble a
> song, score, background track, game track, or video bed from SFX presets.
> Use `game_loop` only when that basic synthetic-loop character was explicitly
> requested.

The current manifest supports `sfx` and `music`. Speech, external-audio import,
audio-to-audio, and inpainting are not yet supported. Run
`audio-lab engine list --json` for the canonical machine-readable routes.

## Prompting rules that survived real audition

1. **Start literal and short.** Name the sound in one sentence before adding
   materials, production language, acoustic perspective, or exclusions.
2. **Generate at least three seeds.** Model output varies even when every other
   input is fixed; audition is part of generation, not an optional final check.
3. **Match short SFX duration first.** For a 1–3 second target, generate that
   intended duration. Increase it only when the event sounds incomplete.
4. **Change one input at a time.** Prompt detail, duration, CFG, and negative
   prompting should be tested separately.
5. **Omit negative prompts at `cfg: 1.0`.** The runtime ignores them there, and
   manifest validation rejects that ineffective combination. At another CFG,
   compare the same prompt and seed with and without the negative prompt.

The simplest swoosh prompt—`A smooth airy whoosh sound effect.`—produced three
manually accepted one-second candidates. Longer prompts generated bells,
organs, thuds, or less convincing motion. See
[the complete evaluation](docs/negative-prompt-evaluation.md).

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

## Recommended workflow

Use discovery before authoring, explore candidates without post-processing,
then build only the accepted seeds:

```console
# 1. Choose the engine and inspect the contract.
uv run audio-lab engine list --json
uv run audio-lab --format > my-audio.yaml

# 2. Validate before loading a model.
uv run audio-lab validate my-audio.yaml

# 3. Generate raw seeded candidates in a disposable exploration workspace.
uv run audio-lab generate my-audio.yaml \
  --output /tmp/audio-assetlab-exploration

# 4. Audition every candidate. Put accepted seeds first or remove rejected
#    seeds, then build and verify in a fresh final workspace.
uv run audio-lab build my-audio.yaml \
  --workspace /tmp/audio-assetlab-final
uv run audio-lab verify my-audio.yaml \
  --workspace /tmp/audio-assetlab-final
```

`variants_to_keep` selects the first requested seeds during `build`; it does
not judge perceptual quality. Raw candidates must be auditioned by a person or
an audio-capable review process. The final build regenerates accepted seeds
reproducibly and records their provenance.

## Minimal manifest examples

### Prompt-driven SFX

Start with the shortest literal description that names the intended sound:

```yaml
version: 1
project: simple-swoosh

defaults:
  sample_rate: 48000
  channels: stereo
  master_format: wav
  exports: [wav]

assets:
  - id: transition-swoosh
    kind: sfx
    engine: stable-audio-3-small-sfx
    prompt: A smooth airy whoosh sound effect.
    duration: 1
    seeds: [54101, 54102, 54103]
    variants_to_keep: 3
    license: Stability AI Community License
    params:
      steps: 8
      cfg: 1.0
      apg: 1.0
    postprocess:
      - op: peak_normalize
        peak_db: -6
```

The same controlled prompt is preserved in
[`examples/simple-swoosh-1s.yaml`](examples/simple-swoosh-1s.yaml).

### Music track

A normal background track uses a music model and a prompt—not presets:

```yaml
- id: product-demo-bed
  kind: music
  engine: stable-audio-3-medium
  prompt: Warm optimistic instrumental product-demo music with light percussion and synths.
  duration: 30
  seeds: [8201, 8202, 8203]
  variants_to_keep: 2
  license: Stability AI Community License
  params:
    steps: 8
    cfg: 1.0
    apg: 1.0
  postprocess:
    - op: fade
      in_ms: 200
      out_ms: 1200
    - op: peak_normalize
      peak_db: -1
```

Use `stable-audio-3-small-music` only when its smaller runtime is the explicit
priority. For a short musical excerpt, generate enough musical context and put
`crop` before `fade`.

### Deterministic cue

Presets remain the reliable route for an individual cue with exact synthetic
behavior:

```yaml
- id: victory
  kind: sfx
  engine: procedural
  preset: victory_jingle
  duration: 1.4
  seeds: [9501]
  license: NOASSERTION
  params:
    root_note: C5
    tone: marimba
    brightness: 0.55
```

Start with the complete commented template rather than memorizing every field:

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
