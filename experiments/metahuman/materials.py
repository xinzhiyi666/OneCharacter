"""Bake the Rodin surface material into the fitted MetaHuman head UV layout."""

import cv2
import numpy as np
from scipy import ndimage

from conform import smooth
import heartwing_surface
import portrait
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
            taper = smooth(-0.12, 0.18, s) * smooth(1.00, 0.92, s)
            if upper:
                density = 0.58 * np.exp(-(distance / 0.102) ** 2) + 0.111 * np.exp(-(distance / 0.278) ** 2)
                density *= 0.87 + 0.19 * smooth(0.16, 0.82, s)
            else:
                density = 0.115 * np.exp(-(distance / 0.10) ** 2) + 0.036 * np.exp(-(distance / 0.29) ** 2)
            density *= 0.81 if actor == "heartwing" else 0.73
            tint *= 1 - (density * (0.36 + 0.64 * taper))[:, None] * [0.86, 1.0, 0.98]
    return tint


def brow_map(actor, *, fine=False):
    """Grow tapered strokes along a neutral brow envelope in head centimetres."""
    from scipy.interpolate import PchipInterpolator

    rng = np.random.default_rng(609)
    density = np.zeros((480, 1920), np.float32)
    heart = actor == "heartwing"
    # Spline channels are centre height, half width and strand opacity.
    stations = [0, 0.15, 0.34, 0.51, 0.70, 0.81, 0.91, 1]
    if heart:
        inner, span = 0.69, 5.19
        height = [149.857, 150.077, 150.293, 150.418, 150.594, 150.625, 150.434, 150.079]
        width = [0.175, 0.328, 0.352, 0.345, 0.371, 0.307, 0.199, 0.008]
        ink = [0.96, 1.23, 2.01, 1.17, 0.693, 0.582, 0.958, 0.222]
    else:
        inner, span = 0.87, 4.97
        height = [149.95, 150.211, 150.42, 150.534, 150.56, 150.47, 150.325, 150.136]
        width = [0.206, 0.302, 0.302, 0.292, 0.244, 0.215, 0.135, 0.009]
        ink = [0.55, 0.86, 1.57, 1.36, 0.764, 0.68, 0.53, 0.22]
    profile = PchipInterpolator(stations, np.column_stack((height, width, ink)))
    t = np.linspace(0, 1, 80)
    for sign in [-1, 1]:
        for _ in range(1040 if heart else 810):
            u = rng.uniform(0, 0.985)
            sweep = smooth(0, 0.29, u)
            length = rng.uniform(0.38, 0.91) * (0.21 + 0.79 * sweep)
            v = u + t * length / span
            x = inner + span * v
            center, spread, opacity = profile(v).T
            center += sign * (0.038 if heart else 0.011)
            root = np.clip(rng.normal(-0.07, 0.58), -1.05, 1.19)
            # Keep stray tips inside the eyebrow even where the upper lid
            # folds back underneath it. The same curve follows the brow lift.
            tip = np.clip(root * 0.71 + rng.normal(-0.02, 0.24) + 1.26 * (1 - sweep) - 0.29 * u, -1.04, 1.49)
            if fine:
                center += .01
                spread *= 1.04
            y = center + spread * (root + (tip - root) * t + 0.123 * np.sin(np.pi * t))
            falloff = opacity * smooth(0, 0.209, v) * smooth(1.0, 0.759, v) * (1 - 0.84 * t)
            keep = (v < 1) & (falloff > 0) & (y > 149.2) & (y < 152.2)
            row = np.int32((y[keep] - 149.2) * 160)
            col = np.int32(960 + sign * x[keep] * 160)
            np.add.at(density, (row, col), falloff[keep])
    density = cv2.GaussianBlur(density, (0, 0), .74 if fine else .89)
    fill = cv2.GaussianBlur(density, (0, 0), 13.4)
    strength = 1.21 if heart else 1.062
    if fine:
        return 1 - np.exp(-strength * (.96 * density + .06 * fill))
    return 1 - np.exp(-strength * (0.66 * density + 0.44 * fill))


def _skye_orbit(rgb, x, y, z):
    """Shared skin undertones in head space; the lashes and brows are separate."""
    u, v = abs(x) - 2.94, y - 149
    face = smooth(6.2, 8.4, z)

    def oval(cx, cy, w, h):
        return np.exp(-((u - cx) / w) ** 2 - ((v - cy) / h) ** 2)

    # Keep the brow ridge warm and break the dark border at the outer lid.
    ridge = 0.036 * oval(0, 1.9, 1.46, 0.44) - 0.036 * oval(0, 1.12, 1.47, 0.37)
    shadow = 0.035 * oval(-0.50, -1.4, 1.36, 0.31) + 0.025 * oval(1.64, 0.24, 0.74, 0.93)
    crease = 0.019 * oval(0.0, 0.50, 1.23, 0.34)
    tint = np.exp(-(u / 1.68) ** 4 - ((v + 0.84) / 0.66) ** 4)
    rgb += ((ridge - shadow - crease) * face)[:, None]
    rgb += (face * tint)[:, None] * [-0.033, -0.009, -0.007]
    arc = v + 1.25 - 0.23 * (u - 0.08) ** 2
    roll = np.exp(-((u - 0.06) / 1.18) ** 4) * smooth(-0.37, -0.83, v)
    relief = 0.029 * np.exp(-((arc - 0.155) / 0.17) ** 2) - 0.048 * np.exp(-((arc + 0.094) / 0.134) ** 2)
    rgb += (face * roll * relief)[:, None]
    inner = oval(-1.17, -0.25, 0.53, 0.30)
    rgb -= (0.025 * face * inner)[:, None]


def _skye_finish(rgb, points):
    """Tint the fitted skin, in head coordinates before animation."""
    x, y, z = points.T
    u = abs(x)
    front = smooth(5, 9, z)

    def stain(cx, cy, width, height, tint, weight=1.0):
        falloff = front * np.exp(-((u - cx) / width) ** 2 - ((y - cy) / height) ** 2)
        rgb[:] += (weight * falloff)[:, None] * tint

    # Restore the cheek and lip gradients lost when removing the scan lighting.
    stain(3.57, 145.44, 2.12, 2.11, [-0.024, -0.036, -0.028])
    stain(1.13, 144.85, 0.89, 0.72, [0.016, 0.018, 0.016])
    stain(0, 145.52, 0.79, 1.04, [-0.034, -0.026, -0.021])
    stain(0.68, 144.55, 0.48, 0.31, [0.091, 0.110, 0.092])
    stain(0, 146.81, 0.63, 1.82, [-0.031, -0.026, -0.021])
    stain(0.90, 146.5, 0.49, 1.56, [0.019, 0.018, 0.023])
    stain(1.34, 142.03, 1.55, 1.22, [-0.015, -0.007, -0.004])
    stain(0, 141.6, 1.43, 0.61, [-0.062, -0.016, -0.035])
    stain(0, 142.8, 1.37, 0.58, [-0.044, -0.042, -0.041])
    stain(0, 142.18, 2.25, 0.28, [0.081, 0.096, 0.077])
    stain(2.03, 142.4, 0.52, 0.44, [0.042, 0.022, 0.019])
    stain(0, 139.45, 2.45, 1.09, [-0.013, -0.007, -0.002])
    stain(1.93, 142.96, 1.04, 0.68, [0.013, 0.015, 0.017])
    stain(0.21, 143.87, 0.48, 0.44, [-0.045, -0.039, -0.035])
    stain(0.02, 144.32, 0.75, 0.43, [0.014, 0.013, 0.012])
    stain(1.48, 143.12, 1.22, 1.49, [-0.015, -0.019, -0.019])
    stain(0, 141.8, 1.94, 0.94, [-0.03, 0.002, -0.012])
    stain(0, 140.35, 1.18, 0.56, [0.034, 0.041, 0.033])

    temple = smooth(3.9, 6.23, u) * smooth(136, 143, y) * smooth(155, 151, y) * smooth(1.4, 6.2, z)
    rgb += temple[:, None] * [0.019, 0.020, 0.017]
    rgb -= (temple * smooth(144, 148, y) * (x < 0))[:, None] * [0.008, 0.008, 0.008]
    rgb += (temple * smooth(144.6, 146.6, y) * (x > 0))[:, None] * [0.023, 0.021, 0.018]
    # Separate the tapered eyebrow strokes from the skin between them.
    stain(3.14, 150.54, 2.12, 0.60, [-0.009, -0.008, -0.007])
    stain(3.33, 148.07, 1.38, 0.62, [0.012, 0.010, 0.010])
    stain(3.36, 147.81, 1.42, 0.23, [-0.014, -0.010, -0.009])
    brow = smooth(5.78, 4.32, u) * smooth(0.7, 1.36, u) * smooth(5.7, 8, z)
    brow *= smooth(149.86, 150.33, y) * smooth(151.24, 150.69, y)
    ink = smooth(0.62, 0.31, rgb[:, 1])
    rgb += (brow * (1 - ink))[:, None] * [0.007, 0.015, 0.015]
    rgb -= (brow * ink)[:, None] * [0.024, 0.021, 0.018]
    rgb -= (brow * ink * smooth(2.92, 4.24, u))[:, None] * [0.027, 0.024, 0.018]
    stain(2.99, 149.24, 1.45, 0.39, [-0.036, -0.029, -0.030], smooth(0.54, 0.21, rgb[:, 1]))
    stain(3.12, 149.38, 1.33, 0.60, [0.022, 0.005, -0.018], smooth(0.37, 0.56, rgb[:, 1]))
    stain(2.96, 148.24, 1.31, 0.44, [0.036, 0.021, 0.009])


def enamel_atlas(path, packet):
    """Vary enamel along the two dental arches in the original MH.6 UVs."""
    select = packet["material"] == 1
    uv = packet["uv"][select]
    faces = packet["faces"][select]
    size = 1024
    xy = grid(size, size, (0, 0, 1, 1))
    p = uv.reshape(-1, 2)
    chart = Surface(np.column_stack((p, np.zeros(len(p)))), np.arange(len(p)).reshape(-1, 3))
    f, w, _ = chart.shoot(np.column_stack((xy, np.ones(len(xy)))))
    valid = f >= 0
    x, y, _ = interpolate(packet["rest"][faces], f[valid], w[valid]).T
    top = uv[f[valid], :, 1].mean(axis=1) > 0.8
    # Teeth narrow toward the canines. Fade the edges into the gum rather
    # than drawing regular, vertical bars over the mouth.
    u = abs(x - 0.018)
    height = np.where(top, y - 142.08 - 0.10 * u**1.6, 142.25 - y + 0.136 * u**1.52)
    spacing = np.where(
        top, np.interp(u, [0, 0.76, 1.32, 1.80, 2.2, 2.5], np.arange(6)),
        np.interp(u, [0, 0.52, 1, 1.45, 1.83, 2.12, 2.40], np.arange(7)),
    )
    bow = np.cos(2 * np.pi * spacing) * 0.5 + 0.5
    gap = np.abs(spacing - np.rint(spacing))
    rim = np.where(top, 0.862, 0.76) - 0.214 * bow**1.25 - 0.06 * u
    gum = smooth(rim - 0.035, rim + 0.144, height)
    tint = np.where(top, 0.79, 0.93) * (1 - 0.053 * smooth(0, 2.34, u))
    tint *= 1 - np.where(top, 0.16, 0.52) * np.exp(-(gap / np.where(top, 0.061, 0.104)) ** 2)
    tint *= 1 - 0.16 * smooth(0.15, 0.78, height)
    tint *= 1 - 0.23 * smooth(0.125, -0.01, height) * bow**1.6
    rgb = np.sqrt(tint[:, None]) * [1.0, 0.91, 0.822]
    warmth = 0.14 + 0.45 * smooth(rim - 0.43, rim, height)
    rgb += warmth[:, None] * [0.046, -0.065, -0.060]
    rgb += (np.array([0.67, 0.372, 0.32]) - rgb) * gum[:, None]
    rgb[~top] *= [0.97, 0.88, 0.865]
    pixels = np.empty((size, size, 3), np.uint8)
    pixels.reshape(-1, 3)[valid] = np.clip(np.rint(rgb[:, ::-1] * 255), 0, 255)
    ix, iy = ndimage.distance_transform_edt(~valid.reshape(size, size), return_distances=False, return_indices=True)
    if not cv2.imwrite(str(path), pixels[ix, iy]):
        raise OSError(path)


def bake(rig, warp, source, path, uv, rest, resolution=2048):
    heart = warp.actor == "heartwing"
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
    brow_detail = None if heart else portrait.brow_detail(brow_map(warp.actor, fine=True))
    fitted = warp.apply(rig.rest[rig.ranges["head"]])[tri]
    sculpted = rest[tri]
    relief = np.zeros_like(covered, np.float32) if heart else None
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
        # The single-mesh scan also projects wisps onto the forehead. Fade
        # to this actor's cheek albedo before adding the moving brows. Hair
        # belongs to the separate rigid crown, not to the facial shape keys.
        if heart:
            # Off the front of the cheek the projection hits the scan's
            # sideburn, not the skin under it.
            sideburn = smooth(4.93, 6.21, abs(bx)) * smooth(143.7, 146.06, by) * smooth(7.18, 5.42, bz)
            weight *= 1 - sideburn
        temple = smooth(4.27, 5.23, abs(bx)) * smooth(146.4, 148.3, by)
        weight *= 1 - np.maximum(temple, smooth(149.24, 149.78, by))
        brow_zone = smooth(0.49, 1.0, abs(bx)) * smooth(5.83, 5.05, abs(bx)) * smooth(6.3, 8.0, bz)
        fold = smooth(148.8, 149.14, by) * smooth(150.29, 149.98, by)
        weight *= 1 - brow_zone * fold * smooth(1.46, 2.16, abs(bx))
        dx, dy = abs(x) - 3.11, (h - 149.16)
        # The source also carries a lower-lid shadow. Fade toward cheek
        # pigment over a wider band below the eye, keeping the brows intact.
        height = 0.68 + 0.75 * smooth(0.0, -0.85, dy)
        socket = (dx / 1.90) ** 2 + ((dy + 0.025 * dx) / height) ** 2
        frontal = smooth(5.6, 8, bz) if heart else 1.0
        lid = smooth(2.16, 0.56, socket) * frontal
        tone = base * (1 - 0.045 * smooth(139, 136, h))[:, None]
        rgb = (1 - weight[:, None]) * tone + albedo * weight[:, None]
        rim = 1 - 0.129 * np.exp(-((dy - 0.46) / 0.40) ** 2)
        lower = dy + 0.856 - 0.127 * dx**2
        roll = np.exp(-((dx / 1.34) ** 4))
        # A full-strength painted roll doubles the relief from Skye's mobile lower lid.
        rim += (0.31 if heart else 0.21) * roll * (
            0.113 * np.exp(-(lower / 0.090) ** 2) - 0.118 * np.exp(-((lower + 0.266) / 0.115) ** 2)
        )
        tone = np.array([0.991, 0.962, 0.945]) if heart else np.array([1.013, 0.960, 0.904])
        rgb = rgb * (1 - lid[:, None]) + base * tone * (rim * lid)[:, None]
        tail = np.exp(-((dx - 1.42) / 0.56) ** 2 - ((dy + 0.09) / 0.25) ** 2)
        rgb *= 1 - (0.128 if heart else 0.103) * (tail * frontal)[:, None]
        canthus = np.exp(-((dx + 1.28) / 0.39) ** 2 - ((dy + 0.24) / 0.28) ** 2)
        depth, spread, shade = (0.91, 0.73, 0.071) if heart else (0.85, 0.57, 0.203)
        shadow = np.exp(-((dx + 0.24) / 1.49) ** 2 - ((dy + depth) / spread) ** 2)
        corner = (0.097 if heart else 0.088) * canthus
        rgb *= 1 - ((corner + shade * shadow) * frontal)[:, None] * [0.63, 1, 0.89]
        medial = np.exp(-((dx + 0.64) / 0.97) ** 2 - ((dy - 0.56) / 0.43) ** 2)
        rgb *= 1 - (0.067 if heart else 0.049) * (medial * frontal)[:, None]
        rgb *= interpolate(pigment, f, w[ok])
        # Carry the outer lash line beyond the canthus onto the skin.
        # Positions are in the rest template, so it folds with the lids.
        wing = dy + 0.035 + 0.25 * (dx - 1.31)
        width = 0.069 + 0.073 * smooth(1.77, 1.20, dx)
        end = 1.89 if heart else 2.08
        taper = smooth(1.01, 1.33, dx) * smooth(end, 1.29, dx) * smooth(7.8, 8.74, z)
        rgb *= 1 - (0.22 if heart else 0.120) * (taper * np.exp(-(wing / width) ** 2))[:, None]
        face = smooth(137.5, 141, h)
        rgb *= 1 + (tint - 1) * (0.55 + 0.45 * face[:, None])
        # Suppress the scan's old brow before adding strokes on the fitted
        # arch. Its original peak can sit above the new moving brow.
        # Follow the arch rather than stamping a rectangle of flat skin
        # above each eye. Preserve the albedo gradient into the forehead.
        band = ((abs(bx) - 2.92) / 2.33) ** 2 + ((by - 150.47 + 0.056 * (abs(bx) - 3.4) ** 2) / 0.78) ** 2
        band = smooth(2.01, 0.47, band) * smooth(5.96, 7.6, bz)
        hairs = ndimage.map_coordinates(brow, ((by - 149.2) * 160, (6 + bx) * 160), order=1)
        if not heart:
            fibres = hairs > 0
            hairs[fibres] *= portrait.brow_envelope(bx[fibres], by[fibres])
        brow_skin = 0.86 if heart else 0.889
        rgb += (base * tint * brow_skin - rgb) * (band * (0.61 if heart else 0.87))[:, None]
        brow_bone = np.exp(-((abs(bx) - 2.19) / 1.51) ** 2 - ((by - 150.15) / 0.78) ** 2)
        rgb *= 1 - 0.049 * (brow_bone * brow_zone)[:, None]
        # Keep a broad, continuous skin gradient under the asymmetric part.
        # The ink has a separate falloff so the socket cannot clip its tips.
        ridge = np.exp(-((abs(bx) - 3.06) / 1.47) ** 4 - ((by - 150.92) / 0.68) ** 2)
        if heart:
            lift, ink = 0.125, [0.146, 0.091, 0.065]
            tone = -0.088 * np.exp(-((bx + 1.15) / 3.19) ** 4 - ((by - 151.04) / 1.21) ** 2)
            tone -= 0.087 * np.exp(-((bx + 4.65) / 1.44) ** 2 - ((by - 150.03) / 0.88) ** 2)
            tone += 0.042 * np.exp(-((bx - 3.51) / 1.48) ** 2 - ((by - 150.29) / 0.74) ** 2)
        else:
            lift, ink = 0.036, [0.206, 0.110, 0.066]
            tone = -0.055 * np.exp(-(bx / 4.5) ** 4 - ((by - 150.3) / 1.16) ** 2)
            tone += 0.056 * band * np.exp(-((abs(bx) - 2.84) / 1.35) ** 2)
        tone *= smooth(149.2, 149.84, by) * smooth(153.39, 152.8, by)
        rgb *= 1 + ((lift * ridge + tone) * smooth(5.48, 7.84, bz))[:, None]
        if not heart:
            _skye_orbit(rgb, bx, by, bz)
        reach = smooth(0.49, 1.0, abs(bx)) * smooth(6.0, 5.79, abs(bx)) * smooth(5.1, 6.75, bz)
        rgb += (ink - rgb) * (hairs * reach)[:, None]
        # Recessed UV islands are the oral cavity and inner eye rim.
        cavity = np.isin(labels[f], [2, 3])
        rgb[cavity] = [0.27, 0.073, 0.071]
        waterline = np.isin(labels[f], [1, 4])
        # The wet rim meets the shaded periphery of the sclera. Carry the
        # local skin tone in from the corners, not across the entire lining.
        lateral = abs(bx[waterline]) - abs(warp.centers[(x[waterline] < 0).astype(int), 0])
        flush = smooth(0.94, 1.15, -lateral)
        corner = smooth(1.06, 1.51, lateral) + 0.87 * flush
        lining = np.array([0.611, 0.472, 0.443]) if heart else np.array([0.756, 0.598, 0.567])
        rgb[waterline] = lining + (base * tint - lining) * (0.68 * corner[:, None])
        if not heart:
            rgb[waterline] += 0.077 * corner[:, None]
        rgb[waterline] -= flush[:, None] * [0.0, 0.023, 0.020]
        points = interpolate(sculpted, f, w[ok])
        if heart:
            heartwing_surface.complexion(rgb, points)
            relief[y:hi].ravel()[ok] = heartwing_surface.relief(points)
        else:
            _skye_finish(rgb, points)
            portrait.skye_brow(rgb, bx, by, bz, hairs * reach, brow_detail)
        portrait.ear_color(warp.actor, rgb, points)
        result[y:hi].reshape(-1, 3)[ok] = rgb
        covered[y:hi].ravel()[ok] = True
    # Dilate only the gutters for bilinear filtering across the UV cuts.
    ix, iy = ndimage.distance_transform_edt(~covered, return_distances=False, return_indices=True)
    if heart:
        # 128 is exactly flat. Dilation keeps UV seam texels neutral on motion.
        detail = np.rint(128 * (1 + relief[ix, iy])).clip(0, 255).astype(np.uint8)
        target = path.with_name("relief.png")
        if not cv2.imwrite(str(target), detail):
            raise OSError(target)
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
    # A circular limbus spanning about 12-13 mm on the resized MH.6 globe UVs.
    heart = actor == "heartwing"
    u = d / (0.35 if heart else 0.375)
    detail = (
        0.06 * np.sin(a * 111 + u * 18)
        + 0.08 * np.cos(a * 37 + 2 * u)
        + 0.07 * np.cos(a * 173 + np.sin(u * 9) * 2)
    )
    # Avoid darkening the sclera a second time at the already shadowed corners.
    white = [0.90, 0.746, 0.702] if heart else [0.876, 0.724, 0.677]
    sclera = np.array(white) * (1.0 - (0.263 if heart else 0.078) * smooth(0.275, 0.77, d))[:, None]
    if not heart:
        sclera *= (1 - 0.121 * np.exp(-((d - 0.42) / 0.148) ** 2))[:, None]
    brown = [0.385, 0.276, 0.216] if heart else [0.364, 0.258, 0.203]
    iris = np.array(brown) * (1.033 + 0.46 * detail - (0.198 if heart else 0.114) * np.sin(a))[:, None]
    iris *= (1 - (0.30 if heart else 0.126) * smooth(0.76, 1.00, u))[:, None]
    m = smooth(0.25, 0.56, u if heart else u - 0.022)[:, None]
    pupil = [0.105, 0.065, 0.043] if heart else [0.093, 0.052, 0.035]
    iris = iris * m + np.array(pupil) * (1 - m)
    ring = smooth(0.916, 1.055, u)[:, None]
    color = iris * (1 - ring) + sclera * ring
    # One soft accent in the exposed band of the iris, still occluded by a
    # blink. The charts share handedness. No emissive or camera-facing surface.
    x, y, strength = (0.103, -0.017, 0.93) if heart else (-0.082, 0.008, 0.92)
    width, height = (0.052, 0.063) if heart else (0.045, 0.058)
    fleck = np.exp(-(((t[:, 0] - x) / width) ** 2 + ((t[:, 1] - y) / height) ** 2))
    color += (np.array([1.0, 0.99, 0.975]) - color) * (strength * fleck[:, None])
    if not cv2.imwrite(
        str(path), np.clip(color.reshape(1024, 1024, 3)[:, :, ::-1] * 255, 0, 255).astype(np.uint8)
    ):
        raise IOError(path)
