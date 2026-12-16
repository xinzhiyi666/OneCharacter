"""Rest-pair neck slip for local AccuRIG timelines (no motion export)."""

import math
from itertools import groupby

import bpy
import numpy as np
from mathutils.kdtree import KDTree

from ..characters import RIG_NAMES
from .protocol import BODY_CSV, MOTION, NECK_SECTORS, rows, save_csv
from .rig import mm, xyz


def interface(body, head, count=NECK_SECTORS):
    """Pair the closest surfaces in each five-degree neck sector, in mm."""

    def ring(points):
        x, y, z = points.T
        radius = np.hypot(x, y - 15)
        return np.flatnonzero((z >= 1570) & (z <= 1640) & (radius < 100) & (radius > 28))

    candidates = ring(head)
    tree = KDTree(len(candidates))
    for i in candidates:
        tree.insert(head[i], int(i))
    tree.balance()
    pairs = {}
    for i in ring(body):
        x, y, _ = body[i]
        sector = math.floor(math.atan2(y - 15, x) * count / (2 * math.pi)) % count
        _, j, distance = tree.find(body[i])
        if sector not in pairs or distance < pairs[sector][0]:
            pairs[sector] = (distance, int(i), j)
    if not pairs:
        raise ValueError("No paired neck sectors")
    # Some scans have only an outer hair shell behind the neck. Preserve
    # real sector numbers and never impute slip for missing surfaces.
    return np.array([(i, *pairs[i][1:]) for i in sorted(pairs)]).T


def measure_neck(method, out):
    actor = out.parent.name
    path = MOTION[actor, method]
    if not path.exists():
        raise FileNotFoundError(f"Restore the licensed Mixamo takes locally first: {path}")
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    scene = bpy.context.scene
    timeline = rows(BODY_CSV)
    body = scene.objects["Body - Rodin v01 Shaded"]
    head = next(o for o in scene.objects if o.name.startswith("Head - original Rodin"))
    rig = scene.objects[RIG_NAMES[actor]]
    measure_loaded(scene, timeline, body, head, rig, out)


def measure_loaded(scene, timeline, body, head, rig, out):
    """Evaluate an assembled character with its motion strips already attached."""
    dg = bpy.context.evaluated_depsgraph_get()
    rig.data.pose_position = "REST"
    scene.frame_set(1)
    rest = []
    for obj in (body, head):
        ob = obj.evaluated_get(dg)
        rest.append(xyz(ob.data.vertices, ob.matrix_world))
    sectors, bi, hi = interface(*rest)
    a, b = rest[0][bi], rest[1][hi]
    ref = b - a
    length = np.linalg.norm(ref, axis=1)
    save_csv(
        out / "contact.csv",
        (
            dict(sector=i, body_vertex=u, head_vertex=v, rest_mm=d)
            for i, u, v, d in zip(sectors, bi, hi, length, strict=True)
        ),
    )
    rest_bone = (rig.matrix_world @ rig.data.bones["CC_Base_Head"].matrix_local).inverted()
    rig.data.pose_position = "POSE"
    strips = list(rig.animation_data.nla_tracks[0].strips)
    result = []
    for clip, (action, group) in zip(strips, groupby(timeline, key=lambda r: r["action"]), strict=True):
        samples = list(group)
        if clip.action.name != action or clip.frame_start != int(samples[0]["frame"]) + 1:
            raise ValueError(f"Unexpected clip: {clip.action.name}, expected {action}")
        for row in samples:
            frame = int(row["frame"])
            scene.frame_set(frame + 1)
            if abs(clip.strip_time - float(row["source_frame"])) > 0.002:
                raise ValueError(f"Action timing mismatch at {frame}")
            current = []
            for obj, ids in ((body, bi), (head, hi)):
                ob = obj.evaluated_get(dg)
                current.append(mm([ob.data.vertices[int(i)].co[:] for i in ids], ob.matrix_world))
            t = rig.matrix_world @ rig.pose.bones["CC_Base_Head"].matrix @ rest_bone
            rot = np.asarray(t.to_3x3())
            expected = ref @ rot.T
            rigid = b @ rot.T + np.asarray(t.translation) * 1000
            data = dict(action=action, frame=frame)
            for label, vertices in [("skinned", current[1]), ("rigid", rigid)]:
                delta = vertices - current[0]
                slip = np.linalg.norm(delta - expected, axis=1)
                extra = np.maximum(np.linalg.norm(delta, axis=1) - length, 0)
                data[label + "_slip_p95_mm"] = np.percentile(slip, 95)
                data[label + "_stretch_p95_mm"] = np.percentile(extra, 95)
            result.append(data)
        print(action, len(result), flush=True)
    save_csv(out / "neck.csv", result)
