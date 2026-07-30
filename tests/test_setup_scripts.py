from __future__ import annotations

import importlib.util
import subprocess
import unittest
from pathlib import Path

from audio_assetlab.stable_audio_runtime import (
    MEDIUM_WEIGHTS_REVISION,
    TEXT_ENCODER_WEIGHTS_REVISION,
    WEIGHTS_REVISION,
)


class SetupScriptTests(unittest.TestCase):
    def test_setup_help_lists_medium_and_updated_all_size(self) -> None:
        result = subprocess.run(
            ["scripts/setup-stable-audio-mlx", "--help"],
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("--download-medium", result.stdout)
        self.assertIn("~5.2 GB", result.stdout)
        self.assertIn("~7.3 GB for all three engines", result.stdout)

    def test_fetcher_pins_medium_and_shared_revisions_separately(self) -> None:
        script = Path("scripts/fetch_stable_audio_weights.py")
        spec = importlib.util.spec_from_file_location(
            "fetch_stable_audio_weights",
            script,
        )
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        self.assertEqual(module.SMALL_REVISION, WEIGHTS_REVISION)
        self.assertEqual(module.MEDIUM_REVISION, MEDIUM_WEIGHTS_REVISION)
        self.assertEqual(
            module.TEXT_ENCODER_REVISION,
            TEXT_ENCODER_WEIGHTS_REVISION,
        )
        medium_files = module.ENGINE_FILES["medium"]
        self.assertEqual(
            medium_files["models/mlx/dit_medium_f16.npz"][1],
            MEDIUM_WEIGHTS_REVISION,
        )
        self.assertIn(
            "models/mlx/same_l_decoder_f32.npz",
            medium_files,
        )
        self.assertNotIn(
            "models/mlx/same_l_encoder_f32.npz",
            medium_files,
        )


if __name__ == "__main__":
    unittest.main()
