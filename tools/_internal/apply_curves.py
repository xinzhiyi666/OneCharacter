"""Apply the body edit to local Actions."""
import csv
from itertools import groupby
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]


def apply_body(scene, rows):
    rig = scene.objects["Heartwing | AccuRIG"]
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
