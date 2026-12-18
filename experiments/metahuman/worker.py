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


def render_brows(rig, out, actor, optix):
    """Re-render only the selected views, with the separate crown and bangs hidden."""
    index = protocol.read(out / "frames/index.json")
    if (index["asset"] != protocol.sha(rig.path) or index["controls"] != protocol.sha(protocol.FACE_CSV)
            or index["optix"] != optix or index["version"] != bpy.app.version_string
            or any(index[k] != v for k, v in capture.light_settings(actor).items())):
        raise ValueError(f"Use the same rig, controls and renderer for the {actor} brow review")
    hair = rig.scene.objects[actor.title() + " | Hair"]
    if hair.hide_render or not any("Fringe" in slot.name for slot in hair.material_slots):
        raise ValueError(f"Expected visible crown with attached fringe: {hair.name}")
    folder = out / "uncovered"
    folder.mkdir(exist_ok=True)
    capture.studio(rig.scene, optix, actor)
    rendered = {}
    hair.hide_render = True
    try:
        for row in protocol.rows(out / "scores.csv"):
            first = index["first"][int(row["frame"])]
            view = int(row["yaw"]), int(row["pitch"])
            name = protocol.stem(first, view) + ".png"
            if first != int(row["first"]) or not (out / "frames" / name).is_file():
                raise ValueError(f"Missing scored view: {name}")
            if name in rendered:
                continue
            rig.set(rig.values[first])
            capture.orbit(rig.scene.camera, *view)
            rig.scene.render.filepath = str(folder / name)
            bpy.ops.render.render(write_still=True)
            rendered[name] = protocol.sha(folder / name)
    finally:
        hair.hide_render = False
    protocol.dump(folder / "index.json", dict(render=protocol.sha(out / "frames/index.json"), files=rendered))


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
    cli.add_argument("tasks", choices=["frames", "geometry", "readiness", "neck", "brows"], nargs="+")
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
    if "brows" in args.tasks:
        render_brows(rig, out, actor, args.optix)
    if "neck" in args.tasks:
        arm, timeline = attach(rig, actor)
        body = rig.scene.objects["Skye | Body" if actor == "skye" else "Body - Rodin v01 Shaded"]
        neck.measure_loaded(rig.scene, timeline, body, rig.head, arm, out)


if __name__ == "__main__":
    main()
