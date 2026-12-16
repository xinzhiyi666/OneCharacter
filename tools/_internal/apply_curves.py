"""Shared MH.6 expression curves and body animation on the actor's own AccuRIG."""

from itertools import groupby

import bpy
import numpy as np

from .bench import protocol
from .characters import BODY_MOTION, RIG_NAMES


def load_actions(path, rows):
    # An older local restore may still contain the pre-PBR geometry. Import only motion.
    if not path.is_file():
        raise FileNotFoundError("Run tools/restore_motions.py with your Mixamo FBXs first.")
    names = sorted({row["action"] for row in rows})
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        missing = set(names) - set(available.actions)
        if missing:
            raise ValueError(f"Missing Mixamo actions in {path}: {sorted(missing)}")
        selected.actions = names


def apply_body(scene, rows, actor="heartwing"):
    rig = scene.objects[RIG_NAMES[actor]]
    track = rig.animation_data_create().nla_tracks.new()
    track.name = "Mixamo review"
    for name, group in groupby(rows, key=lambda row: row["action"]):
        clip = list(group)
        start = int(clip[0]["frame"]) + 1
        scene.timeline_markers.new(name, frame=start)
        action = bpy.data.actions[name]
        strip = track.strips.new(name, start, action)
        strip.action_slot = action.slots[0]
        strip.extrapolation = "NOTHING"
        strip.frame_end = start + len(clip) - 1
        strip.use_animated_time = True
        for i, row in enumerate(clip, start):
            strip.strip_time = float(row["source_frame"])
            strip.keyframe_insert(data_path="strip_time", frame=i)


def attach(rig, actor):
    motion = BODY_MOTION[actor]
    if not motion.is_file():
        raise FileNotFoundError(f"Restore the locally licensed actions first: {motion}")
    timeline = protocol.rows(protocol.BODY_CSV)
    rig.set(rig.peaks[0])
    arm = rig.scene.objects[RIG_NAMES[actor]]
    arm.data.pose_position = "POSE"
    load_actions(motion, timeline)
    apply_body(rig.scene, timeline, actor)
    return arm, timeline


def face_curves(rig, source):
    names, values, cues = protocol.controls(source)
    if set(names) != set(rig.channels):
        raise ValueError(f"Expected the 52 MH.6 controls: {source}")
    keys = rig.keys
    action = bpy.data.actions.new("MetaHuman | " + source.stem)
    anim = keys.animation_data_create()
    anim.action = action
    anim.action_slot = action.slots.new(keys.id_type, keys.name)
    scene = rig.scene
    scene.frame_start, scene.frame_end = 1, len(values)
    for i, cue in enumerate(cues):
        if not i or cue != cues[i - 1]:
            scene.timeline_markers.new(cue, frame=i + 1)
    for name, col in zip(names, values.T, strict=True):
        curve = action.fcurve_ensure_for_datablock(keys, rig.ctrl[name].path_from_id("value"))
        coords = np.column_stack((np.arange(1, len(col) + 1), col)).astype(np.float32)
        curve.keyframe_points.add(len(col))
        curve.keyframe_points.foreach_set("co", coords.ravel())
        for pt in curve.keyframe_points:
            pt.interpolation = "LINEAR"
        curve.update()
    scene.frame_set(1)
    return values
