"""Disposable worker for the seven diagnostic panels and region measurements."""

import argparse
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from _internal.bench.capture import CENTER, WIDTH_M, orbit, studio
from _internal.bench.protocol import dump, sha
from _internal.bench.readiness import MOUTH_PANEL_M, triangle_stretch, uv_anisotropy
from _internal.bench.rig import Rig, xyz
from _internal.bench.visibility import face_mask, mouth

PANEL_SIZE = 256


def _active_uv_for_material(mat, mesh):
    """Follow the neutral surface to its first sampled UV map and image extent."""
    fallback = mesh.uv_layers.active.name if mesh.uv_layers.active else None
    default = fallback, (1, 1)
    if not mat or not mat.node_tree:
        return default
    tree = mat.node_tree
    output = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if output is None:
        output = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if output is None:
        return default

    found = []
    visited = set()

    def walk(node, size=(1, 1)):
        if (node, size) in visited:
            return
        visited.add((node, size))
        if node.type == "UVMAP" and node.uv_map and node.uv_map in mesh.uv_layers:
            found.append((node.uv_map, size))
            return
        if node.type == "TEX_IMAGE":
            if node.image:
                size = tuple(node.image.size)
            vec_in = node.inputs.get("Vector")
            if vec_in is None or not vec_in.is_linked:
                if fallback:
                    found.append((fallback, size))
                return
            for link in vec_in.links:
                walk(link.from_node, size)
            return
        if node.type in ("MIX_SHADER", "MIX", "MIX_RGB"):
            fac_in = node.inputs[0]
            val = float(fac_in.default_value) if hasattr(fac_in, "default_value") else 0.0
            # Pick enabled A/B inputs (handles Blender 4/5 ShaderNodeMix and legacy MixRGB).
            branches = [inp for inp in node.inputs[1:] if getattr(inp, "enabled", True)]
            if len(branches) >= 2:
                chosen = branches[0] if val <= 0.5 else branches[1]
                for link in chosen.links:
                    walk(link.from_node, size)
                return
        for inp in node.inputs:
            for link in inp.links:
                walk(link.from_node, size)

    for link in output.inputs["Surface"].links:
        walk(link.from_node)

    return found[0] if found else default


def _triangulate_polys(mesh, poly_filter):
    v_tris = []
    l_tris = []
    for p in mesh.polygons:
        if not poly_filter(p):
            continue
        verts = p.vertices
        loops = p.loop_indices
        n = len(verts)
        if n < 3:
            continue
        for k in range(1, n - 1):
            v_tris.append((verts[0], verts[k], verts[k + 1]))
            l_tris.append((loops[0], loops[k], loops[k + 1]))
    if not v_tris:
        return np.zeros((0, 3), dtype=np.int64), np.zeros((0, 3), dtype=np.int64)
    return np.asarray(v_tris, dtype=np.int64), np.asarray(l_tris, dtype=np.int64)


def measure_uv(rig):
    rig.set(rig.peaks[0])
    dg = bpy.context.evaluated_depsgraph_get()
    eo = rig.head.evaluated_get(dg)
    mesh = eo.data
    verts_m = xyz(mesh.vertices, eo.matrix_world) * 0.001
    skin_idx = rig.anatomy.skin
    mat = mesh.materials[skin_idx] if skin_idx >= 0 else None
    uv_name, size = _active_uv_for_material(mat, mesh)
    if not uv_name:
        return dict(uv_anisotropy_med=0.0, uv_anisotropy_p95=100.0, uv_smear_pct=100.0,
                    uv_area_p95=100.0, uv_area_smear_pct=100.0, uv_map="")
    uv_layer = mesh.uv_layers[uv_name]
    uvs = np.empty(2 * len(mesh.loops), dtype=np.float32)
    uv_layer.data.foreach_get("uv", uvs)
    uvs = uvs.reshape(-1, 2)

    def is_face_skin(p):
        if skin_idx >= 0 and p.material_index != skin_idx:
            return False
        v0 = verts_m[p.vertices[0]]
        return -0.11 <= v0[0] <= 0.11 and v0[1] <= -0.01 and 1.61 <= v0[2] <= 1.83

    v_tris, l_tris = _triangulate_polys(mesh, is_face_skin)
    stats = uv_anisotropy(verts_m, uvs, (v_tris, l_tris), texture_size=size)
    extra = {}
    if size[0] != size[1]:
        raw = uv_anisotropy(verts_m, uvs, (v_tris, l_tris))
        extra = dict(uv_width=size[0], uv_height=size[1], uv_unit_square_p95=round(raw["p95"], 4))
    return dict(
        uv_anisotropy_med=round(stats["median"], 4),
        uv_anisotropy_p95=round(stats["p95"], 4),
        uv_smear_pct=round(stats["smear_pct"], 2),
        uv_area_p95=round(stats["area_p95"], 4),
        uv_area_smear_pct=round(stats["area_smear_pct"], 2),
        uv_map=uv_name,
        **extra,
    )


def measure_closure(rig):
    """Raycast front (0 deg), back (180 deg), and right profile (+90 deg) for 3D closure."""
    rig.set(rig.peaks[0])
    dg = bpy.context.evaluated_depsgraph_get()
    scene = rig.scene

    xs = np.linspace(-0.145, 0.145, 64)
    zs = np.linspace(1.60, 1.90, 64)
    front_hits = []
    back_valid = 0
    outward_ys = []

    for x in xs:
        for z in zs:
            hit, loc, norm, _, _, _ = scene.ray_cast(
                dg, Vector((float(x), -1.0, float(z))), Vector((0.0, 1.0, 0.0))
            )
            if hit and loc.y < 0.25 and norm.dot(Vector((0.0, -1.0, 0.0))) > 0.0:
                front_hits.append((float(x), float(z), float(loc.y)))
                outward_ys.append(float(loc.y))
                bhit, bloc, bnorm, _, _, _ = scene.ray_cast(
                    dg, Vector((float(x), 1.0, float(z))), Vector((0.0, -1.0, 0.0))
                )
                if bhit and bnorm.dot(Vector((0.0, 1.0, 0.0))) > 0.0 and (bloc.y - loc.y) > 0.03:
                    back_valid += 1
                    outward_ys.append(float(bloc.y))

    ys = np.linspace(-0.18, 0.16, 64)
    prof_total = 0
    prof_outward = 0
    for y in ys:
        for z in zs:
            hit, loc, norm, _, _, _ = scene.ray_cast(
                dg, Vector((1.0, float(y), float(z))), Vector((-1.0, 0.0, 0.0))
            )
            if hit and abs(loc.x) < 0.20:
                prof_total += 1
                if norm.dot(Vector((1.0, 0.0, 0.0))) > 0.0:
                    prof_outward += 1
                    outward_ys.append(float(loc.y))

    n_front = max(1, len(front_hits))
    back_pct = 100.0 * back_valid / n_front
    prof_pct = 100.0 * prof_outward / max(1, prof_total)
    if len(outward_ys) >= 10:
        depth_mm = float((np.percentile(outward_ys, 99) - np.percentile(outward_ys, 1)) * 1000.0)
    else:
        depth_mm = 0.0

    return dict(
        head_depth_mm=round(depth_mm, 2),
        back_frontface_pct=round(back_pct, 2),
        profile_frontface_pct=round(prof_pct, 2),
    )


def measure_mouth_stretch(rig):
    """Keep the original rest-skin triangle selection independent of the visible aperture."""
    rig.set(rig.peaks[0])
    dg0 = bpy.context.evaluated_depsgraph_get()
    eo0 = rig.head.evaluated_get(dg0)
    v0 = xyz(eo0.data.vertices, eo0.matrix_world) * 0.001

    rig.set(rig.peaks[2])  # 03 Laugh
    dg1 = bpy.context.evaluated_depsgraph_get()
    eo1 = rig.head.evaluated_get(dg1)
    v1 = xyz(eo1.data.vertices, eo1.matrix_world) * 0.001

    mask = (np.abs(v0[:, 0]) < 0.032) & (v0[:, 1] < -0.055) & (v0[:, 2] >= 1.63) & (v0[:, 2] <= 1.71)
    idx = np.flatnonzero(mask)
    dz = v1[idx, 2] - v0[idx, 2]
    min_dz = float(dz.min()) if len(dz) else 0.0
    movers = idx[dz <= min(min_dz * 0.45, -0.003)]
    if len(movers) >= 5:
        x_mid = float(np.median(v0[movers, 0]))
        z_lip0 = float(np.percentile(v0[movers, 2], 85))
    else:
        x_mid, z_lip0 = 0.0, 1.675

    rig.set(rig.peaks[0])
    dg0 = bpy.context.evaluated_depsgraph_get()
    eo0 = rig.head.evaluated_get(dg0)
    mesh0 = eo0.data
    skin_idx = rig.anatomy.skin

    def is_mouth_poly(p):
        if skin_idx >= 0 and p.material_index != skin_idx:
            return False
        c = v0[p.vertices[0]]
        return abs(c[0] - x_mid) <= 0.036 and c[1] < -0.055 and (z_lip0 - 0.022) <= c[2] <= (z_lip0 + 0.015)

    mouth_tris, _ = _triangulate_polys(mesh0, is_mouth_poly)
    return round(triangle_stretch(v0, v1, mouth_tris)["p99"], 3)


def measure_parts(rig):
    names = rig.names
    v0 = np.zeros(len(names))
    v_jaw_lo = np.zeros(len(names))
    v_jaw_lo[names.index("jawOpen")] = 0.2
    v_jaw_hi = np.zeros(len(names))
    v_jaw_hi[names.index("jawOpen")] = 1.0
    left_in = v0.copy()
    left_in[names.index("eyeLookInLeft")] = 1.0
    right_out = v0.copy()
    right_out[names.index("eyeLookOutRight")] = 1.0
    v_t0 = np.zeros(len(names))
    v_t0[names.index("jawOpen")] = 0.36
    v_t1 = v_t0.copy()
    v_t1[names.index("tongueOut")] = 1.0

    movement = rig.anatomy.movement
    left = movement("left_eye", v0, left_in)
    right = movement("right_eye", v0, right_out)
    return dict(
        teeth_move_mm=round(movement("lower_teeth", v_jaw_lo, v_jaw_hi), 2),
        eye_left_mm=round(left, 2),
        eye_right_mm=round(right, 2),
        eye_move_mm=round(min(left, right), 2),
        tongue_move_mm=round(movement("tongue", v_t0, v_t1), 2),
    )


def render_panels(rig, mouth_center, out_dir, actor="heartwing", optix=True):
    """Render 7 diagnostic PNG panels and save the frontal face mask."""
    scene = rig.scene
    if scene.camera is None:
        cam = bpy.data.objects.new("ReadinessCam", bpy.data.cameras.new("ReadinessCam"))
        scene.collection.objects.link(cam)
        scene.camera = cam

    studio(scene, optix, actor=actor)
    scene.render.resolution_x = scene.render.resolution_y = PANEL_SIZE
    scene.cycles.samples = 8
    out_dir.mkdir(parents=True, exist_ok=True)

    def shoot(filename):
        scene.render.filepath = str(out_dir / filename)
        bpy.ops.render.render(write_still=True)

    rig.set(rig.peaks[0])
    scene.camera.data.ortho_scale = WIDTH_M
    for fname, yaw in (("01_front.png", 0), ("02_profile.png", 90), ("03_back.png", 180)):
        orbit(scene.camera, yaw, 0)
        shoot(fname)

    # Zoomed 03 Laugh mouth view
    rig.set(rig.peaks[2])
    mx, mz = mouth_center
    scene.camera.data.ortho_scale = MOUTH_PANEL_M
    scene.camera.rotation_euler = (radians(90.0), 0.0, 0.0)
    scene.camera.location = Vector((mx, -3.0, mz))
    shoot("04_mouth.png")

    # Relighting views (all lights off, pitch-black world)
    rig.set(rig.peaks[0])
    scene.camera.data.ortho_scale = WIDTH_M
    orbit(scene.camera, 0, 0)
    mask = face_mask(rig, PANEL_SIZE)
    np.save(out_dir / "face_mask.npy", mask)

    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    world = bpy.data.worlds.new("PitchBlack")
    scene.world = world
    world.color = (0.0, 0.0, 0.0)
    if world.node_tree:
        for node in world.node_tree.nodes:
            if node.type == "BACKGROUND":
                node.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                node.inputs["Strength"].default_value = 0.0
    # Direct lighting only for relighting checks so adjacent emissive hair/clothing
    # cannot contaminate the facial skin shader's own dark-room / directional response.
    scene.cycles.max_bounces = 0
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 0
    shoot("05_dark.png")

    key_data = bpy.data.lights.new("RelightKey", "AREA")
    key_data.energy = 9.0
    key_data.size = 0.24
    key_obj = bpy.data.objects.new("RelightKey", key_data)
    scene.collection.objects.link(key_obj)

    key_obj.location = Vector((-0.45, -0.45, 1.84))
    key_obj.rotation_euler = (CENTER - key_obj.location).to_track_quat("-Z", "Y").to_euler()
    shoot("06_left.png")

    key_obj.location = Vector((0.45, -0.45, 1.84))
    key_obj.rotation_euler = (CENTER - key_obj.location).to_track_quat("-Z", "Y").to_euler()
    shoot("07_right.png")


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", required=True)
    parser.add_argument("--method", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--experiment-root", type=Path, default=None)
    parser.add_argument("--mouth-box", type=float, nargs=3, required=True, metavar=("X", "HIGH", "LOW"))
    parser.add_argument("--optix", action="store_true")
    args = parser.parse_args(argv)
    args.out_dir = args.out_dir.resolve()
    if args.experiment_root is not None:
        args.experiment_root = args.experiment_root.resolve()

    rig = Rig(args.method, args.actor, args.experiment_root)
    closure = measure_closure(rig)
    uv = measure_uv(rig)
    x, high, low = args.mouth_box
    oral = mouth(rig, x, high, low)
    oral["mouth_stretch_p99"] = measure_mouth_stretch(rig)
    parts = measure_parts(rig)
    render_panels(rig, (x, (high + low) / 2), args.out_dir, actor=args.actor, optix=args.optix)

    metrics = dict(
        actor=args.actor,
        method=args.method,
        asset=sha(rig.path),
        engine=bpy.app.version_string,
        optix=args.optix,
        **closure,
        **uv,
        **oral,
        **parts,
    )
    dump(args.out_dir / "geometry_readiness.json", metrics)


if __name__ == "__main__":
    main()
