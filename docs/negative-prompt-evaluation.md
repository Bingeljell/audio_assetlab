# Negative-prompt evaluation

## Finding that motivated the test

The pinned Stable Audio 3 MLX runtime uses `negative_prompt` as the
classifier-free-guidance unconditional branch. It constructs that branch only
when `cfg` is not `1.0`. A manifest that combines a negative prompt with
`cfg: 1.0` records and passes the text to the subprocess, but the runtime
explicitly ignores it and produces the same conditioned sample it would have
produced without the negative prompt.

`examples/negative-prompt-evaluation.yaml` tests both that implementation fact
and the perceptual value of negative prompting for the reported bell-like
failure.

## Experiment design

The identity controls use the original positive prompt, seed `54101`, Medium
model, six-second generation, sampler settings, and post-processing. The only
difference is whether the original negative prompt is present. Both use
`cfg: 1.0`, so their raw candidates and processed masters should be identical.

The blinded comparison uses three conditions and seeds `54101`, `54102`, and
`54103`. Every input is held constant except the negative-prompt text. All
three conditions use `cfg: 3.0`, the value in the upstream runtime's negative-
prompt example. This makes the no-negative condition a valid CFG control with
an empty unconditional branch.

This matrix deliberately retains the Medium music engine and six-second
generation. It measures the marginal effect of negative prompting on the
reported setup; it does not test whether Medium is the right model for a
non-tonal transition effect.

## Procedure

Build into a disposable workspace:

```console
.venv/bin/audio-lab validate examples/negative-prompt-evaluation.yaml
.venv/bin/audio-lab build examples/negative-prompt-evaluation.yaml \
  --workspace /tmp/audio-assetlab-negative-prompt-evaluation
```

First compare the SHA-256 hashes of the `np-control-d` and `np-control-e` raw
candidates and masters. Matching pairs confirm that the negative prompt has no
effect at `cfg: 1.0`.

Then audition `np-eval-a`, `np-eval-b`, and `np-eval-c` without reading the
condition key below. Listen to each full raw candidate before its cropped
master so the fixed crop does not hide or create an apparent difference.
Randomize the order within each seed when possible.

Score each clip from 1 to 5 on:

- target match: airy paper-and-air swipe rather than a musical event
- bell or pitched resonance: 1 is dominant ringing; 5 is absent
- transient quality: crisp but soft rather than impact-like
- motion: convincing fast lateral rise
- artifacts: 1 is obvious garble or clipping; 5 is clean
- overall usability: acceptable as the intended editorial transition

Compare conditions within each seed, then compare the median and acceptance
rate across all three seeds. Treat a negative prompt as useful only if it
improves at least two of the three seeds without a material loss in cleanliness
or target match. Three seeds are directional evidence, not a general model
benchmark.

## Condition key

Read only after scoring:

- `np-eval-a`: original broad negative prompt
- `np-eval-b`: no negative prompt
- `np-eval-c`: short bell-specific negative prompt
- `np-control-d`: no negative prompt at `cfg: 1.0`
- `np-control-e`: original negative prompt at `cfg: 1.0`

## Medium result

Manual audition on 2026-08-03 rejected all nine CFG comparison masters. Every
condition produced bell- or organ-like sounds, and none produced a swoosh. The
original broad negative prompt and the focused anti-bell prompt therefore
provided no practical value in this Medium setup. This result does not show
that negative prompts are universally ineffective; it shows that neither
negative prompt could overcome the music model's prior for this non-tonal SFX
request.

The identity controls were also byte-identical at both the raw candidate and
processed master stages. That confirms empirically that the original negative
prompt had no influence at `cfg: 1.0`.

## Small-SFX follow-up

`examples/swoosh-negative-prompt-evaluation.yaml` moves the request to
`stable-audio-3-small-sfx`, uses the validated three-second starting duration,
and replaces abstract editorial language with a concrete, unpitched Foley
description. Stereo output preserves the requested lateral sense of motion;
downmixing can be evaluated after selecting a useful condition.

The three seed-matched conditions separate guidance from negative prompting:

- `swoosh-eval-a`: `cfg: 1.0`, no negative prompt
- `swoosh-eval-b`: `cfg: 3.0`, no negative prompt
- `swoosh-eval-c`: `cfg: 3.0`, focused anti-tonal negative prompt

Compare `b` with `c` to measure the negative prompt's marginal value at the
same CFG. Compare both with `a` to determine whether enabling stronger guidance
is itself helpful or harmful. A negative prompt earns a place in the agent's
default workflow only if `c` beats `b` across seeds without losing to the
clean `cfg: 1.0` baseline.
