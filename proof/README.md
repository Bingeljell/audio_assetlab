# Procedural proof pack

This pack demonstrates the phase-one procedural pipeline:

- Three seeded wooden-ball impact variations
- Electronic confirmation beep
- Error buzz
- UI success sound
- Transition whoosh
- 15.92-second game loop (16 seconds before the 80 ms loop overlap)

`library/masters/` contains processed lossless 24-bit WAV masters.
`exports/` contains compact OGG delivery assets. `library/provenance/` records
the manifest, seed, parameters, processing, hashes, environment, and license
status for every selected variant.

Raw generated candidates are intentionally excluded from Git because they can
be recreated from `examples/procedural-pack.yaml`.

Rebuild into an empty workspace:

```console
uv run audio-lab build examples/procedural-pack.yaml --workspace proof
uv run audio-lab verify examples/procedural-pack.yaml --workspace proof
```

The build refuses to replace this committed pack unless `--force` is supplied.
AI-generated proof assets will be added only after a model integration and its
licensing have been approved.
