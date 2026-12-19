"""Continuous skin colour responses on the neutral head, in MH.6 centimetres."""

import csv
from functools import lru_cache
from pathlib import Path

import numpy as np


# Sample span, number of controls, vertical offset and Gaussian radii.
# Eye samples run from nose to temple, mouth samples from -X to +X.
_ORBIT = {
    "brow": (-1.80, 2.20, 8, 1.55, .51, .27),
    "above": (-1.82, 2.17, 6, 2.01, .65, .40),
    "socket": (-1.90, 2.00, 7, 1.11, .69, .35),
    "pleat": (-1.28, 1.39, 6, .77, .45, .20),
    "lid": (-1.39, 1.39, 7, .40, .39, .20),
    "rim": (-1.38, 1.38, 7, -.43, .38, .22),
    "roll": (-1.55, 1.55, 6, -.88, .50, .27),
    "groove": (-1.42, 1.45, 6, -1.40, .46, .24),
    "cheek": (-1.46, 1.62, 4, -1.64, .96, .47),
}
_MOUTH = {
    "top": (-2.38, 2.38, 8, .29, .60, .27),
    "line": (-2.54, 2.54, 9, .01, .45, .20),
    "base": (-2.48, 2.48, 8, -.33, .51, .25),
    "dent": (-2.47, 2.47, 7, -.68, .63, .28),
    "shadow": (-2.66, 2.66, 6, -1.02, .75, .42),
    "philtrum": (-2.68, 2.68, 8, .73, .61, .42),
    "nose": (-2.70, 2.70, 6, 1.26, .79, .39),
}


def _bands(pack, site, actor):
    x, y, z = pack["rest"].T
    if site == "Mouth":
        offset, center = (.13, 142.75) if actor == "heartwing" else (.08, 142.76)
        u = x + offset
        gate = np.clip(z - 8.86, 0, 1) * np.clip((3.53 - abs(u)) / .63, 0, 1)
        bands = _MOUTH
    else:
        sign = 1 if site == "Left" else -1
        cx, center, _ = pack["eye_centers"][int(sign < 0)]
        u = sign * (x - cx)
        gate = np.clip((z - 7.82) / .87, 0, 1) * np.clip((2.63 - abs(u)) / .57, 0, 1)
        bands = _ORBIT
    ids = np.flatnonzero(pack["skin"] & (gate > 0) & (abs(y - center) < 3.5))
    u, v = u[ids], y[ids] - center
    fields = {}
    for band, (start, end, count, height, rx, ry) in bands.items():
        if site == "Mouth":
            ridge = -.015 * u * u
        elif band in ("brow", "above", "socket"):
            ridge = .15 * u - .115 * u * u
        elif band in ("lid", "pleat"):
            ridge = .082 * u - .16 * u * u
        else:
            ridge = .02 * u + .16 * u * u
        h = (v - height - ridge) / ry
        d = (u[:, None] - np.linspace(start, end, count)) / rx
        fields[band] = gate[ids, None] * np.exp(-d**2 - h[:, None]**2)
    return ids, fields


def _roll(pack, fit, side, index):
    """Light the pad just above its groove as the cheek contracts."""
    x, y, z = pack["rest"].T
    cx, cy, _ = pack["eye_centers"][index]
    t, h = (x - cx) * (1 if index == 0 else -1), y - cy
    level, tilt, width, amount, pad, lift, tension = (
        (1.203, 0.191, 0.197, 0.088, 0.48, 0.08, 0.12),
        (1.185, 0.2, 0.204, 0.129, 0.48, 0.111, 0.23),
    )[index]
    span = np.exp(-((t - .08) / 1.13)**4) * np.clip((-.53 - h) / .42, 0, 1)
    weight = span * pack["skin"] * np.clip((z - 7.07) / 1.07, 0, 1)

    def light(d):
        crest = pad * np.exp(-((d - .235) / .21)**2)
        return weight * amount * (crest - np.exp(-(d / width)**2) + .14 * np.exp(-((d + .27) / .28)**2))

    d = h + level + tilt * t - .16 * t * t
    low, raised = light(d), light(d - lift)
    fit.neutral += low[:, None]
    for muscle, change in {
        "Smile": -.28 * low,
        "Grin": -.98 * low,
        "Blink": -low,
        "Wide": -.22 * low,
        "Lift": tension * raised - .36 * low,
        "Frown": 2 * (raised - low),
        "Knit": low - raised,
    }.items():
        fit.contrast["Art.Orbit" + muscle + side] += change


def skye_arch(u):
    """Skye's brow_map PCHIP in head units. Blender's Python has no SciPy."""
    knots = .87 + 4.97 * np.array([0, .15, .34, .51, .7, .81, .91, 1])
    height = np.array([149.95, 150.211, 150.42, 150.534, 150.56, 150.47, 150.325, 150.136])
    slope = np.array([.406912061, .273622790, .166900835, .046301329, 0, -.211416110, -.346281955, -.484485863])
    x = np.clip(u, knots[0], knots[-1])
    i = np.clip(np.searchsorted(knots, x) - 1, 0, len(knots) - 2)
    dx = knots[i + 1] - knots[i]
    t = (x - knots[i]) / dx
    return ((1 - t)**2 * ((1 + 2 * t) * height[i] + dx * t * slope[i])
            + t**2 * ((3 - 2 * t) * height[i + 1] + dx * (t - 1) * slope[i + 1]))


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _skye_brow_contrast(pack, fit):
    """Share a bounded 7 x 6 ridge response across all contractions on each side."""
    x, y, z = pack["rest"].T
    u = abs(x)
    region = pack["skin"] * ramp(.31, .97, u) * ramp(6.27, 5.17, u) * ramp(6., 7.55, z)
    region *= ramp(149.22, 149.80, y) * ramp(151.88, 151.36, y)
    ids = np.flatnonzero(region)
    h = y[ids] - skye_arch(u[ids])
    basis = np.float32(np.column_stack([
        region[ids] * np.exp(-((u[ids] - s) / .583)**2 - ((h - r) / .176)**2)
        for s in np.linspace(1., 5.14, 7) for r in (-.62, -.34, -.152, .06, .28, .54)
    ]))
    weights = {}
    with Path(__file__).with_name("skye_brow_contrast.csv").open(newline="") as source:
        rows = csv.reader(source)
        next(rows)
        for name, station, *values in rows:
            co = weights.setdefault(name, [])
            if len(co) != int(station) * 6 or len(values) != 6:
                raise ValueError(f"Bad brow station {name} {station}")
            co.extend(map(float, values))
    field = basis @ np.array(list(weights.values())).T
    for i, name in enumerate(weights):
        field[:, i] *= (x[ids] > 0) if name.endswith("Left") else (x[ids] < 0)
    field = .26 * np.tanh(field / .26)
    field *= np.minimum(1., .54 / np.maximum(abs(field).sum(axis=1), 1.e-5))[:, None]
    for name, change in zip(weights, field.T, strict=True):
        fit.contrast[name][ids] += change

    # The hair casts its own shadow. A second expression-driven shadow above
    # the arch reads as a detached patch, especially on a raised or smiling brow.
    h = y - skye_arch(u)
    forehead = pack["skin"] * ramp(.43, 1.35, u) * ramp(6.2, 4.05, u) * ramp(5.45, 7.5, z)
    forehead *= ramp(153., 152., y)
    arch = ramp(.8, 1.8, u) * ramp(4.64, 3.49, u)
    retain = 1 - forehead * ramp(.18, .44, h) * (.2 + .8 * arch)
    tail = ramp(1.37, 2.75, u) * ramp(5.5, 4.13, u)
    retain *= 1 - .21 * forehead * tail * ramp(.095, .358, h)
    for name, gain in fit.contrast.items():
        if name.startswith("Art.Orbit"):
            gain *= retain


def _skye_temples(pack, fit):
    """Keep the fringe shadow out of the skin, including when the brow moves."""

    x, y, z = pack["rest"].T
    cx, cy, _ = pack["eye_centers"][(x < 0).astype(int)].T
    u, h = abs(x) - abs(cx), y - cy
    outer = ramp(.705, 1.554, u) * ramp(.16, .927, h) * ramp(3.15, 2.32, h)
    above = ramp(0, .93, u) * ramp(1.66, 2.21, h) * ramp(3.12, 2.49, h)
    blend = .966 * np.maximum(outer, above) * ramp(5.7, 7.48, z) * pack["skin"]

    # A broad socket falloff and a narrow ridge. The hair geometry, not
    # the expression fit, casts any additional shadow at the outer ends.
    ridge = 1.62 + .17 * u - .124 * u**2
    shadow = .242 * np.exp(-((h - 1.10) / 1.25)**2) + .13 * np.exp(-((h - ridge) / .243)**2)
    span = ramp(.28, 1.64, u) * ramp(3.38, 2.02, u)
    gain = 1 - span * (shadow - .028 * np.clip(x, -1, 1))
    fit.neutral += blend[:, None] * (gain[:, None] - fit.neutral)
    # Feather the fitted shadow below the more occluded, screen-right tail.
    tail = (x > 0) * pack["skin"] * ramp(1.18, 1.93, u) * ramp(3.13, 2.12, u)
    tail *= ramp(5.7, 7.48, z) * ramp(-.9, .05, h) * ramp(1.23, .51, h)
    fit.neutral += .055 * tail[:, None]
    for key, field in fit.contrast.items():
        if key.startswith("Art.Orbit"):
            field *= 1 - blend

    # A scalar socket shadow over the baked brow washes out the surrounding skin.
    # Fit its RGB residual once in rest space, not in each expression or camera.
    skin = pack["skin"] * ramp(6.9, 8.4, z) * ramp(.32, .85, h) * ramp(2.76, 2.07, h)
    skin *= ramp(-3.1, -2.27, u) * ramp(3.3, 2.26, u)

    def band(center, offset, width, height):
        return np.exp(-((u - center) / width)**2 - ((h - ridge - offset) / height)**2)[:, None]

    correction = skin[:, None] * (
        band(1.95, 0, .84, 1.) * [.12, .05, -.08]
        + band(-1.6, -.18, .85, .85) * [.03, -.01, -.11]
        + band(0, .47, 1., .48) * [-.07, .01, .06]
        + band(0, -.05, 1.45, .27) * [0, .04, .03]
        + band(1.22, -.60, .94, .44) * [.05, .05, .04]
        + band(.4, -.4, .7, .30) * [-.05, -.01, 0]
        + band(-.74, -.47, 1.2, .43) * [.01, 0, -.03]
        - .07 * band(1.05, .30, .55, .70) * (x < 0)[:, None]
    )
    # Fade darkening before the shader's .55 floor; clipped channels lose
    # the local skin gradient. Brightening still lifts the shadow at the tip.
    correction *= np.where(correction < 0, ramp(.55, .88, fit.neutral), 1.)
    fit.neutral += correction
    # Warm the ridge without crushing the darker, moving fibres into the socket.
    fit.neutral += skin[:, None] * (
        .575 * band(0, .47, 1., .48) * [.07, -.01, -.06]
        + .14 * band(0, -.05, 1.45, .27) * [0, -.04, -.03]
        + .06 * band(-.03, .45, 1.33, .39) * [.134, .098, .064]
        + .2 * band(-.21, -.3, 1.7, .63) * [.060, .012, -.033]
    )
    _skye_brow_contrast(pack, fit)


@lru_cache(maxsize=2)
def _pigment(actor):
    """Shared and antisymmetric coefficients on a regular grid, not rendered pixels."""
    grids = {}
    with Path(__file__).with_name("skin_gain.csv").open(newline="") as source:
        for row in csv.DictReader(source):
            if row["actor"] == actor:
                index = row["symmetry"], int(row["u"]), int(row["v"])
                fields = grids.setdefault(row["field"], {})
                if index in fields:
                    raise ValueError(f"Duplicate skin coefficient: {actor} {row['field']} {index}")
                fields[index] = [float(row[k]) for k in "rgb"]
    return grids


def _gain_grid(weights, x, u, v, gate, span, levels, radii, asymmetry):
    """Evaluate on the neutral skin only. No frame, cue or viewing direction."""
    ids = np.flatnonzero(gate > 1e-4)
    result = np.zeros((len(x), 3))

    def weights_at(axis, centers, width):
        dist = (axis[ids, None] - centers) / width
        return np.exp(-dist**2)

    a, b = weights_at(u, span, radii[0]), weights_at(v, levels, radii[1])
    shape = (2, len(span), len(levels), 3)
    if len(weights) != shape[0] * shape[1] * shape[2]:
        raise ValueError("Incomplete skin coefficient grid")
    values = [weights[k, i, j] for k in ("even", "odd") for i in range(len(span)) for j in range(len(levels))]
    even, odd = np.asarray(values).reshape(shape)
    common = np.einsum("ni,nj,ijc->nc", a, b, even, optimize=True)
    skew = np.einsum("ni,nj,ijc->nc", a, b, odd, optimize=True)
    result[ids] = gate[ids, None] * (common + asymmetry * np.sign(x[ids, None]) * skew)
    return result


def _orbital_pigment(actor, pack):
    x, y, z = pack["rest"].T
    u = abs(x)
    arc = skye_arch(u) if actor == "skye" else 150.36 - .142 * (u - 3.3)**2
    gate = pack["skin"] * ramp(.38, 1.26, u) * ramp(5.77, 4.72, u) * ramp(146.15, 147.54, y)
    gate *= ramp(7.24, 8.2, z) * ramp(.37, .04, y - arc)
    if actor == "skye":
        # The outer tip already receives the fitted temple shadow and moving fibres.
        gate *= 1 - ramp(4.04, 4.7, u) * ramp(-.83, -.12, y - arc)
    gain = _gain_grid(_pigment(actor)["orbit"], x, u, y + .58 * (150.39 - arc), gate,
                      np.linspace(.95, 5.08, 13), np.linspace(147.44, 150.41, 12),
                      (.96 * 4.13 / 12, .96 * 2.97 / 11), .81)
    return .161 * gate[:, None] * np.tanh(gain / .161)


def _pinna_pigment(actor, pack):
    """Separate the outer helix from the recessed bowl in the ear's local axes."""
    x, y, z = pack["rest"].T
    u = abs(x)
    tangent, normal = .64 * (u - 7.4) - .77 * z, .77 * (u - 7.4) + .64 * z
    gate = pack["skin"] * ramp(5.23, 6.44, u) * ramp(3.88, 1.2, z)
    gate *= ramp(-1.93, -.68, normal) * ramp(142.11, 144.02, y) * ramp(151.48, 149.44, y)
    fields = _pigment(actor)
    helix = _gain_grid(fields["pinna"], x, .68 * (tangent + normal), y, gate,
                       np.linspace(-2.04, 1.62, 17), np.linspace(143.93, 149.65, 22),
                       (3.91 / 17, 6.1 / 22), .90)
    bowl = _gain_grid(fields["concha"], x, tangent, y, gate * .74 * (1 - ramp(-.37, .34, normal)),
                      np.linspace(-1.66, 1.75, 13), np.linspace(144.36, 149.61, 14),
                      (3.75 / 13, 5.84 / 14), .73)
    # Keep the cartilage warm in profile without baking white highlights
    # or orange contact shadows into the material.
    return np.clip(helix + bowl, -.35 * gate[:, None], .42 * gate[:, None])


def _facial_pigment(actor, pack):
    """A smooth complexion field and a tighter perioral one, excluding the orbits."""
    x, y, z = pack["rest"].T
    u = abs(x)
    fields = _pigment(actor)
    lip = pack["skin"] * ramp(146.34, 145.1, y) * ramp(138.7, 139.86, y)
    lip *= ramp(7.24, 9.25, z) * ramp(4.12, 3.16, u)
    orbit = ramp(146.68, 148., y) * ramp(151.63, 150.44, y) * ramp(.49, 1.32, u) * ramp(5.61, 4.79, u)
    cheek = pack["skin"] * ramp(4.25, 8., z) * ramp(153.33, 151.5, y) * ramp(137.78, 139.24, y)
    cheek *= (1 - orbit) * (1 - .9 * lip)
    fine = _gain_grid(fields["lips"], x, u, y, lip, np.linspace(0, 3.15, 9),
                      np.linspace(139.98, 145.02, 14), (.41, .376), .48)
    broad = _gain_grid(fields["cheek"], x, u, y, cheek, np.linspace(0, 6.29, 8),
                       np.linspace(138.95, 151.94, 14), (.94, 1.07), .64)
    return (.231 * lip[:, None] * np.tanh(fine / .231)
            + .16632 * cheek[:, None] * np.tanh(broad / .16632))


def apply_skin(pack, fit, actor):
    """Bake the fitted bands into the rig's existing bounded, mesh-bound gain."""
    if actor == "heartwing":
        for index, side in enumerate(("Left", "Right")):
            _roll(pack, fit, side, index)
    fields = {site: _bands(pack, site, actor) for site in ("Left", "Right", "Mouth")}
    with Path(__file__).with_name(f"{actor}_skin.csv").open(newline="") as source:
        rows = csv.reader(source)
        next(rows)
        for site, driver, band, *samples in rows:
            ids, basis = fields[site]
            response = basis[band] @ [float(v) for v in samples if v]
            if driver == "Base":
                fit.neutral[ids] += response[:, None]
            elif site != "Mouth":
                fit.contrast["Art.Orbit" + driver + site][ids] += response
            else:
                # Keep the perioral response independent of lid closure.
                if driver == "jawOpen":
                    channels = [driver]
                else:
                    channels = [driver + side for side in ("Left", "Right")]
                for key in channels:
                    if key not in fit.contrast:
                        fit.contrast[key] = np.zeros(len(pack["rest"]))
                    fit.contrast[key][ids] += response / len(channels)
    if actor == "skye":
        _skye_temples(pack, fit)
    fit.neutral += _orbital_pigment(actor, pack)
    fit.neutral += _pinna_pigment(actor, pack)
    fit.neutral += _facial_pigment(actor, pack)
