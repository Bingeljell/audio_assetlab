# Audio Asset Lab

Audio Asset Lab is a local, reusable pipeline for creating reproducible audio
assets for games, videos, advertisements, and web projects.

Consumer repositories receive ordinary WAV, OGG, or MP3 files. They do not need
audio models, model environments, or this repository's Python environment.

## Planned workflow

```text
Manifest
→ validate
→ generate seeded candidates
→ select candidates
→ process and preserve WAV masters
→ export delivery formats
→ write provenance
→ optionally copy exports to a consumer repository
```

The initial implementation focuses on deterministic procedural synthesis. Audio
model integrations will be isolated behind the same manifest and CLI contract.

## Agent-friendly interface

The CLI is designed to explain itself without requiring an agent to read source
code:

```console
uv sync
uv run audio-lab --help
uv run audio-lab --format
uv run audio-lab --schema
uv run audio-lab validate examples/procedural-pack.yaml
uv run audio-lab generate examples/procedural-pack.yaml
uv run audio-lab build examples/procedural-pack.yaml
uv run audio-lab verify examples/procedural-pack.yaml
```

- `--format` prints a commented manifest template.
- `--schema` prints the machine-readable JSON Schema.
- `validate` reports field-level problems before generation begins.
- `generate` creates deterministic seed-addressed 24-bit WAV candidates.
- `build` generates candidates, processes selected variants, preserves 24-bit
  WAV masters, creates delivery exports, and writes provenance.
- `verify` checks output existence, readability, duration, sample rate,
  clipping, hashes, and provenance consistency.

Optional engine readiness can be inspected without loading a model or
downloading anything:

```console
uv run audio-lab engine status stable-audio-3-small-sfx
uv run audio-lab engine status stable-audio-3-small-music
scripts/setup-stable-audio-mlx --help
```

The setup command can install SFX weights, music weights, or both after explicit
acknowledgement of the Stability AI Community License and Gemma Terms. Model
weights remain outside Git.

To copy delivery exports into a consumer repository, supply an explicit target:

```console
uv run audio-lab build manifests/ballsort.yaml \
  --target ../ballsort/assets/audio
```

Generated candidates, masters, provenance, and exports are ignored by Git
unless a proof fixture is intentionally added.

See [docs/manifest-format.md](docs/manifest-format.md) for the manifest contract
and [docs/architecture.md](docs/architecture.md) for system boundaries. The
audited prompt-driven SFX integration is specified in
[docs/stable-audio-sfx.md](docs/stable-audio-sfx.md). Current product use cases,
engine choices, licensing boundaries, and delivery phases are recorded in
[docs/product-use-cases.md](docs/product-use-cases.md).

## Local text-model tools

LM Studio and Ollama are not required. Audio generation uses procedural DSP,
FFmpeg, and dedicated audio-model runners directly. A local text model may later
be offered as an optional manifest-authoring assistant, but generated audio must
not depend on it.

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/) for the project-local environment
- FFmpeg for delivery exports

## Tests

```console
uv run python -m unittest discover -v
```
