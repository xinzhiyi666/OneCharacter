# SPDX-License-Identifier: MIT
"""Experimental 2.5D photo puppet with a single neutral depth sheet and borrowed motion."""

from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from _internal.bench.capture import CENTER, RESOLUTION, WIDTH_M
from _internal.bench.protocol import ROOT, SIZE, dump, sha
from _internal.bench.rig import xyz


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


def build_puppet(rig, actor, out):
    surface_path = out / "surface.npz"
    if not surface_path.is_file():
        raise FileNotFoundError(f"Run surface.py first to create {surface_path}")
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
            if source.data.materials[p.material_index].name.startswith("M_Face")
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
    matches = np.array([tree.find((x, z, 0))[1] for x, z in xz])
    eyes = [33, 263]
    size = np.linalg.norm(xz[33] - xz[263]) / np.linalg.norm(sheet[33, :2] - sheet[263, :2])
    points = (sheet - sheet[eyes].mean(axis=0)) * size
    coords = points[:, [0, 2, 1]] * [1, 1, -1] + base[matches[eyes]].mean(axis=0)
    ref_path = ROOT / "benchmark/Media/images" / actor / "ref/01.png"
    head = textured_surface(
        rig.scene, ref_path, coords, sheet, data["tris"], f"{actor.capitalize()} | 2.5D puppet experiment"
    )
    for key in keys[1:]:
        move = xyz(key.data, transform) * 0.001 - base
        deformed = coords.copy()
        deformed[: len(matches)] += move[matches]
        shape = head.shape_key_add(name=key.name, from_mix=False)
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
            guide=sha(rig.path),
            neutral=sha(ref_path),
            landmarks=len(guide),
            vertices=len(coords),
        ),
    )
    bpy.context.view_layer.objects.active = head
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "puppet-25d.blend"), compress=True)
