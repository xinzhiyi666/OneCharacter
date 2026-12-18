"""Tapered, deforming lash fans rooted on the actual MH.6 lid margins."""

import numpy as np


RINGS = 4
STRAND_VERTICES = 3 * RINGS + 1

# One oriented edge per lid on the fixed LOD0 head. +X is the character's left.
RIMS = {
    "Left": ((7816, 21812), (21743, 7633)),
    "Right": ((13793, 18799), (18730, 13615)),
}


def lid_quads(triangles):
    """Undo the fan split of each MH.6 head quad in epic.topology."""
    return np.column_stack((triangles[::2], triangles[1::2, 2]))


def walk(quads, i, j, n):
    """Walk opposite edges through a regular quad loop."""
    path = [i, j]
    for _ in range(n - 2):
        faces = quads[(quads == j).any(1)]
        sides = np.roll(faces, 1, axis=1)[faces == j]
        same = faces[(faces == i).any(1)]
        other, = [k for k in sides if k not in same]
        path.append(other)
        i, j = j, other
    return path


def margin(quads, seed):
    """Lash roots, inner to outer."""
    i, j = seed
    return np.array(walk(quads, j, i, 11)[:1:-1] + walk(quads, i, j, 12))


def upper_sections(quads, vertices, seed):
    """Cross-sections from the lash margin through the folded upper lid."""
    path = margin(quads, seed)
    rows = []
    for a, b, c in zip(path, path[1:], path[2:]):
        faces = quads[(quads == b).any(1)]
        sides = np.roll(faces, 1, axis=1)[faces == b]
        front = max((k for k in sides if k != a and k != c), key=lambda k: vertices[k, 1])
        rows.append(walk(quads, b, front, 14))
    return np.array(rows)


def fibers(upper, heart, rng):
    """Cluster neighbouring hairs, with shorter lengths at both corners. Units: cm."""
    groups = (24 if heart else 27) if upper else 16
    for j in range(groups):
        t = (j + 0.5 + rng.uniform(-0.21, 0.21)) / groups
        center = (0.035 if upper else 0.18) + (0.935 if upper else 0.78) * t
        spread = 0.58 + 0.42 * np.sin(np.pi * t)
        size = ((0.74 if heart else 0.89) if upper else 0.212) * spread
        size *= (0.65 + 0.56 * t) * rng.uniform(0.91, 1.09)
        sweep = 1.64 * t - 0.39 + rng.uniform(-0.08, 0.08)
        for k in ((0, -1, 1) if upper else (0, 1)):
            root = center + k * rng.uniform(0.20, 0.39) / groups
            length = size * (rng.uniform(0.62, 0.91) if k else 1.0)
            yaw = sweep - 0.045 * k + rng.uniform(-0.06, 0.06)
            radius = (0.0135 if upper else 0.005) * rng.uniform(0.78, 1.14) * spread
            lead = k == 0
            if upper and not heart:
                radius *= 1.51 if lead else 0.78
            yield root, length, yaw, radius, lead


def strand(sign, length, yaw, radius, upper, angle):
    # Four triangular cross-sections and a pointed tip. Unlike a flat card,
    # the hairs remain visible at a grazing angle and cast fine shadows.
    u = np.linspace(0.0, 1.0, RINGS + 1)
    height = (-0.19 + 0.615 * u) * u if upper else (-0.31 - 0.35 * u) * u
    depth = (1 - 0.25 * u**2) * u
    c, s = np.cos(angle), np.sin(angle)
    y, z = c * height - s * depth, c * depth + s * height
    forward = np.array([sign * np.sin(yaw), 0, np.cos(yaw)])
    center = length * (z[:, None] * forward + y[:, None] * [0, 1, 0])
    tangent = np.diff(center, axis=0)
    lateral = np.array([forward[2], 0, -forward[0]])
    normal = np.cross(tangent, lateral)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    circle = lateral * np.array([1, -0.5, -0.5])[:, None] + normal[:, None] * np.array([0, 0.866, -0.866])[:, None]
    rings = center[:-1, None] + circle * (radius * (1 - u[:-1]))[:, None, None]
    return np.vstack((rings.reshape(-1, 3), center[-1]))


def strand_faces():
    """Triangulate one tapered tube, with a fan at the tip."""
    for ring in range(RINGS):
        for k in range(3):
            i, j = 3 * ring + k, 3 * ring + (k + 1) % 3
            if ring == RINGS - 1:
                yield i, j, STRAND_VERTICES - 1
            else:
                yield i, j, i + 3
                yield j, j + 3, i + 3


def lashes(packet, actor):
    """Return lash triangles and a binding shared by the rest pose and all keys."""
    rest = packet["rest"]
    tri = packet["faces"][packet["material"] == 0]
    quads = lid_quads(tri)
    rng = np.random.default_rng(192)
    anchors, strands = [], []
    rotations = {}
    for side, edges in RIMS.items():
        sign = 1 if side == "Left" else -1
        first = len(strands)
        close, half = [], []
        for upper, seed in zip((True, False), edges, strict=True):
            path = margin(quads, seed)
            for t, size, yaw, width, lead in fibers(upper, actor == "heartwing", rng):
                f = t * (len(path) - 1)
                i, j = path[int(f) : int(f) + 2]
                anchors.append((i, j, f - int(f)))
                tilt = rng.uniform(-0.09, 0.10)
                if upper:
                    tilt += (0.133 if actor == "heartwing" else 0.075) + 0.059 * t
                hair = strand(sign, size, yaw, width, upper, tilt)
                if upper:
                    bend = rng.uniform(0.93, 1.08) - tilt * 0.58
                    # At closure the central lashes point down instead of
                    # stacking sideways. Retain the sweep at the outer corner.
                    fan = np.exp(-((t - 0.5) / 0.39) ** 4) if actor == "skye" else 0.0
                    bend += fan * (0.27 if lead else 0.05)
                    end = strand(sign, size, yaw * (1 - 0.44 * fan), width, upper, tilt + bend)
                    mid = strand(sign, size, yaw * (1 - 0.22 * fan), width, upper, tilt + 0.5 * bend)
                    close.append(end - hair)
                    half.append(mid - 0.5 * (hair + end))
                strands.append(hair)
        zone = slice(first, first + len(close))
        rotations["eyeBlink" + side] = zone, np.stack(close)
        rotations["Mid.eyeBlink" + side] = zone, np.stack(half)

    left, right, fraction = zip(*anchors, strict=True)
    i, j = np.array(left), np.array(right)
    weight = np.array(fraction)[:, None]
    offsets = np.stack(strands)

    def bind(vertices, name=None):
        # Transfer every deformation, including the cheek and brow correctives,
        # from the same interpolated point on the animated lid. Only the tips
        # rotate relative to their roots during a blink.
        roots = vertices[i] + weight * (vertices[j] - vertices[i])
        hairs = np.repeat(roots[:, None], offsets.shape[1], axis=1)
        if name is None:
            hairs += offsets
        elif name in rotations:
            section, turn = rotations[name]
            hairs[section] += turn
        return np.vstack((vertices, hairs.reshape(-1, 3)))

    starts = len(rest) + STRAND_VERTICES * np.arange(len(strands))
    faces = starts[:, None, None] + np.array(list(strand_faces()))
    return faces.reshape(-1, 3), bind
