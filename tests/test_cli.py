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
        help_text = output.getvalue()
        self.assertIn("crop before fade", help_text)
        self.assertIn("duration never chooses a model", help_text)
        self.assertIn("audio-lab engine list", help_text)
        self.assertIn("Three manifest-authoring families", help_text)
        self.assertIn("Deterministic preset -> kind + engine=procedural + preset", help_text)
        self.assertIn(
            "Short/non-tonal SFX -> kind=sfx + engine=stable-audio-3-small-sfx",
            help_text,
        )
        self.assertIn(
            "Music -> kind=music + engine=stable-audio-3-medium + prompt",
            help_text,
        )
        self.assertIn("Start Small-SFX at 3 seconds with 3 seeds", help_text)
        self.assertIn("do not default to 5 seconds", help_text)
        self.assertIn("Verification cannot hear model artifacts", help_text)

    def test_format_is_valid_yaml(self) -> None:
        result, output = self.capture("--format")
        self.assertEqual(result, 0)
        self.assertIn("duration never chooses a model", output)
        self.assertIn("audio-lab engine list", output)
        self.assertIn("stabilityai/stable-audio-3-medium", output)
        self.assertIn("Three manifest-authoring families", output)
        self.assertIn("engine: procedural + preset", output)
        self.assertIn("engine: stable-audio-3-small-sfx + prompt", output)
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
        impact = next(
            asset for asset in manifest["assets"] if asset["id"] == "example-impact"
        )
        self.assertEqual(impact["duration"], 3)
        self.assertEqual(len(impact["seeds"]), 3)
        self.assertIn("echo", impact["negative_prompt"])
        self.assertIn("repeated impacts", impact["negative_prompt"])

    def test_engine_status_help_lists_medium(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as context:
                main(["engine", "status", "--help"])
        self.assertEqual(context.exception.code, 0)
        self.assertIn("stable-audio-3-medium", output.getvalue())

    def test_engine_list_json_is_an_agent_selection_contract(self) -> None:
        result, output = self.capture("engine", "list", "--json")
        payload = json.loads(output)
        self.assertEqual(result, 0)
        self.assertEqual(payload["selection_mode"], "explicit_manifest")
        self.assertFalse(payload["automatic_selection"])
        self.assertEqual(payload["selection_field"], "assets[].engine")
        families = {
            family["family"]: family for family in payload["authoring_families"]
        }
        self.assertEqual(set(families), {
            "deterministic_preset",
            "prompt_driven_sfx",
            "prompt_driven_music",
        })
        self.assertEqual(
            families["prompt_driven_sfx"]["manifest_route"],
            {
                "kind": "sfx",
                "engine": "stable-audio-3-small-sfx",
                "input": "prompt",
            },
        )
        self.assertEqual(
            families["prompt_driven_music"]["manifest_route"]["default_engine"],
            "stable-audio-3-medium",
        )
        short_sfx = payload["short_sfx_workflow"]
        self.assertEqual(short_sfx["initial_generation_duration_seconds"], 3)
        self.assertEqual(short_sfx["conditional_generation_duration_seconds"], 4)
        self.assertEqual(short_sfx["avoid_as_initial_duration_seconds"], 5)
        self.assertEqual(short_sfx["recommended_seed_count"], 3)
        self.assertIn(
            "waveform verification cannot detect perceptual echo",
            " ".join(short_sfx["selection_workflow"]).lower(),
        )
        routes = {item["audio_type"]: item for item in payload["routes"]}
        self.assertEqual(
            routes["short_tonal_sfx"]["manifest_route"],
            {
                "kind": "sfx",
                "engine": "procedural",
                "preset": "victory_jingle",
            },
        )
        self.assertEqual(
            routes["short_non_tonal_sfx"]["manifest_route"]["engine"],
            "stable-audio-3-small-sfx",
        )
        self.assertEqual(
            routes["quality_music_or_musical_reaction"]["manifest_route"],
            {
                "kind": "music",
                "engine": "stable-audio-3-medium",
                "input": "prompt",
            },
        )
        self.assertFalse(routes["speech_or_voice"]["supported"])
        self.assertIsNone(routes["external_audio_import"]["manifest_route"])
        engines = {item["engine"]: item for item in payload["engines"]}
        self.assertEqual(
            engines["stable-audio-3-medium"]["model_id"],
            "stabilityai/stable-audio-3-medium",
        )
        self.assertEqual(
            engines["stable-audio-3-medium"]["max_duration_seconds"],
            380,
        )
        self.assertEqual(
            engines["stable-audio-3-small-sfx"]["kinds"],
            ["sfx"],
        )
        self.assertIn(
            "source material",
            engines["stable-audio-3-small-sfx"]["prompt_guidance"],
        )
        self.assertIn("victory_jingle", engines["procedural"]["presets"])

    def test_engine_list_human_output_explains_routing(self) -> None:
        result, output = self.capture("engine", "list")
        self.assertEqual(result, 0)
        self.assertIn("never inferred from duration", output)
        self.assertIn("stabilityai/stable-audio-3-small-sfx", output)
        self.assertIn("Preferred higher-quality music", output)
        self.assertIn("prompt guidance:", output)
        self.assertIn(
            "short tonal SFX: kind=sfx, engine=procedural, preset=victory_jingle",
            output,
        )
        self.assertIn("speech or voice: not supported", output)
        self.assertIn("start: 3 seconds, 3 seeds", output)
        self.assertIn("verification cannot detect echo", output)
        self.assertIn("Three manifest-authoring families", output)
        self.assertIn("prompt-driven music", output)

    def test_schema_is_valid_json_schema(self) -> None:
        result, output = self.capture("--schema")
        schema = json.loads(output)
        self.assertEqual(result, 0)
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        engine_schema = schema["$defs"]["asset"]["properties"]["engine"]
        self.assertIn("never selects an engine", engine_schema["description"])
        self.assertIn("engine list --json", engine_schema["description"])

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
