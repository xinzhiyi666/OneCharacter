"""Disposable checks. Run with Blender -b --factory-startup --python-exit-code 1 -P."""

import sys
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bpy
import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _internal.bench.anatomy import Anatomy
from _internal.bench.protocol import read
from _internal.bench.readiness_blender import (
    measure_closure,
    measure_mouth_stretch,
    measure_parts,
    measure_uv,
)
from _internal.bench.rig import Rig
from _internal.bench.visibility import face_mask, mouth
from _internal.characters import BOUND_BODY, RIG_NAMES, ROOT
from _internal.skye_views import SOURCE, rear_input
from prepare_body import ACTORS, apply_pbr


def evaluate(rig):
    rig.anatomy = Anatomy(rig)
    result = read(ROOT / "benchmark/results/heartwing" / rig.method / "readiness.json")
    oral = mouth(rig, *result["aperture"]["box_m"])
    return measure_closure(rig), measure_uv(rig), oral, measure_mouth_stretch(rig), measure_parts(rig)


def check(method):
    rig = Rig(method)
    baseline = evaluate(rig)
    probe = baseline[2]
    closed = mouth(rig, 0, 1.66, 1.66)
    assert closed["oral_samples"] == 0 and closed["oral_cavity_pct"] == 0
    if method == "manual":
        assert probe["oral_registered_hits"] == 0 and probe["oral_overlay_hits"] == 32 * 24
        assert probe["oral_depth_mm"] >= 8 and probe["oral_jaw_delta_mm"] == 0
        # Fully transparent geometry must not displace the first visible surface.
        vertices = int(np.count_nonzero(face_mask(rig, 256)))
        assert vertices > 8000, "Transparent expression layers masked neutral skin"
    else:
        assert probe["oral_registered_hits"] > 0 and probe["oral_overlay_hits"] == 0
        assert probe["oral_jaw_delta_mm"] > 0 and probe["oral_tongue_delta_mm"] is None
    for i, obj in enumerate(rig.scene.objects):
        if obj.type == "MESH":
            obj.name = f"mesh-{i:03d}"
    for i, material in enumerate(bpy.data.materials):
        material.name = f"material-{i:03d}"
    assert evaluate(rig) == baseline, "Renaming meshes or materials changed the measurements"
    assert baseline[-1]["eye_move_mm"] > 0
    original = rig.set

    def broken(values):
        if values[rig.names.index("eyeLookInLeft")] or values[rig.names.index("eyeLookOutRight")]:
            values = np.zeros_like(values)
            values[rig.names.index("jawOpen")] = 0.6
        original(values)

    rig.set = broken
    assert measure_parts(rig)["eye_move_mm"] == 0, "Jaw motion counted as an eye response"
    print(f"PASS: {method}: {baseline[-1]}")


def check_lip_binding():
    module = run_path(str(ROOT / "experiments/projected-controls/puppet_25d.py"))
    # Both lips project to the same point. Only the lower edge follows the jaw.
    tree = KDTree(32)
    for i in range(32):
        tree.insert(((i % 16) * 0.0001, 0, 0), i)
    tree.balance()
    xz = np.zeros((468, 2))
    drop = np.repeat([0.0, 0.02], 16)
    matches = module["bind_landmarks"](tree, xz, drop)
    for upper, lower in module["INNER_LIPS"]:
        assert drop[matches[upper]] == 0 and drop[matches[lower]] > 0
    print("PASS: touching lip correspondence")


def rebuild(folder):
    for actor in BOUND_BODY:
        bpy.ops.wm.open_mainfile(filepath=str(BOUND_BODY[actor]), use_scripts=False)
        source, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        assert source.find_armature().name == RIG_NAMES[actor]
        assert not bpy.data.actions and len(source.vertex_groups) == 61
        assert all(abs(sum(w.weight for w in v.groups) - 1) < .0001 for v in source.data.vertices)
        # Reapply the original GLB at the FBX preparation boundary, in memory only.
        offset = tuple(source.get("Rodin to bind translation", ()))
        assert bool(offset) == (actor == "skye")
        if offset:
            del source["Rodin to bind translation"]
        apply_pbr(ACTORS[actor], source)
        assert tuple(source.get("Rodin to bind translation", ())) == offset
    rear_input(folder)

    def pixels(path):
        image = bpy.data.images.load(str(path), check_existing=False)
        values = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(values)
        return values

    name = "skye-neutral-back-source.png"
    assert np.array_equal(pixels(folder / name), pixels(SOURCE / "neutral" / name)), (
        "Skye conditioning view drift"
    )
    print("PASS: Skye rear conditioning pixels")


if __name__ == "__main__":
    check_lip_binding()
    check("manual")
    with TemporaryDirectory(prefix="oc-rebuild-") as temp:
        rebuild(Path(temp))
