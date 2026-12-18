"""Build, benchmark and review a MetaHuman experiment without editing OC baselines."""

import argparse
from pathlib import Path
from shutil import copyfile, which
import subprocess
import sys

from common import ACTORS, RIGS, ROOT, WORK
from _internal.characters import FULL_BODY

HERE = Path(__file__).resolve().parent


def blender(args, script, *params):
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
        str(HERE / script),
        "--",
        *map(str, params),
    ]
    if args.optix and script in ("worker.py", "animate.py"):
        cmd.append("--optix")
    subprocess.run(cmd, check=True, cwd=ROOT)


def measure(args, actor, out):
    import cv2
    from _internal.bench import camera, diagnostics, flicker, motion, protocol, references, scores

    cv2.setNumThreads(2)
    if args.stage != "rescore":
        out.mkdir(parents=True, exist_ok=True)
        references.prepare(out.parent / "ref", actor)
        blender(args, "worker.py", out, "frames")
        _, box = diagnostics.locate_aperture(out)
        protocol.dump(out / "aperture.json", box)
        blender(args, "worker.py", out, "readiness", "geometry", *([] if args.face_only else ["neck"]))
        motion.summarize(out)
    camera.search(out)
    flicker.fixed(out)
    scores.evaluate(out)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=["reproduce", "build", "measure", "rescore", "eye-fit", "eye-check", "brows", "review",
                                       "report", "verify", "replay", "all"])
    cli.add_argument("--ue", type=Path, help="UE 5.6 installation for build or reproduce")
    cli.add_argument("--compiler", help="Optional MSVC version for the UE module")
    cli.add_argument("--actor", nargs="+", choices=ACTORS, default=ACTORS)
    cli.add_argument("--run", default="mh6")
    cli.add_argument("--blender", default="blender")
    cli.add_argument("--ffmpeg", default="ffmpeg")
    cli.add_argument("--optix", action="store_true")
    cli.add_argument("--face-only", action="store_true", help="No local motion library required")
    cli.add_argument("--dest", type=Path, help="Report folder; reproduce always writes under scratch/metahuman")
    args = cli.parse_args()
    if not args.run or not args.run.replace("-", "").replace("_", "").isalnum():
        cli.error("Use a simple run label")
    root = WORK / "runs" / args.run
    if args.ue and args.stage not in ("build", "reproduce"):
        cli.error("Use --ue with build or reproduce. See bootstrap.py for standalone setup.")
    if args.compiler and not args.ue:
        cli.error("--compiler requires --ue")
    dest = args.dest.resolve() if args.dest else HERE
    if args.stage == "reproduce":
        if not args.ue:
            cli.error("Supply --ue pointing to your UE_5.6 installation")
        if not args.dest:
            dest = WORK / "reports" / args.run
        if not dest.is_relative_to(WORK) or dest == WORK or dest.is_relative_to(root):
            cli.error("Choose a report folder under scratch/metahuman, separate from the render cache")
        if root.exists() or dest.exists():
            cli.error("Use a new --run label and report directory. To resume use measure, review or report.")
    if dest != HERE and not dest.is_relative_to(WORK):
        cli.error("Use the experiment or a scratch/metahuman subfolder")
    if (
        args.stage in ("review", "report", "all")
        and dest == HERE
        and (tuple(args.actor) != ACTORS or args.face_only)
    ):
        cli.error("Use --dest under scratch/metahuman for partial runs")
    if len(set(args.actor)) != len(args.actor):
        cli.error("Each actor may appear only once")
    if args.stage in ("build", "reproduce") and not which(args.blender):
        cli.error(f"Blender not found: {args.blender}. Supply --blender.")
    if args.stage == "reproduce":
        from _internal.characters import BODY_MOTION

        if not which(args.ffmpeg):
            cli.error(f"FFmpeg not found: {args.ffmpeg}. Supply --ffmpeg.")
        for actor in args.actor:
            if not args.face_only and not BODY_MOTION[actor].is_file():
                cli.error(f"Restore {actor}'s licensed motion library or use --face-only")
        args.stage = "all"
    if args.ue:
        cmd = [sys.executable, "-B", str(HERE / "bootstrap.py"), "--compile", "--ue", str(args.ue.resolve())]
        if args.compiler:
            cmd.extend(["--compiler", args.compiler])
        subprocess.run(cmd, check=True, cwd=ROOT)
    if args.stage in ("build", "all"):
        subprocess.run(
            [sys.executable, "-B", str(HERE / "prepare.py"), "--actor", *args.actor], check=True, cwd=ROOT
        )
        blender(args, "build.py", "--actor", *args.actor)
    for actor in args.actor:
        out = root / actor / "metahuman"
        if args.stage == "eye-check":
            from eye_check import check

            check(out)
            continue
        if args.stage == "eye-fit":
            from alignment import diagnose

            diagnose(out)
            continue
        if args.stage == "replay":
            from report import replay_cameras

            replay_cameras(out, dest)
            continue
        if args.stage in ("measure", "rescore", "all"):
            measure(args, actor, out)
        if args.stage in ("brows", "review", "all"):
            blender(args, "worker.py", out, "brows")
        if args.stage == "build":
            blender(args, "animate.py", out, "--save-only")
        elif args.stage in ("review", "all"):
            from _internal.bench.protocol import read, sha

            if read(out / "frames/index.json")["asset"] != sha(RIGS / actor / "metahuman.blend"):
                raise ValueError("Benchmark and review must use the same rig")
            blender(args, "animate.py", out, *(["--face-only"] if args.face_only else []))
        if args.stage in ("build", "review", "all"):
            master = FULL_BODY[actor]
            master.parent.mkdir(parents=True, exist_ok=True)
            copyfile(RIGS / actor / "metahuman.blend", master)
            blender(args, "check_rig.py", actor)
            print("Verified neutral master:", master)
        if args.stage in ("review", "all"):
            from review import videos

            videos(out, dest, args.ffmpeg, args.face_only)
    if args.stage in ("report", "verify", "all"):
        from report import archive, verify
        from _internal.bench import publish, protocol

        previous = dest / "results/scores.csv"
        old = protocol.rows(previous) if previous.is_file() else []
        if args.stage != "verify":
            archive(root, dest, args.actor, args.face_only)
        verify(dest)
        if dest == HERE and args.stage != "verify":
            publish.refresh_summary(args.ffmpeg)
        if old and args.stage != "verify":
            publish.remove_obsolete_selections(dest, old, protocol.rows(previous))
        print("Verified report:", dest / "index.html")


if __name__ == "__main__":
    main()
