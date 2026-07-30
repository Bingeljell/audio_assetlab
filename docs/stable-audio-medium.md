# Stable Audio 3 Medium integration

## Decision

Stable Audio 3 Medium is the preferred model-backed engine for higher-quality
music and celebratory reactions. It complements rather than replaces:

- `procedural` for deterministic short tonal cues
- `stable-audio-3-small-sfx` for non-tonal effects
- `stable-audio-3-small-music` for lighter-weight music generation

The initial manifest contract deliberately restricts Medium to `kind: music`.
Its official maximum duration is 380 seconds.

## Controlled evaluation

The local comparison used the official pinned MLX runtime and matched
Small-Music against Medium at 5, 10, and 15 seconds. Every run used:

- seed `95017`
- 8 sampling steps
- `cfg: 1.0`
- `apg: 1.0`
- stereo 44.1 kHz output
- no post-processing

Prompt:

> Energetic celebratory puzzle game victory reaction, immediate triumphant
> ascending hook from the first beat, bright brass stabs, sparkling synth
> bells, punchy upbeat percussion, joyful major key, concise instrumental game
> win fanfare, clean studio production, no vocals, no speech, no ambient intro,
> no slow build, no distortion

Manual audition accepted all three Medium durations as useful. Medium also
clamped fewer raw samples than Small-Music for this prompt and seed:

| Duration | Small-Music full-scale samples | Medium full-scale samples |
| ---: | ---: | ---: |
| 5 seconds | 43 | 0 |
| 10 seconds | 180 | 11 |
| 15 seconds | 1,953 | 74 |

This is one controlled comparison, not a universal quality guarantee. Prompts
and seeds must still be auditioned.

## Runtime and weights

Medium uses:

- DiT selector `medium`
- SAME-L decoder
- the shared T5Gemma text encoder
- one-shot execution with progressive model release

The source revision, Medium weight revision, and shared text-encoder revision
are pinned and checked independently. A fresh Medium text-to-audio setup is
approximately 5.2 GB. The unused SAME-L encoder is not downloaded because the
current Audio Asset Lab adapter supports text-to-audio only.

Readiness inspection is non-mutating:

```console
uv run audio-lab engine status stable-audio-3-medium
```

Setup requires explicit acknowledgement of both upstream licenses:

```console
scripts/setup-stable-audio-mlx --download-medium \
  --accept-stability-license --accept-gemma-terms
```

Normal validation, generation, and builds never download missing weights.

## Manifest example

```yaml
- id: victory-reaction
  kind: music
  engine: stable-audio-3-medium
  prompt: >
    Energetic celebratory puzzle game victory reaction, immediate triumphant
    ascending hook from the first beat, bright brass stabs, sparkling synth
    bells, punchy upbeat percussion, joyful major key, concise instrumental
    game win fanfare, clean studio production, no vocals, no speech
  duration: 5
  seeds: [95017]
  variants_to_keep: 1
  license: Stability AI Community License
  params:
    steps: 8
    cfg: 1.0
    apg: 1.0
  postprocess:
    - op: peak_normalize
      peak_db: -1
```

`examples/stable-audio-medium.yaml` preserves the complete 5/10/15-second
duration comparison.

## Output safety

The official runtime writes 16-bit PCM candidates and clamps decoded samples
outside the WAV range. Audio Asset Lab preserves those raw candidates, then
creates 24-bit mastered WAV files and requested exports. Peak normalization
prevents a mastered file from remaining at digital full scale, but it cannot
undo distortion already introduced by raw candidate clamping.

Always audition candidates. Prefer another seed when clipping is audible rather
than relying on normalization to repair it.

## Licensing

Medium uses the Stability AI Community License and the shared text encoder uses
the Gemma Terms of Use. The same commercial-use boundary documented in
`docs/product-use-cases.md` applies. Model weights remain outside Git, and
provenance records the model, resolved revisions, prompt, seed, parameters,
processing, paths, hashes, and licenses.
