"""Optional conversions before and after the manual AccuRIG bind. Blender 5.2."""
import argparse
from hashlib import sha256
from math import pi
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GLB = ROOT / "inputs/intermediate/rodin/3d-modeling/body/heartwing-rodin-v01-shaded.glb"


def original():
    bpy.ops.import_scene.gltf(filepath=str(GLB), merge_vertices=True)
    obj, = bpy.context.selected_objects
    return obj


def export_for_accurig(path):
    body = original()
    body.name = "HeartwingV01"
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    bmesh.ops.remove_doubles(mesh, verts=mesh.verts[:], dist=1e-7)
    mesh.to_mesh(body.data)
    mesh.free()
    body.data.update()
    if (len(body.data.vertices), len(body.data.polygons)) != (249999, 499998):
        raise ValueError("Unexpected v01 geometry after welding UV splits")
    texture = next(n for n in body.active_material.node_tree.nodes if n.type == "TEX_IMAGE")
    texture.image.filepath_raw = "//Heartwing-v01-Shaded.png"
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH"},
                             add_leaf_bones=False, bake_anim=False, path_mode="COPY",
                             embed_textures=True, axis_forward="-Z", axis_up="Y")


def prepare_skin(fbx, path):
    bpy.ops.import_scene.fbx(filepath=str(fbx), use_anim=False)
    rig, = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    body, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if (body.find_armature() != rig or len(rig.data.bones) != 101
            or len(body.data.vertices) != 249999 or len(body.data.polygons) != 499998):
        raise ValueError("Expected the full original v01 and its 101-bone AccuRIG bind")
    rig.name = "Heartwing | AccuRIG"
    rig.data.name = "AccuRIG v01"
    rig.data.display_type = "STICK"
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
        bone.matrix_basis = Matrix.Identity(4)
    body.name = "Body - Rodin v01 Shaded"
    body.data.name = "Heartwing v01 | Full body"
    if body.data.shape_keys:
        keys = body.data.shape_keys.key_blocks
        coords = np.empty((2, 3 * len(body.data.vertices)), np.float32)
        if list(keys.keys()) == ["Basis", "V_None"]:
            for key, array in zip(keys, coords):
                key.data.foreach_get("co", array)
            if np.array_equal(*coords):
                body.shape_key_clear()

    # Assembly samples the body in metres, while the native rig retains its FBX scale.
    body.data.transform(body.matrix_world.copy(), shape_keys=True)
    body.parent = rig
    body.matrix_parent_inverse = rig.matrix_world.inverted()
    body.matrix_basis = Matrix.Identity(4)
    body.data.uv_layers[0].name = "UVMap"
    bpy.context.view_layer.update()
    if abs(body.dimensions.z - 1.899392) > .0001 or not all(
            abs(sum(g.weight for g in v.groups) - 1) < .0001 for v in body.data.vertices):
        raise ValueError("Check AccuRIG export scale and skin coverage")

    # The FBX assigned the baked color to Glow. Reuse the packed GLB material.
    donor = original()
    material = donor.active_material
    material.name = "Heartwing v01 | Shaded"
    nodes = material.node_tree.nodes
    texture = next(n for n in nodes if n.type == "TEX_IMAGE")
    if not texture.image.packed_file:
        raise ValueError("Expected a packed Shaded texture")
    nodes.active = texture
    body.data.materials.clear()
    body.data.materials.append(material)
    bpy.data.objects.remove(donor, do_unlink=True)
    rig["Native binding"] = "AccuRIG 2.1.1 / Blender / Character only / 5 fingers per hand"
    rig["Rig source SHA256"] = sha256(fbx.read_bytes()).hexdigest()
    body["Rodin source"] = GLB.name
    body["GLB SHA256"] = sha256(GLB.read_bytes()).hexdigest()
    bpy.context.scene.render.fps = 24
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_perspective = "ORTHO"
            view.region_3d.view_location = Vector((0, 0, .95))
            view.region_3d.view_rotation = Quaternion((1, 0, 0), pi / 2)
            view.region_3d.view_distance = 3.0
            view.shading.color_type = "TEXTURE"
            view.shading.light = "FLAT"
            view.overlay.show_floor = view.overlay.show_cursor = False
            view.overlay.show_axis_x = view.overlay.show_axis_y = False
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--to-accurig", action="store_true", help="Convert the original GLB to FBX")
    modes.add_argument("--from-accurig", type=Path, metavar="BOUND.fbx",
                       help="Convert a native Blender / Character Only export to a clean Blend")
    parser.add_argument("--directory", type=Path, default=ROOT / "scratch")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = args.directory.resolve() / ("Heartwing-v01.fbx" if args.to_accurig else "heartwing-accurig-body.blend")
    if out.exists():
        parser.error(f"Refusing to replace {out}; choose a fresh --directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.to_accurig:
        export_for_accurig(out)
    else:
        prepare_skin(args.from_accurig.resolve(), out)
    print(f"Prepared {out}")


if __name__ == "__main__":
    main()
