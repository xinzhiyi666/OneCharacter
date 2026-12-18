"""Fit the short Rodin crown to Heartwing's head, ear rims and exposed nape.

All guides here are in the crown fit frame (lateral, posterior, up from
the eyes). The returned layers use the same coordinates as fringe.py.
"""

import numpy as np
from _internal.rodin_hair import _ramp


def fit(q):
    q[:, 1] += 0.32 * _ramp(-8, -4, q[:, 1]) * _ramp(6.5, 8.2, abs(q[:, 0]))
    fringe = _ramp(-6.7, -9.9, q[:, 1]) * _ramp(5.7, 2.3, q[:, 2])
    temple = _ramp(2.15, 4.7, abs(q[:, 0]))
    q[:, 2] -= (0.083 + 0.4 * temple) * fringe
    q[:, 0] -= np.sign(q[:, 0]) * 0.14 * temple * fringe

    # The source ends in a straight cut inside the original, higher collar.
    # Roll that edge into the new neck before extending individual tips.
    x, y, z = q.copy().T
    rad = np.hypot(x, y)
    a = np.arctan2(x, y)
    edge = _ramp(0.9, 1.12, abs(a))
    neck = _ramp(-5.4, -9.95, z) * _ramp(0.1, 1.7, y)
    fall = _ramp(-6.9, -9.91, z)
    wave = 0.31 * np.sin(11 * a + 1.4) + 0.17 * np.sin(25 * a - 0.3) + 0.068 * np.cos(53 * a + 1)
    taper = _ramp(-5.2, -9.94, z - 0.55 * wave)
    pull = neck * (0.07 + 0.93 * taper**4 + 0.33 * _ramp(0.2, 0.92, abs(a)))
    pull += edge * _ramp(0.56, 1.55, y) * _ramp(-2, -6, z) * 0.49
    q[:, :2] *= (1 - pull / np.maximum(rad, 1))[:, None]
    q[:, 2] += neck * (0.69 + 0.43 * edge + wave * (0.66 + fall))

    # Bring the sideburns forward but clear both ear rims.
    temple = _ramp(-1.0, -3.9, y) * _ramp(-7.3, -5.0, y) * _ramp(2, -0.9, z) * _ramp(-4.2, -2.9, z)
    q[:, 1] -= temple * (0.54 + 0.25 * (x > 0))
    q[:, 0] += np.sign(x) * (0.32 * (x > 0) + 0.092) * temple
    q[:, 2] -= _ramp(1.0, -2.9, z) * _ramp(-1.0, -2.6, y) * _ramp(-4.3, -3.3, y) * 0.39
    q[:, 0] -= 0.17 * np.sign(x) * _ramp(-4, -7.9, y) * _ramp(5, 1, z) * _ramp(4.6, 6.3, abs(x))

    ear = _ramp(1.11, 0.38, abs(y + 0.54)) * _ramp(1.48, 0.01, z) * _ramp(-2.42, -0.94, z)
    q[:, 0] -= np.sign(x) * 1.44 * ear * _ramp(9.28, 8.21, abs(x))
    q[:, 2] += 0.4 * ear
    q[:, 0] -= np.sign(x) * 0.16 * _ramp(-3.65, -2.15, y) * _ramp(-0.5, -1.45, y) * _ramp(0.1, -1.96, z)
    q[:, 1] += 0.25 * _ramp(0.1, 1.72, y) * _ramp(4, 2.2, y) * _ramp(-3.5, -6.0, z)
    tip = _ramp(-1.82, -3.86, z) * _ramp(-5.1, -3.91, y) * _ramp(-1.29, -2.56, y)
    q[:, 2] += tip * (0.22 + _ramp(-2.31, -3.79, z) * 0.37)
    q[:, 0] -= np.sign(x) * tip * 0.26
    q[:, 1] += (x < 0) * tip * 0.11
    q[:, 0] += 0.17 * np.sign(x) * _ramp(0.15, -0.84, z) * _ramp(2.0, 1.47, y) * _ramp(0.1, 0.99, y)
    dx, dh, _ = _parting(q[:, 0], q[:, 2], -q[:, 1])
    q[:, 0] += dx
    q[:, 2] += dh


def _parting(x, h, z):
    """Taper the fringe into the brow clearance without shifting the crown."""
    mask = _ramp(6.7, 2.62, h) * _ramp(-0.68, 0.85, h)
    mask *= _ramp(6.4, 9.44, z) * _ramp(6.26, 4.88, abs(x))
    dx, dh = np.zeros_like(x), np.zeros_like(h)
    for center, sideways, lift in (
        (-4.89, -0.045, -0.017),
        (-3.0, 0.0, -0.012),
        (-1.38, 0.0, 0.028),
        (0.0, 0.026, -0.045),
        (1.69, 0.069, -0.071),
        (3.33, 0.0, 0.039),
        (4.93, 0.038, 0.034),
    ):
        weight = np.exp(-(((x - center) / 1.18) ** 2)) * mask
        dx += sideways * weight
        dh += lift * weight
    return dx, dh, mask


def fit_layer(name, vertices):
    x, y, z = vertices.T
    dx, dh, mask = _parting(x, y - 149, z)
    x += dx
    y += dh + 0.044 * mask
    if name in {"Fringe", "Bangs"}:
        # Both guides are tubes with triangular sections, ordered root to tip.
        rings = vertices.reshape(-1, 3, 3)
        rings += 0.159 * (rings.mean(axis=1, keepdims=True) - rings)


def _nape():
    # Distribute short, asymmetric locks around the back of the neck.
    rng = np.random.default_rng(124)
    data = []
    for a in np.linspace(-1.20, 1.20, 67):
        angle = a + rng.normal(0, 0.024)
        side = np.sign(angle)
        m = _ramp(0.69, 1.18, abs(a))
        da = rng.normal(-0.006 * side, 0.036)
        ab = np.array([angle - da, angle, angle + da * 0.87, angle + da * 1.85])
        length = rng.normal(0, 0.425)
        h = (
            np.array([-4.3, -6.61, -8.93, -9.99])
            + m * np.array([0.8, 0.65, 0.41, 0.94])
            + rng.normal(0, 0.16, 4)
        )
        h[2:] += length * np.array([0.25, 1])
        r = [6.51, 6.72, 5.9, 5.36] + rng.normal(0, [0.24, 0.48, 0.31, 0.22])
        x = r * np.sin(ab)
        y = r * np.cos(ab)
        data.append((rng.uniform(0.14, 0.27), np.column_stack((x, y, h))))
    return data


def _sides():
    data = []
    for s in [-1, 1]:
        mirror = np.array([s, 1.0, 1.0])
        for w, *g in (
            (0.45, (6.74, -6.9, 2.7), (7.18, -6.32, -0.34), (7.26, -5.86, -1.52), (6.46, -4.57, -3.14)),
            (0.44, (7.05, -6.21, 1.92), (7.85, -5.36, -0.38), (7.61, -4.65, -2.19), (6.65, -3.65, -3.7)),
            (0.56, (7.31, -5.29, 2.6), (8.42, -4.48, -0.26), (7.29, -3.84, -2.55), (6.71, -3.84, -3.48)),
            (0.52, (7.03, -4.82, 2.9), (8.34, -3.51, 0.02), (7.31, -3.55, -2.41), (6.79, -3.04, -3.94)),
            (0.44, (7.22, -4, 2.9), (7.9, -3, 0.18), (7.8, -2.73, -1.65), (7.03, -2.08, -3.06)),
            (0.41, (7.71, -3.54, 2.87), (7.62, -2.91, 0.65), (8.08, -2.01, -0.83), (7.35, -1.65, -2.15)),
            (0.22, (7.01, -1.87, 3.34), (8.99, -0.9, 1.74), (9.12, 0.42, 0.5), (9.01, 0.9, -0.71)),
            (0.41, (7.57, 0.99, 0.11), (8.3, 1.7, -2.59), (6.66, 1.86, -4.27), (5.65, 1.76, -6.81)),
            (0.47, (6.84, 2.75, -2.1), (8.12, 2.6, -4.34), (6.46, 2.1, -6.84), (4.99, 1.89, -8.03)),
            (0.37, (6.24, 2.55, -3.64), (6.64, 1.5, -5.67), (6.34, 2.55, -6.93), (4.98, 2.04, -9.09)),
        ):
            curve = np.asarray(g) * mirror
            curve[1:3, 0] -= 0.18 * s
            curve[1:3, 1] += 0.14
            if s < 0:
                curve[2:, 2] -= 0.22
                curve[2:, 1] += 0.27
            data.append((0.48 * w, curve))
    return data


def _underlayer():
    """Bridge the scan's open edge behind the left ear; the other side is intact."""
    locks = []
    for t in np.linspace(0, 1, 9):
        tilt = np.sin(8.7 * t + 1)
        path = np.array([
            [6.71 + 0.32 * t, 0.63 + 1.72 * t, -1.55 - t],
            [6.71 - 0.41 * t, 0.82 + 1.57 * t, -4.28 + 0.37 * tilt],
            [5.52 + 0.34 * t, 0.80 + 1.92 * t, -5.15 - 1.35 * t],
            [5.24 - 0.59 * t, 1.0 + 1.9 * t, -8.02 - 1.51 * t + 0.27 * tilt],
        ])
        locks.append((0.295 + 0.039 * tilt, path))
    return locks


def _tufts(locks):
    """Sweep tapered elliptical locks with four finer hairs around each one."""
    rng = np.random.default_rng(165)
    t = np.linspace(0, 1, 12)
    bezier = np.stack(((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3), axis=1)
    paths = []
    sizes = []
    for w, g in locks:
        paths.append(bezier @ g)
        sizes.append([w, 0.48 * w])
        for _ in range(4):
            normal = g[:, :2] / np.linalg.norm(g[:, :2], axis=1)[:, None]
            side = normal[:, [1, 0]] * [1, -1]
            p = g.copy()
            p[:, :2] += (
                rng.normal(0, 0.57) * w * side + normal * w * np.array([0.0, 0.51, 0.44, 0.25])[:, None]
            )
            p[1:] += rng.normal(0, [0.105, 0.105, 0.245], (3, 3))
            p[-1, 2] -= rng.uniform(-0.09, 0.51)
            paths.append(bezier @ p)
            sizes.append(np.repeat(rng.uniform(0.013, 0.043), 2))
    pts = np.array(paths)

    def unit(v):
        return v / np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 0.0001)

    tang = unit(np.gradient(pts, axis=1))
    outer = pts.copy()
    outer[:, :, 2] = 0
    side = unit(np.cross(tang, outer))
    up = unit(np.cross(side, tang))
    a = 2 * np.pi * np.arange(5)[:, None] / 5
    s = np.asarray(sizes)[:, None, None, :]
    shell = side[:, :, None] * s[..., 0, None] * np.cos(a) + up[:, :, None] * s[..., 1, None] * np.sin(a)
    points = (
        pts[:, :, None]
        + shell * ((0.02 + 0.98 * (1 - t**1.94)) * (0.05 + 0.95 * _ramp(0, 0.29, t)))[None, :, None, None]
    )
    p = points.reshape(-1, 3)
    p = p[:, [0, 2, 1]] * [1, 1, -1] + [0, 149, 0]
    grid = np.arange(len(p)).reshape(len(paths), len(t), -1)
    nxt = np.roll(grid, -1, axis=2)
    return p, np.stack((grid[:, :-1], grid[:, 1:], nxt[:, 1:], nxt[:, :-1]), axis=-1).reshape(-1, 4)


def _front():
    data = []
    for s in (-1, 1):
        for w, *g in (
            (0.27, (5.7, -7.29, 4.25), (6.08, -8.83, 1.82), (6.05, -7.71, 0.22), (6.46, -6.21, -0.43)),
            (0.23, (5.86, -6.96, 3.57), (6.54, -8.14, 1.21), (6.58, -6.43, -0.72), (6.91, -5.22, -1.75)),
            (0.29, (6.43, -5.5, 2.88), (7.35, -6.94, 0.18), (7.15, -6.11, -1.46), (6.41, -5.27, -2.19)),
            (0.19, (6.71, -5.5, 1.93), (6.91, -5.84, -0.33), (7.05, -5.5, -2.19), (6.33, -4.54, -2.85)),
        ):
            curve = np.asarray(g) * [s, 1, 1]
            curve[:, 1] += 0.14 if s > 0 else 0
            curve[2:, 0] += 0.12 * s
            curve[2:, 2] += 0.14 * (s > 0)
            data.append((0.61 * w, curve))
    for w, *g in (
        (0.21, (-4.1, -9.92, 6.35), (-4.89, -11.39, 4.56), (-5.04, -10.84, 2.54), (-4.26, -10.32, 0.84)),
        (0.19, (-3.46, -9.95, 6.25), (-4.71, -11.58, 2.57), (-4.03, -10.84, 2.69), (-3.84, -10.37, 1.43)),
        (0.23, (-2.66, -10.01, 6.57), (-3.24, -11.12, 4.95), (-3.44, -11.24, 2.57), (-2.85, -10.81, 1.33)),
        (0.16, (-1.21, -10.1, 5.82), (-1.68, -12.16, 3.19), (-2.1, -11.49, 2.46), (-2.92, -11.21, 1.64)),
        (0.20, (-0.02, -10.34, 5.88), (-0.19, -12.97, 3.78), (-1.2, -12.61, 2.26), (-2.39, -11.13, 1.32)),
        (0.25, (1.19, -10.01, 5.91), (0.69, -13.06, 4.74), (0.03, -12.53, 2.39), (-0.98, -11.32, 1.23)),
        (0.24, (1.39, -9.8, 5.54), (1.63, -12.89, 3.48), (1.65, -11.95, 2.49), (0.84, -11.48, 1.42)),
        (0.15, (3.56, -9.63, 5.23), (3.84, -12.18, 3.34), (4.28, -10.94, 2.51), (3.78, -10.37, 1.47)),
        (0.14, (3.92, -9.25, 5.85), (4.53, -11.92, 3.45), (5.05, -10.92, 2.51), (4.84, -9.93, 1.08)),
    ):
        data.append((0.61 * w, np.array(g)))
    return data


def finish(hair):
    """Warm the scan in linear space while retaining its normal and ORM maps."""
    tree = hair.data.materials[0].node_tree
    inp = tree.nodes.get("Principled BSDF").inputs["Base Color"]
    node = tree.nodes.new("ShaderNodeMixRGB")
    node.location = (inp.node.location.x - 250, inp.node.location.y + 95)
    node.label = "Crown warmth"
    node.blend_type = "MULTIPLY"
    node.inputs[0].default_value = 1
    node.inputs[2].default_value = (1.72, 1.24, 1.07, 1.0)
    tree.links.new(inp.links[0].from_socket, node.inputs[1])
    tree.links.new(node.outputs[0], inp)
    return [
        ("Ends", (0.039, 0.026, 0.024), _tufts(_nape() + _sides())),
        ("Temples", (0.182972, 0.114204, 0.090872), _tufts(_front())),
        ("Underlayer", (0.048, 0.031, 0.027), _tufts(_underlayer())),
    ]
