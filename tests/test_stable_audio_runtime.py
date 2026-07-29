from __future__ import annotations

import json
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch

from audio_assetlab.stable_audio_runtime import (
    REQUIRED_WEIGHTS,
    STABLE_AUDIO_MUSIC_ENGINE,
    STABLE_AUDIO_SFX_ENGINE,
    SOURCE_REVISION,
    WEIGHTS_REVISION,
    RuntimeStatus,
    generate_candidate,
    inspect_runtime,
)


class StableAudioRuntimeTests(unittest.TestCase):
    def test_missing_runtime_is_reported_without_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "missing"
            status = inspect_runtime(runtime)
            self.assertFalse(status.ready)
            self.assertFalse(status.source_present)
            self.assertEqual(len(status.missing_weights), 3)
            self.assertFalse(runtime.exists())

    def test_music_status_requires_music_diffusion_weight(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "missing"
            status = inspect_runtime(
                runtime,
                engine=STABLE_AUDIO_MUSIC_ENGINE,
            )
            self.assertIn(
                "models/mlx/dit_sm-music_f16.npz",
                status.missing_weights,
            )
            self.assertNotIn(
                "models/mlx/dit_sm-sfx_f16.npz",
                status.missing_weights,
            )

    def test_symlinked_weights_report_pinned_snapshot_revision(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = root / "runtime" / "optimized" / "mlx"
            (runtime / "scripts").mkdir(parents=True)
            (runtime / "scripts" / "sa3_mlx.py").write_text(
                "# fake runtime marker\n",
                encoding="utf-8",
            )
            interpreter = runtime / ".venv" / "bin" / "python"
            interpreter.parent.mkdir(parents=True)
            interpreter.write_text("", encoding="utf-8")
            snapshot = root / "cache" / "snapshots" / WEIGHTS_REVISION / "MLX"
            snapshot.mkdir(parents=True)
            for relative_path in REQUIRED_WEIGHTS:
                target = snapshot / Path(relative_path).name
                target.write_bytes(b"test")
                link = runtime / relative_path
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(target)

            with patch(
                "audio_assetlab.stable_audio_runtime._source_revision",
                return_value=SOURCE_REVISION,
            ):
                status = inspect_runtime(runtime)

            self.assertTrue(status.ready)
            self.assertEqual(status.weights_revision, WEIGHTS_REVISION)
            self.assertTrue(status.as_dict()["weights"]["matches"])

    def test_adapter_passes_engine_seed_and_offline_environment(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "mlx"
            interpreter = runtime / ".venv" / "bin" / "python"
            script = runtime / "scripts" / "sa3_mlx.py"
            interpreter.parent.mkdir(parents=True)
            script.parent.mkdir(parents=True)
            script.write_text("# fake runtime marker\n", encoding="utf-8")
            interpreter.write_text(
                textwrap.dedent(
                    """\
                    #!/usr/bin/env python3
                    import json
                    import os
                    import sys
                    import wave
                    from pathlib import Path

                    arguments = sys.argv[2:]
                    output = Path(arguments[arguments.index("--out") + 1])
                    seconds = float(arguments[arguments.index("--seconds") + 1])
                    output.parent.mkdir(parents=True, exist_ok=True)
                    with wave.open(str(output), "wb") as target:
                        target.setnchannels(2)
                        target.setsampwidth(2)
                        target.setframerate(44100)
                        target.writeframes(b"\\x00\\x00\\x00\\x00" * round(seconds * 44100))
                    (output.parent / "invocation.json").write_text(
                        json.dumps({
                            "arguments": arguments,
                            "offline": os.environ.get("HF_HUB_OFFLINE"),
                        }),
                        encoding="utf-8",
                    )
                    """
                ),
                encoding="utf-8",
            )
            interpreter.chmod(0o755)
            status = RuntimeStatus(
                engine=STABLE_AUDIO_MUSIC_ENGINE,
                path=runtime,
                source_present=True,
                source_revision=SOURCE_REVISION,
                source_revision_matches=True,
                environment_present=True,
                missing_weights=(),
                weights_revision=WEIGHTS_REVISION,
            )
            output = Path(directory) / "candidate.wav"
            asset = {
                "engine": STABLE_AUDIO_MUSIC_ENGINE,
                "prompt": "short glass crash",
                "negative_prompt": "music",
                "duration": 0.1,
                "params": {"steps": 8, "cfg": 3.0, "apg": 1.0},
            }

            with patch(
                "audio_assetlab.stable_audio_runtime.require_runtime",
                return_value=status,
            ):
                metadata = generate_candidate(asset, 4321, output)

            invocation = json.loads(
                (output.parent / "invocation.json").read_text(encoding="utf-8")
            )
            arguments = invocation["arguments"]
            self.assertEqual(arguments[arguments.index("--seed") + 1], "4321")
            self.assertEqual(arguments[arguments.index("--dit") + 1], "sm-music")
            self.assertEqual(
                arguments[arguments.index("--prompt") + 1], "short glass crash"
            )
            self.assertEqual(invocation["offline"], "1")
            self.assertEqual(metadata["sample_rate"], 44100)
            self.assertEqual(metadata["channels"], "stereo")
            self.assertEqual(metadata["weights_revision"], WEIGHTS_REVISION)
            self.assertEqual(
                metadata["model_id"],
                "stabilityai/stable-audio-3-small-music",
            )


if __name__ == "__main__":
    unittest.main()
