# Changelog

## Unreleased

### Added

- `examples/simple-swoosh-1s.yaml`, `docs/negative-prompt-evaluation.md` — Added a seed-matched one-second follow-up after the minimal two-second swooshes passed manual audition.
- `examples/simple-swoosh-2s.yaml`, `docs/negative-prompt-evaluation.md` — Added a seed-matched two-second follow-up after the minimal prompt produced the first consistently swoosh-like three-second candidates.
- `examples/simple-swoosh.yaml` — Added a minimal one-sentence, no-negative-prompt Small-SFX probe to test whether simpler prompting outperforms accumulated descriptive constraints.
- `examples/swoosh-thud-negative-prompt-evaluation.yaml`, `docs/negative-prompt-evaluation.md` — Added a one-seed low-CFG probe that removes collision-prone positive language and isolates a focused anti-thud negative prompt after the initial Small-SFX matrix failed audition.
- `examples/swoosh-negative-prompt-evaluation.yaml`, `docs/negative-prompt-evaluation.md` — Added a Small-SFX follow-up that separates CFG strength from the marginal value of a focused anti-tonal negative prompt after every Medium condition failed perceptual audition.
- `examples/negative-prompt-evaluation.yaml`, `docs/negative-prompt-evaluation.md` — Added reproducible identity controls and a blinded, seed-matched evaluation of broad and targeted negative prompts for the reported bell-like transition failure.
- `README.md`, `docs/manifest-format.md`, `docs/stable-audio-sfx.md`, `examples/stable-audio-sfx.yaml` — Documented the controlled 3/4/5-second Small-SFX matrix, its perceptual findings, the three-second starting policy, and an aligned repository example.
- `src/audio_assetlab/engine_catalog.py`, `src/audio_assetlab/cli.py`, `src/audio_assetlab/resources/manifest-template.yaml`, `tests/test_cli.py` — Added an agent-discoverable short-effect workflow covering duration, seed count, dry prompting, perceptual audition, candidate rejection, cropping, fading, and the limits of automated verification.
- `src/audio_assetlab/engine_catalog.py`, `src/audio_assetlab/cli.py`, `tests/test_cli.py` — Added human-readable and JSON `audio-lab engine list` discovery with explicit routing, exact model IDs, use boundaries, duration limits, manifest inputs, defaults, setup requirements, and licenses.
- `CONTRIBUTING.md` — Added contributor setup, pull-request workflow, testing expectations, and audio provenance safeguards.
- `docs/assets/audio-asset-lab-cover.jpg` — Added a 1280×640 repository cover and GitHub social-preview image with a shared Audio Asset Lab visual identity.
- `examples/stable-audio-medium.yaml`, `src/audio_assetlab/resources/manifest-template.yaml`, `tests/test_cli.py`, `tests/test_manifest.py`, `README.md`, `docs/architecture.md`, `docs/manifest-format.md`, `docs/product-use-cases.md`, `docs/stable-audio-medium.md`, `docs/stable-audio-sfx.md` — Added agent-discoverable Medium examples, setup guidance, routing, controlled 5/10/15-second evaluation results, performance and clipping observations, and public documentation.
- `scripts/setup-stable-audio-mlx`, `scripts/fetch_stable_audio_weights.py`, `tests/test_setup_scripts.py` — Added license-gated, revision-pinned Medium text-to-audio setup while preserving separate Small, Medium, and shared-encoder snapshots and keeping model files outside Git.
- `src/audio_assetlab/manifest.py`, `src/audio_assetlab/stable_audio_runtime.py`, `src/audio_assetlab/provenance.py`, `src/audio_assetlab/resources/manifest.schema.json`, `tests/test_manifest.py`, `tests/test_stable_audio_runtime.py`, `tests/test_build.py` — Added Stable Audio 3 Medium as a pinned music engine with a 380-second limit, SAME-L decoding, distinct model and text-encoder revision checks, one-shot generation, and provenance coverage.
- `src/audio_assetlab/processing.py`, `src/audio_assetlab/manifest.py`, `src/audio_assetlab/resources/manifest.schema.json`, `tests/test_processing.py`, `tests/test_manifest.py`, `tests/test_build.py`, `docs/manifest-format.md`, `docs/product-use-cases.md` — Added frame-accurate manifest-driven cropping so a coherent longer generation can produce a reproducible short mastered reaction with subsequent fades.
- `src/audio_assetlab/generators/procedural.py`, `src/audio_assetlab/manifest.py`, `src/audio_assetlab/resources/manifest.schema.json`, `src/audio_assetlab/resources/manifest-template.yaml`, `examples/victory-jingle.yaml`, `tests/test_manifest.py`, `tests/test_procedural.py`, `docs/manifest-format.md`, `docs/product-use-cases.md`, `docs/stable-audio-sfx.md` — Added a deterministic configurable victory-jingle preset with bell, marimba, and arcade timbres for clean short tonal cues.
- `src/audio_assetlab/generate.py`, `src/audio_assetlab/provenance.py`, `tests/test_build.py`, `README.md`, `docs/architecture.md`, `docs/product-use-cases.md` — Integrated Small-Music candidates into mastering and export, recorded the exact music model and licenses in provenance, and documented setup and architecture.
- `src/audio_assetlab/manifest.py`, `src/audio_assetlab/resources/manifest.schema.json`, `src/audio_assetlab/resources/manifest-template.yaml`, `examples/stable-audio-music.yaml`, `docs/manifest-format.md`, `tests/test_manifest.py` — Added validated manifest and discovery support for Stable Audio 3 Small-Music with ball-sort and product-video examples.
- `docs/product-use-cases.md`, `README.md` — Documented the ball-sort and HyperFrames audio use cases, commercially usable engine strategy, licensing boundary, and delivery roadmap.
- `AGENTS.md` — Established repository operating rules, Git workflow, changelog requirements, and Audio Asset Lab safeguards.
- `.gitignore` — Excluded local operating-system metadata from version control.
- `docs/changelog.md` — Created the required project change history.
- `README.md`, `docs/architecture.md` — Documented the Audio Asset Lab workflow, component boundaries, model isolation, and optional role of local text-model tools.
- `docs/manifest-format.md`, `examples/procedural-pack.yaml` — Defined the discoverable manifest contract and added a procedural proof-pack example.
- `pyproject.toml`, `src/audio_assetlab/` — Added the installable Python package, self-describing CLI, packaged YAML template, JSON Schema, and field-level manifest validation.
- `src/audio_assetlab/generators/procedural.py`, `src/audio_assetlab/audio.py`, `src/audio_assetlab/generate.py` — Added deterministic seeded procedural synthesis and safe 24-bit WAV candidate generation for six initial presets.
- `src/audio_assetlab/build.py`, `src/audio_assetlab/processing.py`, `src/audio_assetlab/provenance.py` — Added guarded end-to-end builds with ordered processing, lossless masters, WAV/OGG/MP3 exports, target copying, hashes, and provenance.
- `src/audio_assetlab/verify.py`, `tests/` — Added build verification and automated coverage for CLI discovery, manifests, procedural determinism, processing, exports, clipping, hashes, and provenance.
- `proof/` — Added the reproducible procedural proof pack with 24-bit WAV masters, OGG delivery files, and per-variant provenance.
- `docs/stable-audio-sfx.md`, `docs/architecture.md` — Documented the audited Stable Audio 3 Small-SFX MLX integration, isolated runtime boundary, model footprint, license gates, and initial manifest contract.
- `src/audio_assetlab/manifest.py`, `src/audio_assetlab/resources/manifest.schema.json`, `examples/stable-audio-sfx.yaml` — Added validated manifest and JSON Schema support for prompt-driven Small-SFX requests without loading or downloading a model.
- `src/audio_assetlab/stable_audio_runtime.py`, `scripts/setup-stable-audio-mlx`, `scripts/fetch_stable_audio_weights.py` — Added a pinned, offline-at-generation MLX subprocess adapter with non-mutating status checks and explicit license-gated setup tooling.
- `src/audio_assetlab/build.py`, `src/audio_assetlab/provenance.py` — Integrated 44.1 kHz stereo model candidates into requested mastering formats and recorded model, runtime, weight revision, and dual-license provenance.
- `scripts/committer` — Added the guarded, file-scoped commit helper to the repository baseline.

### Changed

- `src/audio_assetlab/engine_catalog.py`, `src/audio_assetlab/cli.py`, `src/audio_assetlab/resources/manifest-template.yaml`, `tests/test_cli.py`, `README.md`, `docs/manifest-format.md` — Organized the four concrete engines into three prominent manifest-authoring families so agents can map deterministic presets, prompt-driven SFX, and prompt-driven music to their required YAML fields.
- `README.md`, `docs/manifest-format.md`, `src/audio_assetlab/engine_catalog.py`, `src/audio_assetlab/cli.py`, `src/audio_assetlab/resources/manifest-template.yaml`, `src/audio_assetlab/resources/manifest.schema.json`, `tests/test_cli.py` — Made explicit audio-type routing, model identities, prompt construction, duration behavior, unsupported boundaries, and exact manifest routes visible through help, human and JSON catalogs, template, and schema surfaces.
- `AGENTS.md` — Required confirmation before browser-controlled work and established authenticated CLI or API access as the preferred equivalent when it is more efficient.
- `README.md` — Rebuilt the public project guide with current engine capabilities, a weight-free quick start, manifest and cross-repository examples, model setup, licensing boundaries, architecture, and documentation links.
- `examples/stable-audio-music.yaml`, `src/audio_assetlab/resources/manifest-template.yaml`, `docs/manifest-format.md` — Set music examples to the clean default guidance after real inference showed stronger guidance could clip the decoded waveform.
- `src/audio_assetlab/stable_audio_runtime.py`, `src/audio_assetlab/cli.py`, `scripts/setup-stable-audio-mlx`, `scripts/fetch_stable_audio_weights.py`, `tests/test_stable_audio_runtime.py` — Generalized the isolated Stable Audio runtime for independently inspectable and downloadable Small-SFX and Small-Music engines with shared weights.
- `docs/stable-audio-sfx.md` — Removed MusicGen from the supported fallback plan and documented the commercial-use license requirement for future model integrations.
- `AGENTS.md`, `docs/changelog.md` — Adopted a grouped, release-ready changelog format based on Keep a Changelog.
- `.gitignore` — Excluded local Python environments, caches, and generated audio workspaces.
- `.gitignore`, `examples/procedural-pack.yaml` — Kept regenerable proof candidates out of Git and avoided duplicate WAV delivery files alongside committed lossless masters.
- `.gitignore` — Excluded isolated third-party model runtimes and their environments from Git.
- `.python-version` — Pinned the project environment to Python 3.13 for reproducible local execution.

### Fixed

- `src/audio_assetlab/cli.py`, `src/audio_assetlab/resources/manifest-template.yaml`, `tests/test_cli.py` — Made CLI help and the emitted manifest format teach the longer-generation, crop, then fade workflow for short model-generated reactions.
- `examples/stable-audio-sfx.yaml`, `src/audio_assetlab/resources/manifest-template.yaml`, `docs/stable-audio-sfx.md`, `docs/product-use-cases.md`, `docs/manifest-format.md` — Replaced the misleading model-generated victory example with a non-tonal impact and documented the validated routing of short tonal cues to procedural synthesis.
- `src/audio_assetlab/stable_audio_runtime.py`, `tests/test_stable_audio_runtime.py` — Preserved the pinned Hugging Face snapshot revision when snapshot files resolve onward to blob storage and required the expected revision for engine readiness.
- `src/audio_assetlab/audio.py`, `src/audio_assetlab/build.py` — Preserved the correct duration and channel count when mastering already-interleaved stereo model output.
