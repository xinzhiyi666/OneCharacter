"""Fine, tapered temple strands following the silhouette of each neutral Rodin crown."""

import numpy as np

from _internal.rodin_hair import _ramp


# Cubic guides in the fitted head's local space: lateral, height above
# the eye line, depth. Roots start inside the scan; thin ends break up
# the coarse edge of the clipped hair shell. No billboards or UV alpha.
_GUIDES = {
    "heartwing": (
        (10, (-5.78, 5.9, 9.25), (-5.86, 4.02, 10.85), (-5.28, 1.24, 9.8), (-4.52, 1.395, 9.72)),
        (10, (-5.34, 5.8, 9.3), (-5.39, 3.84, 10.95), (-5.03, 2.13, 10.5), (-4.10, 1.42, 10.46)),
        (7, (-4.19, 5.72, 9.63), (-4.34, 4.01, 11.4), (-4.10, 2.42, 11.2), (-3.44, 1.49, 10.61)),
        (5, (-3.05, 5.51, 9.7), (-3.35, 4.08, 11.3), (-3.13, 2.84, 11.2), (-2.82, 1.51, 10.71)),
        (6, (4.32, 5.83, 9.28), (4.52, 3.8, 10.87), (5.22, 2.4, 10.29), (5.15, 1.27, 9.57)),
        (9, (4.98, 5.1, 9.11), (5.57, 3.33, 10.45), (6.01, 2.76, 9.75), (5.43, 1.39, 9.23)),
    ),
    "skye": (
        (9, (-2.45, 7.42, 9.48), (-4.45, 6.76, 12.09), (-3.73, 0.35, 11.05), (-6.26, -2.03, 8.11)),
        (9, (-2.92, 7.52, 9.61), (-4.69, 6.28, 12.31), (-4.29, 0.74, 10.78), (-5.94, -2.73, 8.02)),
        (14, (-3.03, 7.38, 9.61), (-4.76, 5.88, 12.18), (-5.59, -0.18, 9.37), (-6.32, -4.36, 7.72)),
        (13, (-3.62, 6.98, 9.21), (-5.11, 5.02, 11.78), (-5.69, 0.18, 9.1), (-6.83, -3.46, 5.56)),
        (12, (-4.67, 6.42, 8.1), (-5.61, 4.88, 10.59), (-6.38, 0.7, 8.19), (-6.7, -4.04, 4.76)),
        (9, (-5.41, 5.9, 7.48), (-6.49, 3.34, 8.33), (-6.62, -0.61, 7.34), (-7.32, -3.11, 3.28)),
        (4, (-5.82, 5.91, 6.51), (-7.15, 2.23, 8.63), (-7.57, 1.06, 5.45), (-7.72, -2.61, 3.76)),
        # The longer side crosses the other temple.
        (9, (2.84, 7.36, 8.53), (4.79, 4.46, 12.02), (3.66, 1.62, 11.25), (6.18, -2.01, 8.44)),
        (17, (3.22, 7.09, 8.94), (4.89, 4.88, 11.94), (4.43, -1.61, 10.56), (6.42, -4.51, 7.0)),
        (16, (3.56, 6.45, 8.37), (5.65, 3.74, 11.62), (4.87, -1.94, 10.7), (7.11, -4.09, 5.52)),
        (12, (3.75, 6.58, 8.71), (5.09, 3.45, 11.96), (5.39, -1.93, 10.19), (6.06, -5.47, 8.09)),
        (10, (4.03, 6.65, 8.97), (5.71, 3.88, 11.60), (6.03, -1.94, 9.93), (6.91, -5.39, 6.91)),
        (14, (4.48, 6.18, 8.22), (5.62, 3.08, 11.76), (6.78, -1.96, 9.35), (7.54, -4.34, 4.06)),
        (12, (4.86, 6.46, 7.96), (6.62, 2.96, 10.71), (6.24, -1.89, 8.61), (7.83, -3.57, 2.78)),
        (14, (5.1, 5.89, 7.26), (6.44, 2.48, 10.12), (7.58, -1.99, 7.89), (7.39, -4.51, 3.4)),
        (9, (5.9, 5.03, 6.11), (6.82, 2.14, 8.95), (8.09, -2.09, 6.64), (7.86, -4.68, 2.5)),
        (7, (6.22, 4.19, 5.6), (7.32, 1.8, 8.02), (7.69, -3.31, 5.56), (7.34, -5.98, 4.6)),
        # Short hairs following the part.
        (6, (2.61, 7.79, 8.78), (2.85, 6.56, 10.76), (4.08, 6.1, 10.88), (4.03, 2.39, 10.42)),
        (7, (-1.53, 7.93, 9.34), (-1.72, 6.11, 10.02), (-3.71, 6.23, 10.88), (-4.52, 3.47, 10.29)),
        (3, (1.25, 8.67, 9.14), (0.88, 7.83, 10.32), (-1.68, 7.5, 10.67), (-2.66, 5.48, 10.52)),
        (5, (1.74, 8.35, 8.87), (1.8, 7.09, 10.03), (3.56, 6.65, 10.02), (3.8, 4.58, 10.42)),
        (6, (0.37, 8.47, 9.21), (-1.16, 7.48, 10.14), (-3.65, 7.57, 11.13), (-4.52, 4.77, 10.76)),
    ),
}


# Heartwing's finer front locks replace the wisps baked into the scan.
# A separate seed keeps the temple silhouette independent of this layer.
_BANGS = (
    (5, (-4.78, 5.8, 9.52), (-5.19, 3.664, 11.46), (-5.13, 1.8, 10.55), (-4.29, 0.61, 10.14)),
    (4, (-3.65, 5.65, 9.83), (-4.388, 3.874, 11.82), (-3.74, 2.21, 11.36), (-3.14, 1.48, 10.89)),
    (4, (-1.94, 5.88, 10.16), (-2.048, 3.878, 12.88), (-2.53, 3.05, 12.05), (-2.93, 1.98, 11.34)),
    (4, (-1.14, 5.77, 10.02), (-1.08, 4.398, 12.95), (-2.02, 3.14, 12.52), (-2.57, 2.09, 11.71)),
    (4, (-0.26, 5.84, 10.15), (-0.422, 3.55, 12.92), (-1.05, 2.9, 12.46), (-2.25, 1.74, 11.78)),
    (3, (0.07, 5.62, 10.19), (-0.082, 3.728, 12.79), (-0.53, 2.75, 12.65), (-1.62, 1.73, 11.54)),
    (4, (1.1, 5.64, 10.1), (0.678, 3.508, 13.01), (-0.01, 2.12, 12.62), (-1.06, 0.92, 11.68)),
    (4, (1.62, 5.72, 10.27), (0.96, 3.704, 12.71), (0.44, 2.72, 12.57), (-0.9, 1.12, 11.81)),
    (4, (2.16, 5.81, 10.11), (2.58, 3.814, 12.79), (1.95, 2.3, 12), (1.09, 1.26, 11.87)),
    (3, (1.18, 5.72, 10.14), (1.31, 4.134, 12.44), (1.7, 3.26, 12.25), (1.46, 1.61, 11.64)),
    (3, (3.03, 5.91, 9.88), (3.872, 3.594, 12.57), (3.89, 2.52, 11.94), (3.16, 1.99, 11.29)),
    (3, (3.63, 5.62, 9.61), (3.924, 4.824, 11.87), (3.87, 2.81, 11.53), (4.55, 1.69, 10.81)),
    (4, (4.41, 5.43, 9.32), (5.03, 3.982, 11.58), (5.18, 1.87, 10.62), (5.28, 0.98, 9.82)),
)


# Long strands bridge the detailed head scan and the locks modelled into
# the jacket. Their ends lie inside the lower locks, not above the shoulders.
_SHOULDER_LOCKS = (
    (20, (7.9, -2.62, -2.7), (8.3, -11.4, 1.3), (5.26, -11.45, 6.42), (9.23, -19.47, 13.27)),
    (19, (8.2, -2.92, -3.03), (9.2, -10.7, 1.67), (7.82, -11.96, 6.86), (8.43, -17.72, 12.47)),
    (26, (7.96, -2.1, -3.04), (9.46, -11.43, 2.03), (8.95, -11.45, 7.93), (9.83, -19.05, 13.49)),
    (13, (7.84, -3.45, -2.4), (7.26, -9.92, 1.62), (5.09, -11.58, 5.61), (8.51, -18.16, 13.85)),
    (22, (7.8, -2.63, -3.1), (10.23, -11.45, 0.93), (10.17, -11.93, 6.18), (10.88, -16.9, 12.23)),
    (18, (8.25, -2.23, -3.17), (9.83, -12.28, 0.91), (11.86, -11.31, 6.67), (10.57, -18.68, 11.71)),
    (12, (8.18, -4.01, -1.62), (8.12, -9.65, 3.19), (7.87, -13.15, 5.46), (10.07, -18.96, 13.54)),
    (8, (7.98, -1.87, -3.07), (10.03, -10.27, 2.09), (11.34, -11.6, 5.91), (10.24, -16.93, 12.17)),
    (15, (-7.32, -3.58, -2.43), (-7.19, -10.72, 2.31), (-7.47, -11.62, 2.58), (-10.32, -16.48, 3.61)),
    (16, (-8.31, -3.04, -2.79), (-8.51, -10.52, 2.23), (-10.41, -12.4, 1.94), (-12.23, -16.16, 3.36)),
    (14, (-7.97, -3.56, -2.64), (-9.58, -10.07, 1.74), (-11.53, -11.74, 2.33), (-12.62, -16.21, 2.91)),
    (9, (-8.09, -3.84, -2.56), (-9.87, -10.61, 0.71), (-12.96, -11.21, 1.44), (-13.78, -15.97, 2.71)),
    (13, (-7.99, -3.15, -2.09), (-8.58, -9.47, 2.69), (-6.42, -12.68, 3.14), (-5.53, -15.84, 3.31)),
    (22, (-6.84, -3.36, -2.3), (-6.16, -8.94, 0.5), (-3.87, -11.53, 0.42), (-4.79, -15.39, 0.63)),
    (32, (-6.89, -3.08, -2.9), (-5.52, -8.18, -0.71), (-3.92, -10.92, 0.01), (-3.54, -14.15, 0.63)),
    (15, (-7.17, -4.15, -2.5), (-6.94, -8.79, -0.73), (-4.89, -11.49, 1.28), (-4.73, -14.78, 1.12)),
    (22, (6.97, -3.17, -2.53), (6.08, -8.05, -0.06), (6.55, -10.91, 2.1), (6.83, -15.18, 7.77)),
)

_EAR_WISPS = (
    (10, (5.87, 3.81, 6.13), (7.96, -4.19, 4.31), (8.82, -6.86, -1.53), (8.31, -11.81, 2.24)),
    (10, (6.73, 2.96, 4.9), (8.45, -4.43, 2.96), (8.51, -7.81, -3.55), (9.16, -12.81, -0.17)),
    (9, (6.95, 3.25, 3.51), (8.91, -4.58, 1.36), (8.34, -6.73, -2.18), (10.27, -13.41, 1.11)),
    (7, (5.53, 3.01, 6.16), (7.21, -4.21, 5.31), (8.14, -4.82, 2.23), (8.57, -8.61, 0.21)),
    (5, (6.51, 3.47, 4.78), (7.61, -3.51, 4.01), (8.72, -6.24, -1.56), (8.21, -12.79, -0.27)),
    (8, (6.63, 3.27, 4.16), (8.76, -3.56, 1.41), (9.19, -8.12, -3.23), (9.78, -13.94, -0.43)),
)


_TEMPLE_TIPS = (
    (11, (4.81, 3.04, 7.34), (5.49, 1.11, 8.48), (6.28, -0.68, 8.18), (6.93, -2.07, 6.73)),
    (8, (5.12, 3.51, 6.79), (5.77, 1.23, 8.23), (6.61, -0.47, 7.34), (7.24, -1.63, 5.72)),
    (9, (5.48, 2.77, 6.33), (6.35, 1.13, 8.14), (6.91, -0.76, 6.42), (7.43, -2.35, 4.91)),
    (14, (5.18, 2.67, 6.84), (6.34, 1.07, 7.85), (6.72, -1.21, 6.11), (7.51, -3.19, 4.67)),
    (11, (5.66, 2.84, 5.79), (6.38, 0.95, 7.58), (6.89, -0.62, 5.59), (7.38, -1.14, 4.51)),
    (12, (5.77, 3.11, 6.14), (6.21, 1.73, 7.25), (7.01, -0.53, 5.04), (7.42, -1.56, 3.35)),
    (9, (5.83, 2.11, 5.71), (6.76, 0.91, 6.79), (7.28, -0.51, 5.46), (7.51, -1.81, 3.69)),
    (11, (6.02, 2.44, 4.17), (7.04, 0.81, 6.13), (7.54, -0.69, 3.61), (7.68, -1.77, 2.89)),
    (9, (5.89, 2.58, 3.87), (7.44, 0.78, 5.88), (7.93, -0.65, 3.14), (7.87, -1.63, 2.22)),
    (9, (6.21, 2.31, 3.47), (7.91, 0.48, 4.38), (8.04, -0.19, 3.07), (8.08, -1.21, 1.72)),
)


def fit_skye_hair(q):
    """Fit the neutral crown in head space (X lateral, Y back, Z up from the eyes)."""
    x, y, z = q.T.copy()
    u, side = abs(x), np.sign(x)
    depth = -y

    # The scan has an ear painted into each temple. Bury just that patch,
    # not the full cross section of the long hair at the same height.
    ear = _ramp(1.5, -0.6, z) * _ramp(-6.7, -4.2, z) * _ramp(4.5, 6.55, u)
    behind = _ramp(-0.4, 2.75, y)
    q[:, 0] -= side * ear * (1 - behind) * (
        2.68 * _ramp(-2.95, -0.12, y) + 0.68 * _ramp(-4.4, -2.3, y)
    )
    lobe = _ramp(7.27, 6.2, u) * _ramp(-3.46, -2.24, y) * _ramp(3.36, 0.68, y)
    q[:, 0] -= side * 2.4 * lobe * _ramp(-3.19, -4.84, z) * _ramp(-8.8, -6.4, z)
    q[:, 1] += 0.86 * ear * _ramp(-1.55, 1.44, y) * _ramp(8, 4.1, y)
    q[:, 2] -= 0.42 * _ramp(-6, 0, y)

    # Sweep the part back from the forehead. Leave one ear exposed and
    # carry the opposite side forward under the longer loose strands.
    part = _ramp(1, 7, depth) * _ramp(1, 6, z)
    q[:, 1] += 0.30 * part + 0.24 * _ramp(6.4, 9.4, depth) * _ramp(11.2, 7.3, z) * _ramp(0.56, 4.7, z) * _ramp(1, 3, u)
    temple = _ramp(6.5, 9.5, depth) * _ramp(5, 2, z) * _ramp(-6, -1, z)
    q[:, 0] -= side * 0.14 * temple
    q[:, 2] -= 0.19 * part + 0.33 * temple
    left = (x < 0) * _ramp(1.2, 6.0, depth) * _ramp(8.6, 5.2, u)
    tuck = left * _ramp(5.7, 2.32, z) * _ramp(-6.2, -2.12, z)
    q[:, 0] += 0.44 * tuck + 0.71 * (x < 0) * ear * _ramp(0.1, 4, depth)
    q[:, 1] += 0.48 * tuck * _ramp(2, -0.6, z)
    sweep = (x > 0) * _ramp(1.93, 4.2, depth) * _ramp(8.4, 6, depth)
    sweep *= _ramp(0, -1.6, z) * _ramp(-5, -3, z)
    q[:, 0] -= 0.64 * sweep
    q[:, 1] -= 0.68 * sweep

    # Separate the side locks from the half-up tail. Drape the latter over
    # the hood, then turn its tips into the longer hair on the bound body.
    ends = _ramp(-8, -14, z)
    lengths = _ramp(-5, -12.5, z) * _ramp(3.6, 6.3, u) * _ramp(9.6, 4.78, y)
    q[:, 0] -= 0.08 * x * ends + 1.36 * side * _ramp(-10.3, -13.89, z) * _ramp(6.3, 9.48, u) * _ramp(10, 6, y)
    q[:, 1] -= (y - 3.71) * ends * 0.04
    q[:, 2] -= (2.1 + 0.36 * np.cos(1.65 * x)) * ends
    q[:, 1] -= lengths * _ramp(5.72, 1.41, y) * np.where(x > 0, 2.73, 0.92)
    q[:, 2] -= lengths * np.where(x > 0, 1.04, 1.68)

    tail = _ramp(10.5, 5.7, u) * _ramp(6.4, 10.5, y)
    fall = tail * _ramp(-4.6, -13.58, z)
    q[:, 2] -= 8.37 * fall * (1 - 0.13 * np.cos(1.52 * x))
    q[:, 0] += fall * (0.21 * x + 0.39 * np.sin(0.6 * q[:, 2] + 0.9))
    q[:, 1] += tail * (5.07 * _ramp(-6.21, -18.65, q[:, 2]) - 2.94 * _ramp(-11.21, -13.51, z))
    q[:, 1] += 0.9 * tail * _ramp(-3, -9.4, z) * _ramp(-14, -9, z)

    # Work in the fitted space for the second pass: the edge of the
    # original ear and the underside of the loose locks must stay inside.
    x, y, z = q.T.copy()
    u, side = abs(x), np.sign(x)
    edge = _ramp(-5, -2.5, y) * _ramp(3.1, 1.14, y) * _ramp(2.35, 0.7, z) * _ramp(-1.8, -0.21, z)
    edge *= _ramp(5, 7, u)
    q[:, 0] -= side * 0.65 * edge
    q[:, 2] += 0.32 * edge
    loose = _ramp(-3, -6.1, y) * _ramp(-9.5, -7.1, y) * _ramp(1.8, -1.75, z) * _ramp(-5.7, -3.1, z)
    q[:, 0] -= side * 0.34 * loose
    curl = (x > 0) * _ramp(-1.2, -3, y) * _ramp(-8.82, -6.27, y) * _ramp(-0.62, -2.32, z) * _ramp(-5, -4, z)
    q[:, 0] -= 1.42 * curl
    q[:, 1] += 0.84 * curl

    nape = _ramp(7.35, 5.21, u) * _ramp(-5, -2, y) * _ramp(3.94, 1.25, y) * _ramp(-4.3, -7, z)
    q[:, 1] += 2.1 * nape
    q[:, 0] -= side * 0.8 * nape
    drape = _ramp(-6, -10, z) * _ramp(5, 8, u) * _ramp(7, 2, y) * _ramp(-6, -2, y)
    q[:, 0] += side * 0.8 * drape
    q[:, 1] -= drape * np.where(x > 0, 2.33, -0.45)
    q[:, 2] -= 1.8 * drape

    # The full-body scan has its own lower hair. Keep the middle wave
    # outside the hood, then taper it into those locks under the shoulders.
    x, y, z = q.T.copy()
    u = abs(x)
    lower = _ramp(-9, -22, z) * _ramp(9.33, 13.9, y)
    wave = lower * (0.37 + 0.63 * _ramp(8.15, 4.77, u))
    q[:, 2] -= wave * (4.21 + 0.7 * np.sin(1.12 * x))
    q[:, 0] -= wave * (0.2 * x + 1.1 * np.sin(0.48 * z + 2.16))
    q[:, 1] += wave * (1.63 * _ramp(-25, -19, z) - 0.71 * _ramp(-3, 3, x))
    q[:, 1] -= 1.32 * _ramp(-14, -21, z) * _ramp(10, 15, y) * _ramp(-1, -6, x)
    shoulder = _ramp(-7.12, -15, z) * _ramp(5.69, 8, u) * _ramp(3, 7, y) * _ramp(14.54, 10.36, y)
    q[:, 2] -= 1.91 * shoulder
    q[:, 1] += 1.75 * shoulder
    q[:, 0] -= 0.66 * shoulder * side
    ridge = _ramp(4, 6.2, u) * _ramp(9.15, 7.11, u) * _ramp(-10, -14, z) * _ramp(-20, -15, z)
    q[:, 1] += 0.52 * ridge * _ramp(9, 14, y)


def hairline_return(points, triangles):
    """Smooth the cut surface in place, then close the visible brow rim."""
    edges = np.column_stack((triangles.ravel(), np.roll(triangles, -1, axis=1).ravel()))
    _, index, count = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    boundary = edges[index[count == 1]]
    x, height, depth = points[boundary].mean(axis=1).T
    rim = boundary[(depth > 6.4) & (height > 150.3) & (abs(x) < 6.2)]
    # Only the central hairline meets the scalp. An isolated wisp has its
    # own boundary; extruding that too puts a dark triangle on the forehead.
    ids, ends = np.unique(rim, return_inverse=True)
    ends = ends.reshape(-1, 2)
    active = np.zeros(len(ids), dtype=bool)
    active[points[ids, 1].argmax()] = True
    while True:
        paired = active[ends]
        if np.all(paired[:, 0] == paired[:, 1]):
            break
        active[ends[paired.any(axis=1)]] = True
    rim = rim[active[ends[:, 0]]]

    # Relax along the border, never across the parting. Ease the last few
    # rows of the cut back into the head while retaining the source UVs.
    ids, ends = np.unique(boundary, return_inverse=True)
    a, b = ends.reshape(-1, 2).T
    i, j = np.r_[a, b], np.r_[b, a]
    degree = np.bincount(i)[:, None]
    height, depth = points[:, 1] - 149, points[:, 2]
    front = _ramp(3.1, 7.83, depth) * _ramp(-4.51, 0.4, height)
    temple = _ramp(-0.51, 4.14, depth) * _ramp(5, 1, height) * _ramp(-6.21, -3.3, height)
    blend = (0.48 * front + 0.41 * temple * (1 - front))[ids, None]
    pos = points[ids]
    for _ in range(9):
        mean = np.column_stack([np.bincount(i, pos[j, k]) for k in range(3)]) / degree
        pos += blend * (mean - pos)
    points[ids] = pos
    layer = np.zeros(len(points))
    layer[ids] = 1
    for _ in range(3):
        np.maximum.at(layer, edges[:, 0], 0.66 * layer[edges[:, 1]])
    points[:, 0] -= np.sign(points[:, 0]) * 0.28 * layer * temple
    points[:, 2] -= 0.39 * layer * front
    points[:, 1] += 0.03 * layer * front

    # Tuck the opaque edge of the longer side into the temple. Loose
    # strands are a separate surface; their roots stay outside the skin.
    x, z, depth = points[:, 0].copy(), points[:, 1] - 149, points[:, 2].copy()
    tip = _ramp(3.1, 5.5, x) * _ramp(5.1, 7.3, depth) * _ramp(10.33, 8.48, depth) * _ramp(1.68, -0.81, z)
    side = _ramp(4.7, 6.23, x) * _ramp(9.15, 7, depth) * _ramp(1, 3.6, depth)
    side *= _ramp(2.68, -0.46, z) * _ramp(-3.05, -1.45, z)
    points[:, 0] -= 0.5 * tip + 0.45 * side
    points[:, 1] += 0.37 * side
    points[:, 2] -= tip

    ids, ends = np.unique(rim, return_inverse=True)
    a, b = ends.reshape(-1, 2).T
    outer = points[ids]
    inner = outer * [0.84, 1, 0.66] - [0, 0.7, 0]
    faces = np.column_stack((b, a, a + len(ids), b + len(ids)))
    return np.vstack((outer, inner)), faces


def strands(actor):
    if actor == "heartwing":
        return _bundle(_GUIDES[actor], 178, 0.152, 0.20, (0.022, 0.043), 0.69, 3.7, sharpen=True)

    temple, faces = _bundle(_GUIDES[actor], 157, 0.17, 0.74, (0.021, 0.043), 0.97, 2.2, side_scale=(0.72, 0.95))
    locks, lower = _bundle(_SHOULDER_LOCKS, 693, 0.34, 0.64, (0.032, 0.058), 0.93, 2.1)
    wisps, side = _bundle(_EAR_WISPS, 1791, 0.29, 0.65, (0.017, 0.032), 0.92, 1.73)
    ends, short = _bundle(_TEMPLE_TIPS, 3324, 0.133, 0.57, (0.014, 0.032), 0.98, 1.85)
    # Sweep the front lock around the neck, leaving its ends anchored.
    x, height, depth = locks.T
    z = height - 149
    turn = _ramp(-3.1, -6.8, z) * _ramp(-14, -9.2, z)
    x -= 1.19 * turn * _ramp(2, 4, x) * _ramp(9.48, 6.3, x)
    depth += 1.18 * turn * _ramp(2, 4, x) * _ramp(9.48, 6.3, x)

    z = wisps[:, 1] - 149
    bend = _ramp(2, -3.9, z) * _ramp(-11, -7, z)
    wisps[:, 2] -= (0.09 + 0.15 * np.cos(0.9 * z - 0.12)) * bend
    # Let the hair caught in front of the ear meet the crown above it.
    for hair in (temple, wisps):
        x, height, depth = hair.T
        x += 0.58 * _ramp(4.51, 6.32, x) * _ramp(7.3, 4.7, depth) * _ramp(-2.45, 1.2, height - 149)
    # Follow the part across the brow, then let the long side curve back
    # out over the cheek. The ear and shoulder guides stay in place.
    x, height, depth = temple.T
    z = height - 149
    part = _ramp(5.69, 2.07, z) * _ramp(-5.7, -1.16, z) * _ramp(5.61, 8.77, depth)
    x += part * _ramp(-4.5, -0.6, z) * np.where(x < 0, -0.22, -0.215)
    x += 0.26 * (x > 0) * _ramp(0.8, -3.6, z) * _ramp(6.1, 7.84, depth)
    layers = (temple, locks, wisps, ends)
    offsets = np.cumsum([0, len(temple), len(locks), len(wisps)])
    return np.vstack(layers), np.vstack([f + i for f, i in zip((faces, lower, side, short), offsets)])


def bangs():
    return _bundle(_BANGS, 1489, 0.203, 0.197, (0.03196, 0.06204), 0.64, 3.7, sharpen=True)


def _bundle(guides, seed, scatter, tip_spread, thickness, taper, power, *, side_scale=None, sharpen=False):
    rng = np.random.default_rng(seed)
    steps = 16
    t = np.linspace(0, 1, steps)
    weights = np.stack(((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3), axis=1)
    # Keep the short fringe ends grouped. The longer side locks spread
    # into finer bundles, leaving the tapered brow visible between them.
    points = []
    for count, *guide in guides:
        jitter = rng.normal(size=(count, 4, 3)) * [0.15, 0.35, 0.09]
        jitter[:, -1] *= 1.45
        jitter[:, -1, 1] *= tip_spread
        jitter[:, :, 0] += rng.normal(0, scatter, (count, 1))
        points.extend(weights @ (np.asarray(guide) + jitter))
    path = np.asarray(points)
    path[:, :, 1] += 149
    tangent = np.gradient(path, axis=1)
    tangent /= np.linalg.norm(tangent, axis=2, keepdims=True)
    side = np.cross(tangent, [0, 0, 1])
    side /= np.linalg.norm(side, axis=2, keepdims=True)
    normal = np.cross(tangent, side)
    theta = 2 * np.pi * np.arange(3)[:, None] / 3
    shell = side[:, :, None] * np.cos(theta) + normal[:, :, None] * np.sin(theta)
    radius = rng.uniform(*thickness, (len(path), 1)) * (1 - taper * t**power)
    if side_scale is not None:
        # Fade into the scalp at the roots and use finer hairs at the part.
        short = path[:, -1:, 1] > 150
        radius *= np.where(short, 0.63, np.where(path[:, :1, 0] < 0, *side_scale))
        radius *= 0.08 + 0.92 * _ramp(0, 0.29, t)
    if sharpen:
        radius *= 1 - 0.76 * t**4
    vertices = path[:, :, None] + radius[:, :, None, None] * shell
    if sharpen:
        # Let the central wisps extend past the brow while tapering to a fine tip.
        vertices[..., 1] -= _ramp(2, 0.9, abs(vertices[..., 0])) * 0.15 * t[None, :, None] ** 2
    idx = np.arange(vertices.size // 3).reshape(len(path), steps, 3)
    adj = np.roll(idx, -1, axis=2)
    faces = np.stack((idx[:, :-1], adj[:, :-1], adj[:, 1:], idx[:, 1:]), axis=-1)
    return vertices.reshape(-1, 3), faces.reshape(-1, 4)
