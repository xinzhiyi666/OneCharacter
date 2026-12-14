# SPDX-License-Identifier: MIT
"""Experimental single-image 2D TPS template fit. Not a benchmark entry."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from _internal.bench.capture import CENTER, RESOLUTION, WIDTH_M
from _internal.bench.protocol import ROOT, SIZE, dump, sha
from _internal.bench.rig import xyz


def sample(field, xy):
    points = np.clip(xy, 0, SIZE - 1.00001)
    x, y = points.astype(np.int32).T
    u, v = (points - np.floor(points)).T[:, :, None]
    return (
        (1 - u) * (1 - v) * field[y, x]
        + u * (1 - v) * field[y, x + 1]
        + (1 - u) * v * field[y + 1, x]
        + u * v * field[y + 1, x + 1]
    )


def build_tps(rig, actor, out):
    tps_path = out / "tps.npz"
    if not tps_path.is_file():
        raise FileNotFoundError(f"Run surface.py first to create {tps_path}")
    world = rig.head.matrix_world.copy()
    rig.head.parent = None
    rig.head.matrix_world = world
    for obj in list(rig.scene.objects):
        if obj.type in {"MESH", "ARMATURE"} and obj != rig.head:
            bpy.data.objects.remove(obj, do_unlink=True)
    rig.dg.update()

    guide = np.load(tps_path)
    mesh = rig.head.data
    world = rig.head.matrix_world.copy()
    base = guide["base"]
    neutral = xyz(rig.ctrl[0].data, world) * 0.001
    pixel = (neutral[:, [0, 2]] - [CENTER.x, CENTER.z]) * [1.0, -1.0] * RESOLUTION / WIDTH_M
    photo = (pixel + RESOLUTION * 0.5 - 0.5) @ base[:, :2].T + base[:, 2]
    # Do not wrap the frontal warp around the cranium. Apply the same rest
    # displacement to all targets, including eyeballs and the oral components.
    delta = sample(guide["offsets"], photo)
    delta *= np.clip(-neutral[:, 1:2] / 0.045, 0, 1)
    delta *= np.clip((neutral[:, 2:3] - 1.565) / 0.055, 0, 1)
    offset = np.zeros_like(neutral)
    offset[:, [0, 2]] = delta * [1.0, -1.0] * WIDTH_M / (RESOLUTION * base[0, 0])
    local = offset @ np.linalg.inv(np.asarray(world)[:3, :3]).T
    for key in rig.ctrl:
        values = xyz(key.data, np.eye(4)) * 0.001 + local
        key.data.foreach_set("co", values.astype(np.float32).ravel())
    buffer = np.empty(len(neutral) * 3, np.float32)
    rig.ctrl[0].data.foreach_get("co", buffer)
    mesh.vertices.foreach_set("co", buffer)

    # Project the actor's own neutral colors only on skin. Eyes and teeth
    # keep their original component shaders; no expression panel is sampled.
    uv = mesh.uv_layers.new(name="Neutral projection")
    coords = (photo + delta + 0.5) / SIZE
    coords[:, 1] = 1 - coords[:, 1]
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    uv.uv.foreach_set("vector", coords[corners].astype(np.float32).ravel())
    material = next(m for m in mesh.materials if m.name.startswith("M_Face"))
    tree = material.node_tree
    mapping = tree.nodes.new("ShaderNodeUVMap")
    mapping.uv_map = uv.name
    texture = tree.nodes.new("ShaderNodeTexImage")
    ref_path = ROOT / "benchmark/Media/images" / actor / "ref/01.png"
    texture.image = bpy.data.images.load(str(ref_path))
    texture.image.pack()
    texture.extension = "EXTEND"
    emission = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(mapping.outputs["UV"], texture.inputs["Vector"])
    tree.links.new(texture.outputs["Color"], emission.inputs["Color"])
    tree.links.new(emission.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    mesh.update()
    rig.head.name = f"{actor.capitalize()} | TPS template experiment"
    rig.set(rig.peaks[0])

    out.mkdir(parents=True, exist_ok=True)
    dump(
        out / "tps.json",
        dict(actor=actor, guide=sha(rig.path), neutral=sha(ref_path), landmarks=468, smoothing=0.002),
    )
    bpy.context.view_layer.objects.active = rig.head
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "tps.blend"), compress=True)
