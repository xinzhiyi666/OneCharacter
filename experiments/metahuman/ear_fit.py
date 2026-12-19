"""Ear identity, attachment motion and crown clearance in MH.6 centimetres."""

import csv
from itertools import product
from pathlib import Path

import numpy as np


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def placement(actor, points, skin):
    """Rotate about the ear root, then adjust the lobule without moving the jaw."""
    if actor == "skye":
        turn, sweep, lateral, lift, advance = 5.4, -2.8, -.048, -.075, .08
        lobe, tip, curl, bias, attachment, rounding = .089, .013, .132, -.036, .196, .093
        shape = .72
    elif actor == "heartwing":
        turn, sweep, lateral, lift, advance = -1.92, -.48, .0012, -.1328, .068
        lobe, tip, curl, bias, attachment, rounding = .09916, -.059, .1638, -.144, .11465, .037
        shape = .68
    else:
        raise ValueError(actor)

    x, y, z = points.T
    u = abs(x)
    base = 6.38 + .05 * (y - 147)
    ear = skin * smooth(base - .68, base + .67, u) * smooth(2.52, .86, z) * smooth(-3.55, -1.45, z)
    ear *= smooth(142, 144, y) * smooth(151.6, 149.45, y)
    root, depth = base + .14, .78
    lower = smooth(146.49, 144.44, y)
    upper = smooth(146.51, 149.15, y)
    phi = np.radians(turn + sweep * upper)
    c, s = np.cos(phi), np.sin(phi)
    out = (u - root) * (c - 1) - (z - depth) * s
    forward = (u - root) * s + (z - depth) * (c - 1)
    out += lateral + lobe * lower + tip * upper + bias * np.sign(x)
    delta = np.c_[np.sign(x) * out, lift + curl * lower, forward + advance] * ear[:, None]

    join = skin * smooth(5.07, 6.22, u) * smooth(4.26, 1.52, z) * smooth(-2.55, .22, z)
    delta[:, 1] += attachment * join * smooth(141.1, 143.8, y) * smooth(145.82, 144.31, y)
    bulb = np.exp(-((u - 6.67) / .53)**2 - ((y - 144.5) / .61)**2 - ((z - .48) / 1.12)**2) * skin
    delta[:, 0] += np.sign(x) * rounding * bulb
    delta[:, 1] -= .5 * rounding * bulb

    # Tangent and normal in the plane of the pinna. The helix should roll
    # forward without sharpening the notch above the lobe.
    a, b = local_axes(u, z)
    band = skin * smooth(5.65, 6.31, u) * smooth(-1.55, -.63, b) * smooth(2.31, 1.36, z)

    def field(v, h, w, r):
        return np.exp(-((a - v) / w)**2 - ((y - h) / r)**2) * band

    corner = field(-1.47, 145.85, .68, .61)
    top = field(-1.04, 146.55, .37, .42)
    ridge = field(-.59, 145.74, .37, .29)
    groove = field(-.92, 145.8, .22, .34)
    arc = np.exp(-((y - 146.03 - .075 * a - .31 * (a - .02)**2) / .193)**2)
    arc *= smooth(-.74, -.32, a) * smooth(.98, .67, a) * band
    tangent = (.255 * corner + .087 * top) * shape
    normal = .83 * (.066 * ridge + .104 * top - .058 * groove + .055 * arc
                    + .073 * field(.53, 147.33, .25, .89))
    delta[:, 0] += np.sign(x) * (.64 * tangent + .77 * normal)
    delta[:, 1] += shape * (.19 * corner + .029 * top)
    delta[:, 2] += -.77 * tangent + .64 * normal
    return delta


def local_axes(u, z):
    return .64 * (u - 7.4) - .77 * z, .77 * (u - 7.4) + .64 * z


def _support(x, y, z):
    u = abs(x)
    return (smooth(5.11, 6., u) * smooth(7.81, 6.01, u) * smooth(4.24, 1.6, z)
            * smooth(-2., .62, z) * smooth(141, 143.8, y) * smooth(145.97, 144.8, y))


def _basis(x, y, z):
    """Broad root and lobe controls first; finer relief is static only."""
    u = abs(x)
    v, k = local_axes(u, z)
    gate = (smooth(5.14, 6.51, u) * smooth(3.88, 1.2, z) * smooth(-2.42, -.85, k)
            * smooth(141.91, 144.12, y) * smooth(152.13, 149.45, y))
    band = gate * smooth(-2.06, -.61, k) * smooth(5.27, 6.37, u)
    lateral = smooth(5.61, 7.2, u)
    upper, lower = smooth(146.1, 149.22, y), smooth(147.41, 144.31, y)
    pinna = band * (.48 + .52 * lateral)
    rim = smooth(-.9, .07, k) * smooth(.64, -.04, k) * smooth(-.64, .58, v)
    lobe = np.exp(-((u - 6.64) / .53)**2 - ((y - 144.42) / .62)**2 - ((z - .7) / 1.28)**2)
    modes = [pinna, pinna * upper, pinna * lower, _support(x, y, z), pinna * lateral,
             .35 * band * k, .35 * band * v, pinna * rim, gate * lobe, band * lateral * lower,
             band * lateral * upper, gate]
    for center in (-1.19, -.24, .77, 1.55):
        for height in (144.47, 145.75, 147.01, 148.29, 149.53):
            modes.append(band * np.exp(-((v - center) / .93)**2 - ((y - height) / 1.17)**2))
    return np.column_stack(modes)


def auricle(actor, points, skin):
    """One fitted pinna per side, with a small continuous slide at the attachment."""
    controls = (
        ("Jaw", ("jawOpen",), "1-(1-a)**3"),
        ("Press", ("browDownLeft", "browDownRight"), ".5*(a+b)"),
        ("Smile", ("mouthSmileLeft", "mouthSmileRight"), ".5*(a+b)"),
        ("Lift", ("browInnerUp",), "a"),
    )
    fields = {"Rest": np.zeros_like(points)}
    fields.update({name: np.zeros_like(points) for name, _, _ in controls})
    with Path(__file__).with_name("auricle.csv").open(newline="") as source:
        rows = [row for row in csv.DictReader(source) if row["actor"] == actor]
    x, y, z = points.T
    active = skin & (abs(x) > 5.1) & (z < 4.3) & (y > 141) & (y < 152.2)
    for side, sign in (("R", -1), ("L", 1)):
        region = active & (sign * x > 0)
        modes = _basis(*points[region].T)
        for key, field in fields.items():
            weights = [r for r in rows if r["side"] == side and r["field"] == key]
            n = modes.shape[1] if key == "Rest" else 5
            if [int(r["mode"]) for r in weights] != list(range(n)):
                raise ValueError(f"Invalid auricle fit: {actor} {side} {key}")
            field[region] = modes[:, :n] @ [[float(r[k]) for k in "xyz"] for r in weights]
    # Bound simultaneous contractions, including controls never seen together in the study.
    displacement = fields.pop("Rest")
    # The norm of a linear blend is convex. Its maximum on the control
    # cube occurs at a corner; opposing muscles do not add in magnitude.
    corners = np.array(list(product((0., 1.), repeat=len(fields))))
    moves = np.array(list(fields.values()))[:, active].reshape(len(fields), -1)
    travel = np.zeros(len(points))
    peak = (corners @ moves).reshape(len(corners), -1, 3)
    if active.any():
        travel[active] = np.linalg.norm(peak, axis=2).max(axis=0)
    limit = .22 + .12 * smooth(147.7, 144.38, y)
    scale = (limit / np.maximum(limit, travel))[:, None]
    keys = [("Art.Auricle" + name, inputs, drive, fields[name] * scale) for name, inputs, drive in controls]
    return displacement, keys


def clear_hair(actor, points):
    """Displace the crown and its attached strands together behind the helix."""
    x, y, z = points.T
    u = abs(x)
    side = (smooth(5.95, 7.52, u) * smooth(11.98, 9.4, u) * smooth(140.2, 145.3, y)
            * smooth(153.16, 149.7, y) * smooth(-3.02, .40, z) * smooth(7.5, 3.53, z))
    delta = np.zeros_like(points)
    if actor == "skye":
        right = (x > 0) * side
        left = ((x < 0) * smooth(5.22, 6.57, u) * smooth(9.23, 7.92, u) * smooth(143., 146.8, y)
                * smooth(152, 149.2, y) * smooth(.73, 2.73, z) * smooth(7.3, 4.3, z))
        delta[:, 0] = .59 * right - .025 * left
        delta[:, 1] = -.08 * right + .025 * left
        delta[:, 2] = .409 * right
        tuck = .425
    elif actor == "heartwing":
        front = side * smooth(-.62, 1.3, z)
        delta[:, 0] = -np.sign(x) * front * (.085 + .129 * (x < 0))
        delta[:, 1] = (.743 + .103 * (x < 0)) * front
        delta[:, 2] = .139 * front
        tuck = .94
    else:
        raise ValueError(actor)
    bend = smooth(5.98, 7.87, u) * smooth(11.28, 9.38, u) * smooth(144.4, 146.4, y) * smooth(150.58, 148.05, y)
    fold = tuck * bend * smooth(-4.96, -1.89, z) * smooth(1.56, -.21, z)
    delta[:, 2] -= fold
    delta[:, 0] -= fold * .26 * np.sign(x)
    # Lift the locks that previously clipped the top of the fitted helix.
    x, y, z = (points + delta).T
    u = abs(x)
    if actor == "skye":
        left = ((x < 0) * smooth(5.7, 7.1, u) * smooth(10., 8.5, u) * smooth(146.3, 148.9, y)
                * smooth(152., 150., y) * smooth(-2., .5, z))
        right = ((x > 0) * smooth(5.3, 6.84, u) * smooth(9.41, 7.9, u) * smooth(141, 143.5, y)
                 * smooth(146.3, 144.6, y) * smooth(-2., .75, z))
        delta[:, 0] += .08 * (left + right)
        delta[:, 1] += .19 * left + .032 * right
    else:
        lock = (smooth(5.4, 6.65, u) * smooth(10., 8.6, u) * smooth(142.5, 145.25, y)
                * smooth(152.1, 148.6, y) * smooth(.26, 2.16, z))
        delta[:, 0] -= .1 * lock * (x > 0)
        delta[:, 1] += lock * np.where(x > 0, .22, .1)
        # Keep the two sideburn tips on the front of the ear, with a
        # bilinear sweep from the lower root to the top of the free rim.
        x, y, z = (points + delta).T
        u = abs(x)
        end = (smooth(5.2, 6.3, u) * smooth(10., 8.7, u) * smooth(141.2, 144.75, y)
               * smooth(152.5, 149.66, y) * smooth(-.78, 2.1, z) * smooth(9., 5., z))
        high, outer = smooth(146.18, 148.48, y), smooth(6.58, 7.81, u)
        basis = end[:, None] * np.column_stack((np.ones_like(y), high, outer, high * outer))
        delta[x < 0, :2] += basis[x < 0] @ [
            [.14794, -.21724], [-.19245, .11339], [-.04478, .2061], [.12113, -.10729]]
        delta[x >= 0, :2] += basis[x >= 0] @ [
            [-.21658, -.25452], [.23113, .30879], [.13576, .34465], [-.24491, -.23022]]
    return delta
