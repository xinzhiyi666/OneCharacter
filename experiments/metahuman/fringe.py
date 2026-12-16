"""Fine, tapered temple strands following the silhouette of each neutral Rodin crown."""

import numpy as np


# Cubic guides in the fitted head's local space: lateral, height above
# the eye line, depth. Roots start inside the scan; thin ends break up
# the coarse edge of the clipped hair shell. No billboards or UV alpha.
_GUIDES = {
    "heartwing": (
        (8, (-5.68, 5.9, 9.25), (-5.88, 4.02, 10.85), (-5.20, 1.88, 9.8), (-5.25, 0.95, 9.1)),
        (6, (-5.36, 5.8, 9.3), (-5.06, 3.84, 10.95), (-5.52, 2.35, 10.4), (-4.52, 1.23, 9.54)),
        (4, (-4.19, 5.72, 9.63), (-4.45, 4.01, 11.4), (-4.76, 2.63, 11.2), (-3.75, 1.41, 10.12)),
        (5, (4.32, 5.83, 9.28), (4.52, 3.8, 10.87), (5.22, 2.4, 10.29), (4.97, 0.91, 9.45)),
        (8, (4.98, 5.1, 9.11), (5.57, 3.33, 10.45), (6.01, 2.76, 9.75), (5.5, 0.86, 8.94)),
    ),
    "skye": (
        (6, (-3.5, 5.9, 9.45), (-4.1, 4.15, 11.42), (-4.08, 1.18, 10.86), (-6.8, -1.89, 8.85)),
        (6, (-3.9, 5.7, 9.03), (-4.28, 3.65, 11.22), (-5.67, 0.43, 9.5), (-6.44, -3.82, 7.74)),
        (4, (-4.8, 5.7, 9.03), (-4.65, 3.64, 11.2), (-5.4, 0.54, 9.6), (-7.1, -3.22, 5.8)),
        (4, (4.1, 5.8, 9.3), (4.44, 3.55, 11.35), (4.34, 0.41, 10.51), (5.96, -1.72, 8.5)),
        (10, (4.54, 5.7, 9.05), (4.2, 2.68, 11.6), (6.34, -0.04, 10.1), (5.5, -5.38, 8.25)),
        (8, (5.1, 5.76, 9.24), (4.88, 3.12, 11.65), (5.7, -2.12, 9.39), (6.6, -4.92, 5.67)),
        (7, (5.62, 5.66, 8.24), (4.98, 2.02, 10.95), (7.29, -0.78, 7.92), (7.12, -4.71, 4.51)),
    ),
}


def strands(actor):
    rng = np.random.default_rng(178)
    steps = 16
    t = np.linspace(0, 1, steps)
    weights = np.stack(((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3), axis=1)
    points = []
    for count, *guide in _GUIDES[actor]:
        jitter = rng.normal(size=(count, 4, 3)) * [0.15, 0.35, 0.09]
        jitter[:, -1] *= 1.45
        if actor == "heartwing":
            jitter[:, -1, 1] *= 0.48
        jitter[:, :, 0] += rng.normal(0, 0.17, (count, 1))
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
    radius = rng.uniform(0.026, 0.059, (len(path), 1)) * (1 - 0.975 * t**2.55)
    vertices = path[:, :, None] + radius[:, :, None, None] * shell
    idx = np.arange(vertices.size // 3).reshape(len(path), steps, 3)
    adj = np.roll(idx, -1, axis=2)
    faces = np.stack((idx[:, :-1], adj[:, :-1], adj[:, 1:], idx[:, 1:]), axis=-1)
    return vertices.reshape(-1, 3), faces.reshape(-1, 4)
