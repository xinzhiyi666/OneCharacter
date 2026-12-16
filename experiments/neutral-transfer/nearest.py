# SPDX-License-Identifier: MIT
"""Experimental 3D displacement transfer. Not a benchmark entry."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from _internal.bench.capture import CENTER, RESOLUTION, WIDTH_M
from _internal.bench.donors import import_scan
from _internal.bench.guide import linear_targets, load_guide, signature
from _internal.bench.protocol import ROOT, dump, read, scan_paths, sha
from _internal.bench.rig import xyz


def neutral_fit(guide, source, target):
    # The initial matrices contain only neutral outer-eye distances and centers.
    # No expression scans, image scores or per-pose registration are used.
    calibration = read(ROOT / "benchmark/calibration.json")
    template = np.asarray(calibration["metahuman"]["matrix"])
    scan = np.asarray(calibration["rodin"]["matrix"])
    ratio = scan[0, 0] / template[0, 0]
    offset = (scan[:, 2] - template[:, 2]) / template[0, 0]
    offset += (ratio - 1) * RESOLUTION * 0.5
    pivot = np.asarray(CENTER) * 1000
    mapped = (source - pivot) * ratio + pivot
    mapped[:, [0, 2]] += offset * [1, -1] * WIDTH_M * 1000 / RESOLUTION

    def front(points):
        x, y, z = points.T
        return np.percentile(y[(abs(x) < 25) & (z > 1670) & (z < 1760)], 0.5)

    mapped[:, 1] += front(target[guide]) - front(mapped)
    return mapped, ratio


def nearest(out):
    rig = load_guide()
    donor = rig.head
    scan = scan_paths("heartwing")[1]
    mesh = import_scan(scan)
    guide = np.array(
        sorted(
            {
                i
                for p in donor.data.polygons
                if p.material_index == rig.anatomy.skin
                for i in p.vertices
            }
        )
    )
    world = donor.matrix_world
    neutral = xyz(donor.data.shape_keys.key_blocks[0].data, world)
    target = xyz(mesh.data.vertices, mesh.matrix_world)
    mapped, ratio = neutral_fit(guide, target, neutral)
    tree = KDTree(len(guide))
    for i in guide:
        tree.insert(neutral[i], int(i))
    tree.balance()
    matches = np.array([tree.find(p)[1:] for p in mapped])
    indices = matches[:, 0].astype(int)
    # Discard distant hair, shoulders and the back of the head.
    valid = matches[:, 1] <= 15.0
    basis = mesh.shape_key_add(name="Basis", from_mix=False)
    local = xyz(basis.data, np.eye(4)) / 1000
    inverse = np.linalg.inv(np.asarray(mesh.matrix_world)[:3, :3]) / (1000 * ratio)
    for name, points in linear_targets(rig):
        delta = points - neutral
        coords = local.copy()
        coords[valid] += delta[indices[valid]] @ inverse.T
        shape = mesh.shape_key_add(name=name, from_mix=False)
        shape.data.foreach_set("co", coords.astype(np.float32).ravel())
    identity = signature(rig)
    for obj in list(rig.scene.objects):
        if obj != mesh and obj.type in {"MESH", "ARMATURE"}:
            bpy.data.objects.remove(obj, do_unlink=True)
    mesh.name = "Heartwing | Nearest transfer experiment"
    out.mkdir(parents=True, exist_ok=True)
    dump(
        out / "nearest.json",
        dict(guide=identity, scan=sha(scan), scale=ratio, threshold_mm=15, mapped=int(valid.sum())),
    )
    bpy.context.view_layer.objects.active = mesh
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "nearest.blend"), compress=True)


if __name__ == "__main__":
    nearest(ROOT / "scratch/experiments/neutral-transfer")
