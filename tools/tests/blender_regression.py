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
from _internal.bench.protocol import read, targets
from _internal.bench.readiness_blender import (
    measure_closure,
    measure_mouth_stretch,
    measure_parts,
    measure_uv,
)
from _internal.bench.rig import Rig
from _internal.bench.visibility import face_mask, mouth
from _internal.characters import BOUND_BODY, FULL_BODY, RIG_NAMES, ROOT
from _internal.skye_views import SOURCE, rear_input
from build_character import main as build
from prepare_body import ACTORS, apply_pbr


def evaluate(rig):
    rig.anatomy = Anatomy(rig)
    folder = "benchmark" if rig.manual else "experiments/metahuman"
    result = read(ROOT / folder / "results/heartwing" / rig.method / "readiness.json")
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
        assert probe["oral_jaw_delta_mm"] > 0 and probe["oral_tongue_delta_mm"] > 0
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
    if method == "metahuman":

        def unilateral(values):
            values = values.copy()
            values[rig.names.index("eyeLookInLeft")] = 0
            original(values)

        rig.set = unilateral
        parts = measure_parts(rig)
        assert parts["eye_move_mm"] == 0 and parts["eye_right_mm"] > 0, (
            "One moving eye masked a missing response"
        )
        rig.head.data.polygons[0].material_index = 1 - rig.head.data.polygons[0].material_index
        try:
            Anatomy(rig)
        except ValueError as exc:
            assert "topology" in str(exc)
        else:
            raise AssertionError("Changed material partition accepted as registered anatomy")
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


def mesh_signature(obj):
    """Compare the contents that affect assembly, not Blender file timestamps."""
    mesh = obj.data
    digest = sha256(np.asarray(obj.matrix_world).tobytes())

    def include(elements, name, width, dtype=np.float32):
        array = np.empty(len(elements) * width, dtype)
        elements.foreach_get(name, array)
        digest.update(array)

    include(mesh.vertices, "co", 3)
    include(mesh.loops, "vertex_index", 1, np.int32)
    include(mesh.polygons, "material_index", 1, np.int32)
    for layer in mesh.uv_layers:
        include(layer.data, "uv", 2)
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            digest.update(key.name.encode())
            include(key.data, "co", 3)
    if obj.vertex_groups:
        for vertex in mesh.vertices:
            digest.update(str([(g.group, g.weight) for g in vertex.groups]).encode())
    for material in mesh.materials:
        for node in material.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                assert node.image.packed_file, f"External map in {material.name}"
                digest.update(node.image.packed_file.data)
    return digest.hexdigest()


def character(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    assert not bpy.data.actions, f"Neutral master contains Actions: {path}"
    return {obj.name: mesh_signature(obj) for obj in bpy.context.scene.objects if obj.type == "MESH"}


def check_attachment(actor):
    """A static prop can match every neutral pixel. Exercise the actual skin."""
    scene = bpy.context.scene
    rig = scene.objects[RIG_NAMES[actor]]
    meshes = [o for o in scene.objects if o.type == "MESH"]
    assert len(meshes) == 3 and len(rig.data.bones) == 101
    assert all(o.find_armature() == rig for o in meshes)
    face, = [o for o in meshes if o.data.shape_keys]
    keys = face.data.shape_keys
    assert all(name in keys.key_blocks for name in targets()[0])
    assert keys.animation_data.drivers and all(fc.driver.is_valid for fc in keys.animation_data.drivers)
    hair, = [o for o in meshes if o.name.endswith(" | Hair")]
    # Both cuts now blend the nape into the neck and torso. Empty groups do not count.
    head, neck, spine = (hair.vertex_groups[name].index for name in (
        "CC_Base_Head", "CC_Base_NeckTwist01", "CC_Base_Spine02"
    ))
    weights = np.zeros((len(hair.data.vertices), len(hair.vertex_groups)), np.float32)
    for vertex in hair.data.vertices:
        for group in vertex.groups:
            weights[vertex.index, group.group] = group.weight
    assert np.allclose(weights.sum(axis=1), 1, rtol=0, atol=1e-5), actor
    assert weights[:, neck].max() > 0, actor
    graph = bpy.context.evaluated_depsgraph_get()

    def posed(obj):
        evaluated = obj.evaluated_get(graph)
        coords = np.empty((len(evaluated.data.vertices), 3), np.float32)
        evaluated.data.vertices.foreach_get("co", coords.ravel())
        matrix = np.asarray(evaluated.matrix_world)
        return coords @ matrix[:3, :3].T + matrix[:3, 3]

    before = [posed(obj) for obj in (face, hair)]
    height = before[1][:, 2]
    assert weights[height.argmax(), head] == 1 and weights[height.argmin(), spine] > 0, actor
    bone = rig.pose.bones["CC_Base_Head"]
    bone.rotation_mode = "XYZ"
    bone.rotation_euler.z += .35
    graph.update()
    for obj, rest in zip((face, hair), before, strict=True):
        delta = np.linalg.norm(posed(obj) - rest, axis=1)
        assert np.isfinite(delta).all() and np.max(delta) > .01, obj.name


def rebuild(folder):
    for actor, master in FULL_BODY.items():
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
        output = folder / master.name
        with patch.object(sys, "argv", ["blender", "--", "--actor", actor, "--output", str(output)]):
            build()
        assert character(output) == character(master), f"Assembly drift: {actor}"
        check_attachment(actor)
        print(f"PASS: {actor} neutral build and packed maps")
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
    check("metahuman")
    check("manual")
    with TemporaryDirectory(prefix="oc-rebuild-") as temp:
        rebuild(Path(temp))
