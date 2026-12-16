"""Bake the Rodin surface material into the fitted MetaHuman head UV layout."""

import cv2
import numpy as np
from scipy import ndimage

from conform import smooth
from eyelashes import RIMS, lid_quads, margin
from surface import Surface, grid, interpolate, sample


def islands(rig, name):
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse import coo_matrix

    _, links = np.unique(rig.uv[name].reshape(-1, 2), axis=0, return_inverse=True)
    links = links.reshape(-1, 3)
    topology = coo_matrix((np.ones(links.size), (links.ravel(), np.roll(links, -1, axis=1).ravel())))
    _, ids = connected_components(topology, directed=False)
    return ids[links[:, 0]]


def complexion(actor, scan):
    # One albedo estimate per identity, from two broad cheek patches in the
    # original 01 input. Never sample an evaluated render or other poses.
    from _internal.bench.references import images, detector

    _, neutral = next(images(actor))
    with detector() as locate:
        landmarks, _ = locate(neutral)
    yy, xx = np.indices(neutral.shape[:2])
    points = landmarks[[50, 280, 205, 425]]
    radius = np.linalg.norm(landmarks[33] - landmarks[263]) * 0.065
    area = np.minimum.reduce([(xx - x) ** 2 + (yy - y) ** 2 for x, y in points]) < radius**2
    # Allow for diffuse shading in the concept art. Preserve the scan's
    # small-scale variation rather than imprinting shadows or painted features.
    tone = np.median(neutral[area, ::-1], axis=0) / (255 * 0.938)
    return np.clip(tone / scan, 0.90, 1.20)


def lid_pigment(vertices, triangles, actor):
    """Lash roots and warm waterlines in the skin UVs, not floating liner strips."""
    from scipy.spatial import cKDTree

    quads = lid_quads(triangles)
    tint = np.ones_like(vertices)
    for edges in RIMS.values():
        for upper, seed in zip((True, False), edges, strict=True):
            path = vertices[margin(quads, seed)]
            t = np.linspace(0, len(path) - 1, 201)
            line = np.column_stack([np.interp(t, np.arange(len(path)), col) for col in path.T])
            distance, ix = cKDTree(line).query(vertices)
            s = ix / (len(line) - 1)
            taper = smooth(0.00, 0.23, s) * smooth(1.00, 0.92, s)
            if upper:
                density = 0.61 * np.exp(-(distance / 0.096) ** 2) + 0.083 * np.exp(-(distance / 0.27) ** 2)
                density *= 0.78 + 0.28 * smooth(0.16, 0.82, s)
            else:
                density = 0.115 * np.exp(-(distance / 0.10) ** 2) + 0.036 * np.exp(-(distance / 0.29) ** 2)
            tint *= 1 - (density * (0.36 + 0.64 * taper))[:, None] * [0.86, 1.0, 0.98]
    return tint


def brow_map(actor):
    """Bake a directional, softly feathered brow once on the neutral cage."""
    rng = np.random.default_rng(609)
    density = np.zeros((480, 1920), np.float32)
    heart = actor == "heartwing"
    inner, span, width = (0.82, 4.79, 0.37) if heart else (1.235, 4.38, 0.275)
    t = np.linspace(0, 1, 60)
    for sign in [-1, 1]:
        for _ in range(810 if heart else 610):
            u = rng.uniform(0, 0.925)
            sweep = smooth(0.015, 0.37, u)
            length = rng.uniform(0.31, 0.74) * (0.36 + 0.64 * sweep)
            v = u + t * length / span
            x = inner + span * v
            # The peak is over the lateral limbus. Short upward strokes at
            # the head turn into longer, downward combed hairs in the tail.
            center = (150.008 if heart else 149.984) + (0.459 if heart else 0.528) * np.sin(2.42 * v)
            center -= (0.30 if heart else 0.355) * smooth(0.55, 1.02, v)
            center += sign * (0.062 if heart else 0.042)
            spread = width * (1 - 0.62 * smooth(0.31, 1.0, v))
            root = rng.uniform(-1.05, 0.96)
            tip = root * 0.64 + rng.normal(0.016, 0.29) + 0.94 * (1 - sweep) - 0.24 * v
            y = center + spread * (root + (tip - root) * t + 0.136 * np.sin(np.pi * t))
            falloff = smooth(0, 0.21, v) * smooth(1.0, 0.46, v) * (1 - 0.71 * t)
            keep = falloff > 0
            row = np.int32((y[keep] - 149.2) * 160)
            col = np.int32(960 + sign * x[keep] * 160)
            np.add.at(density, (row, col), falloff[keep])
    density = cv2.GaussianBlur(density, (0, 0), 1.12)
    fill = cv2.GaussianBlur(density, (0, 0), 10.6)
    strength = 1.165 if heart else 0.88
    return 1 - np.exp(-strength * (0.47 * density + 0.70 * fill))


def bake(rig, warp, source, path, uv, resolution=2048):
    tri = rig.faces["head"]
    uvflat = uv.reshape(-1, 2)
    atlas = Surface(
        np.column_stack((uvflat, np.zeros(len(uvflat)))), np.arange(uvflat.shape[0]).reshape(-1, 3)
    )
    surface = Surface(source.vertices, source.faces)
    original = source.visual.uv[source.faces]
    skin = np.asarray(source.visual.material.baseColorTexture.convert("RGB"), np.float32) / 255
    # Keep pigmentation registered to the scan, independently of the round
    # eye socket correction. In particular never rebake the iris onto a lid.
    ref = warp.to_source(warp.face_cage(rig.rest[rig.ranges["head"]]))
    pigment = lid_pigment(rig.rest[rig.ranges["head"]], tri, warp.actor)[tri]
    labels = islands(rig, "head")
    p, q = warp.origin
    # Derive the fallback for occluded scalp/neck from both cheeks on this particular bust.
    samples = np.array(
        [[p + s * dx, q + dy] for s in (-1, 1) for dx in range(110, 175, 5) for dy in range(53, 110, 5)]
    )
    fid, b, _ = surface.shoot(
        np.column_stack(
            ((samples[:, 0] - 400) * 0.001375, 1.56 - samples[:, 1] * 0.001375, np.full(len(samples), 1.1))
        )
    )
    base = np.median(sample(skin, interpolate(original, fid, b)), axis=0)
    tint = complexion(warp.actor, base)
    print(warp.actor, "skin reflectance gain", tint.round(4), flush=True)
    result = np.zeros((resolution, resolution, 3), np.float32)
    covered = np.zeros((resolution, resolution), bool)
    brow = brow_map(warp.actor)
    fitted = warp.apply(rig.rest[rig.ranges["head"]])[tri]
    for y in range(0, resolution, 128):
        hi = min(y + 128, resolution)
        xy = grid(resolution, hi - y, (0, 1 - hi / resolution, 1, 1 - y / resolution))
        fi, w, _ = atlas.shoot(np.column_stack((xy, np.ones(len(xy)))))
        ok = fi >= 0
        if not np.any(ok):
            continue
        f = fi[ok]
        v = interpolate(ref[tri], f, w[ok])
        pos = interpolate(rig.rest[tri], f, w[ok])
        x, h, z = pos.T
        hit, bary, t = surface.shoot(v + [0, 0, 0.135])
        albedo = sample(skin, interpolate(original, hit, bary))
        distance = np.abs(t - 0.135)
        weight = (hit >= 0) * smooth(0.125, 0.035, distance) * smooth(1.6, 5.5, z)
        # Exclude fringe and side locks; do not carry the source's painted eyeballs
        # onto the moving eyelids.
        hair = smooth(150, 152, h) * smooth(0.51, 0.28, albedo[:, 0])
        weight *= 1 - np.maximum(hair, smooth(4.4, 5.5, abs(x)) * smooth(0.69, 0.46, albedo[:, 0]))
        weight *= smooth(137.7, 139.3, h)
        # Thin strands from the scan can cross the upper lid even if their
        # roots lie outside the socket. Keep them off the deforming fold.
        bx, by, bz = interpolate(fitted, f, w[ok]).T
        brow_zone = smooth(0.49, 1.0, abs(bx)) * smooth(5.83, 5.05, abs(bx)) * smooth(6.3, 8.0, bz)
        fold = smooth(148.8, 149.14, by) * smooth(150.29, 149.98, by)
        weight *= 1 - brow_zone * fold * smooth(2.42, 3.17, abs(bx))
        dx, dy = abs(x) - 3.11, (h - 149.16)
        # The source also carries a lower-lid shadow. Fade toward cheek
        # pigment over a wider band below the eye, keeping the brows intact.
        height = 0.68 + 0.75 * smooth(0.0, -0.85, dy)
        socket = (dx / 1.90) ** 2 + ((dy + 0.025 * dx) / height) ** 2
        lid = smooth(2.16, 0.56, socket)
        tone = base * (1 - 0.045 * smooth(139, 136, h))[:, None]
        rgb = (1 - weight[:, None]) * tone + albedo * weight[:, None]
        rim = 1 - 0.084 * np.exp(-((dy - 0.46) / 0.27) ** 2)
        lower = dy + 0.90 - 0.17 * dx**2
        rim += 0.087 * np.exp(-(lower / 0.132) ** 2) - 0.086 * np.exp(-((lower + 0.282) / 0.116) ** 2)
        tone = np.array([0.991, 0.953, 0.944]) if warp.actor == "heartwing" else np.array([1.0, 0.935, 0.925])
        rgb = rgb * (1 - lid[:, None]) + base * tone * (rim * lid)[:, None]
        tail = np.exp(-((dx - 1.42) / 0.63) ** 2 - ((dy + 0.14) / 0.43) ** 2)
        rgb *= 1 - (0.196 if warp.actor == "heartwing" else 0.262) * tail[:, None]
        canthus = np.exp(-((dx + 1.19) / 0.51) ** 2 - ((dy + 0.24) / 0.35) ** 2)
        shadow = np.exp(-(dx / 1.38) ** 2 - ((dy + 0.96) / 0.53) ** 2)
        rgb *= 1 - (0.101 * canthus + 0.049 * shadow)[:, None] * [0.46, 1, 0.86]
        rgb *= interpolate(pigment, f, w[ok])
        # Carry the outer lash line beyond the canthus onto the skin.
        # Positions are in the rest template, so it folds with the lids.
        wing = dy + 0.035 + 0.33 * (dx - 1.31)
        width = 0.061 + 0.064 * smooth(1.77, 1.20, dx)
        end = 1.79 if warp.actor == "heartwing" else 1.94
        taper = smooth(1.01, 1.33, dx) * smooth(end, 1.29, dx) * smooth(7.8, 8.74, z)
        rgb *= 1 - 0.44 * (taper * np.exp(-(wing / width) ** 2))[:, None]
        face = smooth(137.5, 141, h)
        rgb *= 1 + (tint - 1) * (0.55 + 0.45 * face[:, None])
        # Reduce the opaque clumps beneath the fringe, then bake tapered
        # strokes onto the fitted brow. They move with the skin, not the view.
        band = smooth(149.60, 150.04, by) * smooth(151.8, 151.05, by)
        band *= brow_zone
        hairs = ndimage.map_coordinates(brow, ((by - 149.2) * 160, (6 + bx) * 160), order=1)
        rgb += np.maximum(0, base * tint * 0.92 - rgb) * (0.54 * band)[:, None]
        rgb += ([0.072, 0.047, 0.039] - rgb) * (hairs * band)[:, None]
        # Recessed UV islands are the oral cavity and inner eye rim.
        cavity = np.isin(labels[f], [2, 3])
        rgb[cavity] = [0.27, 0.073, 0.071]
        rgb[np.isin(labels[f], [1, 4])] = [0.612, 0.337, 0.266]
        result[y:hi].reshape(-1, 3)[ok] = rgb
        covered[y:hi].ravel()[ok] = True
    # Dilate only the gutters for bilinear filtering across the UV cuts.
    ix, iy = ndimage.distance_transform_edt(~covered, return_distances=False, return_indices=True)
    color = result[ix, iy]
    out = np.clip(np.rint(color * 255), 0, 255).astype(np.uint8)
    if not cv2.imwrite(str(path), out[:, :, ::-1]):
        raise IOError(path)


def eye_atlas(path, actor):
    # Ocular color map in globe UVs. The Principled coat supplies live reflections.
    t = grid(1024, 1024, (-1, -1, 1, 1))
    t[:, 1] += 0.003
    a = np.arctan2(t[:, 1], t[:, 0])
    d = np.linalg.norm(t, axis=1)
    # A circular limbus spanning about 12 mm on the resized MH.6 globe UVs.
    u = d / (0.333 if actor == "heartwing" else 0.352)
    detail = (
        0.06 * np.sin(a * 111 + u * 18)
        + 0.08 * np.cos(a * 37 + 2 * u)
        + 0.07 * np.cos(a * 173 + np.sin(u * 9) * 2)
    )
    sclera = np.array([0.891, 0.746, 0.683]) * (1.0 - 0.47 * smooth(0.24, 0.72, d))[:, None]
    brown = [0.398, 0.286, 0.228] if actor == "heartwing" else [0.418, 0.287, 0.237]
    iris = np.array(brown) * (1.112 + detail - 0.235 * np.sin(a))[:, None]
    iris *= (1 - 0.41 * smooth(0.70, 1.00, u))[:, None]
    m = smooth(0.29, 0.60, u)[:, None]
    iris = iris * m + np.array([0.106, 0.066, 0.046]) * (1 - m)
    ring = smooth(0.916, 1.055, u)[:, None]
    color = iris * (1 - ring) + sclera * ring
    # Small hand-painted accents, like the reference art. Both UV charts
    # have the same handedness. No emissive or camera-facing surface.
    glint = 0.093 if actor == "heartwing" else -0.089
    fleck = np.exp(-(((t[:, 0] - glint) / 0.048) ** 2 + ((t[:, 1] - 0.088) / 0.046) ** 2))
    color += (np.array([1.0, 0.99, 0.975]) - color) * (0.82 * fleck[:, None])
    if not cv2.imwrite(
        str(path), np.clip(color.reshape(1024, 1024, 3)[:, :, ::-1] * 255, 0, 255).astype(np.uint8)
    ):
        raise IOError(path)
