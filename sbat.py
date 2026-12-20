#!/usr/bin/env python3
"""Stizzy Blender Automation Toolkit command-line entry point."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from sbat_core import PROFILES, VERSION, init_project, input_blend, new_file, profile_dict


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--version", action="version", version=VERSION)
    root.add_argument("--blender", help="Path to Blender executable (default: blender on PATH)")
    commands = root.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="Create a reusable project folder structure")
    init.add_argument("directory")
    commands.add_parser("profiles", help="Print profile settings as JSON")

    def scene_args(command):
        command.add_argument("blend", help="Existing .blend file")
        command.add_argument("--scene", help="Scene name (default: active scene)")

    def profile_args(command, required=False):
        command.add_argument("--profile", choices=PROFILES, required=required)
        command.add_argument("--simplify", action="store_true",
                             help="Opt in to global subdivision limits; may affect appearance")
        command.add_argument("--denoise", action=argparse.BooleanOptionalAction, default=None,
                             help="Explicitly enable/disable Cycles denoising (default: keep scene setting)")
        command.add_argument("--cpu", action="store_true",
                             help="Use CPU for Cycles, not a GPU selection tool")

    audit = commands.add_parser("audit", help="Analyze a scene without saving changes")
    scene_args(audit)
    audit.add_argument("--report", required=True, help="New JSON report path")
    optimize = commands.add_parser("optimize", help="Plan settings changes or save a new .blend copy")
    scene_args(optimize)
    profile_args(optimize, required=True)
    optimize.add_argument("--output", help="New .blend copy; required unless --dry-run")
    optimize.add_argument("--dry-run", action="store_true", help="Only report settings changes")
    optimize.add_argument("--report", required=True, help="New JSON report path")
    render = commands.add_parser("render-frame", help="Render one frame to a new PNG")
    scene_args(render)
    profile_args(render)
    render.add_argument("--frame", required=True, type=int)
    render.add_argument("--output", required=True, help="New PNG output path")
    return root


def find_blender(value: str | None) -> str:
    if value:
        candidate = Path(value).expanduser()
        if candidate.is_file():
            return str(candidate.resolve())
        found = shutil.which(value)
    else:
        found = shutil.which("blender")
    if not found:
        raise ValueError("Blender not found. Use --blender with the executable's full path.")
    return found


def run(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "init":
            created = init_project(args.directory)
            print(f"Project ready: {Path(args.directory).resolve()} ({len(created)} new folders)")
            return 0
        if args.command == "profiles":
            print(json.dumps({name: profile_dict(name) for name in PROFILES}, indent=2))
            return 0
        payload = vars(args).copy()
        payload.pop("blender")
        payload["blend"] = str(input_blend(args.blend))
        if args.command in {"audit", "optimize"}:
            payload["report"] = str(new_file(args.report, ".json"))
        if args.command == "optimize":
            if args.dry_run and args.output:
                raise ValueError("--dry-run cannot be combined with --output")
            if not args.dry_run and not args.output:
                raise ValueError("Use --output with a new .blend path or choose --dry-run")
            if args.output:
                payload["output"] = str(new_file(args.output, ".blend"))
        if args.command == "render-frame":
            if args.simplify and not args.profile:
                raise ValueError("--simplify requires --profile")
            payload["output"] = str(new_file(args.output, ".png"))
        executable = find_blender(args.blender)
        worker = Path(__file__).resolve().with_name("blender_worker.py")
        command = [
            executable, "--background", "--factory-startup", "--disable-autoexec",
            payload["blend"], "--python-exit-code", "1", "--python", str(worker),
            "--", json.dumps(payload, ensure_ascii=False),
        ]
        # Arguments are passed directly, with no shell or generated Python expressions.
        return subprocess.run(command, check=False).returncode
    except (OSError, ValueError) as error:
        print(f"SBAT: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run())
