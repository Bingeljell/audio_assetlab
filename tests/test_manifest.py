from __future__ import annotations

import copy
import unittest
from pathlib import Path

from audio_assetlab.manifest import ManifestValidationError, load_manifest, validate_manifest


class ManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = load_manifest(Path("examples/procedural-pack.yaml"))

    def test_example_is_valid(self) -> None:
        self.assertEqual(self.manifest["version"], 1)
        self.assertEqual(len(self.manifest["assets"]), 6)

    def test_duplicate_asset_id_has_field_path(self) -> None:
        invalid = copy.deepcopy(self.manifest)
        invalid["assets"][1]["id"] = invalid["assets"][0]["id"]
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn("assets[1].id", {issue.path for issue in context.exception.issues})

    def test_unknown_parameter_is_rejected(self) -> None:
        invalid = copy.deepcopy(self.manifest)
        invalid["assets"][0]["params"]["typo"] = True
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[0].params.typo",
            {issue.path for issue in context.exception.issues},
        )

    def test_variants_cannot_exceed_seeds(self) -> None:
        invalid = copy.deepcopy(self.manifest)
        invalid["assets"][1]["variants_to_keep"] = 2
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[1].variants_to_keep",
            {issue.path for issue in context.exception.issues},
        )

    def test_stable_audio_sfx_example_is_valid(self) -> None:
        manifest = load_manifest(Path("examples/stable-audio-sfx.yaml"))
        self.assertEqual(
            manifest["assets"][0]["engine"], "stable-audio-3-small-sfx"
        )

    def test_stable_audio_sfx_requires_prompt(self) -> None:
        invalid = copy.deepcopy(
            load_manifest(Path("examples/stable-audio-sfx.yaml"))
        )
        del invalid["assets"][0]["prompt"]
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[0].prompt",
            {issue.path for issue in context.exception.issues},
        )

    def test_stable_audio_sfx_parameters_are_bounded(self) -> None:
        invalid = copy.deepcopy(
            load_manifest(Path("examples/stable-audio-sfx.yaml"))
        )
        invalid["assets"][0]["params"]["steps"] = 17
        invalid["assets"][0]["params"]["cfg"] = 11
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        paths = {issue.path for issue in context.exception.issues}
        self.assertIn("assets[0].params.steps", paths)
        self.assertIn("assets[0].params.cfg", paths)

    def test_stable_audio_music_example_is_valid(self) -> None:
        manifest = load_manifest(Path("examples/stable-audio-music.yaml"))
        self.assertEqual(len(manifest["assets"]), 2)
        self.assertTrue(
            all(
                asset["engine"] == "stable-audio-3-small-music"
                for asset in manifest["assets"]
            )
        )

    def test_stable_audio_music_requires_music_kind(self) -> None:
        invalid = copy.deepcopy(
            load_manifest(Path("examples/stable-audio-music.yaml"))
        )
        invalid["assets"][0]["kind"] = "sfx"
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[0].kind",
            {issue.path for issue in context.exception.issues},
        )

    def test_stable_audio_medium_accepts_music_up_to_380_seconds(self) -> None:
        manifest = copy.deepcopy(
            load_manifest(Path("examples/stable-audio-music.yaml"))
        )
        manifest["assets"] = [manifest["assets"][0]]
        manifest["assets"][0]["engine"] = "stable-audio-3-medium"
        manifest["assets"][0]["duration"] = 380

        validate_manifest(manifest)

    def test_stable_audio_medium_example_is_valid(self) -> None:
        manifest = load_manifest(Path("examples/stable-audio-medium.yaml"))

        self.assertEqual(len(manifest["assets"]), 3)
        self.assertTrue(
            all(
                asset["engine"] == "stable-audio-3-medium"
                for asset in manifest["assets"]
            )
        )
        self.assertEqual(
            [asset["duration"] for asset in manifest["assets"]],
            [5, 10, 15],
        )

    def test_stable_audio_medium_rejects_sfx_and_longer_duration(self) -> None:
        manifest = copy.deepcopy(
            load_manifest(Path("examples/stable-audio-music.yaml"))
        )
        manifest["assets"] = [manifest["assets"][0]]
        manifest["assets"][0]["engine"] = "stable-audio-3-medium"
        manifest["assets"][0]["kind"] = "sfx"
        manifest["assets"][0]["duration"] = 381

        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(manifest)

        paths = {issue.path for issue in context.exception.issues}
        self.assertIn("assets[0].kind", paths)
        self.assertIn("assets[0].duration", paths)

    def test_victory_jingle_example_is_valid(self) -> None:
        manifest = load_manifest(Path("examples/victory-jingle.yaml"))
        self.assertEqual(len(manifest["assets"]), 3)
        self.assertTrue(
            all(asset["preset"] == "victory_jingle" for asset in manifest["assets"])
        )

    def test_victory_jingle_rejects_unknown_tone(self) -> None:
        invalid = copy.deepcopy(
            load_manifest(Path("examples/victory-jingle.yaml"))
        )
        invalid["assets"][0]["params"]["tone"] = "broken"
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[0].params.tone",
            {issue.path for issue in context.exception.issues},
        )

    def test_procedural_sfx_preset_rejects_music_kind(self) -> None:
        invalid = copy.deepcopy(self.manifest)
        invalid["assets"][0]["kind"] = "music"
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[0].kind",
            {issue.path for issue in context.exception.issues},
        )

    def test_game_loop_requires_music_kind(self) -> None:
        invalid = copy.deepcopy(self.manifest)
        game_loop = next(
            asset for asset in invalid["assets"] if asset["preset"] == "game_loop"
        )
        game_loop["kind"] = "sfx"
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[5].kind",
            {issue.path for issue in context.exception.issues},
        )

    def test_procedural_sfx_preset_rejects_track_length_and_prompts(self) -> None:
        invalid = copy.deepcopy(self.manifest)
        invalid["assets"][0]["duration"] = 30
        invalid["assets"][0]["prompt"] = "background track"
        invalid["assets"][0]["negative_prompt"] = "silence"
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        paths = {issue.path for issue in context.exception.issues}
        self.assertIn("assets[0].duration", paths)
        self.assertIn("assets[0].prompt", paths)
        self.assertIn("assets[0].negative_prompt", paths)

    def test_negative_prompt_is_rejected_at_cfg_one(self) -> None:
        invalid = copy.deepcopy(
            load_manifest(Path("examples/stable-audio-sfx.yaml"))
        )
        invalid["assets"][0]["negative_prompt"] = "thud, impact"
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        issue = next(
            issue
            for issue in context.exception.issues
            if issue.path == "assets[0].negative_prompt"
        )
        self.assertIn("ignored when params.cfg is 1.0", issue.message)

    def test_crop_must_fit_inside_generated_duration(self) -> None:
        invalid = copy.deepcopy(
            load_manifest(Path("examples/victory-jingle.yaml"))
        )
        invalid["assets"][0]["postprocess"].insert(
            0,
            {
                "op": "crop",
                "start_seconds": 1.0,
                "duration_seconds": 1.0,
            },
        )
        with self.assertRaises(ManifestValidationError) as context:
            validate_manifest(invalid)
        self.assertIn(
            "assets[0].postprocess[0].duration_seconds",
            {issue.path for issue in context.exception.issues},
        )


if __name__ == "__main__":
    unittest.main()
