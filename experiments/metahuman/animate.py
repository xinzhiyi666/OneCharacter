"""Render actual Blender curves, never a slideshow of PSNR winners."""

import argparse
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import LOCAL
from worker import subject
from _internal.apply_curves import attach, face_curves
from _internal.bench import capture, protocol


def render(scene, path):
    tmp = path.with_suffix(".part.png")
    scene.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    tmp.replace(path)


def eye_detail(rig, values, folder):
    """Inspect the actual animated lid at three angles, separate from scoring."""
    folder.mkdir(exist_ok=True)
    scene = rig.scene
    scene.camera.data.ortho_scale = 0.12
    scene.cycles.samples = 24
    cfg = scene.render
    cfg.resolution_x = cfg.resolution_y = 1152
    cfg.use_border = cfg.use_crop_to_border = True
    cfg.border_min_y, cfg.border_max_y = 0.3125, 0.6875
    blink = np.array([name in ("eyeBlinkLeft", "eyeBlinkRight") for name in rig.names])
    panels = []
    for amount in (0, 50, 100):
        target = blink * (amount / 100)
        frame = np.flatnonzero(np.isclose(values, target).all(axis=1))[0]
        scene.frame_set(int(frame) + 1)
        row = []
        for yaw, left in ((0, 0.5), (32, 0.375), (68, 0.15625)):
            capture.orbit(scene.camera, yaw, 0)
            cfg.border_min_x, cfg.border_max_x = left, left + 0.5
            path = folder / f"{amount}-{yaw}.png"
            render(scene, path)
            row.append(dict(file=path.name, frame=int(frame) + 1, blink=amount, yaw=yaw))
        panels.append(row)
    protocol.dump(folder / "index.json", panels)


def portrait(actor, source, out, optix, *, save_only=False):
    rig = subject(actor)
    scene = rig.scene
    capture.studio(scene, optix, actor)
    capture.orbit(scene.camera, 0, 0)
    values = face_curves(rig, source)
    expression = source == protocol.FACE_CSV
    if expression:
        # A playable working copy, independent of the neutral editable master.
        directory = LOCAL / "outputs" / actor
        directory.mkdir(exist_ok=True, parents=True)
        bpy.context.preferences.filepaths.save_version = 0
        scene.render.filepath = "//render/"
        scene.render.use_persistent_data = False
        bpy.ops.wm.save_as_mainfile(
            filepath=str(directory / f"{actor}-expressions.blend"), compress=True, copy=True
        )
        if save_only:
            return
        scene.render.use_persistent_data = True
    else:
        scene.render.resolution_x = scene.render.resolution_y = 448
    view = "quarter" if expression else "isolated"
    folder = out / view
    folder.mkdir(exist_ok=True)
    seen = {}
    first = []
    for frame, row in enumerate(values):
        scene.frame_set(frame + 1)
        actual = np.array([rig.ctrl[name].value for name in rig.names])
        if not np.allclose(row, actual, atol=1.0e-6):
            raise ValueError(f"FCurve mismatch: {source} / {frame}")
        i = seen.setdefault(tuple(row), frame)
        first.append(i)
        if i != frame:
            continue
        path = folder / f"{frame:04d}.png"
        if not path.is_file():
            capture.orbit(scene.camera, 32 if expression else 0, 0)
            render(scene, path)
    protocol.dump(folder / "index.json", dict(controls=protocol.sha(source), first=first))
    if expression:
        eye_detail(rig, values, out / "eyes")


def body(actor, out, optix, frames=None):
    rig = subject(actor)
    scene = rig.scene
    arm, timeline = attach(rig, actor)
    scene.frame_start, scene.frame_end = 1, len(timeline)
    capture.studio(scene, optix, actor)
    capture.orbit(scene.camera, 0, 0)
    scene.cycles.samples = 3
    # Use the same OC action framing and head-following illumination as tools/render.py.
    head = arm.data.bones["CC_Base_Head"]
    for light in (obj for obj in scene.objects if obj.type == "LIGHT"):
        light.location -= arm.matrix_world @ head.head_local
        follow = light.constraints.new("COPY_LOCATION")
        follow.target = arm
        follow.subtarget = head.name
        follow.use_offset = True
    folder = out / "body"
    folder.mkdir(exist_ok=True, parents=True)
    for frame in range(len(timeline)) if frames is None else frames:
        path = folder / f"{frame:04d}.png"
        if path.exists():
            continue
        scene.frame_set(frame + 1)
        shot = {"Mixamo | Landing": (2.04, 4.7), "Mixamo | Ascending_Stairs": (1.1, 2.65)}
        scene.camera.location.z, scene.camera.data.ortho_scale = shot.get(
            timeline[frame]["action"], (0.99, 2.65)
        )
        render(scene, path)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--face-only", action="store_true")
    cli.add_argument("--save-only", action="store_true")
    cli.add_argument("--optix", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.out.resolve()
    actor = out.parent.name
    portrait(actor, protocol.FACE_CSV, out, args.optix, save_only=args.save_only)
    if args.save_only:
        return
    portrait(actor, protocol.ISO_CSV, out, args.optix)
    if not args.face_only:
        body(actor, out, args.optix)


if __name__ == "__main__":
    main()
