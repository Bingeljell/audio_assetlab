# Contributing

Thanks for helping improve Audio Asset Lab. The project is early, so focused
issues and small pull requests are especially useful.

## Before starting

- Open an issue before a large change so its scope and engine/licensing impact
  can be discussed.
- Do not add model weights, generated candidate libraries, caches, virtual
  environments, or third-party runtimes to Git.
- Do not introduce a model whose terms are incompatible with the intended
  public and potentially commercial use cases.
- Keep model execution isolated and one-shot by default so memory is released
  after generation.

## Development setup

Requirements:

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- FFmpeg for tests and delivery exports

```console
git clone https://github.com/Bingeljell/audio_assetlab.git
cd audio_assetlab
uv sync
uv run python -m unittest discover -v
```

Tests must not download weights, require an installed model runtime, or invoke
Metal inference. Model integration tests should use a fake runtime unless they
are explicitly opt-in.

## Pull-request workflow

1. Create a dedicated branch.
2. Make small, logical, reversible commits.
3. Add or update tests for behavior changes.
4. Update `docs/changelog.md` under `## Unreleased`.
5. Run the complete test suite.
6. Open a pull request explaining the user-facing behavior, verification, and
   any model or licensing implications.

Repository maintainers use `scripts/committer` for file-scoped commits:

```console
scripts/committer "type: concise summary" path/to/file another/file
```

Do not rewrite published history, force-push, or add AI/LLM co-author credits.

## Audio and provenance expectations

Generated assets must retain enough information to reproduce and audit them:

- generator and model identifier
- resolved source and weight revisions
- prompt, negative prompt, and seed
- generation and post-processing parameters
- source and output paths
- applicable licenses
- output hashes

Preserve lossless WAV masters. Consumer repositories should receive ordinary
delivery assets, not this repository's model environments.
