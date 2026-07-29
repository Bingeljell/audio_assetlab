from __future__ import annotations

import tempfile
import unittest
import wave
from pathlib import Path

from audio_assetlab.generate import OutputExistsError, generate_candidates
from audio_assetlab.generators.procedural import synthesize
from audio_assetlab.manifest import load_manifest


class ProceduralTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = load_manifest(Path("examples/procedural-pack.yaml"))

    def test_same_seed_is_sample_deterministic(self) -> None:
        asset = self.manifest["assets"][0]
        first = synthesize(asset, 48000, 142)
        second = synthesize(asset, 48000, 142)
        self.assertEqual(first, second)

    def test_different_seed_changes_seeded_preset(self) -> None:
        asset = self.manifest["assets"][0]
        self.assertNotEqual(
            synthesize(asset, 48000, 142),
            synthesize(asset, 48000, 143),
        )

    def test_candidate_is_24_bit_wav_and_overwrite_is_guarded(self) -> None:
        manifest = {
            **self.manifest,
            "assets": [self.manifest["assets"][1]],
        }
        with tempfile.TemporaryDirectory() as directory:
            candidates = generate_candidates(manifest, Path(directory))
            with wave.open(str(candidates[0].path), "rb") as source:
                self.assertEqual(source.getsampwidth(), 3)
                self.assertEqual(source.getframerate(), 48000)
                self.assertEqual(source.getnchannels(), 1)
            with self.assertRaises(OutputExistsError):
                generate_candidates(manifest, Path(directory))


if __name__ == "__main__":
    unittest.main()
