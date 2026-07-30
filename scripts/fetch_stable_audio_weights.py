#!/usr/bin/env python3
"""Fetch selected pinned Stable Audio MLX files into the shared HF cache."""

from __future__ import annotations

import argparse
from pathlib import Path

MODEL_ID = "stabilityai/stable-audio-3-optimized"
SMALL_REVISION = "08c64b96b1e59942aade69759f60fb88c58c90c4"
MEDIUM_REVISION = "06debc30bee4d94aa6a93e5f100d73245c02e5b0"
TEXT_ENCODER_REVISION = SMALL_REVISION
SHARED_FILES = {
    "models/mlx/t5gemma_f16.npz": (
        "MLX/t5gemma_f16.npz",
        TEXT_ENCODER_REVISION,
    ),
}
ENGINE_FILES = {
    "sfx": {
        "models/mlx/dit_sm-sfx_f16.npz": (
            "MLX/dit_sm-sfx_f16.npz",
            SMALL_REVISION,
        ),
        "models/mlx/same_s_decoder_f32.npz": (
            "MLX/same_s_decoder_f32.npz",
            SMALL_REVISION,
        ),
    },
    "music": {
        "models/mlx/dit_sm-music_f16.npz": (
            "MLX/dit_sm-music_f16.npz",
            SMALL_REVISION,
        ),
        "models/mlx/same_s_decoder_f32.npz": (
            "MLX/same_s_decoder_f32.npz",
            SMALL_REVISION,
        ),
    },
    "medium": {
        "models/mlx/dit_medium_f16.npz": (
            "MLX/dit_medium_f16.npz",
            MEDIUM_REVISION,
        ),
        "models/mlx/same_l_decoder_f32.npz": (
            "MLX/same_l_decoder_f32.npz",
            MEDIUM_REVISION,
        ),
    },
}


def main() -> int:
    from huggingface_hub import hf_hub_download

    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument(
        "--engine",
        choices=sorted(ENGINE_FILES),
        action="append",
        required=True,
        help="weight family to fetch; repeat to fetch both",
    )
    args = parser.parse_args()
    runtime = args.runtime.resolve()
    files = dict(SHARED_FILES)
    for engine in args.engine:
        files.update(ENGINE_FILES[engine])

    for local_relative, (remote_name, revision) in files.items():
        target = runtime / local_relative
        if target.exists():
            resolved = target.resolve()
            if revision not in resolved.parts:
                raise SystemExit(
                    f"refusing to replace weight from another revision: {target}"
                )
            print(f"present: {target}")
            continue
        if target.is_symlink():
            raise SystemExit(f"refusing to replace broken weight symlink: {target}")
        cached = Path(
            hf_hub_download(
                repo_id=MODEL_ID,
                filename=remote_name,
                revision=revision,
            )
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(cached)
        print(f"linked: {target} -> {cached}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
