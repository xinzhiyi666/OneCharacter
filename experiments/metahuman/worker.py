"""Blender side of the experiment. Reuse the OC tests on the actual evaluated rig."""

import argparse
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ACTORS, RIGS, provenance
from _internal.apply_curves import attach
from _internal.bench import capture, measure, neck, protocol, readiness_blender as check, stress
from _internal.bench.rig import Rig


def subject(actor):
    rig = Rig("metahuman", actor, source=RIGS / actor / "metahuman.blend")
    if json.loads(rig.head.get("OC UE export", "{}")) != provenance():
        raise ValueError("Rebuild the rig from the current local MH.6 export")
    drivers = rig.keys.animation_data.drivers
    if len(rig.channels) != 52 or not drivers or not all(fc.driver.is_valid for fc in drivers):
        raise ValueError("Invalid control bake")
    return rig


def readiness(rig, out, actor, optix):
    folder = out / "readiness"
    folder.mkdir(exist_ok=True)
    x, hi, lo = protocol.read(out / "aperture.json")["box_m"]
    closure = check.measure_closure(rig)
    uv = check.measure_uv(rig)
    oral = check.mouth(rig, x, hi, lo)
    oral["mouth_stretch_p99"] = check.measure_mouth_stretch(rig)
    parts = check.measure_parts(rig)
    check.render_panels(rig, (x, (hi + lo) / 2), folder, actor=actor, optix=optix)
    data = dict(
        actor=actor,
        method=rig.method,
        asset=protocol.sha(rig.path),
        engine=bpy.app.version_string,
        optix=optix,
        **closure,
        **uv,
        **oral,
        **parts,
    )
    protocol.dump(folder / "geometry_readiness.json", data)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("tasks", choices=["frames", "geometry", "readiness", "neck"], nargs="+")
    cli.add_argument("--optix", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.out.resolve()
    actor = out.parent.name
    if actor not in ACTORS or out.name != "metahuman":
        raise ValueError(out)
    rig = subject(actor)
    if "frames" in args.tasks:
        capture.render(rig, out / "frames", protocol.read(out.parent / "ref/plan.json"), args.optix)
        stress.release(rig, out, args.optix)
        protocol.dump(out / "origin.json", dict(
            rig=protocol.sha(rig.path), source=json.loads(rig.head["OC UE export"])
        ))
    if "readiness" in args.tasks:
        readiness(rig, out, actor, args.optix)
    if "geometry" in args.tasks:
        measure.measure(rig, out)
    if "neck" in args.tasks:
        arm, timeline = attach(rig, actor)
        body = rig.scene.objects["Skye | Body" if actor == "skye" else "Body - Rodin v01 Shaded"]
        neck.measure_loaded(rig.scene, timeline, body, rig.head, arm, out)


if __name__ == "__main__":
    main()
