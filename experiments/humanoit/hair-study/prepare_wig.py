"""Isolate only the neutral Rodin crown for Humanoit's mesh-to-strands tool."""

from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from _internal.bench import protocol as oc
from _internal.rodin_hair import _crown_component, extract_surface


def crown(points, faces, uv, image):
    """Split the packed base colour at Otsu's threshold, then keep the dark crown."""
    w, h = image.size
    pixels = np.empty((h, w, 4), np.float32)
    image.pixels.foreach_get(pixels.ravel())
    u, v = uv.mean(1).T % 1
    rgb = pixels[(v*h).astype(int), (u*w).astype(int), :3]
    gray = np.rint(rgb @ [0.299, 0.587, 0.114] * 255).astype(np.uint8)
    hist = np.bincount(gray, minlength=256) / len(gray)
    weight = np.cumsum(hist)
    mean = np.cumsum(hist * np.arange(256))
    separation = (mean[-1]*weight - mean)**2 / np.maximum(weight*(1-weight), 1e-12)
    candidate = gray <= separation.argmax()
    height = points[:, 2]
    top = height.argmax()
    if not candidate[np.any(faces == top, axis=1)].any():
        raise ValueError("The crown is not in the dark cluster; inspect this source")
    # Open one triangle ring to break isolated contacts with dark clothing.
    clean = np.ones(len(points), bool)
    clean[faces[~candidate]] = False
    interior = clean[faces].all(1)
    summit = faces[interior].ravel()
    seed = summit[height[summit].argmax()]
    shell = faces[interior]
    core = shell[_crown_component(shell, len(points), seed)]
    surface = np.zeros(len(points), bool)
    surface[core] = True
    candidate &= surface[faces].any(1)
    # Fill only small highlights; retain the connected component rooted at the crown.
    degree = np.bincount(faces.ravel(), minlength=len(points))
    for _ in range(2):
        votes = np.bincount(faces[candidate].ravel(), minlength=len(points))
        candidate = (votes * 2 > degree)[faces].sum(axis=1) >= 2
    candidate &= ~np.any(faces == np.roll(faces, 1, axis=1), axis=1)
    candidate[candidate] = _crown_component(faces[candidate], len(points), seed)
    print("Threshold", separation.argmax())
    return candidate


def export(actor):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = oc.scan_paths(actor)[1]
    wig = extract_surface(source, actor + " wig", crown, lambda p: p, packed_color=True)
    dest = ROOT / "local/humanoit/hair-study" / (actor + "-wig.glb")
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Both automatic placement and UV-guided flow reject >600,000 indices.
    # Collapse the same fraction needed to fit that limit, never edit guides.
    original = len(wig.data.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    wig.select_set(True)
    bpy.context.view_layer.objects.active = wig
    if original > 200_000:
        modifier = wig.modifiers.new(name="Fit import budget", type="DECIMATE")
        modifier.ratio = 199_999 / original
        modifier.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh = wig.data
    if mesh.validate() or not 0 < len(mesh.polygons) <= 200_000 or not mesh.uv_layers.active:
        raise ValueError("Expected a textured hair-only mesh within Humanoit's auto-fit budget")
    points = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", points.ravel())
    print(actor, "crown bounds", points.min(0), points.max(0), "faces", len(mesh.polygons))
    bpy.ops.export_scene.gltf(
        filepath=str(dest), export_format="GLB", use_selection=True, export_yup=True,
        export_materials="EXPORT", export_normals=False, export_texcoords=True, export_animations=False,
    )
    oc.dump(dest.with_suffix(".json"), dict(
        source=oc.sha(source), recipe=oc.sha(Path(__file__)),
        wig=oc.sha(dest), original_faces=original, vertices=len(mesh.vertices), triangles=len(mesh.polygons),
    ))


if __name__ == "__main__":
    for identity in oc.HUMANOIT:
        export(identity)
