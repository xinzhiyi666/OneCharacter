"""Reopen both editable deliverables in Blender without executing embedded scripts."""

from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import LOCAL
from eyelashes import RIMS, STRAND_VERTICES, lid_quads, margin
from _internal.bench import protocol as oc
from _internal.bench.rig import xyz
from _internal.characters import FULL_BODY


def reopen(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    (obj,) = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.shape_keys]
    if obj.find_armature() is None:
        raise ValueError("Missing AccuRIG armature")
    missing = [t.name for t in bpy.data.images if t.source == "FILE" and not t.packed_file]
    if missing:
        raise ValueError(f"Unpacked image references: {missing}")
    return obj


def triangles(mesh):
    tri = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", tri)
    slots = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", slots)
    return tri.reshape(-1, 3), slots


def check_lashes(head, poses):
    """Each strand starts with a triangular ring centered on a moving lid edge."""
    tri, slots = triangles(head.data)
    ids = np.unique(tri[slots == 5])
    if not ids.size or ids.size % STRAND_VERTICES:
        raise ValueError("Missing or incomplete lash geometry")
    roots = ids.reshape(-1, STRAND_VERTICES)[:, :3]
    worst = 0.0
    for frame, coords in poses.items():
        skin = BVHTree.FromPolygons(coords, tri[slots == 0], all_triangles=True)
        error = max(skin.find_nearest(p)[3] for p in coords[roots].mean(axis=1))
        if not np.isfinite(error) or error > 0.01:
            raise ValueError(f"Lash root detached by {error} mm at frame {frame + 1}")
        worst = max(worst, error)
    print("Maximum lash root offset (mm):", worst)


def check_coverage(head, dg, eye):
    """Cast through skin only: a protruding cornea can hide behind eyelashes."""
    mesh = head.evaluated_get(dg).data
    coords = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", coords.ravel())
    tri, slots = triangles(mesh)
    skin = BVHTree.FromPolygons(coords, tri[slots == 0], all_triangles=True)
    # In head space -Y faces forward. Check oblique views too: the
    # cornea can clear the front of the lid but poke through a corner.
    for yaw in (-68, -55, -32, 0, 32, 55, 68):
        angle = np.radians(yaw)
        direction = (np.sin(angle), -np.cos(angle), 0)
        for point in coords[eye]:
            if skin.ray_cast(point, direction)[0] is None:
                raise ValueError(f"Exposed cornea through closed lid at {point}, yaw {yaw}")


def check_fold(head, dg, blink_side, amount):
    """The active lid darkens along its own crease, not the other eye's."""
    nodes = head.data.materials[0].evaluated_get(dg).node_tree.nodes
    for side in RIMS:
        name = "LidFold" + side
        mask, = (n for n in nodes if n.type == "ATTRIBUTE" and n.attribute_name == name)
        gate, = mask.outputs["Fac"].links
        value = gate.to_node.inputs[1].default_value
        expected = (1 - amount) ** 2 if side == blink_side else 1
        if not np.isclose(value, expected, atol=1e-5):
            raise ValueError(f"{name} at {blink_side} blink {amount}: {value} instead of {expected}")
        name = "SkinBlink" + side
        tint, = (n for n in nodes if n.type == "ATTRIBUTE" and n.attribute_name == name)
        link, = tint.outputs["Color"].links
        value = link.to_node.inputs[0].default_value
        expected = amount**2 * (3 - 2 * amount) if side == blink_side else 0
        if not np.isclose(value, expected, atol=1e-5):
            raise ValueError(f"{name} at {blink_side} blink {amount}: {value} instead of {expected}")


def check_eyes(head, dg):
    """Exercise the actual drivers after reopening, including half and diagonal turns."""
    keys = head.data.shape_keys
    # Centering millimetre coordinates at world head height loses precision
    # in float32 across hundreds of vertices.
    rest = xyz(head.evaluated_get(dg).data.vertices, head.matrix_world).astype(np.float64)
    tri, slots = triangles(head.data)
    quads = lid_quads(tri[slots == 0])
    ids = np.unique(tri[slots == 4])
    if not len(ids):
        raise ValueError("No eyeballs in packed head")
    lid = np.ones(len(rest), dtype=bool)
    lid[ids] = False
    worst = 0.0
    for sign, side in ((1, "Left"), (-1, "Right")):
        own = ids[sign * rest[ids, 0] > 0]
        other = ids[sign * rest[ids, 0] < 0]
        spans = np.ptp(rest[own], axis=0)
        spacing = abs(rest[own, 0].mean() - rest[other, 0].mean())
        if not (21 <= spans[0] <= 27 and 55 <= spacing <= 72 and spans.max() <= 1.10 * spans.min()):
            raise ValueError(f"{side} globe spans {spans} mm, center spacing {spacing:.2f} mm")
        a = rest[own] - rest[own].mean(axis=0)
        for channels in (
            {"eyeLookOut": 0.5},
            {"eyeLookIn": 1.0},
            {"eyeLookUp": 0.64, "eyeLookOut": 0.73, "eyeBlink": 0.3},
            {"eyeLookDown": 0.87, "eyeLookIn": 0.42, "eyeSquint": 0.23},
        ):
            for name, value in channels.items():
                keys.key_blocks[name + side].value = value
            keys.update_tag()
            dg.update()
            pose = xyz(head.evaluated_get(dg).data.vertices, head.matrix_world).astype(np.float64)
            motion = np.linalg.norm(pose - rest, axis=1)
            if motion[own].max() < 1.0 or motion[other].max() > 0.002:
                raise ValueError(f"{side} gaze not isolated: {channels}")
            # A true rotation preserves distances even between key endpoints.
            b = pose[own] - pose[own].mean(axis=0)
            u, _, vt = np.linalg.svd(a.T @ b)
            rotation = u @ vt
            error = np.linalg.norm(a @ rotation - b, axis=1).max()
            if np.linalg.det(rotation) < 0 or not np.isfinite(error) or error > 0.002:
                raise ValueError(f"{side} non-rigid gaze ({error} mm): {channels}")
            worst = max(worst, error)
            for name in channels:
                keys.key_blocks[name + side].value = 0.0
        # Paired lash roots measure progress, not closure: the two margins
        # have thickness. The ray tests below check actual coverage.
        upper, lower = (margin(quads, seed)[3:14] for seed in RIMS[side])
        previous = rest[upper, 2] - rest[lower, 2]
        for amount in (0.25, 0.5, 0.75, 1.0):
            keys.key_blocks["eyeBlink" + side].value = amount
            keys.update_tag()
            dg.update()
            check_fold(head, dg, side, amount)
            closed = xyz(head.evaluated_get(dg).data.vertices, head.matrix_world)
            gap = closed[upper, 2] - closed[lower, 2]
            if not (gap < previous).all():
                raise ValueError(f"{side} blink reverses or stalls at {amount}")
            previous = gap
        check_coverage(head, dg, own)
        for channel in ("eyeLookUp", "eyeLookDown", "eyeLookIn", "eyeLookOut", "eyeWide"):
            control = keys.key_blocks[channel + side]
            control.value = 0.75
            keys.update_tag()
            dg.update()
            test = xyz(head.evaluated_get(dg).data.vertices, head.matrix_world)
            if np.linalg.norm(test[lid] - closed[lid], axis=1).max() > 0.002:
                raise ValueError(f"{channel} moved a closed lid: {side}")
            check_coverage(head, dg, own)
            control.value = 0.0
        keys.key_blocks["eyeBlink" + side].value = 0.0
    # A brow or cheek corrective can open a slit even if blink by itself
    # passes. Exercise both lids with the other expression channels live.
    names, _, cues, peaks = oc.targets()
    for cue, pose in zip(cues, peaks, strict=True):
        for name, value in zip(names, pose, strict=True):
            keys.key_blocks[name].value = 1.0 if name.startswith("eyeBlink") else float(value)
        keys.update_tag()
        dg.update()
        try:
            check_coverage(head, dg, ids)
        except ValueError as exc:
            raise ValueError(f"Blink during {cue}: {exc}") from exc
    for name in names:
        keys.key_blocks[name].value = 0.0
    keys.update_tag()
    dg.update()
    print("Maximum eye rigidity error (mm):", worst)


def check_incisors(head, dg):
    """A unilateral smile must not shear or displace either dental arch."""
    tri, slots = triangles(head.data)
    teeth = np.unique(tri[slots == 1])
    keys = head.data.shape_keys
    poses = []
    keys.key_blocks["jawOpen"].value = 0.73
    for side in ("Left", "Right"):
        smile = keys.key_blocks["mouthSmile" + side]
        smile.value = 1.0
        keys.update_tag()
        dg.update()
        poses.append(xyz(head.evaluated_get(dg).data.vertices, head.matrix_world)[teeth])
        smile.value = 0.0
    keys.key_blocks["jawOpen"].value = 0.0
    keys.update_tag()
    dg.update()
    error = np.linalg.norm(poses[0] - poses[1], axis=1).max()
    if not np.isfinite(error) or error > 0.002:
        raise ValueError(f"Changing smile side moved the teeth by {error} mm")


def check_tongue_clearance(head, dg):
    """Test lip clearance at partial extension, including a solitary tongueOut signal."""
    mesh = head.data
    tri, slots = triangles(mesh)
    uv = np.empty((len(mesh.loops), 2), np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv.ravel())
    # Same tongue island as finish.tongue_pose; the material also covers the throat.
    tongue = tri[(slots == 2) & (uv.reshape(-1, 3, 2)[:, :, 0].mean(axis=1) < 0.45)]
    if not len(tongue):
        raise ValueError("Missing tongue surface")
    keys = mesh.shape_keys
    coords = np.empty((len(mesh.vertices), 3), np.float32)
    keys.key_blocks["Basis"].data.foreach_get("co", coords.ravel())
    # -Y is forward in this head. Include the lips and inner cheeks up to
    # 4 cm behind the resting tip, not the template's tongue/throat junction.
    skin = tri[slots == 0]
    lips = skin[coords[skin, 1].min(axis=1) <= coords[tongue, 1].min() + 0.04]
    if not len(lips):
        raise ValueError("Missing lip surface")
    for opening in (0, 0.36, 0.5):
        for amount in np.linspace(0, 1, 33):
            keys.key_blocks["tongueOut"].value = amount
            keys.key_blocks["jawOpen"].value = opening * amount
            keys.update_tag()
            dg.update()
            head.evaluated_get(dg).data.vertices.foreach_get("co", coords.ravel())
            oral = BVHTree.FromPolygons(coords, tongue, all_triangles=True)
            rim = BVHTree.FromPolygons(coords, lips, all_triangles=True)
            if oral.overlap(rim):
                raise ValueError(f"Tongue crosses lip region: tongueOut={amount}, jawOpen={opening * amount}")
    keys.key_blocks["tongueOut"].value = keys.key_blocks["jawOpen"].value = 0
    keys.update_tag()
    dg.update()


def check(actor):
    folder = LOCAL / "outputs" / actor
    source = reopen(FULL_BODY[actor])
    keys = source.data.shape_keys
    scene = bpy.context.scene
    if keys.animation_data.action or any(o.animation_data for o in scene.objects if o.type == "ARMATURE"):
        raise ValueError("The master must not embed animation")
    dg = bpy.context.evaluated_depsgraph_get()
    names, poses, _ = oc.controls()
    if any(keys.key_blocks[n].value != 0 for n in names):
        raise ValueError("Saved neutral master opens with active expression controls")
    check_eyes(source, dg)
    check_incisors(source, dg)
    if actor == "heartwing":
        check_tongue_clearance(source, dg)
    expected = {}
    for i in range(0, 288, 9):
        for name, val in zip(names, poses[i], strict=True):
            keys.key_blocks[name].value = float(val)
        keys.update_tag()
        dg.update()
        expected[i] = xyz(source.evaluated_get(dg).data.vertices, source.matrix_world)
    check_lashes(source, expected)
    head = reopen(folder / f"{actor}-expressions.blend")
    keys = head.data.shape_keys
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    if (scene.frame_start, scene.frame_end, scene.render.fps) != (1, len(poses), oc.FPS):
        raise ValueError("Unexpected frame range")
    changes = []
    for i, values in enumerate(poses):
        scene.frame_set(i + 1)
        observed = np.array([keys.key_blocks[n].value for n in names])
        if not np.allclose(values, observed, atol=1e-6, rtol=0):
            raise ValueError(f"Control values changed at {actor} frame {i}")
        if any(not driver.driver.is_valid for driver in keys.animation_data.drivers):
            raise ValueError(f"Invalid corrective at {actor} frame {i}")
        if i in expected:
            coords = xyz(head.evaluated_get(dg).data.vertices, head.matrix_world)
            changes.append(np.linalg.norm(coords - expected[i], axis=1).max())
    if max(changes) > 0.003:
        raise ValueError(f"Master/playback discrepancy in mm: {max(changes)}")
    print(
        actor,
        len(keys.animation_data.drivers),
        "drivers, master/playback maximum difference in mm:",
        max(changes),
    )


if __name__ == "__main__":
    for actor in sys.argv[sys.argv.index("--") + 1 :]:
        check(actor)
