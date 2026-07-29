"""Command-line interface for Audio Asset Lab."""

from __future__ import annotations

import argparse
import json
import sys
from importlib.resources import files
from pathlib import Path
from typing import Sequence

from audio_assetlab import __version__
from audio_assetlab.generate import OutputExistsError, generate_candidates
from audio_assetlab.manifest import ManifestValidationError, load_manifest


def _resource_text(name: str) -> str:
    return files("audio_assetlab.resources").joinpath(name).read_text(encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audio-lab",
        description=(
            "Generate reproducible audio assets from a manifest. "
            "Use --format for a YAML template or --schema for JSON Schema."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    discovery = parser.add_mutually_exclusive_group()
    discovery.add_argument(
        "--format",
        action="store_true",
        help="print a documented YAML manifest template and exit",
    )
    discovery.add_argument(
        "--schema",
        action="store_true",
        help="print the machine-readable manifest JSON Schema and exit",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    validate_parser = subparsers.add_parser(
        "validate",
        help="validate a YAML manifest without generating audio",
    )
    validate_parser.add_argument("manifest", type=Path, help="path to a YAML manifest")
    validate_parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable validation result",
    )
    generate_parser = subparsers.add_parser(
        "generate",
        help="generate deterministic WAV candidates without post-processing",
    )
    generate_parser.add_argument("manifest", type=Path, help="path to a YAML manifest")
    generate_parser.add_argument(
        "--output",
        type=Path,
        default=Path("library/candidates"),
        help="candidate root directory (default: library/candidates)",
    )
    generate_parser.add_argument(
        "--force",
        action="store_true",
        help="explicitly replace candidate files that already exist",
    )
    generate_parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable generation result",
    )
    return parser


def _validate_command(path: Path, *, as_json: bool) -> int:
    try:
        manifest = load_manifest(path)
    except ManifestValidationError as error:
        if as_json:
            print(
                json.dumps(
                    {
                        "valid": False,
                        "manifest": str(path),
                        "errors": [
                            {"path": issue.path, "message": issue.message}
                            for issue in error.issues
                        ],
                    },
                    indent=2,
                )
            )
        else:
            print(f"Invalid manifest: {path}", file=sys.stderr)
            for issue in error.issues:
                print(f"  {issue.path}: {issue.message}", file=sys.stderr)
        return 2

    asset_count = len(manifest["assets"])
    if as_json:
        print(
            json.dumps(
                {
                    "valid": True,
                    "manifest": str(path),
                    "project": manifest["project"],
                    "assets": asset_count,
                },
                indent=2,
            )
        )
    else:
        print(f"Valid manifest: {path} ({asset_count} assets)")
    return 0


def _generate_command(
    path: Path,
    *,
    output: Path,
    force: bool,
    as_json: bool,
) -> int:
    try:
        manifest = load_manifest(path)
        candidates = generate_candidates(manifest, output, force=force)
    except ManifestValidationError as error:
        if as_json:
            print(
                json.dumps(
                    {
                        "generated": False,
                        "manifest": str(path),
                        "errors": [
                            {"path": issue.path, "message": issue.message}
                            for issue in error.issues
                        ],
                    },
                    indent=2,
                )
            )
        else:
            print(f"Invalid manifest: {path}", file=sys.stderr)
            for issue in error.issues:
                print(f"  {issue.path}: {issue.message}", file=sys.stderr)
        return 2
    except OutputExistsError as error:
        if as_json:
            print(
                json.dumps(
                    {
                        "generated": False,
                        "manifest": str(path),
                        "error": str(error),
                    },
                    indent=2,
                )
            )
        else:
            print(f"Generation stopped: {error}", file=sys.stderr)
        return 3

    if as_json:
        print(
            json.dumps(
                {
                    "generated": True,
                    "manifest": str(path),
                    "project": manifest["project"],
                    "candidates": [
                        {
                            "asset_id": candidate.asset_id,
                            "seed": candidate.seed,
                            "path": str(candidate.path),
                            "sample_rate": candidate.sample_rate,
                            "channels": candidate.channels,
                            "duration": candidate.duration,
                        }
                        for candidate in candidates
                    ],
                },
                indent=2,
            )
        )
    else:
        print(f"Generated {len(candidates)} candidates for {manifest['project']}:")
        for candidate in candidates:
            print(f"  {candidate.path}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the Audio Asset Lab CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.format:
        print(_resource_text("manifest-template.yaml"), end="")
        return 0
    if args.schema:
        schema = json.loads(_resource_text("manifest.schema.json"))
        print(json.dumps(schema, indent=2))
        return 0
    if args.command == "validate":
        return _validate_command(args.manifest, as_json=args.json)
    if args.command == "generate":
        return _generate_command(
            args.manifest,
            output=args.output,
            force=args.force,
            as_json=args.json,
        )

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
