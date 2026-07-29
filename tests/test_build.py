from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
