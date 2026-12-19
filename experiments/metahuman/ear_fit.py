"""Neutral ear placement and clearance of the Rodin crown, in MH.6 centimetres."""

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
    return delta
