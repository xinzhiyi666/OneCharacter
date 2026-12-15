"""Apply the body edit to local Actions."""
import csv
from itertools import groupby
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]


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
