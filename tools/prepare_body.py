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
ACTORS = {
    "heartwing": dict(
        glb=ROOT / "inputs/heartwing/intermediate/rodin/3d-modeling/body/heartwing-rodin-v01-pbr.glb",
        mesh_name="HeartwingV01",
        tex_name="//Heartwing-v01-PBR-Diffuse.png",
        fbx_name="Heartwing-v01.fbx",
        blend_name="heartwing-accurig-body.blend",
        rig_name="Heartwing | AccuRIG",
        rig_data="AccuRIG v01",
        body_name="Body - Rodin v01 Shaded",
        body_data="Heartwing v01 | Full body",
        mat_name="Heartwing v01 | PBR",
        verts=249999,
        polys=499998,
        height=1.899392,
        align_to_scan=False,
    ),
    "skye": dict(
        glb=ROOT / "inputs/skye/intermediate/rodin/3d-modeling/body/skye-body-pbr-detail-10.glb",
        mesh_name="SkyeV01",
        tex_name="//Skye-v01-PBR-Diffuse.png",
        fbx_name="Skye-v01.fbx",
        blend_name="skye-accurig-body.blend",
        rig_name="Skye | AccuRIG",
        rig_data="AccuRIG v01",
        body_name="Body - Skye PBR",
        body_data="Skye v01 | Full body",
        mat_name="Skye v01 | PBR",
        verts=249964,
        polys=500000,
        height=1.905314,
        align_to_scan=True,
    ),
}


def original(spec):
    bpy.ops.import_scene.gltf(filepath=str(spec["glb"]), merge_vertices=True)
    obj, = bpy.context.selected_objects
    return obj


def export_for_accurig(spec, path):
    body = original(spec)
    body.name = spec["mesh_name"]
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    bmesh.ops.remove_doubles(mesh, verts=mesh.verts[:], dist=1e-7)
    mesh.to_mesh(body.data)
    mesh.free()
    body.data.update()
    if (len(body.data.vertices), len(body.data.polygons)) != (spec["verts"], spec["polys"]):
        raise ValueError("Unexpected body geometry after welding UV splits")
    texture = next(
        (n for n in body.active_material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower()),
        next(n for n in body.active_material.node_tree.nodes if n.type == "TEX_IMAGE"),
    )
    texture.image.filepath_raw = spec["tex_name"]
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types={"MESH"},
                             add_leaf_bones=False, bake_anim=False, path_mode="COPY",
                             embed_textures=True, axis_forward="-Z", axis_up="Y")


def head_offset(donor, body):
    # FBX keeps face-corner order, even though welding changes vertex indices.
    # Measure on the rigid upper head, not the shoulders adjusted by AccuRIG.
    def corners(mesh):
        xyz = np.empty((len(mesh.vertices), 3), np.float32)
        index = np.empty(len(mesh.loops), np.int32)
        mesh.vertices.foreach_get("co", xyz.ravel())
        mesh.loops.foreach_get("vertex_index", index)
        return xyz[index]

    source = corners(donor.data)
    mask = source[:, 2] > 1.635
    bound = corners(body.data)
    if bound.shape != source.shape or not mask.any():
        raise ValueError("Head registration requires matching face corners and an upper head")
    delta = bound[mask] - source[mask]
    offset = np.median(delta, axis=0)
    if np.max(np.linalg.norm(delta - offset, axis=1)) > .001:
        raise ValueError("The bound head does not match the original Rodin face corners")
    return offset.tolist()


def apply_pbr(spec, body):
    # The FBX assigned the baked color to Glow. Reuse the packed GLB material.
    donor = original(spec)
    material = donor.active_material
    material.name = spec["mat_name"]
    nodes = material.node_tree.nodes
    texture = next(
        (n for n in nodes if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower()),
        next(n for n in nodes if n.type == "TEX_IMAGE"),
    )
    if not texture.image.packed_file:
        raise ValueError("Expected a packed diffuse texture")
    nodes.active = texture
    body.data.materials.clear()
    body.data.materials.append(material)
    # Heartwing fits directly in bind space; welding drops two source faces.
    if spec["align_to_scan"]:
        body["Rodin to bind translation"] = head_offset(donor, body)
    bpy.data.objects.remove(donor, do_unlink=True)
    body["Rodin source"] = spec["glb"].name
    body["GLB SHA256"] = sha256(spec["glb"].read_bytes()).hexdigest()


def prepare_skin(spec, fbx, path):
    bpy.ops.import_scene.fbx(filepath=str(fbx), use_anim=False)
    rig, = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    body, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if (body.find_armature() != rig or len(rig.data.bones) != 101
            or len(body.data.vertices) != spec["verts"] or len(body.data.polygons) != spec["polys"]):
        raise ValueError("Expected the full original body and its 101-bone AccuRIG bind")
    rig.name = spec["rig_name"]
    rig.data.name = spec["rig_data"]
    rig.data.display_type = "STICK"
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
        bone.matrix_basis = Matrix.Identity(4)
    body.name = spec["body_name"]
    body.data.name = spec["body_data"]
    if body.data.shape_keys:
        keys = body.data.shape_keys.key_blocks
        coords = np.empty((2, 3 * len(body.data.vertices)), np.float32)
        if list(keys.keys()) == ["Basis", "V_None"]:
            for key, array in zip(keys, coords, strict=True):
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
    if abs(body.dimensions.z - spec["height"]) > .001 or not all(
            abs(sum(g.weight for g in v.groups) - 1) < .0001 for v in body.data.vertices):
        raise ValueError("Check AccuRIG export scale and skin coverage")

    apply_pbr(spec, body)
    rig["Native binding"] = "AccuRIG 2.1.1 / Blender / Character only / 5 fingers per hand"
    rig["Rig source SHA256"] = sha256(fbx.read_bytes()).hexdigest()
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
    parser.add_argument("--actor", choices=tuple(ACTORS), default="heartwing")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--to-accurig", action="store_true", help="Convert the original GLB to FBX")
    modes.add_argument("--from-accurig", type=Path, metavar="BOUND.fbx",
                       help="Convert a native Blender / Character Only export to a clean Blend")
    parser.add_argument("--directory", type=Path, default=ROOT / "scratch")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    spec = ACTORS[args.actor]
    out = args.directory.resolve() / (spec["fbx_name"] if args.to_accurig else spec["blend_name"])
    if out.exists():
        parser.error(f"Refusing to replace {out}; choose a fresh --directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.to_accurig:
        export_for_accurig(spec, out)
    else:
        prepare_skin(spec, args.from_accurig.resolve(), out)
    print(f"Prepared {out}")


if __name__ == "__main__":
    main()
