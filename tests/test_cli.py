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

    def test_format_is_valid_yaml(self) -> None:
        result, output = self.capture("--format")
        self.assertEqual(result, 0)
        self.assertEqual(yaml.safe_load(output)["version"], 1)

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
