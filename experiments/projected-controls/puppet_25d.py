# SPDX-License-Identifier: MIT
"""Experimental 2.5D photo puppet with a single neutral depth sheet and borrowed motion.

This is a negative control for 2D pixel metrics, not a complete 3D head rig.
Run inside Blender after preparing surface.npz with surface.py:
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
        -P experiments/projected-controls/puppet_25d.py -- --actor heartwing
"""

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from _internal.bench.capture import CENTER, RESOLUTION, WIDTH_M
from _internal.bench.protocol import ROOT, SIZE, dump, sha
from _internal.bench.guide import linear_targets, load_guide, signature
from _internal.bench.rig import xyz

# Opposing inner-lip pairs on the 468-point neutral sheet. The corners are shared.
INNER_LIPS = (
    (191, 95),
    (80, 88),
    (81, 178),
    (82, 87),
    (13, 14),
    (312, 317),
    (311, 402),
    (310, 318),
    (415, 324),
)


def bind_landmarks(tree, xz, jaw_drop):
    """Distinguish touching lips by the source rig's own isolated jaw motion."""
    matches = np.array([tree.find((x, z, 0))[1] for x, z in xz])
    for upper, lower in INNER_LIPS:
        # A 2D nearest search alone can bind both landmarks to one lower-lip
        # vertex. Split the local neutral neighbourhood before selecting either.
        x, z = (xz[upper] + xz[lower]) * 0.5
        near = np.array([i for _, i, _ in tree.find_n((x, z, 0), 32)])
        lo, hi = np.percentile(jaw_drop[near], [10, 90])
        if hi - lo < 0.001:
            raise ValueError(f"No separate jaw motion at inner lip {upper}/{lower}")
        mid = (lo + hi) * 0.5
        for landmark, follows_jaw in ((upper, False), (lower, True)):
            x, z = xz[landmark]
            matches[landmark] = next(
                i for _, i, _ in tree.find_n((x, z, 0), 32) if (jaw_drop[i] >= mid) == follows_jaw
            )
    return matches


def textured_surface(scene, image, coords, sheet, triangles, name):
    mesh = bpy.data.meshes.new("Neutral face sheet")
    mesh.from_pydata(coords.tolist(), [], triangles[:, ::-1].tolist())
    mesh.update()
    uv = mesh.uv_layers.new(name="Frontal")
    for loop in mesh.loops:
        x, y = sheet[loop.vertex_index, :2]
        uv.data[loop.index].uv = ((x + 0.5) / SIZE, 1 - (y + 0.5) / SIZE)
    material = bpy.data.materials.new("Panel 01")
    material.use_nodes = True
    tree = material.node_tree
    texture = tree.nodes.new("ShaderNodeTexImage")
    texture.image = bpy.data.images.load(str(image))
    texture.image.pack()
    texture.extension = "EXTEND"
    emission = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(texture.outputs["Color"], emission.inputs["Color"])
    tree.links.new(emission.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    mesh.materials.append(material)
    head = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(head)
    head.shape_key_add(name="Basis", from_mix=False)
    return head


def build_puppet(actor, out):
    surface_path = out / "surface.npz"
    if not surface_path.is_file():
        raise FileNotFoundError(f"Run surface.py first to create {surface_path}")
    rig = load_guide()
    identity = signature(rig)
    source = rig.head
    data = np.load(surface_path)
    sheet, guide = data["sheet"], data["guide"]
    keys = source.data.shape_keys.key_blocks
    transform = source.matrix_world
    base = xyz(keys[0].data, transform) * 0.001
    skin = sorted(
        {
            i
            for p in source.data.polygons
            if p.material_index == rig.anatomy.skin
            for i in p.vertices
            if base[i, 1] < 0
        }
    )
    tree = KDTree(len(skin))
    for i in skin:
        tree.insert((base[i, 0], base[i, 2], 0), i)
    tree.balance()
    # Correspondence from the two *neutral* images only. No expression targets,
    # no training, no PSNR fit and no material changes at runtime.
    xz = (guide + 0.5 - RESOLUTION * 0.5) * [1, -1] * WIDTH_M / RESOLUTION + [CENTER.x, CENTER.z]
    jaw = np.zeros(len(rig.names))
    jaw[rig.names.index("jawOpen")] = 1
    rig.set(jaw)
    jaw_drop = base[:, 2] - xyz(rig.head_points(), transform)[:, 2] * 0.001
    rig.set(np.zeros_like(jaw))
    matches = bind_landmarks(tree, xz, jaw_drop)
    eyes = [33, 263]
    size = np.linalg.norm(xz[33] - xz[263]) / np.linalg.norm(sheet[33, :2] - sheet[263, :2])
    points = (sheet - sheet[eyes].mean(axis=0)) * size
    coords = points[:, [0, 2, 1]] * [1, 1, -1] + base[matches[eyes]].mean(axis=0)
    ref_path = ROOT / "benchmark/Media/images" / actor / "ref/01.png"
    head = textured_surface(
        rig.scene, ref_path, coords, sheet, data["tris"], f"{actor.capitalize()} | 2.5D puppet experiment"
    )
    for name, points in linear_targets(rig):
        move = points * 0.001 - base
        deformed = coords.copy()
        deformed[: len(matches)] += move[matches]
        shape = head.shape_key_add(name=name, from_mix=False)
        shape.data.foreach_set("co", deformed.astype(np.float32).ravel())
    for obj in list(rig.scene.objects):
        if obj != head and obj.type in {"MESH", "ARMATURE"}:
            bpy.data.objects.remove(obj, do_unlink=True)
    rig.head = head
    rig.keys = head.data.shape_keys
    rig.ctrl = rig.keys.key_blocks
    rig.set(rig.peaks[0])

    out.mkdir(parents=True, exist_ok=True)
    dump(
        out / "puppet-25d.json",
        dict(
            actor=actor,
            guide=identity,
            neutral=sha(ref_path),
            landmarks=len(guide),
            vertices=len(coords),
            lip_matches={str(i): int(matches[i]) for pair in INNER_LIPS for i in pair},
        ),
    )
    bpy.context.view_layer.objects.active = head
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "puppet-25d.blend"), compress=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", choices=("heartwing", "skye"), default="heartwing")
    parser.add_argument("--out", type=Path, default=ROOT / "scratch/experiments/projected-controls")
    args = parser.parse_args(argv)
    build_puppet(args.actor, args.out.resolve() / args.actor)


if __name__ == "__main__":
    main()
