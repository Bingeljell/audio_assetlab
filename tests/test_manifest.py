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


if __name__ == "__main__":
    unittest.main()
