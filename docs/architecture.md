# Architecture

## Design goals

- Provide one stable interface for procedural and model-backed audio generation.
- Keep generation reproducible from a manifest and seed.
- Preserve lossless masters and detailed provenance.
- Keep audio models and their environments out of consumer repositories.
- Load large models for one job and release their memory afterward by default.
- Avoid duplicating model weights already present in shared machine caches.

## Components

```text
CLI
├── manifest template and JSON Schema discovery
├── manifest loading and validation
└── build orchestration
    ├── generator adapter
    │   ├── procedural (project Python environment)
    │   └── model runner (isolated environment/process)
    ├── post-processing
    ├── master and delivery export
    ├── provenance writer
    └── optional target-repository copy
```

### CLI and manifest layer

The CLI is the public contract for people, agents, and consumer repositories.
It exposes a documented YAML format, a machine-readable JSON Schema, validation,
and a single build command.

### Generator adapters

Every generator adapter receives a normalized asset request and returns one or
more lossless candidate files plus generation metadata. The first adapter is a
deterministic procedural synthesizer.

Model-backed adapters run in separate processes and may use separate virtual
environments. This prevents dependency conflicts and ensures that model memory
is released after a job.

The model-backed adapters are Stable Audio 3 Small-SFX, Small-Music, and Medium
using Stability AI's official pure-MLX runtime. Their source, shared
environment, and shared-cache weight symlinks live under an ignored
`.runtimes/` directory. Each engine has an independent readiness check and
task-specific diffusion weight. The Small engines share the SAME-S decoder;
Medium uses SAME-L. All three share a text encoder whose snapshot revision is
tracked separately from each model bundle. See `docs/stable-audio-sfx.md` and
`docs/stable-audio-medium.md` for the audited runtime contracts, and
`docs/product-use-cases.md` for the engine strategy.

### Processing and export

Selected candidates pass through explicit manifest-defined processing steps.
The pipeline retains a WAV master and creates requested delivery formats with
FFmpeg. Processing operations and tool versions are written to provenance.
OGG exports prefer Vorbis and fall back to Opus-in-Ogg when the installed
FFmpeg does not provide a Vorbis encoder.

### Storage

```text
library/
├── candidates/   # generated candidates; ignored by default
├── masters/      # selected lossless masters
└── provenance/   # reproducibility and licensing records
exports/          # delivery copies for consumer projects
```

Bulk generated output is local workspace data rather than source code. Small,
intentional proof assets may be committed as fixtures.

## LM Studio and Ollama

LM Studio and Ollama serve text-oriented models and are not part of the audio
generation runtime. They may later assist with prompt expansion or manifest
authoring through an optional integration. The canonical manifest remains the
input so builds do not depend on an LLM response.

## Initial delivery phases

1. Manifest documentation, schema discovery, loading, and validation.
2. Deterministic procedural synthesis and candidate generation.
3. Post-processing, WAV masters, OGG/MP3 exports, and provenance.
4. Automated validation and a procedural proof pack.
5. Stable Audio 3 Small-SFX MLX integration in an isolated environment after
   dependency, weight-download, and license approval.
6. Stable Audio 3 Small-Music integration in the same isolated runtime with
   independently selected weights and music-specific manifests.
7. Stable Audio 3 Medium integration for the higher-quality music and
   celebratory-reaction path, with independent model and text-encoder revision
   checks.

## Build safety

The build performs an output preflight before generation. If any candidate,
master, provenance record, delivery export, or target-repository file would be
replaced, the build stops before writing. `--force` is the explicit opt-in for
rebuilding those paths.

When `--target` is supplied, exports are copied beneath
`TARGET/PROJECT/ASSET_ID/`. No target path is inferred automatically.

## Verification

`audio-lab verify` checks that expected masters, exports, and provenance exist;
that audio is readable, non-silent, within the requested duration, at the
requested sample rate, and below digital full scale; and that recorded SHA-256
hashes match the files on disk.
