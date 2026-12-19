"""Heartwing's fitted skin detail in the same rest space as his facial controls."""

import numpy as np
from conform import smooth


def complexion(rgb, p):
    """Add local colour and fine variation without projecting the fringe onto skin."""
    x, y, z = p.T
    u = np.abs(x)
    f = smooth(5.5, 8.6, z)

    def oval(cx, cy, wx, wy):
        return f * np.exp(-(((u - cx) / wx) ** 2) - ((y - cy) / wy) ** 2)

    def tint(cx, cy, wx, wy, rgb0):
        rgb[:] += oval(cx, cy, wx, wy)[:, None] * rgb0

    # Preserve contrast from the cheekbones to the sides of the nose.
    tint(3.42, 146.04, 1.91, 1.85, [0.023, 0.017, 0.018])
    tint(3.13, 147.78, 1.61, 0.60, [0.025, 0.018, 0.009])
    tint(3.36, 148.26, 1.55, 0.285, [0.006, -0.007, -0.014])
    tint(0.14, 145.51, 0.59, 0.41, [0.058, 0.055, 0.065])
    tint(0.54, 146.45, 0.97, 1.56, [0.009, 0.006, 0.0])
    tint(1.165, 145.28, 0.322, 0.32, [-0.023, -0.027, -0.03])
    tint(1.32, 144.88, 0.18, 0.43, [-0.034, -0.025, -0.021])
    tint(0.27, 144.9, 0.42, 0.234, [-0.024, -0.032, -0.029])
    tint(0.455, 142.81, 1.63, 0.55, [-0.017, -0.020, -0.015])
    tint(0.64, 141.83, 1.72, 0.44, [-0.039, -0.012, -0.005])
    tint(0.44, 141.43, 0.96, 0.29, [-0.029, -0.025, -0.026])
    tint(2.04, 142.37, 0.46, 0.62, [-0.044, -0.036, -0.029])
    tint(0.64, 139.72, 1.98, 0.88, [0.006, 0.005, 0.018])
    tint(3.82, 141.7, 1.22, 1.26, [-0.022, -0.012, -0.003])
    tint(3.03, 149.3, 1.28, 0.49, [0.008, 0.0, -0.012])
    tint(3.63, 149.6, 0.8, 0.225, [0.007, -0.001, -0.012])
    # Pigmentation follows the unposed skin, not screen or world coordinates.
    fleck = (
        np.sin(x * 23.32 + np.sin(y * 18.8 + z * 8.51) * 2.5)
        * np.cos(y * 31.13 + x * 6.7)
        * np.cos(z * 23.73 + x * 5.1)
    )
    edge = np.sin(y * 13.74 + z * 7.31) * np.cos(x * 12.83 - z * 5.9) * np.sin(y * 19.42 + x * 6.4)
    wide = oval(3.76, 145.87, 2.5, 2.36) + oval(1.05, 144.79, 1.28, 2.14) + oval(0.9, 140.97, 2.56, 1.46)
    rgb[:] += (wide * (0.025 * fleck + 0.017 * edge - 0.099 * np.clip(-edge - 0.70, 0, 0.31)))[:, None]
    rgb[:] -= (oval(5.35, 146.75, 0.066, 0.083) * (x < 0))[:, None] * [0.115, 0.108, 0.080]


def relief(points):
    """Signed relief; driven by the smile and cheek, never baked into a relaxed face."""
    x, y, z = points.T
    u = np.abs(x)
    h = np.zeros_like(u)

    def ridge(d, fade, s, t):
        h[:] += fade * t * (np.exp(-(((d - 1.45 * s) / (1.36 * s)) ** 2)) * 0.45 - np.exp(-((d / s) ** 2)))

    # Short outside fan, always rooted beyond the outer lid margin.
    t = u - 4.28
    fan = smooth(-0.19, 0.39, t) * smooth(1.62, 0.58, t)
    shift = 0.027 * np.sin(7 * t + x) + 0.039 * np.sin(x * 3.71)
    b = y - 148.78 - shift
    ridge(b - 0.21 * t - 0.11 * t * t, fan, 0.079, 0.51)
    ridge(b + 0.17 + 0.17 * t + 0.19 * t * t, fan, 0.098, 0.69)
    ridge(b + 0.395 + 0.48 * t + 0.12 * t * t, fan, 0.082, 0.57)
    # Contact at the bottom of the roll, then two thinner branches.
    arc = u - 3.09
    r = y - 147.47 - 0.21 * arc**2
    ridge(r, smooth(1.45, 2.5, u) * smooth(4.87, 3.84, u), 0.104, 0.52)
    t = u - 3.65
    fan = smooth(-0.56, 0.32, t) * smooth(2.42, 1.04, t)
    ridge(y - 147.20 + 0.13 * t + 0.215 * t * t + 0.053 * np.sin(3.31 * t + 0.71 * x), fan, 0.102, 0.69)
    ridge(
        y - 146.87 + 0.05 * t + 0.31 * t * t - 0.043 * np.sin(4 * t + 0.5 * x),
        fan * smooth(1.94, 1.07, t),
        0.083,
        0.272,
    )
    # Secondary arcs outside the nasolabial groove.
    t = y - 142.46
    c = u - 3.08 + 0.208 * t + 0.116 * t * t
    smile = smooth(-1.18, -0.12, t) * smooth(2.32, 1.34, t)
    ridge(c + 0.03 * np.cos(y * 3), smile, 0.137, 0.51)
    ridge(c - 0.44 - 0.1 * t, smooth(-1.27, -0.43, t) * smooth(1.61, 0.7, t), 0.13, 0.38)
    return h * smooth(5.29, 7.62, z)
