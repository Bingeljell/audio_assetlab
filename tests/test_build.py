from __future__ import annotations

import json
import math
import struct
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from audio_assetlab.build import BuildOutputExistsError, build_manifest
from audio_assetlab.manifest import load_manifest
from audio_assetlab.verify import verify_workspace


class BuildTests(unittest.TestCase):
    def setUp(self) -> None:
        source = load_manifest(Path("examples/procedural-pack.yaml"))
        self.manifest = {
            **source,
            "project": "test-build",
            "defaults": {**source["defaults"], "exports": ["wav", "ogg", "mp3"]},
            "assets": [source["assets"][1]],
        }

    def test_build_exports_provenance_and_verifies(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            built = build_manifest(
                self.manifest,
                Path("examples/procedural-pack.yaml"),
                workspace,
            )
            self.assertEqual(len(built), 1)
            item = built[0]
            self.assertTrue(item.master_path.is_file())
            self.assertEqual({path.suffix for path in item.export_paths}, {".wav", ".ogg", ".mp3"})
            record = json.loads(item.provenance_path.read_text(encoding="utf-8"))
            self.assertEqual(record["generation"]["seed"], 210)
            self.assertEqual(record["licenses"]["model"], "not applicable")
            self.assertEqual(verify_workspace(self.manifest, workspace), [])
            with self.assertRaises(BuildOutputExistsError):
                build_manifest(
                    self.manifest,
                    Path("examples/procedural-pack.yaml"),
                    workspace,
                )

    def test_crop_shortens_master_and_is_recorded_in_provenance(self) -> None:
        manifest = {
            **self.manifest,
            "project": "test-crop",
            "defaults": {**self.manifest["defaults"], "exports": ["wav"]},
            "assets": [
                {
                    **self.manifest["assets"][0],
                    "postprocess": [
                        {
                            "op": "crop",
                            "start_seconds": 0.05,
                            "duration_seconds": 0.1,
                        },
                        {"op": "fade", "in_ms": 2, "out_ms": 20},
                        {"op": "peak_normalize", "peak_db": -3},
                    ],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            built = build_manifest(
                manifest,
                Path("examples/procedural-pack.yaml"),
                workspace,
            )
            with wave.open(str(built[0].master_path), "rb") as master:
                self.assertAlmostEqual(
                    master.getnframes() / master.getframerate(),
                    0.1,
                    places=6,
                )
            record = json.loads(
                built[0].provenance_path.read_text(encoding="utf-8")
            )
            self.assertEqual(record["postprocess"][0]["op"], "crop")
            self.assertEqual(
                record["postprocess"][0]["duration_seconds"],
                0.1,
            )
            self.assertEqual(verify_workspace(manifest, workspace), [])

    def test_stable_audio_candidate_is_mastered_and_provenance_is_recorded(
        self,
    ) -> None:
        manifest = load_manifest(Path("examples/stable-audio-sfx.yaml"))
        manifest["defaults"]["exports"] = ["wav"]
        manifest["assets"][0]["duration"] = 0.1
        manifest["assets"][0]["seeds"] = [7101]
        manifest["assets"][0]["variants_to_keep"] = 1

        def fake_generate(asset, seed, path):
            path.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(path), "wb") as output:
                output.setnchannels(2)
                output.setsampwidth(2)
                output.setframerate(44100)
                frames = bytearray()
                for index in range(round(asset["duration"] * 44100)):
                    sample = round(
                        math.sin(math.tau * 440 * index / 44100) * 12000
                    )
                    frames.extend(struct.pack("<hh", sample, sample))
                output.writeframes(frames)
            return {
                "sample_rate": 44100,
                "channels": "stereo",
                "duration": asset["duration"],
                "source_revision": "source-revision",
                "weights_revision": "weights-revision",
                "model_id": "stabilityai/stable-audio-3-small-sfx",
                "optimized_model_id": "stabilityai/stable-audio-3-optimized",
                "stdout": "",
            }

        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            with patch(
                "audio_assetlab.generate.generate_stable_audio_candidate",
                side_effect=fake_generate,
            ):
                built = build_manifest(
                    manifest,
                    Path("examples/stable-audio-sfx.yaml"),
                    workspace,
                )

            item = built[0]
            with wave.open(str(item.master_path), "rb") as master:
                self.assertEqual(master.getframerate(), 48000)
                self.assertEqual(master.getnchannels(), 2)
                self.assertEqual(master.getsampwidth(), 3)
            record = json.loads(item.provenance_path.read_text(encoding="utf-8"))
            self.assertEqual(
                record["generator"]["model"],
                "stabilityai/stable-audio-3-small-sfx",
            )
            self.assertEqual(
                record["generator"]["runtime_source_revision"],
                "source-revision",
            )
            self.assertEqual(
                record["generator"]["model_revision"], "weights-revision"
            )
            self.assertEqual(
                record["licenses"]["model"], "Stability AI Community License"
            )
            self.assertEqual(record["licenses"]["text_encoder"], "Gemma Terms of Use")
            self.assertEqual(verify_workspace(manifest, workspace), [])

    def test_stable_audio_music_uses_music_model_in_provenance(self) -> None:
        manifest = load_manifest(Path("examples/stable-audio-music.yaml"))
        manifest["defaults"]["exports"] = ["wav"]
        manifest["assets"] = [manifest["assets"][1]]
        manifest["assets"][0]["duration"] = 0.1
        manifest["assets"][0]["seeds"] = [8201]
        manifest["assets"][0]["variants_to_keep"] = 1
        manifest["assets"][0]["postprocess"] = []

        def fake_generate(asset, seed, path):
            path.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(path), "wb") as output:
                output.setnchannels(2)
                output.setsampwidth(2)
                output.setframerate(44100)
                frames = bytearray()
                for index in range(round(asset["duration"] * 44100)):
                    sample = round(
                        math.sin(math.tau * 220 * index / 44100) * 12000
                    )
                    frames.extend(struct.pack("<hh", sample, sample))
                output.writeframes(frames)
            return {
                "sample_rate": 44100,
                "channels": "stereo",
                "duration": asset["duration"],
                "source_revision": "source-revision",
                "weights_revision": "weights-revision",
                "model_id": "stabilityai/stable-audio-3-small-music",
                "optimized_model_id": "stabilityai/stable-audio-3-optimized",
                "stdout": "",
            }

        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            with patch(
                "audio_assetlab.generate.generate_stable_audio_candidate",
                side_effect=fake_generate,
            ):
                built = build_manifest(
                    manifest,
                    Path("examples/stable-audio-music.yaml"),
                    workspace,
                )

            record = json.loads(
                built[0].provenance_path.read_text(encoding="utf-8")
            )
            self.assertEqual(
                record["generator"]["model"],
                "stabilityai/stable-audio-3-small-music",
            )
            self.assertEqual(record["generator"]["engine"], manifest["assets"][0]["engine"])
            self.assertEqual(
                record["licenses"]["model"],
                "Stability AI Community License",
            )
            self.assertEqual(verify_workspace(manifest, workspace), [])

    def test_stable_audio_medium_records_distinct_model_revisions(self) -> None:
        manifest = load_manifest(Path("examples/stable-audio-music.yaml"))
        manifest["project"] = "test-medium"
        manifest["defaults"]["exports"] = ["wav"]
        manifest["assets"] = [manifest["assets"][1]]
        manifest["assets"][0]["engine"] = "stable-audio-3-medium"
        manifest["assets"][0]["duration"] = 0.1
        manifest["assets"][0]["seeds"] = [95017]
        manifest["assets"][0]["variants_to_keep"] = 1
        manifest["assets"][0]["postprocess"] = []

        def fake_generate(asset, seed, path):
            path.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(path), "wb") as output:
                output.setnchannels(2)
                output.setsampwidth(2)
                output.setframerate(44100)
                frames = bytearray()
                for index in range(round(asset["duration"] * 44100)):
                    sample = round(
                        math.sin(math.tau * 330 * index / 44100) * 12000
                    )
                    frames.extend(struct.pack("<hh", sample, sample))
                output.writeframes(frames)
            return {
                "sample_rate": 44100,
                "channels": "stereo",
                "duration": asset["duration"],
                "source_revision": "source-revision",
                "weights_revision": "medium-weights-revision",
                "text_encoder_weights_revision": "text-weights-revision",
                "model_id": "stabilityai/stable-audio-3-medium",
                "optimized_model_id": "stabilityai/stable-audio-3-optimized",
                "stdout": "",
            }

        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            with patch(
                "audio_assetlab.generate.generate_stable_audio_candidate",
                side_effect=fake_generate,
            ):
                built = build_manifest(
                    manifest,
                    Path("examples/stable-audio-music.yaml"),
                    workspace,
                )

            record = json.loads(
                built[0].provenance_path.read_text(encoding="utf-8")
            )
            self.assertEqual(
                record["generator"]["model"],
                "stabilityai/stable-audio-3-medium",
            )
            self.assertEqual(
                record["generator"]["model_revision"],
                "medium-weights-revision",
            )
            self.assertEqual(
                record["generator"]["text_encoder_revision"],
                "text-weights-revision",
            )
            self.assertEqual(verify_workspace(manifest, workspace), [])


if __name__ == "__main__":
    unittest.main()
