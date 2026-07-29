from __future__ import annotations

import tempfile
import unittest
import wave
from pathlib import Path

from audio_assetlab.generate import OutputExistsError, generate_candidates
from audio_assetlab.audio import peak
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

    def test_victory_jingle_is_clean_and_timbres_are_distinct(self) -> None:
        manifest = load_manifest(Path("examples/victory-jingle.yaml"))
        generated = [
            synthesize(asset, 48000, asset["seeds"][0])
            for asset in manifest["assets"]
        ]
        for samples in generated:
            self.assertGreater(peak(samples), 0.1)
            self.assertLess(peak(samples), 1.0)
        self.assertNotEqual(generated[0], generated[1])
        self.assertNotEqual(generated[1], generated[2])


if __name__ == "__main__":
    unittest.main()
