# Manifest format

Audio Asset Lab manifests are UTF-8 YAML files. They describe what to generate,
how to process it, which formats to export, and the information required to
reproduce it.

The CLI is the canonical discovery mechanism:

```console
uv run audio-lab engine list
uv run audio-lab engine list --json
uv run audio-lab --format
uv run audio-lab --schema
uv run audio-lab validate path/to/manifest.yaml
```

`engine list` explains which engine and exact model fit each use case, required
manifest inputs, duration ceilings, prompt construction, setup, and licenses.
Its `--json` form is the canonical agent-facing selection catalog. `--format`
emits a ready-to-edit YAML template, and `--schema` emits JSON Schema Draft
2020-12 for agents, editors, and other tooling. `validate --json` returns a
machine-readable success or error result with dotted field paths.

## Engine selection

Every asset must choose `engine` explicitly. Audio Asset Lab never infers a
model from `duration`: the same duration could represent a deterministic UI
tone, a realistic crash, lightweight background music, or a higher-quality
musical reaction. Duration only controls generation and validates the chosen
engine's ceiling.

Use one of three manifest-authoring families:

| Family | What the asset must write | Use for |
| --- | --- | --- |
| Deterministic preset | `kind`, `engine: procedural`, `preset`, `duration`, `seeds` | Individual clean cues and explicitly requested basic synthetic loops—not songs, scores, or background tracks |
| Prompt-driven SFX | `kind: sfx`, `engine: stable-audio-3-small-sfx`, `prompt`, `duration`, `seeds` | Short or long non-tonal sound design |
| Prompt-driven music | `kind: music`, `engine: stable-audio-3-medium`, `prompt`, `duration`, `seeds` | Preferred-quality music and musical reactions |

For the music family, substitute `stable-audio-3-small-music` only when the
lighter model footprint is more important than the preferred Medium quality
route. Every asset also requires a unique `id`.

Use this routing rule:

| Intended result | Engine |
| --- | --- |
| Clean deterministic UI tone or short tonal cue | `procedural` |
| Short or long prompt-driven non-tonal impact, crash, whoosh, texture, or ambience | `stable-audio-3-small-sfx` |
| Simple deterministic synthesized music loop | `procedural` with `game_loop` |
| Lightweight background music or video bed | `stable-audio-3-small-music` |
| Preferred-quality music or celebratory reaction | `stable-audio-3-medium` |

For a song, score, background track, game track, or video music bed, use a
prompt-driven music engine. Never assemble a music track from procedural SFX
presets. `game_loop` is one fixed basic synthetic recipe and should be selected
only when that exact deterministic result is explicitly wanted.

After choosing an engine, use `--format` for complete YAML examples and
`validate --json` before generation.

Only `sfx` and `music` are supported manifest kinds today. Speech/voice,
external-audio import, audio-to-audio, and inpainting have no manifest route
yet; `engine list` reports these boundaries rather than silently substituting
an unsuitable model.

## Top-level fields

| Field | Required | Description |
| --- | --- | --- |
| `version` | Yes | Manifest contract version. Initially `1`. |
| `project` | Yes | Stable, filesystem-safe project identifier. |
| `defaults` | No | Default audio and export settings shared by all assets. |
| `assets` | Yes | One or more asset definitions. Asset IDs must be unique. |

## Defaults

| Field | Default | Description |
| --- | --- | --- |
| `sample_rate` | `48000` | Output sample rate in Hz. |
| `channels` | `mono` | `mono` or `stereo`. |
| `master_format` | `wav` | Lossless master format; currently always WAV. |
| `exports` | `[wav]` | Delivery formats chosen from `wav`, `ogg`, and `mp3`. |

## Asset fields

| Field | Required | Description |
| --- | --- | --- |
| `id` | Yes | Unique filesystem-safe asset identifier. |
| `kind` | Yes | `sfx` or `music`. |
| `engine` | Yes | `procedural`, `stable-audio-3-small-sfx`, `stable-audio-3-small-music`, or `stable-audio-3-medium`. |
| `preset` | For procedural | Procedural synthesis recipe. Not used by prompt-driven engines. |
| `duration` | Yes | Requested duration in seconds, greater than zero. |
| `seeds` | Yes | One or more integer seeds used for reproducible candidates. |
| `variants_to_keep` | No | Candidate count retained as masters; defaults to `1`. |
| `params` | No | Preset-specific synthesis controls. |
| `prompt` | For AI engines | Positive text prompt retained in provenance. |
| `negative_prompt` | No | Optional CFG comparison input; ignored at `cfg: 1.0`, so manifests reject that combination. |
| `license` | No | Asset license or `NOASSERTION` when undecided. |
| `postprocess` | No | Ordered processing operations. |

Initial procedural presets are `ball_impact`, `beep`, `error_buzz`,
`success`, `victory_jingle`, `whoosh`, and `game_loop`.
`game_loop` requires `kind: music` and may run up to 600 seconds. Every other
procedural preset requires `kind: sfx`, rejects prompt fields, and is capped at
10 seconds so a cue recipe cannot be silently treated as a music track.

Stable Audio 3 Small-SFX requires a non-empty `prompt`, supports durations up
to 120 seconds, and accepts `steps` (`1`–`16`), `cfg` (`0`–`10`), and `apg`
(`0`–`1`) in `params`. The separate MLX runtime must be installed before
generation; manifest validation does not download or load the model. Use it for
non-tonal effects rather than short clean notes or victory jingles.

For a single-event or short-reaction Small-SFX asset intended to deliver in
approximately 1–4 seconds, start with one short literal sentence, at least 3
seeds, and the intended duration when it is 1–3 seconds. Audition before adding
detail: `verify` detects technical problems but cannot recognize perceptual
echo, repetition, model garble, or a semantic mismatch. Change one input at a
time and add one detail only to correct a heard failure. A negative prompt has
no effect at `cfg: 1.0`; use it only in a seed-matched comparison at another
CFG. Try 4 seconds only when the intended duration provides insufficient usable
action, and do not default to 5 seconds merely to add context. See
`docs/stable-audio-sfx.md` for the controlled results and complete workflow.

Stable Audio 3 Small-Music uses the same controls and duration limit, requires
`kind: music`, and shares the isolated MLX runtime. Model output is not assumed
to form a seamless loop; use the `loop` post-processing operation and audition
the resulting boundary. Start music generation at the model's default
`cfg: 1.0`; stronger guidance can overdrive the decoded waveform and should be
auditioned for clipping before use.

Stable Audio 3 Medium accepts the same controls, requires `kind: music`, and
supports durations up to 380 seconds. It uses the larger SAME-L decoder and a
separately pinned model snapshot. Medium is the preferred quality engine for
music and celebratory reactions when its additional weight footprint is
acceptable; Small-Music remains the lighter option. Start at `cfg: 1.0` and
audition raw candidates because the upstream runtime clamps decoded samples to
the 16-bit WAV range before Audio Asset Lab mastering.

### Procedural preset parameters

| Preset | Optional parameters |
| --- | --- |
| `ball_impact` | `material`: `wood`, `metal`, `glass`, or `rubber`; `intensity`: `0`–`1` |
| `beep` | `frequency_hz`: `20`–`20000`; `waveform`: `sine`, `square`, or `triangle` |
| `error_buzz` | `frequency_hz`: `20`–`20000` |
| `success` | `frequency_hz`: `20`–`20000` |
| `victory_jingle` | `root_note`: note such as `C5`; `tone`: `bell`, `marimba`, or `arcade`; `brightness`: `0`–`1` |
| `whoosh` | `brightness`: `0`–`1` |
| `game_loop` | `bpm`: `40`–`240`; `root_note`: note and octave such as `C4` or `F#3` |

## Post-processing

Each item is an object with an `op` field and optional operation settings:

```yaml
postprocess:
  - op: crop
    start_seconds: 0
    duration_seconds: 5
  - op: trim_silence
    threshold_db: -50
  - op: fade
    in_ms: 5
    out_ms: 20
  - op: mono
  - op: peak_normalize
    peak_db: -1
  - op: loop
    crossfade_ms: 80
```

Supported operations will be validated before generation. An unknown operation
is an error rather than being silently ignored. `crop` preserves the complete
generated candidate while limiting the selected master and exports to the
requested range. Put `crop` before `fade` when the extracted clip needs its own
fade-in or fade-out.

## Reproducibility

The manifest, generator version, seed, generated duration, processing steps,
tool versions, file hashes, source paths, output paths, and applicable licenses
are recorded in provenance. Given the same supported environment and manifest,
procedural generation must produce the same samples.

## Path behavior

Build output defaults to the local `library/` and `exports/` directories.
A target consumer repository may be supplied explicitly at export time. The CLI
must never infer or modify a target repository without a requested target path.

Candidate generation refuses to overwrite an existing path by default. Passing
`generate --force` is an explicit request to replace matching candidate files.
