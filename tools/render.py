"""Render a clip from the neutral character without changing the master file."""
import argparse
from pathlib import Path
from shutil import copyfile
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _internal.apply_curves import attach, face_curves
from _internal.bench import capture, protocol
from _internal.bench.rig import Rig
from _internal.characters import FULL_BODY, RIG_NAMES

parser = argparse.ArgumentParser()
parser.add_argument("clip", choices=["expressions", "isolated-52", "accurig-mixamo"])
parser.add_argument("directory", type=Path)
parser.add_argument("--actor", choices=FULL_BODY, default="heartwing")
parser.add_argument("--frames", nargs="+", type=int, help="One-based frames for spot checks")
parser.add_argument("--save-blend", action="store_true", help="Save an editable copy beside the PNGs")
parser.add_argument("--optix", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
subject = Rig("metahuman", args.actor)
scene = subject.scene
body = args.clip == "accurig-mixamo"
if body:
    _, timeline = attach(subject, args.actor)
    scene.frame_start, scene.frame_end = 1, len(timeline)
else:
    face_curves(subject, protocol.FACE_CSV if args.clip == "expressions" else protocol.ISO_CSV)
capture.studio(scene, args.optix, actor=args.actor)
capture.orbit(scene.camera, 0, 0)
camera = scene.camera
if not body and args.clip == "isolated-52":
    scene.render.resolution_x = scene.render.resolution_y = 448
if body:
    # Keep the face in the same light during jumps and crouches.
    rig = scene.objects[RIG_NAMES[args.actor]]
    head = rig.data.bones["CC_Base_Head"]
    for light in (obj for obj in scene.objects if obj.type == "LIGHT" and not obj.hide_render):
        light.location -= rig.matrix_world @ head.head_local
        follow = light.constraints.new("COPY_LOCATION")
        follow.target = rig
        follow.subtarget = head.name
        follow.use_offset = True

    # Landing starts in mid-air. Keep one fixed framing within each shot.
    shots = {"Mixamo | Landing": (2.04, 4.7), "Mixamo | Ascending_Stairs": (1.1, 2.65)}
    for strip in rig.animation_data.nla_tracks[0].strips:
        camera.location.z, camera.data.ortho_scale = shots.get(strip.action.name, (0.99, 2.65))
        for point in (strip.frame_start, strip.frame_end):
            camera.keyframe_insert(data_path="location", index=2, frame=point)
            camera.data.keyframe_insert(data_path="ortho_scale", frame=point)
    scene.cycles.samples = 3
    scene.frame_set(1)

out = args.directory.resolve()
out.mkdir(parents=True, exist_ok=True)
if args.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{args.clip}.blend"), copy=True, compress=True)
if args.frames:
    for frame in args.frames:
        if not scene.frame_start <= frame <= scene.frame_end:
            raise ValueError(frame)
        scene.frame_set(frame)
        scene.render.filepath = str(out / f"{frame:04}.png")
        bpy.ops.render.render(write_still=True)
elif body:
    scene.render.filepath = str(out / "####")
    bpy.ops.render.render(animation=True)
else:
    # Static camera and body: reuse identical evaluated poses, including held expressions.
    keys = [subject.ctrl[name] for name in subject.names]
    poses = {}
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        pose = tuple(key.value for key in keys)
        path = out / f"{frame:04}.png"
        if pose in poses:
            copyfile(poses[pose], path)
        else:
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            poses[pose] = path
