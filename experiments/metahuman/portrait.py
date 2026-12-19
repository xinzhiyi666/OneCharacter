"""Low-dimensional, view-independent tint fields for the two portrait rigs."""

import csv
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage

from ear_fit import local_axes, smooth
from skin_fit import skye_arch


@lru_cache(maxsize=2)
def _colors(actor):
    fields = {}
    with Path(__file__).with_name("portrait_rgb.csv").open(newline="") as source:
        for row in csv.DictReader(source):
            if row["actor"] != actor:
                continue
            label = row["field"]
            w, h = {"ear_coarse": (6, 8), "ear_fine": (9, 11), "ear_relief": (9, 11), "brow": (9, 7)}[label]
            slot = (int(row["symmetry"] == "odd") * w + int(row["u"])) * h + int(row["v"])
            samples = fields.setdefault(label, [])
            if slot != len(samples):
                raise ValueError(f"Unordered portrait field: {label} {slot}")
            samples.append([float(row[k]) for k in "rgb"])
    return {k: np.array(v) for k, v in fields.items()}


def _basis(x, u, v, gate, spans, levels, width, height, skew):
    """Symmetric pigment first, then a smaller left-right difference."""
    fields = np.column_stack([
        np.float32(gate * np.exp(-((u - p) / width)**2 - ((v - h) / height)**2))
        for p in spans for h in levels
    ])
    return np.column_stack((fields, fields * np.float32(skew * np.sign(x))[:, None]))


def brow_detail(fibres):
    """Sample once per bake. Grain and fine fibres stay attached to the same UVs."""
    noise = np.random.default_rng(816).normal(size=(608, 1920)).astype("f")
    fine = cv2.GaussianBlur(noise, (0, 0), .69) * 2.5
    broad = cv2.GaussianBlur(noise, (0, 0), 2.4) * 7.5
    return .48 * broad + .52 * fine, fibres, cv2.GaussianBlur(fibres, (0, 0), 5.8)


def brow_envelope(x, y):
    """Taper detached tips on the fringe side without trimming the brow tail."""
    u = abs(x)
    outer = smooth(1.93, 3.12, u) * smooth(5.5, 4.13, u) * smooth(-.31, 1.56, x)
    return 1 - .81 * outer * smooth(.205, .331, y - skye_arch(u))


def skye_brow(rgb, bx, by, bz, opacity, detail):
    active = (by > 149.4) & (by < 153.) & (bz > 5.1) & (abs(bx) < 6.)
    if not active.any():
        return
    x, y, z = bx[active], by[active], bz[active]
    u = abs(x)
    h = y - skye_arch(u)
    support = (smooth(.38, 1.20, u) * smooth(6., 5.11, u) * smooth(5.3, 7.5, z)
               * smooth(149.4, 149.72, y) * smooth(151.66, 151.1, y))
    basis = _basis(x, u, h, support, np.linspace(1.03, 5.2, 9),
                   (-.65, -.37, -.218, -.06, .09, .3, .53), .51, .183, .61)
    gap = (np.exp(-(h / .53)**2) * smooth(.72, 1.36, u) * smooth(5.95, 4.68, u)
           * smooth(5.6, 7.12, z) * smooth(149.4, 149.7, y))
    rgb[active] += .006 * gap[:, None] * [1., -.15, -1.] + basis @ _colors("skye")["brow"]

    # Preserve the natural skin between dark hairs. Keep the raised brow
    # distinct from the shallow crease on its forehead side.
    ink = opacity[active]
    band = (smooth(149.4, 149.74, y) * smooth(152.94, 152.32, y) * smooth(.32, 1.42, u)
            * smooth(6., 4.11, u) * smooth(5.45, 7.6, z))
    inner = np.exp(-((u - 3.08) / 1.03)**2)
    ridge = np.exp(-((h - .55) / .41)**2) * inner * band * smooth(.52, .04, ink)
    rgb[active] += .75 * ridge[:, None] * [.009, -.001, -.011]
    rgb[active] += .83 * (smooth(149.7, 150.56, y) * band * inner)[:, None] * (
        np.exp(-((h - .64) / .22)**2)[:, None] * [.020, .017, .013]
        - np.exp(-((h - .32) / .147)**2)[:, None] * [.006, .002, .003]
    )
    outer = (x > 0) * np.exp(-((u - 3.24) / .99)**2 - ((h - 1.6) / .69)**2)
    rgb[active] += (.69 * band * outer)[:, None] * [.032, .024, .012]
    lower = np.exp(-((h + .34) / .37)**2) * smooth(.5, .03, ink)
    rgb[active] += (.16 * band * lower)[:, None] * [.019, .006, .001]
    grain, fibres, blurred = (ndimage.map_coordinates(img, ((y - 149.2) * 160, (x + 6) * 160), order=1)
                               for img in detail)
    rgb[active] += (.34 * band * grain * smooth(.85, .07, ink))[:, None] * [.023, .017, .014]
    rgb[active] += (.10 * band * (blurred - fibres))[:, None] * [.266, .208, .185]


def _folds(actor, x, y, z, a, b):
    # Recesses and the helix use an ear-local coordinate frame rather
    # than an image-space shadow or a second texture on top of the head.
    u = abs(x)
    band = (smooth(5.97, 6.6, u) * smooth(-1.48, -.58, b) * smooth(2.56, 1.42, z)
            * smooth(143.36, 144.52, y) * smooth(151.41, 149.63, y))

    def oval(v, t, r, s):
        return np.exp(-((a - v) / r)**2 - ((y - t) / s)**2)

    helix = np.sqrt(((a - .25) / 1.36)**2 + ((y - 147.88) / 1.48)**2)
    arc = smooth(146.44, 148.17, y) * smooth(-.93, .13, a)
    edge = (np.exp(-((helix - 1.05) / .115)**2) - .84 * np.exp(-((helix - .787) / .198)**2)) * arc
    axis = y - 146.03 - .075 * a - .31 * (a - .02)**2
    fold = smooth(-.82, -.32, a) * smooth(.97, .61, a)
    fold *= np.exp(-(axis / .135)**2) - .44 * np.exp(-((axis + .219) / .14)**2)
    tragus = oval(-.57, 145.88, .269, .17) - .57 * oval(-.99, 146, .226, .234)
    upper = oval(.38, 148.61, 1.13, .59)
    lobe = oval(-.86, 144.93, .71, .58)
    core = (.074 * edge + .039 * oval(.62, 147.08, .218, .89) + .073 * fold + .05 * tragus
            + .045 * oval(.68, 145.87, .44, .28) - .063 * oval(-.30, 147.05, .74, 1.15) - .046 * upper)
    if actor == "skye":
        gain = -.126 * 1.01 - .045 * upper + .041 * lobe - .015 * (x > 0) + .85 * core
        color = gain[:, None] * [1., .935, 1.07] + [.012, .005, -.003]
    else:
        gain = -.019 * .72 + .074 * (x > 0) + .035 * lobe - .065 * upper - .019 * (x <= 0) + .79 * core
        color = gain[:, None] * [1.07, .96, .91] + [.010, .002, -.001]
    return band[:, None] * color


def ear_color(actor, rgb, points):
    x, y, z = points.T
    active = (abs(x) > 5.45) & (y > 142.86) & (y < 151.44) & (z < 3.45)
    if not active.any():
        return
    x, y, z = points[active].T
    a, b = local_axes(abs(x), z)
    mask = (smooth(5.94, 6.57, abs(x)) * smooth(2.54, 1.07, z) * smooth(-1.57, -.59, b)
            * smooth(143.1, 144.46, y) * smooth(151.11, 149.72, y))
    skew = .31 if actor == "skye" else .54
    coarse = _basis(x, a, y, mask, np.linspace(-1.34, 1.66, 6), np.linspace(144.72, 149.45, 8), .59, .72, skew)
    fine = _basis(x, a, y, mask, np.linspace(-1.5, 1.62, 9), np.linspace(144.64, 149.45, 11), .453, .487, skew)
    weights = _colors(actor)

    def srgb8(values):
        # Residuals were fitted between successive quantized albedo bakes.
        return np.clip(np.rint(255 * values), 0, 255) / 255.

    base = srgb8(rgb[active] + _folds(actor, x, y, z, a, b))
    diffuse = srgb8(base + np.clip(coarse @ weights["ear_coarse"], -.143, .148))
    detail = srgb8(base + np.clip(fine @ weights["ear_fine"], -.143, .148))
    limit = .096 if actor == "skye" else .109
    rgb[active] = srgb8(.69 * detail + .31 * diffuse) + limit * np.tanh((fine @ weights["ear_relief"]) / limit)
