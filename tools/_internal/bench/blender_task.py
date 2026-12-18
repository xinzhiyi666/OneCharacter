"""Internal worker. Use tools/benchmark.py from ordinary Python."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from _internal.bench.protocol import HUMANOIT, HUMANOIT_ROOT, dump, read
from _internal.bench.rig import Rig


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "steps", nargs="+", choices=["geometry", "render", "neck", "stress", "calibration", "readiness", "brows"]
    )
    parser.add_argument("--optix", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.out.resolve()
    method = out.name
    out.mkdir(exist_ok=True, parents=True)
    if args.steps == ["calibration"]:
        from _internal.bench.capture import gray_card

        gray_card(out / "gray-card.png", args.optix, actor=out.parent.name)
        if out.parent.name == "heartwing":
            from _internal.bench.guide import render_guide

            render_guide(out, args.optix)
        return
    if method == "rodin":
        from _internal.bench.donors import capture_scans

        capture_scans(out, args.optix)
        return
    if method in HUMANOIT[out.parent.name]:
        sys.path.insert(0, str(HUMANOIT_ROOT))
        from adapter import GameRig

        rig = GameRig(out.parent.name, method)
        if args.steps == ["brows"]:
            from _internal.bench import brow_review

            brow_review.render(rig, out, rig.hair, args.optix)
            return
        if "render" in args.steps:
            dump(out / "origin.json", rig.origin)
    else:
        rig = Rig(method, out.parent.name, out.parents[1] / "rigs")
    if "readiness" in args.steps:
        from _internal.bench import experiment_checks

        experiment_checks.render(rig, out, args.optix)
    if "geometry" in args.steps:
        from _internal.bench.measure import measure

        measure(rig, out)
    if "render" in args.steps:
        from _internal.bench.capture import render

        render(rig, out / "frames", read(out.parent / "ref/plan.json"), args.optix)
    if "stress" in args.steps:
        from _internal.bench.stress import release

        release(rig, out, args.optix)
    if "neck" in args.steps:
        from _internal.bench.neck import measure_neck

        measure_neck(method, out)


if __name__ == "__main__":
    main()
