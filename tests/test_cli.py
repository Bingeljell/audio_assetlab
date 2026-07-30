from __future__ import annotations

import contextlib
import io
import json
import unittest

import yaml

from audio_assetlab.cli import main


class CliTests(unittest.TestCase):
    def capture(self, *arguments: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = main(arguments)
        return result, output.getvalue()

    def test_help_explains_longer_generation_crop_workflow(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as context:
                main(["--help"])
        self.assertEqual(context.exception.code, 0)
        self.assertIn("crop before fade", output.getvalue())

    def test_format_is_valid_yaml(self) -> None:
        result, output = self.capture("--format")
        self.assertEqual(result, 0)
        manifest = yaml.safe_load(output)
        self.assertEqual(manifest["version"], 1)
        crop_operations = [
            operation
            for asset in manifest["assets"]
            for operation in asset.get("postprocess", [])
            if operation["op"] == "crop"
        ]
        self.assertEqual(
            crop_operations,
            [{"op": "crop", "start_seconds": 0, "duration_seconds": 5}],
        )
        self.assertIn(
            "stable-audio-3-medium",
            {asset["engine"] for asset in manifest["assets"]},
        )

    def test_engine_status_help_lists_medium(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as context:
                main(["engine", "status", "--help"])
        self.assertEqual(context.exception.code, 0)
        self.assertIn("stable-audio-3-medium", output.getvalue())

    def test_schema_is_valid_json_schema(self) -> None:
        result, output = self.capture("--schema")
        schema = json.loads(output)
        self.assertEqual(result, 0)
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

    def test_validate_json_is_machine_readable(self) -> None:
        result, output = self.capture(
            "validate", "examples/procedural-pack.yaml", "--json"
        )
        payload = json.loads(output)
        self.assertEqual(result, 0)
        self.assertTrue(payload["valid"])
        self.assertEqual(payload["assets"], 6)


if __name__ == "__main__":
    unittest.main()
