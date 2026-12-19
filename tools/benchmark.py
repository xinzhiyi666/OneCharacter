"""OneCharacter benchmark CLI. Run with ordinary Python, not Blender Python."""

import argparse
import subprocess
import sys
from pathlib import Path

from _internal.characters import FULL_BODY
from _internal.bench.protocol import (
    DEFAULTS,
    EXPERIMENT,
    HUMANOIT,
    HUMANOIT_ROOT,
    MOTION,
    PROJECTED_FILES,
    ROOT,
    dump,
    read,
    sha,
    source_paths,
    suite,
)


def prepare_projected(args, actor, methods):
    """Build from the published neutral guide only. Never silently reuse an old template."""
    guide = read(ROOT / "benchmark/calibration.json")["guide"]
    folder = args.run_dir / "rigs"
    common = ["--actor", actor, "--out", str(folder)]
    prepared = False
    for method in methods:
        source = source_paths(actor, method)
        hashes = {p.name: sha(p) for p in source}
        hashes["template"] = sha(FULL_BODY["heartwing"])
        blend = folder / actor / PROJECTED_FILES[method]
        manifest = blend.with_suffix(".inputs.json")
        if manifest.is_file():
            if blend.is_file() and read(manifest) == dict(inputs=hashes, asset=sha(blend)):
                continue
            raise ValueError(f"Stale projected rig: {blend}. Choose a fresh run directory.")
        if not prepared:
            subprocess.run([sys.executable, str(EXPERIMENT / "surface.py"), *common], check=True)
            prepared = True
        subprocess.run(
            [
                args.blender,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "6",
                "--python-exit-code",
                "1",
                "-P",
                str(source[-1]),
                "--",
                *common,
            ],
            check=True,
        )
        meta = read(blend.with_suffix(".json"))
        if meta["actor"] != actor or meta["guide"] != guide or meta["neutral"] != sha(source[2]):
            raise ValueError(f"Wrong projection inputs: {blend}")
        dump(manifest, dict(inputs=hashes, asset=sha(blend)))


def run(args):
    import cv2
    from _internal.bench.camera import search, search_scans
    from _internal.bench.flicker import archived, fixed
    from _internal.bench.jobs import check_track, run_blender
    from _internal.bench.motion import summarize
    from _internal.bench.references import prepare
    from _internal.bench.scores import evaluate

    cv2.setNumThreads(2)
    subjects = args.subjects
    actors = [args.actor] if args.actor else list(subjects)
    if args.method and (not args.actor or args.method not in subjects[args.actor]):
        raise SystemExit("Choose a compatible --actor with --method.")
    for actor in actors:
        root = args.run_dir / actor
        # A scoring-only change can alter the reference mask. Reuse the
        # expensive 3D captures, not the support of a previous objective.
        prepare(root / "ref", actor)
        if args.references_only:
            continue
        if not (args.projected or args.humanoit or args.rescore or args.method):
            run_blender(root / "ref", ["calibration"], args.blender, args.optix)
        methods = [args.method] if args.method else subjects[actor]
        if args.projected and not args.rescore:
            prepare_projected(args, actor, methods)
        for method in methods:
            out = root / method
            print(f"Benchmark: {actor} / {method}", flush=True)
            if not args.rescore:
                steps = ["render"] if method == "rodin" else ["geometry", "render", "stress"]
                if args.neck and (actor, method) in MOTION:
                    steps.append("neck")
                run_blender(out, steps, args.blender, args.optix)
                if method != "rodin":
                    check_track(out, args.blender, args.optix)
            if method == "rodin":
                search_scans(out)
            else:
                summarize(out)
                search(out)
                fixed(out)
                if (actor, method) in MOTION:
                    archived(out)
            evaluate(out)
            if args.humanoit and not args.rescore:
                run_blender(out, ["brows"], args.blender, args.optix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run", "publish", "refresh", "verify", "calibrate", "models", "lighting"])
    parser.add_argument("--run-dir", type=Path)
    reports = parser.add_mutually_exclusive_group()
    reports.add_argument("--humanoit", action="store_true", help="Run both local Humanoit game exports")
    reports.add_argument(
        "--projected", action="store_true", help="Run the separate projected-controls experiment"
    )
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--actor", choices=list(DEFAULTS))
    parser.add_argument("--method", choices=DEFAULTS["heartwing"] + tuple(PROJECTED_FILES) + HUMANOIT["heartwing"])
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--optix", action="store_true")
    parser.add_argument(
        "--neck", action="store_true", help="Requires the restored local Mixamo library for each full rig"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--references-only", action="store_true")
    group.add_argument("--rescore", action="store_true", help="Use existing renders and geometry samples")
    args = parser.parse_args()
    flags = dict(projected=args.projected, humanoit=args.humanoit)
    name, args.subjects, canonical = suite(**flags)
    args.run_dir = (args.run_dir or ROOT / "scratch" / f"{name}-v2").resolve()
    args.dest = (args.dest or canonical).resolve()
    if args.humanoit and args.command in ("run", "publish") and not any(
        args.run_dir.is_relative_to(ROOT / name) for name in ("scratch", "local")
    ):
        parser.error("Keep Humanoit working files in ignored local/ or scratch/ storage.")
    if args.dest in (ROOT / "benchmark", EXPERIMENT, HUMANOIT_ROOT) and args.dest != canonical:
        parser.error("Use the matching experimental flag for the selected report.")
    if (args.projected or args.humanoit) and (args.neck or args.command in ("calibrate", "lighting")):
        parser.error("The experiment uses the main calibration and has no body motions.")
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
    elif args.command == "refresh":
        from _internal.bench.audit import verify
        from _internal.bench.publish import refresh_summary

        if args.dest != ROOT / "benchmark" or args.actor or args.method:
            parser.error("refresh updates the full main comparison from canonical reports only.")
        refresh_summary(args.ffmpeg)
        verify(args.dest)
    elif args.command == "verify":
        from _internal.bench.audit import verify

        verify(args.dest, **flags)
    else:
        from _internal.bench.publish import publish

        publish(args.run_dir, args.dest, args.ffmpeg, **flags)


if __name__ == "__main__":
    main()
