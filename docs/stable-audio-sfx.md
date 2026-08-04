# Stable Audio 3 Small-SFX integration

## Decision

Audio Asset Lab will integrate Stability AI's official pure-MLX runtime for
Stable Audio 3 Small-SFX. The procedural engine remains available as a
zero-dependency fallback, but new SFX work should prefer prompt-driven
generation when the runtime is installed.

The official implementation lives in:

- Source: <https://github.com/Stability-AI/stable-audio-3>
- MLX runtime: `optimized/mlx/`
- Optimized weights: <https://huggingface.co/stabilityai/stable-audio-3-optimized>
- SFX model card: <https://huggingface.co/stabilityai/stable-audio-3-small-sfx>

The initial audit was performed against source revision
`124e8a799f57a1f665495ecb72e547d0a62867f1`.

## Why MLX

The MLX runtime is Apple-Silicon-native and uses Metal without PyTorch,
Transformers, or `stable-audio-tools` at runtime. Its documented one-shot
behavior progressively frees the text encoder and diffusion model before
decoding, matching this repository's memory-lifecycle requirements.

The official benchmark reports approximately 1.6 GB peak memory for a
10-second Small-SFX generation on an M1. The local machine is Apple Silicon
with 32 GB unified memory, so the small SFX model has ample headroom.

## Runtime isolation

Third-party source and its Python environment must not be installed into the
Audio Asset Lab package environment.

The planned layout is:

```text
.runtimes/
└── stable-audio-3/
    └── optimized/mlx/
        ├── .venv/
        ├── scripts/
        ├── models/mlx/      # symlinks into the shared Hugging Face cache
        └── sa3
```

`.runtimes/` is local machine state and must remain ignored by Git. The setup
workflow will pin the official source revision and refuse to replace an
unexpected checkout.

The main `audio-lab` process will invoke the isolated runtime as a subprocess.
Each seeded candidate will use a separate one-shot process by default so model
memory is released after generation.

## Model footprint

Text-to-audio Small-SFX needs:

| Component | Approximate size |
| --- | ---: |
| T5Gemma text encoder | 567 MB |
| Small-SFX diffusion transformer | 919 MB |
| SAME-S decoder | 218 MB |
| Total | 1.7 GB |

Audio-to-audio and inpainting additionally need the SAME-S encoder, bringing
the bundle to approximately 1.9 GB.

Weights must live in the shared Hugging Face cache and be symlinked into the
runtime. They must never be committed or duplicated inside the repository.

The existing local Hugging Face cache does not contain Stable Audio 3 weights.
MusicGen is not supported, downloaded, or used as a fallback by Audio Asset
Lab because its non-commercial weight license is unsuitable for assets that
may later be used in product advertising. New model integrations must be
commercially usable for the intended project and must retain their license in
asset provenance.

## Licensing

The source repository is MIT-licensed. The model weights are governed by the
Stability AI Community License, and the redistributed T5Gemma text encoder is
also subject to Google's Gemma Terms of Use.

Stability AI's current license guidance states:

- Individuals, creators, developers, and organizations with less than USD $1M
  in annual revenue may use Stable Audio 3 under the free Community License.
- Commercial users above that revenue threshold require an Enterprise license.
- As between the user and Stability AI, generated outputs are owned by the
  user, subject to applicable law and the Acceptable Use Policy.

Sources:

- <https://stability.ai/license>
- <https://ai.google.dev/gemma/terms>
- <https://huggingface.co/stabilityai/stable-audio-3-optimized/blob/main/LICENSE.md>
- <https://huggingface.co/stabilityai/stable-audio-3-optimized/blob/main/LICENSE_GEMMA.md>

This documentation records the upstream terms; it is not legal advice. Setup
must require explicit license acknowledgement before downloading weights.

## Initial manifest contract

The first adapter will support text-to-audio only:

```yaml
- id: wooden-ball-impact
  kind: sfx
  engine: stable-audio-3-small-sfx
  prompt: >
    Single wooden game ball dropping onto a smooth wooden board,
    compact hollow impact, warm natural resonance, isolated studio recording
  duration: 3
  seeds: [7101, 7102, 7103, 7104]
  variants_to_keep: 3
  license: Stability AI Community License
  params:
    steps: 8
    cfg: 1.0
    apg: 1.0
  postprocess:
    - op: fade
      in_ms: 3
      out_ms: 40
    - op: peak_normalize
      peak_db: -1
```

Initial controls:

- `prompt`
- `negative_prompt`
- `duration` up to 120 seconds
- reproducible integer seed
- `steps` from 1 to 16, default `8`
- `cfg` from 0 to 10, default `1`
- `apg` from 0 to 1, default `1`

At the default `cfg: 1.0`, the runtime does not construct an unconditional
branch and ignores `negative_prompt`. Manifests now reject that ineffective
combination. Omit negative prompts by default; test one only with `cfg != 1.0`
against the same seed and CFG without a negative prompt.

The runtime produces 16-bit stereo WAV at 44.1 kHz. The mastering pipeline
will preserve that raw candidate, then convert selected variants to the
manifest's requested sample rate and channel layout before post-processing.

Audio-to-audio, inpainting, LoRA training, and server/batch mode are explicitly
out of scope for this first adapter.

## Validated use boundary

Manual tests on the pinned Small-SFX runtime produced harsh, garbled results
for short tonal victory chimes even when the waveform itself was not clipped.
Small-SFX should therefore be used for non-tonal effects such as impacts,
whooshes, crashes, textures, and environmental sounds. It is not the preferred
engine for clean notes or short musical UI feedback.

Use the deterministic procedural `victory_jingle` preset for a short clean
victory flourish, or `success` for a simpler notification. Use Stable Audio 3
Medium for the preferred model-backed victory-screen cue or background track;
Small-Music remains the lighter-weight alternative. Very short generated music
stings remain prompt- and seed-dependent and should not be treated as a
guaranteed replacement for procedural UI synthesis. See
`docs/stable-audio-medium.md` for the controlled 5/10/15-second evaluation.

## Validated short-SFX workflow

A controlled duration matrix held prompt, seed, sampler settings, and
post-processing constant across 3-, 4-, and 5-second generations for four
non-tonal sound types:

| Sound | 3 seconds | 4 seconds | 5 seconds |
| --- | --- | --- | --- |
| Dry swoosh | Usable; main action within about 1.5 seconds | Usable; main action within about 1.5 seconds | Degraded result |
| Celebration, cheers, and confetti pop | Clean and useful | Echo/garbled artifacts | Echo/garbled artifacts |
| Crowd booing | Clean and useful | Perceptual distortion | Perceptual distortion |
| Single mild attack hit | One clean hit | One clean hit | Repeated hits |

Eleven of the twelve untouched candidates had zero full-scale samples. The
five-second attack candidate had only two. These failures were therefore
perceptual model artifacts rather than ordinary waveform clipping, and
automated verification could not detect them.

For a prompt-driven, single-event or short-reaction SFX intended to deliver in
approximately 1–4 seconds:

1. Start with one short literal sentence naming the sound and at least 3 seeds.
2. For a 1–3 second intended delivery, generate the intended duration first.
3. Audition every full candidate and reject weak seeds. Passing `verify` is
   necessary but does not establish perceptual quality.
4. Add one prompt detail only when audition identifies a specific failure.
   Do not front-load materials, production adjectives, or exclusions.
5. Change one input at a time so prompt, duration, CFG, and negative-prompt
   effects remain attributable.
6. Crop the useful action window, then apply a short entrance fade and a longer
   exit fade.
7. Try 4 seconds only when the intended duration does not contain enough usable
   action, and audition the result explicitly.
8. Do not use 5 seconds merely to provide context for a short effect; the
   controlled matrix showed echo, garble, degraded output, or repeated events.

A later swoosh evaluation found that `A smooth airy whoosh sound effect.` at
`cfg: 1.0`, without a negative prompt, produced manually accepted candidates
at 1, 2, and 3 seconds across three matched seeds. Longer prompts that added
materials, transient descriptions, editorial adjectives, and exclusions
produced bells, organs, thuds, or less convincing motion instead.

This is a starting policy rather than a manifest validation limit. Small-SFX
continues to support longer ambience, textures, and environmental sound when
the requested asset is genuinely long-form.

## Safety and reproducibility

- Generation must refuse to auto-download missing weights. Setup and download
  are separate explicit operations.
- Candidate generation must pass an explicit seed.
- Provenance must record the official source revision, resolved Hugging Face
  snapshot revision, model identifier, relevant weight files, generation
  parameters, and both upstream licenses.
- Candidate, master, export, and target overwrite protection remains unchanged.
- Tests must use a fake runtime; normal automated tests must not require model
  weights or Metal execution.
- A separate opt-in integration test will generate a short real clip after
  the runtime is installed.
