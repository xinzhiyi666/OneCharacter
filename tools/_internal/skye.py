"""Skye's neutral full-body facial study; units after placement are metres."""

import math

import bpy
import numpy as np

from .rodin_hair import _crown_component, _ramp, extract_surface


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
