from __future__ import annotations

import unittest

from audio_assetlab.audio import db_to_amplitude, peak
from audio_assetlab.processing import AudioBuffer, apply_postprocess


class ProcessingTests(unittest.TestCase):
    def test_peak_normalize_hits_requested_level(self) -> None:
        buffer = AudioBuffer([0.1, -0.25, 0.2], 48000, 1)
        result = apply_postprocess(
            buffer, [{"op": "peak_normalize", "peak_db": -3}]
        )
        self.assertAlmostEqual(peak(result.samples), db_to_amplitude(-3), places=7)

    def test_mono_averages_channels(self) -> None:
        buffer = AudioBuffer([1.0, -1.0, 0.5, 0.25], 48000, 2)
        result = apply_postprocess(buffer, [{"op": "mono"}])
        self.assertEqual(result.channels, 1)
        self.assertEqual(result.samples, [0.0, 0.375])

    def test_loop_crossfade_reduces_only_overlap(self) -> None:
        buffer = AudioBuffer([0.25] * 4800, 48000, 1)
        result = apply_postprocess(
            buffer, [{"op": "loop", "crossfade_ms": 10}]
        )
        self.assertEqual(result.frame_count, 4320)

    def test_crop_is_frame_accurate_and_preserves_channels(self) -> None:
        buffer = AudioBuffer(list(range(20)), 10, 2)
        result = apply_postprocess(
            buffer,
            [
                {
                    "op": "crop",
                    "start_seconds": 0.2,
                    "duration_seconds": 0.3,
                }
            ],
        )
        self.assertEqual(result.channels, 2)
        self.assertEqual(result.frame_count, 3)
        self.assertEqual(result.samples, [4, 5, 6, 7, 8, 9])

    def test_crop_rejects_range_past_available_audio(self) -> None:
        buffer = AudioBuffer([0.25] * 10, 10, 1)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            apply_postprocess(
                buffer,
                [
                    {
                        "op": "crop",
                        "start_seconds": 0.8,
                        "duration_seconds": 0.3,
                    }
                ],
            )


if __name__ == "__main__":
    unittest.main()
