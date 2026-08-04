"""Command-line interface for Audio Asset Lab."""

from __future__ import annotations

import argparse
import json
import sys
from importlib.resources import files
from pathlib import Path
from typing import Sequence

from audio_assetlab import __version__
from audio_assetlab.build import (
    BuildOutputExistsError,
    ExportToolError,
    build_manifest,
)
from audio_assetlab.engine_catalog import (
    AGENT_RULES,
    AUTHORING_FAMILIES,
    ENGINE_CATALOG,
    ROUTING_GUIDE,
    SHORT_SFX_WORKFLOW,
    engine_catalog_payload,
)
from audio_assetlab.generate import OutputExistsError, generate_candidates
from audio_assetlab.manifest import ManifestValidationError, load_manifest
from audio_assetlab.stable_audio_runtime import (
    ENGINE_CONFIGS,
    StableAudioRuntimeError,
    inspect_runtime,
)
from audio_assetlab.verify import verify_workspace


def _resource_text(name: str) -> str:
    return files("audio_assetlab.resources").joinpath(name).read_text(encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audio-lab",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Generate reproducible audio assets from a manifest. "
            "Use --format for a YAML template or --schema for JSON Schema."
        ),
        epilog=(
            "Three manifest-authoring families (all assets also need id, duration, seeds):\n"
            "  1. Deterministic preset -> kind + engine=procedural + preset\n"
            "     Individual cues only. Never assemble a music track from SFX presets.\n"
            "     game_loop is only an explicitly requested basic synthetic loop.\n"
            "  2. Short/non-tonal SFX -> kind=sfx + "
            "engine=stable-audio-3-small-sfx + prompt\n"
            "  3. Music -> kind=music + engine=stable-audio-3-medium + prompt\n"
            "     Use stable-audio-3-small-music only for the lighter music runtime.\n"
            "     Songs, scores, background tracks, and video beds always use a music model.\n"
            "Engine selection is explicit; duration never chooses a model.\n"
            "  Run `audio-lab engine list` for manifest routes and exact model IDs.\n"
            "\nShort prompt-driven SFX workflow (intended delivery 1-4 seconds):\n"
            "  Start with one short literal sentence and at least 3 seeds.\n"
            "  For a 1-3 second target, generate the intended duration first.\n"
            "  Add one detail only after audition identifies a failure.\n"
            "  negative_prompt is ignored at cfg=1.0; omit it by default.\n"
            "  Verification cannot hear model artifacts.\n"
            "\nShort music workflow:\n"
            "  Generate enough musical context, then apply crop before fade."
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
        help="generate reproducible seeded WAV candidates without post-processing",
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
    build_parser = subparsers.add_parser(
        "build",
        help="generate, process, export, and write provenance",
        description=(
            "Generate candidates, apply ordered post-processing such as crop and "
            "fade, export delivery files, and write provenance."
        ),
        epilog=(
            "For a short model-generated reaction, request a longer asset duration "
            "and put crop before fade in the manifest postprocess list."
        ),
    )
    build_parser.add_argument("manifest", type=Path, help="path to a YAML manifest")
    build_parser.add_argument(
        "--workspace",
        type=Path,
        default=Path("."),
        help="workspace containing library/ and exports/ (default: current directory)",
    )
    build_parser.add_argument(
        "--target",
        type=Path,
        help="explicit consumer directory that receives delivery exports",
    )
    build_parser.add_argument(
        "--force",
        action="store_true",
        help="explicitly replace matching generated files and exports",
    )
    build_parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable build result",
    )
    verify_parser = subparsers.add_parser(
        "verify",
        help="verify built audio, exports, hashes, and provenance",
    )
    verify_parser.add_argument("manifest", type=Path, help="path to a YAML manifest")
    verify_parser.add_argument(
        "--workspace",
        type=Path,
        default=Path("."),
        help="workspace containing library/ and exports/ (default: current directory)",
    )
    verify_parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable verification result",
    )
    engine_parser = subparsers.add_parser(
        "engine",
        help="list engines or inspect optional runtimes without loading models",
        description=(
            "Discover which engine fits an asset or inspect an optional runtime. "
            "Engine choice is explicit in assets[].engine; duration does not select it."
        ),
    )
    engine_subparsers = engine_parser.add_subparsers(
        dest="engine_command", metavar="ENGINE_COMMAND"
    )
    engine_list_parser = engine_subparsers.add_parser(
        "list",
        help="explain engine selection, models, limits, and manifest inputs",
    )
    engine_list_parser.add_argument(
        "--json",
        action="store_true",
        help="emit the machine-readable engine selection catalog",
    )
    engine_status_parser = engine_subparsers.add_parser(
        "status",
        help="report installation status for an optional engine",
    )
    engine_status_parser.add_argument(
        "engine",
        choices=sorted(ENGINE_CONFIGS),
    )
    engine_status_parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable runtime status",
    )
    return parser


def _engine_list_command(*, as_json: bool) -> int:
    payload = engine_catalog_payload()
    if as_json:
        print(json.dumps(payload, indent=2))
        return 0

    print("Engine selection: explicit in assets[].engine (never inferred from duration)")
    print()
    print("Agent rules")
    for label, rule in AGENT_RULES.items():
        print(f"  {label}: {rule}")
    print()
    print("Three manifest-authoring families")
    for index, family in enumerate(AUTHORING_FAMILIES, start=1):
        route = family["manifest_route"]
        fields = ", ".join(f"{key}={value}" for key, value in route.items())
        print(f"  {index}. {family['label']}: {fields}")
        print(f"     choose for: {family['choose_for']}")
        required = ", ".join(family["required_asset_fields"])
        print(f"     required asset fields: {required}")
    print()
    print("Audio-type routing")
    for route in ROUTING_GUIDE:
        label = route["label"]
        manifest_route = route["manifest_route"]
        if not route["supported"]:
            print(f"  {label}: not supported — {route['reason']}")
            continue
        fields = ", ".join(f"{key}={value}" for key, value in manifest_route.items())
        print(f"  {label}: {fields}")
    print()
    print("Short prompt-driven SFX workflow")
    print(
        "  start: intended 1-3 second duration, "
        f"{SHORT_SFX_WORKFLOW['recommended_seed_count']} seeds, one literal sentence"
    )
    print(
        "  conditional: try "
        f"{SHORT_SFX_WORKFLOW['conditional_generation_duration_seconds']} seconds "
        "only when needed and audition it"
    )
    print(
        "  avoid: do not default to "
        f"{SHORT_SFX_WORKFLOW['avoid_as_initial_duration_seconds']} seconds for "
        "a short effect"
    )
    print("  iterate: audition, reject weak seeds, then change one input at a time")
    print("  negative prompt: ignored at cfg=1.0; omit it by default")
    print("  warning: verification cannot detect echo, repetition, or model garble")
    print()
    print("Engine details")
    for item in ENGINE_CATALOG:
        print(item["engine"])
        print(f"  model: {item['model_id'] or 'none (built-in synthesis)'}")
        print(f"  kind: {', '.join(item['kinds'])}")
        print(f"  choose for: {item['best_for']}")
        print(f"  avoid for: {item['avoid_for']}")
        print(f"  duration: greater than 0, up to {item['max_duration_seconds']} seconds")
        if item["duration_guidance"]:
            print(f"  duration guidance: {item['duration_guidance']}")
        print(f"  manifest input: {item['manifest_input']}")
        if item["prompt_guidance"]:
            print(f"  prompt guidance: {item['prompt_guidance']}")
        if item["default_params"]:
            settings = ", ".join(
                f"{key}={value}" for key, value in item["default_params"].items()
            )
            print(f"  starting params: {settings}")
        if item["setup"]:
            print(
                "  setup: scripts/setup-stable-audio-mlx "
                f"{item['setup']} --accept-stability-license "
                "--accept-gemma-terms"
            )
        else:
            print("  setup: none")
        print()
    print("Manifest examples: audio-lab --format")
    print("Machine-readable schema: audio-lab --schema")
    return 0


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
    except (OutputExistsError, StableAudioRuntimeError) as error:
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


def _engine_status_command(engine: str, *, as_json: bool) -> int:
    status = inspect_runtime(engine=engine)
    payload = status.as_dict()
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        label = "ready" if status.ready else "not ready"
        print(f"{engine}: {label}")
        print(f"  runtime: {status.path}")
        print(
            f"  source: {'present' if status.source_present else 'missing'} "
            f"({status.source_revision or 'no revision'})"
        )
        print(
            f"  environment: "
            f"{'present' if status.environment_present else 'missing'}"
        )
        print(f"  missing weights: {len(status.missing_weights)}")
        for weight in status.missing_weights:
            print(f"    {weight}")
        if not status.ready:
            print("  setup: scripts/setup-stable-audio-mlx --help")
    return 0 if status.ready else 5


def _build_command(
    path: Path,
    *,
    workspace: Path,
    target: Path | None,
    force: bool,
    as_json: bool,
) -> int:
    try:
        manifest = load_manifest(path)
        built = build_manifest(
            manifest,
            path,
            workspace,
            target=target,
            force=force,
        )
    except ManifestValidationError as error:
        payload = {
            "built": False,
            "manifest": str(path),
            "errors": [
                {"path": issue.path, "message": issue.message}
                for issue in error.issues
            ],
        }
        if as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"Invalid manifest: {path}", file=sys.stderr)
            for issue in error.issues:
                print(f"  {issue.path}: {issue.message}", file=sys.stderr)
        return 2
    except (
        BuildOutputExistsError,
        ExportToolError,
        StableAudioRuntimeError,
        ValueError,
    ) as error:
        if as_json:
            print(
                json.dumps(
                    {
                        "built": False,
                        "manifest": str(path),
                        "error": str(error),
                    },
                    indent=2,
                )
            )
        else:
            print(f"Build stopped: {error}", file=sys.stderr)
        return 3

    if as_json:
        print(
            json.dumps(
                {
                    "built": True,
                    "manifest": str(path),
                    "project": manifest["project"],
                    "assets": [
                        {
                            "asset_id": item.asset_id,
                            "seed": item.seed,
                            "variant": item.variant,
                            "master": str(item.master_path),
                            "exports": [str(path) for path in item.export_paths],
                            "provenance": str(item.provenance_path),
                        }
                        for item in built
                    ],
                },
                indent=2,
            )
        )
    else:
        print(f"Built {len(built)} selected variants for {manifest['project']}:")
        for item in built:
            print(f"  {item.master_path}")
    return 0


def _verify_command(path: Path, *, workspace: Path, as_json: bool) -> int:
    try:
        manifest = load_manifest(path)
    except ManifestValidationError as error:
        issues = [
            {"path": issue.path, "message": issue.message} for issue in error.issues
        ]
    else:
        issues = [
            {"path": issue.path, "message": issue.message}
            for issue in verify_workspace(manifest, workspace)
        ]

    if as_json:
        print(
            json.dumps(
                {
                    "valid": not issues,
                    "manifest": str(path),
                    "workspace": str(workspace),
                    "errors": issues,
                },
                indent=2,
            )
        )
    elif issues:
        print(f"Verification failed: {path}", file=sys.stderr)
        for issue in issues:
            print(f"  {issue['path']}: {issue['message']}", file=sys.stderr)
    else:
        print(f"Verified build: {path} in {workspace}")
    return 0 if not issues else 4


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
    if args.command == "build":
        return _build_command(
            args.manifest,
            workspace=args.workspace,
            target=args.target,
            force=args.force,
            as_json=args.json,
        )
    if args.command == "verify":
        return _verify_command(
            args.manifest,
            workspace=args.workspace,
            as_json=args.json,
        )
    if args.command == "engine" and args.engine_command == "status":
        return _engine_status_command(args.engine, as_json=args.json)
    if args.command == "engine" and args.engine_command == "list":
        return _engine_list_command(as_json=args.json)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
