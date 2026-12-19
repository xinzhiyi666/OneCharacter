"""A swept, rounded tongue on the existing MH.6 articulation and UV island."""

import numpy as np


def _ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _sweep(t, nodes, thickness):
    # Carry thickness perpendicular to the curve, not parallel to the jaw.
    # The two sides of the blade must turn together as they pass the lip.
    a, b, c, d = np.asarray(nodes)
    t = t[:, None]
    s = 1 - t
    center = a * s**3 + 3 * b * s**2 * t + 3 * c * s * t**2 + d * t**3
    tangent = (b - a) * s**2 + 2 * (c - b) * s * t + (d - c) * t**2
    normal = tangent[:, ::-1] * [-1, 1] / np.linalg.norm(tangent, axis=1)[:, None]
    return center + thickness[:, None] * normal


def _axis(z, heart):
    k = z - 9.1
    return 141.08 - .276 * k - .009 * k**2 if heart else 141.0 - .26 * k - .014 * k**2


def support_delta(source, scale, heart):
    """Fill the gap just over the lower lip without lowering the tip."""
    x, y, z = source
    seat = _ramp(8.62, 9.24, z) * _ramp(10.75, 9.54, z) * _ramp(1.19, .62, abs(x))
    seat *= _ramp(.46, -.355, y - _axis(z, heart))
    seat *= 1 + .58 * np.exp(-((z - 9.26) / .42)**2 - (x / .62)**2)
    depth = (3.0 if heart else 2.69) / scale
    return seat[:, None] * depth * [0, -1, -.075]


def sweep_delta(pose, source, scale, heart, full):
    """Correction in DNA cm. Guide points are (forward, height) in mm from the eye plane."""
    x, y, z = source
    # Use the *unbent* DNA blade as material coordinates for both guides.
    # This preserves the same longitudinal order, including the underside.
    height = (y - _axis(z, heart)) * scale
    if full:
        guide = (
            [(87, -74.2), (103.36, -73.2), (112.34, -90), (121, -124.7)] if heart else
            [(91, -79.2), (109.36, -78.1), (116.34, -94), (125, -125.5)]
        )
        t = np.clip((z - 9.1) / (z.max() - 9.1), 0, 1)
        t += (.5 * t**7 - .15 * t**2) * (1 - t)
        height *= 1.05 * (.42 + .88 * _ramp(9.47, 10.65, z) + .56 * _ramp(z.max() - .49, z.max(), z))
        height -= .6 * np.exp(-(x / .16)**2) * _ramp(9.6, 10.64, z) * _ramp(z.max(), z.max() - .56, z)
        height -= 1.6 * x**2 * _ramp(9.72, 10.38, z)
        height += .12 * _ramp(9, 9.58, z) * _ramp(10.98, 10.1, z)
        width = (8.4 + 8.2 * _ramp(9.47, 10.34, z) + 3.25 * _ramp(10.18, 11.42, z)) * (.97 if heart else 1.)
        gate = _ramp(9.20, 9.98, z)
        flare = _ramp(9.35, 10.43, z)
    else:
        # The tip is still crossing the incisors: less flare, a flatter path.
        guide = (
            [(85, -73.4), (96.21, -72.7), (104.50, -75.50), (110.50, -92.4)] if heart else
            [(88, -78.1), (101.33, -77.21), (111.79, -79.01), (117.79, -92.27)]
        )
        t = np.clip((z - 9.5) / (z.max() - 9.5), -.3, 1)
        height *= (1.42 if heart else 1.18) * (.234 + .36 * _ramp(10.06, 10.93, z) + .89 * _ramp(10.9, 11.56, z))
        height -= (.35 if heart else .59) * x**2 * _ramp(9.6, 10.39, z)
        width = 7.7 + 1.45 * _ramp(9.6, 10.42, z) + 4.6 * _ramp(10.41, 11.01, z) + 2.95 * _ramp(11, 11.5, z)
        width *= .92 if heart else .94
        gate = _ramp(9.19, 10, z)
        flare = _ramp(9.28, 10, z)

    forward, up = _sweep(t, guide, height).T
    correction = np.zeros_like(pose)
    correction[:, 0] = (x * width / scale - pose[:, 0]) * flare
    correction[:, 1] = (149 + up / scale - pose[:, 1]) * gate
    correction[:, 2] = ((forward + 13) / scale - pose[:, 2]) * gate
    if full:
        sides = _ramp(.71, 1.27, abs(x)) * _ramp(7.85, 8.82, z) * _ramp(10.1, 9.6, z)
        correction[:, 0] -= 1.12 / scale * np.sign(x) * sides
    return correction


def contact_delta(pack, blade, scale, heart):
    """Round the blade against the rim once it is clear of the teeth (mm)."""
    ids, x, y, z, _ = blade
    u = abs(x)
    depth = y - _axis(z, heart)
    above = _ramp(-.12, .39, depth)
    if heart:
        lip, pressure = .95, 0
        crown, side, shoulder, width, spread = 2.79, .28, .86, 1.56, 1.16
        taper, reach, push = .63, 1.56, .21
    else:
        lip, pressure = .12, .34
        crown, side, shoulder, width, spread = 3.51, .27, .87, .14, .71
        taper, reach, push = .74, .18, .12

    # The oral surface above the tongue yields to the same arc. Keep the
    # lip support on the sides, away from the centre of the moving blade.
    px, py, pz = pack["rest"].T
    lower = _ramp(142.41, 142.28, py) * _ramp(141.21, 142.05, py)
    lower *= _ramp(.41, .92, abs(px)) * _ramp(1.95, 1.47, abs(px)) * _ramp(9.38, 9.87, pz) * _ramp(10.89, 10.44, pz)
    upper = _ramp(142.22, 142.48, py) * _ramp(144.4, 143, py) * _ramp(9.1, 10, pz) * _ramp(1.65, .04, abs(px))
    result = np.zeros_like(pack["rest"])
    result[:, 1] = pack["skin"] * (pressure * lower + lip * upper)

    band = _ramp(9.01 if heart else 9., 9.70 if heart else 9.69, z) * _ramp(11.4, 9.88, z)
    outer = _ramp(9.62, 10.14, z) * _ramp(10.96, 10.21, z)
    up = band * (crown * _ramp(1.31, .69 if heart else .67, u) + side * _ramp(.25, .99, u) * _ramp(1.46, 1., u))
    up += shoulder * (outer * _ramp(.29, 1.12, u) + .43 * _ramp(9.74, 10.12, z) * _ramp(11.06, 10.33, z))
    up += .96 * lip * _ramp(9.1, 9.73, z) * _ramp(10.72, 9.82, z) * _ramp(1.46, 0., u)
    up -= (.34 if heart else .33) * np.exp(-(x / .12)**2) * _ramp(9.5, 10.35, z) * _ramp(11.56, 10.77, z)
    height = above * up
    if not heart:
        pad = _ramp(8.53, 9., z) * _ramp(9.48, 9.14, z) * _ramp(.88, .41, u)
        height -= .24 * pad * _ramp(-.12, -.52, depth) * (1 + .38 * np.exp(-(x / .245)**2))

    # Flare outside the mouth; round the end instead of dropping all
    # lateral samples to the same height.
    lateral = width * _ramp(9.81, 10.39, z) * _ramp(11.88, 10.64, z)
    result[ids, 0] = x * (lateral + spread * outer - taper * _ramp(10.53, 11.51, z))
    height -= (reach - 2.44 * x**2) * _ramp(10.06, 11.74, z)
    height -= .72 * _ramp(10.47, 11.58, z) * _ramp(.77, 0., u)
    result[ids, 1] = height
    result[ids, 2] = push * band * above
    return result / scale


def _ease(start, stop, channel="a"):
    """Smoothstep for a Blender simple-expression driver, without Python callbacks."""
    t = f"min(1,max(0,({channel}-{start:g})/{stop-start:g}))"
    return f"({t}**2*(3-2*{t}))"


def dental_guides(source, heart):
    """Local support in mm. a = tongueOut, b = jawOpen. The dental arches stay rigid."""
    x, y, z = source
    u, h = abs(x), y - _axis(z, heart)
    side = _ramp(.76, 1.32, u)
    # First lift the back edges over the molars. The underside bears
    # against the incisors later, then eases as the tip passes the lip.
    rear = _ramp(1.17, 1.85 if heart else 1.74, u) * _ramp(4.16, 6.2, z) * _ramp(9.48, 7.22, z)
    if not heart:
        rear *= 1 - .156 * _ramp(.06, .31, h)
    yield "Molar", _ease(.03, .58), (5.17 if heart else 5.74) * rear, None
    bottom = _ramp(.34, -.29, h)
    seat = _ramp(7.1, 8.12, z) * _ramp(10.31, 9.48, z)
    seat *= (.79 + .21 * _ramp(.28, .73, u)) * (1 - .61 * side)
    seat *= bottom + (1 - bottom) * (.09 + .71 * side)
    lift = f"{_ease(.23, .504)}*(1-.52*{_ease(.57, 1)})"
    yield "Incisor", lift, seat * (3.12 if heart else 3.54), None

    # Duck below the upper incisors before the forward stroke. The two
    # teeth-to-lip distances differ, especially at a small opening.
    tip = _ramp(9.30, 10.36, z)
    depth = _ramp(-.35, .21, h)
    tip *= .35 * (.69 + .31 * depth) if heart else 2.1 * (.65 + .35 * depth) * _ramp(1.54, .75, u)
    yield "Duck", f"{_ease(.154, .25)}*{_ease(.387, .265)}", -tip, None
    if not heart:
        through = _ramp(10.32, 11.21, z) * _ramp(.25, -.21, h)
        yield "Through", f"{_ease(.235, .321)}*{_ease(.426, .32)}", .9844 * through, None

    # Restore section thickness where the transferred upper and lower
    # surfaces would otherwise fold through one another at narrow openings.
    wing = _ramp(6.2, 8.17, z) * _ramp(10.93, 9.44, z) * side * (h - .12)
    spread = f"{_ease(.05, .57)}*(1+1.4*(1-b)**8)/2.4"
    yield "Wing", spread, wing * (2.4 * (.88 if heart else .78)), None
    band = _ramp(7.1, 8.39, z) * _ramp(10.31, 9.31, z)
    outer = _ramp(1.11, 1.68, u) * _ramp(7.1, 8.4, z) * _ramp(10.68, 9.58, z)
    edge = outer * (h - .05) * (.9 if heart else 1.42)
    if heart:
        edge += 1.54 * band * _ramp(1.38, 1.69, u) * (h - .07)
        spine = band * _ramp(.62, .19, u) * (h - .032)
        yield "Spine", f"{_ease(.62, 1)}*{_ease(.24, 0, 'b')}", 2.2 * spine, None
    yield "Rim", f"{_ease(.26, .72)}*(1-.96*{_ease(0, .36, 'b')})", edge, None

    turn = _ramp(1.24, 1.61, u) * _ramp(7.63, 8.8, z) * _ramp(10.5, 9.47, z)
    crown = np.minimum(h, .29)
    if heart:
        height, width = 4 * turn * (crown - .22), None
    else:
        height = turn * (3 * (crown - .11) + .15) - .86 * band * _ramp(.83, 1.32, u)
        width = .65 * np.sign(x) * turn
    shut = _ease(.43, 0, "b") if heart else _ease(.38, .17, "b")
    yield "Edge", f"{_ease(.68, 1)}*{shut}", height, width


def exposed_gain(x, d, heart):
    """RGB multiplier on the wet surface as it emerges from the lip shadow."""
    gain, edge, red, blue, groove, floor = (
        (1.43, .20, .055, .235, .45, .234) if heart else (1.18, .216, .035, .136, .335, .235)
    )
    shadow = 1 - _ramp(-.06, .455, d)
    shadow += .145 * _ramp(.55, 1.19, abs(x)) * _ramp(1, .53, d)
    shadow += groove * np.exp(-(x / .121)**2) * _ramp(1.11, .78, d)
    tip, root = _ramp(.49, 1.08, d), _ramp(.87, .29, d)
    value = np.maximum(floor, 1 - (1 - floor) * shadow) * gain * (1 - edge * tip)
    tint = np.column_stack((1 - red * root, 1 + blue * root - .15 * tip, 1 + .94 * blue * root - .19 * tip))
    return value[:, None] * tint


class RoundedTip:
    """One local Loop refinement shared by the basis, every delta and the colour depth."""

    def __init__(self, faces, ids, z, count):
        active = np.zeros(count, bool)
        active[ids[z > 8.66]] = True
        selected = active[faces]
        self.outer = np.flatnonzero(selected.sum(1) < 2)
        inner = np.flatnonzero(selected.sum(1) >= 2)
        self.full = selected[inner].all(1)

        # Rotate the transition triangles to put their only split edge first.
        # This leaves the throat boundary intact and produces no T junctions.
        self.corners = (np.argmin(selected[inner], 1)[:, None] + [1, 2, 0]) % 3
        self.corners[self.full] = [0, 1, 2]
        self.inner = inner
        local = np.take_along_axis(faces[inner], self.corners, 1)
        directed = np.stack((local, np.roll(local, -1, axis=1)), axis=2)
        split = active[directed].all(2)
        edges, mapping, n = np.unique(np.sort(directed[split], axis=1), axis=0, return_inverse=True, return_counts=True)
        if np.any(n != 2):
            raise ValueError("Tongue refinement must stay inside a manifold patch")
        self.edges = edges
        self.opposite = np.roll(local, 1, axis=1)[split][np.argsort(mapping.ravel())].reshape(-1, 2)
        mid = np.zeros_like(local)
        mid[split] = count + mapping.ravel()
        self.faces = np.vstack((faces[self.outer], self._pieces(local, mid)))
        self.parents = np.r_[self.outer, np.repeat(inner, np.where(self.full, 4, 2))]
        self.vertices, index, degree = np.unique(edges.ravel(), return_inverse=True, return_counts=True)
        self.index = index
        taper = np.zeros(count)
        taper[ids] = np.clip((z - 8.93) / 1.1, 0, 1)
        self.vertex_weight = .375 * taper[self.vertices]
        self.edge_weight = .25 * taper[edges].mean(1)
        self.degree = degree

    def _pieces(self, corners, mid):
        # Indices 0..2 are A,B,C and 3..5 are AB,BC,CA.
        points = np.concatenate((corners, mid), axis=1)
        groups = points[:, [[0, 3, 5], [1, 4, 3], [2, 5, 4], [3, 4, 5]]]
        groups[~self.full, :2] = points[~self.full][:, [[0, 3, 2], [3, 1, 2]]]
        return groups[self.full[:, None] | (np.arange(4) < 2)]

    def uv(self, uv):
        local = np.take_along_axis(uv[self.inner], self.corners[..., None], axis=1)
        mid = .5 * (local + np.roll(local, -1, axis=1))
        return np.vstack((uv[self.outer], self._pieces(local, mid)))

    def extend(self, data):
        scalar = data.ndim == 1
        p = data.reshape(len(data), -1)
        mid = p[self.edges].mean(1)
        mid += self.edge_weight[:, None] * (p[self.opposite].mean(1) - mid)
        neighbors = np.zeros_like(p[self.vertices])
        np.add.at(neighbors, self.index, p[self.edges[:, ::-1].ravel()])
        result = np.vstack((p, mid))
        result[self.vertices] += self.vertex_weight[:, None] * (neighbors / self.degree[:, None] - p[self.vertices])
        return result[:, 0] if scalar else result
