"""OneCharacter benchmark CLI. Run with ordinary Python, not Blender Python."""

import argparse
import subprocess
import sys
from pathlib import Path

from _internal.bench.protocol import (
    DEFAULTS,
    EXPERIMENT,
    MOTION,
    PROJECTED,
    PROJECTED_FILES,
    ROOT,
    dump,
    read,
    sha,
    source_paths,
)


def prepare_projected(args, actor, methods):
    raise ValueError("Projected source guide not distributed in this snapshot")


def run(args):
    import cv2
    from _internal.bench.camera import search, search_scans
    from _internal.bench.diagnostics import run_track
    from _internal.bench.flicker import archived, fixed
    from _internal.bench.motion import summarize
    from _internal.bench.references import prepare
    from _internal.bench.scores import evaluate

    cv2.setNumThreads(2)
    worker = ROOT / "tools/_internal/bench/blender_task.py"

    def blender(out, steps):
        cmd = [
            args.blender,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            "6",
            "--python-exit-code",
            "1",
            "-P",
            str(worker),
            "--",
            str(out),
            *steps,
        ]
        if args.optix:
            cmd.append("--optix")
        subprocess.run(cmd, check=True)

    subjects = PROJECTED if args.projected else DEFAULTS
    actors = [args.actor] if args.actor else list(subjects)
    if args.method and (not args.actor or args.method not in subjects[args.actor]):
        raise SystemExit("Choose a compatible --actor with --method.")
    for actor in actors:
        root = args.run_dir / actor
        if not args.rescore:
            prepare(root / "ref", actor)
        if args.references_only:
            continue
        methods = [args.method] if args.method else subjects[actor]
        if args.projected and not args.rescore:
            prepare_projected(args, actor, methods)
        for method in methods:
            out = root / method
            print(f"Benchmark: {actor} / {method}", flush=True)
            if not args.rescore:
                steps = ["render"] if method == "rodin" else ["geometry", "render", "stress"]
                if args.neck and method in MOTION and actor == "heartwing":
                    steps.append("neck")
                blender(out, steps)
                if method != "rodin":
                    run_track(out, args.blender, args.optix)
            if method == "rodin":
                search_scans(out)
            else:
                summarize(out)
                search(out)
                fixed(out)
                if actor == "heartwing" and method in MOTION:
                    archived(out)
            evaluate(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run", "publish", "verify", "calibrate", "models", "lighting"])
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument(
        "--projected", action="store_true", help="Run the separate projected-controls experiment"
    )
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--actor", choices=list(DEFAULTS))
    parser.add_argument("--method", choices=DEFAULTS["heartwing"] + tuple(PROJECTED_FILES))
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--optix", action="store_true")
    parser.add_argument(
        "--neck", action="store_true", help="Requires the two restored local Mixamo libraries"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--references-only", action="store_true")
    group.add_argument("--rescore", action="store_true", help="Use existing renders and geometry samples")
    args = parser.parse_args()
    canonical = EXPERIMENT if args.projected else ROOT / "benchmark"
    args.run_dir = (
        args.run_dir or ROOT / ("scratch/projected-v2" if args.projected else "scratch/benchmark-v2")
    ).resolve()
    args.dest = (args.dest or canonical).resolve()
    if args.dest in (ROOT / "benchmark", EXPERIMENT) and args.dest != canonical:
        parser.error("Use --projected only with the separate experimental report.")
    if args.projected and (args.neck or args.command in ("calibrate", "lighting")):
        parser.error("The experimental suite uses the main calibration and has no body motions.")
    if args.command == "models":
        from _internal.bench.models import cached_model
        from _internal.bench.protocol import MODELS

        for name in MODELS:
            print(f"SHA-256 verified: {cached_model(name)}")
    elif args.command == "lighting":
        from _internal.bench.lighting import solve

        solve(args.blender)
    elif args.command == "run":
        run(args)
    elif args.command == "calibrate":
        from _internal.bench.calibrate import calibrate

        calibrate(args.run_dir, args.dest)
    elif args.command == "verify":
        from _internal.bench.audit import verify

        verify(args.dest, projected=args.projected)
    else:
        from _internal.bench.publish import publish

        publish(args.run_dir, args.dest, args.ffmpeg, projected=args.projected)


if __name__ == "__main__":
    main()
