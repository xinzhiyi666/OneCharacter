"""Skye's neutral full-body facial study; units after placement are metres."""

import math

import bmesh
import bpy
from mathutils import Vector
import numpy as np

from .rodin_hair import _crown_component, _ramp, extract_surface, selection_image


def points(data):
    coords = np.empty(len(data) * 3, np.float32)
    data.foreach_get("co", coords)
    return coords.reshape(-1, 3)


def _red(uv, image):
    width, height = image.size
    pixels = np.empty((height, width, 4), dtype=np.float32)
    image.pixels.foreach_get(pixels.ravel())
    u, v = uv.mean(axis=1).T % 1
    return pixels[(v * height).astype(int), (u * width).astype(int), 0]


def _crown(p, triangles, uv, image):
    x, y, z = p[triangles].mean(axis=1).T
    side = abs(x - 0.024)
    floor = 1.286 - 0.326 * _ramp(0.246, 0.378, side)
    floor += 0.208 * _ramp(-0.44, -0.165, y)
    red = _red(uv, image)
    keep = (z > floor) & (red < 0.415)
    keep |= (z > 1.58) | ((y > -0.27) & (z > 1.255))
    keep &= y < 0.33
    # The neutral bust supplies the under-layer behind the ear. Never copy its ear.
    under = (y > -0.013) & (y < 0.33) & (side > 0.305) & (z > 0.43)
    keep |= under & ((red < 0.49) | (y > 0.075))
    keep |= (z > 1.19) & (side > 0.323) & (y > -0.43)
    degree = np.bincount(triangles.ravel(), minlength=len(p))
    for _ in range(2):
        votes = np.bincount(triangles[keep].ravel(), minlength=len(p))
        keep = (2 * votes > degree)[triangles].sum(axis=1) >= 2
    # Preserve isolated bright strands that the colour threshold labels as skin.
    keep[~keep] = ~_crown_component(triangles[~keep], len(p), p[:, 2].argmin())
    keep &= ~np.any(triangles == np.roll(triangles, 1, axis=1), axis=1)
    keep[keep] = _crown_component(triangles[keep], len(p), p[:, 2].argmax())
    return keep


def _torso(p, triangles, uv, image):
    x, y, z = p[triangles].mean(axis=1).T
    # The neckline is V-shaped. Keep the hood and hair crossing the shoulders.
    collar = 1.555 + 0.96 * np.minimum(abs(x), 0.066)
    # Side locks travel from ear to shoulder. Exclude the original eyebrows.
    limit = 0.056 + 0.013 * _ramp(1.68, 1.73, z) - 0.057 * _ramp(1.78, 1.836, z)
    hair = (abs(x) > limit) & (_red(uv, image) < 0.46) & (z > 1.539)
    keep = (z < collar) | hair | (y > 0.014) | (z > 1.832)
    # A few skin highlights would otherwise leave pinholes in the side locks.
    keep |= (abs(x) > 0.088) & (y > -0.050) & (z < 1.70)
    degree = np.bincount(triangles.ravel(), minlength=len(p))
    for _ in range(2):
        votes = np.bincount(triangles[keep].ravel(), minlength=len(p))
        keep |= (2 * votes > degree)[triangles].sum(axis=1) >= 2
    keep[keep] = (z[keep] < 1.54) | _crown_component(triangles[keep], len(p), p[:, 2].argmax())
    return keep


def _place_torso(p):
    q = p.copy()
    x, y, z = p.T
    neck = _ramp(1.525, 1.545, z) * _ramp(1.635, 1.60, z)
    skin = _ramp(-0.059, -0.041, y) * _ramp(0.020, -0.015, y) * _ramp(0.065, 0.045, abs(x))
    q[:, 1] += 0.035 * neck * skin
    cap = _ramp(1.602, 1.734, z)
    ear = _ramp(1.605, 1.68, z) * _ramp(1.795, 1.73, z) * np.exp(-(((y + 0.034) / 0.05) ** 2))
    inside = _ramp(0.117, 0.086, abs(x)) * _ramp(-0.10, -0.043, y)
    q[:, 0] *= 1 - 0.052 * cap + (0.086 - 0.151 * inside) * ear
    q[:, 1] -= (0.006 + 0.015 * inside) * ear
    overlap = _ramp(-0.011, -0.101, y) * _ramp(1.701, 1.78, z)
    q[:, 0] *= 1 - 0.12 * overlap
    q[:, 1] += 0.024 * cap + 0.044 * overlap
    q[:, 2] -= 0.011 * cap + 0.019 * overlap
    # Keep the side locks outside the ear rims without reshaping the face.
    distance = ((q[:, 1] - 0.015) / 0.034) ** 2 + ((q[:, 2] - 1.71) / 0.053) ** 2
    q[:, 0] *= 1 + 0.157 * np.exp(-distance)
    return q


def _weight_skirt(body, bm, xyz):
    # The skirt is one continuous shell. Blend across the centreline and
    # spread the knee bend over several pleats instead of splitting it by leg.
    x, y, z = xyz.T
    radius = np.hypot(x, y)
    fabric = _ramp(.105, .202, radius) * _ramp(.38, .475, z) * _ramp(1.025, .86, z)
    rows = np.flatnonzero((abs(x) < .341) & (fabric > 0))
    left = .05 + .90 * _ramp(-.16, .16, x)
    hip = .10 + .90 * _ramp(.68, 1.01, z)
    calf = .50 * _ramp(.745, .44, z)
    thigh = 1 - calf - hip
    groups = {"Hip": hip, "L_ThighTwist02": thigh * left, "R_ThighTwist02": thigh * (1 - left),
              "L_CalfTwist01": calf * left, "R_CalfTwist01": calf * (1 - left)}
    weights = {body.vertex_groups["CC_Base_" + k].index: v for k, v in groups.items()}
    legs = {g.index for g in body.vertex_groups if "Thigh" in g.name or "Calf" in g.name}
    deform = bm.verts.layers.deform.active
    bm.verts.ensure_lookup_table()
    for i in rows:
        skin = bm.verts[i][deform]
        if not any(index in legs for index in skin.keys()):
            continue
        mix = fabric[i]
        keep = {index: w * (1 - mix) for index, w in skin.items()}
        for index, w in weights.items():
            keep[index] = keep.get(index, 0) + mix * w[i]
        skin.clear()
        for index, w in keep.items():
            if w > 1e-7:
                skin[index] = w


def _trim_body(body, rodin):
    # Mask in the original Rodin space, then trim the bound copy in place.
    # Deleting faces rather than rebuilding the mesh preserves its skin weights.
    mesh = body.data
    offset = np.asarray(body["Rodin to bind translation"])
    xyz = points(mesh.vertices) - offset
    triangles = np.empty((len(mesh.polygons), 3), np.int32)
    uv = np.empty((*triangles.shape, 2), np.float32)
    mesh.loops.foreach_get("vertex_index", triangles.ravel())
    mesh.uv_layers.active.uv.foreach_get("vector", uv.ravel())
    image = selection_image(rodin / "body" / body["Rodin source"])
    try:
        keep = _torso(xyz, triangles, uv, image)
    finally:
        bpy.data.images.remove(image)
    mesh.vertices.foreach_set("co", (_place_torso(xyz) + offset).astype(np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(mesh)
    _weight_skirt(body, bm, xyz)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~keep)], context="FACES")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    body.name = mesh.name = "Skye | Body"
