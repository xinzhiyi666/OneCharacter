"""Export the MetaHuman ARKit animation poses from the installed UE 5.6 plugin."""

import json
import os
from pathlib import Path

import unreal as ue


def export():
    destination = Path(os.environ["OC_ARKIT_MAPPING"])
    base = "/MetaHumanCharacter/Face/ARKit/"
    sequence = ue.load_asset(base + "AS_MetaHuman_ARKit_Mapping")
    poses = ue.load_asset(base + "PA_MetaHuman_ARKit_Mapping").get_pose_names()
    lib = ue.AnimationLibrary
    names = lib.get_animation_curve_names(sequence, ue.RawCurveTrackTypes.RCT_FLOAT)
    times = [lib.get_time_at_frame(sequence, i) for i in range(len(poses))]
    curves = {
        str(name).lower(): [lib.get_float_value_at_time(sequence, name, t) for t in times]
        for name in names
        if str(name).lower().startswith("ctrl_expressions_")
    }
    data = dict(poses=list(map(str, poses)), curves=curves)
    if data["poses"][0] != "Default" or not curves:
        raise RuntimeError("Unexpected ARKit mapping asset")
    destination.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")
    ue.log(f"Exported {len(poses)} poses x {len(curves)} MetaHuman animation curves")


export()
