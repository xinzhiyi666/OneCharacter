# SPDX-License-Identifier: MIT
"""Experimental single-image 2D TPS template fit. Not a benchmark entry.

Run inside Blender after preparing tps.npz with surface.py:
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
        -P experiments/projected-controls/tps_template.py -- --actor heartwing
"""

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from _internal.bench.capture import CENTER, RESOLUTION, WIDTH_M
from _internal.bench.protocol import ROOT, SIZE, dump, sha
from _internal.bench.guide import load_guide, signature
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


def build_tps(actor, out):
    tps_path = out / "tps.npz"
    if not tps_path.is_file():
        raise FileNotFoundError(f"Run surface.py first to create {tps_path}")
    rig = load_guide()
    identity = signature(rig)
    for mod in list(rig.head.modifiers):
        if mod.type == "ARMATURE":
            rig.head.modifiers.remove(mod)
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
    # displacement to all targets, keeping the evaluated MH.6 drivers intact.
    delta = sample(guide["offsets"], photo)
    delta *= np.clip(-neutral[:, 1:2] / 0.045, 0, 1)
    delta *= np.clip((neutral[:, 2:3] - 1.565) / 0.055, 0, 1)
    offset = np.zeros_like(neutral)
    offset[:, [0, 2]] = (delta @ np.linalg.inv(base[:, :2]).T) * [1, -1] * WIDTH_M / RESOLUTION
    # Warping the cornea independently would turn a round eye into an ellipsoid.
    for name in ("left_eye", "right_eye"):
        for _, indices in rig.anatomy.parts[name]:
            offset[indices] = offset[indices].mean(axis=0)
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
    material = mesh.materials[rig.anatomy.skin]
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
        dict(actor=actor, guide=identity, neutral=sha(ref_path), landmarks=468, smoothing=0.002),
    )
    bpy.context.view_layer.objects.active = rig.head
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "tps.blend"), compress=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", choices=("heartwing", "skye"), default="heartwing")
    parser.add_argument("--out", type=Path, default=ROOT / "scratch/experiments/projected-controls")
    args = parser.parse_args(argv)
    build_tps(args.actor, args.out.resolve() / args.actor)


if __name__ == "__main__":
    main()
