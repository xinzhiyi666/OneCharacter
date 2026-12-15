"""Blender-side 3D asset readiness diagnostics and panel renderer (bpy + numpy only).

Invoked by tools/check_readiness.py inside Blender:
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
        -P tools/_internal/bench/readiness_blender.py -- \
        --actor heartwing --method manual --out-dir scratch/readiness/heartwing/manual --optix
"""

import argparse
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from _internal.bench.capture import CENTER, WIDTH_M, orbit, studio
from _internal.bench.protocol import ROOT, dump, targets
from _internal.bench.readiness import triangle_stretch, uv_anisotropy
from _internal.bench.rig import Rig, xyz

PANEL_SIZE = 256
ORAL_KEYWORDS = (
    "teeth",
    "dental",
    "maxillary",
    "mandibular",
    "palatal",
    "tongue",
    "fluid",
    "occ",
    "laugh",
    "open vowel",
)
HAIR_KEYWORDS = ("hair", "crown")


class ProjectedRig:
    """Thin Rig adapter for experimental TPS / 2.5D puppet .blend files."""

    def __init__(self, path):
        self.path = Path(path)
        bpy.ops.wm.open_mainfile(filepath=str(self.path), use_scripts=False)
        self.scene = bpy.context.scene
        self.scene.frame_set(1)
        self.names, self.values, self.cues, self.peaks = targets()
        self.manual = False
        self.head = next(o for o in self.scene.objects if o.type == "MESH" and not o.hide_render)
        self.keys = self.head.data.shape_keys
        self.ctrl = self.keys.key_blocks
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.set(self.peaks[0])

    def set(self, values):
        for name, v in zip(self.names, values, strict=True):
            if name in self.ctrl:
                self.ctrl[name].value = float(v)
        self.keys.update_tag()
        self.dg.update()


def load_rig(actor, method, experiment_root=None):
    if method in ("tps", "proxy"):
        root = Path(experiment_root or (ROOT / "scratch/experiments/projected-controls"))
        fname = "tps.blend" if method == "tps" else "puppet-25d.blend"
        path = root / actor / fname
        if not path.is_file():
            raise FileNotFoundError(f"Missing experimental blend: {path}")
        return ProjectedRig(path)
    return Rig(method, actor)


def _active_uv_for_material(mat, mesh):
    """Trace active Material Output surface chain to find the UV map actually sampled at neutral."""
    fallback = mesh.uv_layers.active.name if mesh.uv_layers.active else None
    if not mat or not mat.node_tree:
        return fallback
    tree = mat.node_tree
    output = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if output is None:
        output = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if output is None:
        return fallback

    found = []
    visited = set()

    def walk(node):
        if node in visited:
            return
        visited.add(node)
        if node.type == "UVMAP" and node.uv_map and node.uv_map in mesh.uv_layers:
            found.append(node.uv_map)
            return
        if node.type == "TEX_IMAGE":
            vec_in = node.inputs.get("Vector")
            if vec_in is None or not vec_in.is_linked:
                if fallback:
                    found.append(fallback)
                return
            for link in vec_in.links:
                walk(link.from_node)
            return
        if node.type in ("MIX_SHADER", "MIX", "MIX_RGB"):
            fac_in = node.inputs[0]
            val = float(fac_in.default_value) if hasattr(fac_in, "default_value") else 0.0
            # Pick enabled A/B inputs (handles Blender 4/5 ShaderNodeMix and legacy MixRGB).
            branches = [inp for inp in node.inputs[1:] if getattr(inp, "enabled", True)]
            if len(branches) >= 2:
                chosen = branches[0] if val <= 0.5 else branches[1]
                for link in chosen.links:
                    walk(link.from_node)
                return
        for inp in node.inputs:
            for link in inp.links:
                walk(link.from_node)

    for link in output.inputs["Surface"].links:
        walk(link.from_node)

    return found[0] if found else fallback


def _primary_skin_material_index(mesh):
    for i, m in enumerate(mesh.materials):
        if m and m.name.startswith("M_Face"):
            return i
    return 0 if len(mesh.materials) else -1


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
    skin_idx = _primary_skin_material_index(mesh)
    mat = mesh.materials[skin_idx] if skin_idx >= 0 else None
    uv_name = _active_uv_for_material(mat, mesh)
    if not uv_name:
        return dict(uv_anisotropy_med=0.0, uv_anisotropy_p95=100.0, uv_smear_pct=100.0, uv_map="")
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
    stats = uv_anisotropy(verts_m, uvs, (v_tris, l_tris))
    return dict(
        uv_anisotropy_med=round(stats["median"], 4),
        uv_anisotropy_p95=round(stats["p95"], 4),
        uv_smear_pct=round(stats["smear_pct"], 2),
        uv_map=uv_name,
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

    has_hair_obj = any(
        o.type == "MESH"
        and not o.hide_render
        and any(k in o.name.lower() for k in HAIR_KEYWORDS)
        for o in scene.objects
    )
    head_max_z = max((z for _, z, _ in front_hits), default=0.0)
    has_3d_hair = int(has_hair_obj or head_max_z >= 1.875)

    return dict(
        head_depth_mm=round(depth_mm, 2),
        back_frontface_pct=round(back_pct, 2),
        profile_frontface_pct=round(prof_pct, 2),
        has_3d_hair=has_3d_hair,
    )


def _locate_mouth_box(rig):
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
        z_low = float(np.percentile(v1[movers, 2], 70))
    else:
        x_mid, z_lip0, z_low = 0.0, 1.675, 1.655
    if z_lip0 - z_low < 0.008:
        z_low = z_lip0 - 0.015
    return x_mid, z_lip0, z_low, v0, v1


def _is_oral_hit(obj, poly_idx):
    name = obj.name.lower()
    if any(k in name for k in ORAL_KEYWORDS):
        return True
    mesh = obj.data
    if 0 <= poly_idx < len(mesh.polygons):
        mat_idx = mesh.polygons[poly_idx].material_index
        if 0 <= mat_idx < len(mesh.materials) and mesh.materials[mat_idx]:
            mname = mesh.materials[mat_idx].name.lower()
            if any(k in mname for k in ORAL_KEYWORDS):
                return True
    return False


def measure_oral_and_stretch(rig):
    x_mid, z_lip0, z_low, v0, v1 = _locate_mouth_box(rig)

    rig.set(rig.peaks[0])
    dg0 = bpy.context.evaluated_depsgraph_get()
    eo0 = rig.head.evaluated_get(dg0)
    mesh0 = eo0.data
    skin_idx = _primary_skin_material_index(mesh0)

    def is_mouth_poly(p):
        if skin_idx >= 0 and p.material_index != skin_idx:
            return False
        c = v0[p.vertices[0]]
        return (
            abs(c[0] - x_mid) <= 0.036
            and c[1] < -0.055
            and (z_lip0 - 0.022) <= c[2] <= (z_lip0 + 0.015)
        )

    mouth_tris, _ = _triangulate_polys(mesh0, is_mouth_poly)
    stretch = triangle_stretch(v0, v1, mouth_tris)

    rig.set(rig.peaks[2])
    dg = bpy.context.evaluated_depsgraph_get()
    scene = rig.scene

    rim_ys = []
    for x in np.linspace(x_mid - 0.018, x_mid + 0.018, 13):
        for z in (z_lip0 + 0.008, z_low - 0.006):
            hit, loc, _, _, _, _ = scene.ray_cast(
                dg, Vector((float(x), -1.0, float(z))), Vector((0.0, 1.0, 0.0))
            )
            if hit:
                rim_ys.append(float(loc.y))
    y_rim = float(np.median(rim_ys)) if rim_ys else -0.10

    ax = np.linspace(x_mid - 0.018, x_mid + 0.018, 32)
    az = np.linspace(z_low + 0.002, z_lip0 + 0.002, 24)
    recess_mm = []
    oral_hits = 0
    total_hits = 0
    for x in ax:
        for z in az:
            hit, loc, _, poly_idx, obj, _ = scene.ray_cast(
                dg, Vector((float(x), -1.0, float(z))), Vector((0.0, 1.0, 0.0))
            )
            if not hit:
                continue
            total_hits += 1
            depth = max(0.0, (float(loc.y) - y_rim) * 1000.0)
            recess_mm.append(depth)
            if depth >= 8.0 or _is_oral_hit(obj, poly_idx):
                oral_hits += 1

    oral_pct = 100.0 * oral_hits / max(1, total_hits)
    oral_depth = float(np.percentile(recess_mm, 75)) if recess_mm else 0.0

    return (
        dict(
            oral_cavity_pct=round(oral_pct, 2),
            oral_depth_mm=round(oral_depth, 2),
            mouth_stretch_p99=round(stretch["p99"], 3),
        ),
        (x_mid, 0.5 * (z_lip0 + z_low)),
    )


def _max_scene_disp(rig, v0, v1, obj_filter=None):
    rig.set(v0)
    dg0 = bpy.context.evaluated_depsgraph_get()
    pts0 = {}
    for o in rig.scene.objects:
        if o.type == "MESH" and not o.hide_render:
            if obj_filter and not obj_filter(o):
                continue
            eo = o.evaluated_get(dg0)
            pts0[o.name] = xyz(eo.data.vertices, eo.matrix_world)
    rig.set(v1)
    dg1 = bpy.context.evaluated_depsgraph_get()
    best = 0.0
    for o in rig.scene.objects:
        if o.type == "MESH" and not o.hide_render and o.name in pts0:
            eo = o.evaluated_get(dg1)
            p1 = xyz(eo.data.vertices, eo.matrix_world)
            if p1.shape == pts0[o.name].shape and len(p1):
                best = max(best, float(np.linalg.norm(p1 - pts0[o.name], axis=1).max()))
    return best


def measure_parts(rig):
    names = rig.names
    v0 = np.zeros(len(names))
    v_jaw_lo = np.zeros(len(names))
    v_jaw_lo[names.index("jawOpen")] = 0.2
    v_jaw_hi = np.zeros(len(names))
    v_jaw_hi[names.index("jawOpen")] = 1.0
    v_eye = np.zeros(len(names))
    v_eye[names.index("eyeLookInLeft")] = 1.0
    v_eye[names.index("eyeLookOutRight")] = 1.0
    v_t0 = np.zeros(len(names))
    v_t0[names.index("jawOpen")] = 0.36
    v_t1 = v_t0.copy()
    v_t1[names.index("tongueOut")] = 1.0

    teeth_obj = _max_scene_disp(
        rig,
        v_jaw_lo,
        v_jaw_hi,
        lambda o: any(k in o.name.lower() for k in ("mandibular", "maxillary", "teeth")),
    )
    teeth_mat = 0.0
    mesh = rig.head.data
    teeth_slots = {i for i, m in enumerate(mesh.materials) if m and "teeth" in m.name.lower()}
    if teeth_slots:
        tverts = sorted({vi for p in mesh.polygons if p.material_index in teeth_slots for vi in p.vertices})
        rig.set(v_jaw_lo)
        dg = bpy.context.evaluated_depsgraph_get()
        p0 = xyz(rig.head.evaluated_get(dg).data.vertices, rig.head.matrix_world)[tverts]
        rig.set(v_jaw_hi)
        dg = bpy.context.evaluated_depsgraph_get()
        p1 = xyz(rig.head.evaluated_get(dg).data.vertices, rig.head.matrix_world)[tverts]
        teeth_mat = float(np.linalg.norm(p1 - p0, axis=1).max())

    eye_move = _max_scene_disp(rig, v0, v_eye)
    tongue_move = _max_scene_disp(rig, v_t0, v_t1)

    return dict(
        teeth_move_mm=round(max(teeth_obj, teeth_mat), 2),
        eye_move_mm=round(eye_move, 2),
        tongue_move_mm=round(tongue_move, 2),
    )


def _frontal_face_mask(rig, size=PANEL_SIZE):
    """Raycast frontal pixels hitting the primary facial skin material on rig.head."""
    rig.set(rig.peaks[0])
    dg = bpy.context.evaluated_depsgraph_get()
    scene = rig.scene
    skin_idx = _primary_skin_material_index(rig.head.data)
    mask = np.zeros((size, size), dtype=np.uint8)
    step = WIDTH_M / size
    for row in range(0, size, 2):
        z = CENTER.z + (0.5 * size - (row + 0.5)) * step
        if not (1.62 <= z <= 1.81):
            continue
        for col in range(0, size, 2):
            x = CENTER.x + ((col + 0.5) - 0.5 * size) * step
            if abs(x) > 0.065:
                continue
            hit, loc, norm, poly_idx, obj, _ = scene.ray_cast(
                dg, Vector((float(x), -1.0, float(z))), Vector((0.0, 1.0, 0.0))
            )
            if not hit or obj != rig.head or loc.y >= 0.0 or norm.dot(Vector((0.0, -1.0, 0.0))) <= 0.1:
                continue
            if skin_idx >= 0 and 0 <= poly_idx < len(obj.data.polygons):
                if obj.data.polygons[poly_idx].material_index != skin_idx:
                    continue
            mask[row : row + 2, col : col + 2] = 255
    return mask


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
    scene.camera.data.ortho_scale = 0.14
    scene.camera.rotation_euler = (radians(90.0), 0.0, 0.0)
    scene.camera.location = Vector((mx, -3.0, mz))
    shoot("04_mouth.png")

    # Relighting views (all lights off, pitch-black world)
    rig.set(rig.peaks[0])
    scene.camera.data.ortho_scale = WIDTH_M
    orbit(scene.camera, 0, 0)
    mask = _frontal_face_mask(rig, PANEL_SIZE)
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
    parser.add_argument("--optix", action="store_true")
    args = parser.parse_args(argv)
    args.out_dir = args.out_dir.resolve()
    if args.experiment_root is not None:
        args.experiment_root = args.experiment_root.resolve()

    rig = load_rig(args.actor, args.method, experiment_root=args.experiment_root)
    closure = measure_closure(rig)
    uv = measure_uv(rig)
    oral, mouth_center = measure_oral_and_stretch(rig)
    parts = measure_parts(rig)
    render_panels(rig, mouth_center, args.out_dir, actor=args.actor, optix=args.optix)

    metrics = dict(
        actor=args.actor,
        method=args.method,
        **closure,
        **uv,
        **oral,
        **parts,
    )
    dump(args.out_dir / "geometry_readiness.json", metrics)


if __name__ == "__main__":
    main()
