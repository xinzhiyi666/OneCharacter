"""Continuous skin colour responses on the neutral head, in MH.6 centimetres."""

import csv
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


def _skye_temples(pack, fit):
    """Keep the fringe shadow out of the skin, including when the brow moves."""
    def ramp(a, b, x):
        t = np.clip((x - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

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
