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
audio-lab --help
audio-lab --format
audio-lab --schema
audio-lab validate examples/procedural-pack.yaml
audio-lab build examples/procedural-pack.yaml
```

- `--format` prints a commented manifest template.
- `--schema` prints the machine-readable JSON Schema.
- `validate` reports field-level problems before generation begins.
- `build` runs generation, processing, export, and provenance in one command.

See [docs/manifest-format.md](docs/manifest-format.md) for the manifest contract
and [docs/architecture.md](docs/architecture.md) for system boundaries.

## Local text-model tools

LM Studio and Ollama are not required. Audio generation uses procedural DSP,
FFmpeg, and dedicated audio-model runners directly. A local text model may later
be offered as an optional manifest-authoring assistant, but generated audio must
not depend on it.

## Project status

The repository foundation is being implemented. Commands shown above describe
the committed interface and may not be executable until the corresponding
implementation commit lands.
