"""Local brow and eyelid correctives. MH.6 coordinates are in centimetres."""

import csv
from pathlib import Path

import numpy as np

from _internal.rodin_hair import _ramp as ramp
from eyelashes import RIMS, lid_quads, upper_sections, walk
from skin_fit import apply_skin


def _controls(side, actor):
    blink = "eyeBlink" + side
    wide = "eyeWide" + side
    down = "browDown" + side
    smile = ("mouthSmile" + side, "cheekSquint" + side, blink)
    yield "Rest", (blink,), "1-a"
    yield "Smile", smile, "a*(2-a)*(1-b)*(1-c)"
    yield "Grin", smile, "a*b*(2-a*b)*(1-c)"
    yield "Blink", (blink,), "a"
    yield "Wide", (wide, blink), "a*(2-a)*(1-b)"
    if actor == "skye":
        # Signed cubic through the fitted mid-open arch. No threshold at half travel.
        yield "WideArc", (blink, wide), "(1-a)*b*(b-.49248)*(1.911-0.8*b)"
    yield "Lift", ("browInnerUp", wide, blink), "a*(2-a)*(1-b)**2*(1-c)"
    yield "Frown", (down, blink), "a*(2-a)*(1-b)"
    yield "Down", ("eyeLookDown" + side, blink), "a*(2-a)*(1-b)"
    # Ease out a strong joint contraction before it can pull the canthus
    # through the lid. Unit response and zero slope at and above a*b=.42.
    yield "Knit", (down, "eyeSquint" + side, blink), (
        "(min(.42,a*b)-max(0,min(.42,a*b)-.28)**2/.28)/.35*(1-c)"
    )


# Each pair gives the lid margin and the extra crease return in millimetres
# at the 19 lash sections, tear duct to temple, anatomical left then right.
_SKYE_LID_ARCS = (
    (
        (-0.1, -0.17, -0.04, 0.01, -0.06, 0.06, 0.22, 0.23, 0.05, -0.2,
         -0.32, -0.21, 0.08, 0.31, 0.34, 0.28, 0.13, 0.09, -0.02),
        (0, -0.03, 0.05, -0.02, -0.02, 0, 0.01, 0.02, 0.04, -0.01,
         -0.05, -0.05, -0.01, 0.03, 0.01, 0, 0, 0, 0),
    ),
    (
        (-0.2, -0.43, -0.44, -0.36, -0.31, -0.07, 0.15, 0.17, -0.05, -0.33,
         -0.46, -0.27, 0.15, 0.56, 0.74, 0.63, 0.27, -0.05, -0.2),
        (0, -0.03, 0.02, -0.02, -0.01, 0.04, 0.07, 0.07, 0.07, -0.02,
         -0.12, -0.14, -0.05, 0.02, 0.06, 0, 0, 0, 0),
    ),
)


def _skye_lid_fields(pack, index, side):
    """Carry the corrected arch through the thickness of the deforming lid."""
    rest = pack["rest"]
    quads = lid_quads(pack["faces"][pack["material"] == 0])
    sections = upper_sections(quads, rest, RIMS[side][0])
    inside = [walk(quads, row[1], row[0], 7)[:1:-1] for row in sections]
    path = np.column_stack((inside, sections))
    # Fade into the inner wall behind the lashes and out through the fold.
    margin, crease = np.asarray(_SKYE_LID_ARCS[index])[:, :, None]
    rim = [0.11, 0.47, 0.78, 0.95, 1, 1, 1, 1, 0.99, 0.98, 0.96, 0.95, 0.94, 0.94, 0.9, 0.79, 0.53, 0.23, 0]
    fold = [0, 0, 0, 0, 0, 0, 0.02, 0.08, 0.18, 0.4, 0.65, 0.9, 1, 1, 0.93, 0.68, 0.43, 0.19, 0]
    h = rest[path, 1] - pack["eye_centers"][index, 1]

    def surface(mm):
        delta = np.zeros_like(rest)
        delta[path, 1] = mm / 10
        delta[path, 2] = -0.78 * h * delta[path, 1]
        return delta

    lid = {"Wide": surface(margin * rim + crease * fold)}
    if side == "Right":
        # Relax the temporal crease at full extension, without lifting the lash roots.
        release = -0.38 * np.exp(-0.5 * ((np.arange(len(path)) - 10.3) / 1.45) ** 2)
        lid["WideArc"] = surface(release[:, None] * fold)
    return lid


def _orbit_relief(pack, index, actor):
    """Arc the lower margin over the fixed globe; soften the motion near either corner."""
    x, y, z = pack["rest"].T
    cx, cy, _ = pack["eye_centers"][index]
    sign = 1 if index == 0 else -1
    t, h = sign * (x - cx), y - cy
    band = pack["skin"] * ramp(7.9, 8.7, z) * ramp(-.23, -.50, h)
    band *= ramp(-1.55, -.76, h) * ramp(1.35, .78, abs(t))

    # Centre and radius in cm, displacement and slope in mm. Taper
    # before the corners so moving the low point does not widen the eye.
    if actor == "heartwing":
        # Blend the nasal and temporal slopes separately. On a deep squint
        # the resting arc recedes instead of adding to the cheek raise.
        fields = (
            {
                "Rest": ((-0.25, 0.12, 0.97, 0.6), (0.52, 0.155, 0.13, 0.39)),
                "Smile": ((-0.25, -0.12, -0.97, 0.6), (0.53, -0.224, -0.06, 0.38)),
                "Lift": ((-0.25, -0.144, -1.164, 0.6), (0.53, -0.25, -0.06, 0.38)),
                "Wide": ((-0.25, -0.1308, -0.97, 0.6), (0.52, -0.17, 0, 0.39)),
                "Frown": ((-0.65, -1.64, 0.15, 0.425), (-0.18, 1.31, -2.25, 0.425), (0.5, -0.31, 0.02, 0.4)),
                "Knit": ((-0.61, 0.94, 0.53, 0.39), (-0.07, -0.57, 1.32, 0.45), (0.52, 0.18, 0.04, 0.42)),
                "Grin": ((-0.25, -0.0342, -0.27645, 0.6),),
            },
            {
                "Rest": ((-0.145, 0.145, 0.3, 0.5),),
                "Lift": ((-0.31, -0.13, 0.22, 0.67),),
                "Smile": ((-0.03, -0.054, -0.405, 0.52),),
                "Wide": ((-0.03, -0.043, -0.323, 0.52),),
                "Grin": ((-0.13, 0, -0.16, 0.56),),
                "Frown": ((-0.02, -0.04, -0.37, 0.57),),
            },
        )[index]
    else:
        fields = (
            {
                "Wide": ((0.24, 0.42, 0.33, 0.62),),
                "Lift": ((-0.24, 0.13, -0.2, 0.48),),
            },
            {
                "Rest": ((-0.52, -0.17, 0.17, 0.55),),
                "Wide": ((0.22, 0.28, 0.3, 0.66),),
                "Frown": ((0.08, 0.2, 1.9, 0.65),),
                "Lift": ((0.45, 0.25, 0.13, 0.56),),
                "Grin": ((-0.56, 0.2, -0.15, 0.55),),
            },
        )[index]
    result = {}
    for muscle, terms in fields.items():
        dy = np.zeros_like(h)
        for center, drop, slope, radius in terms:
            u = (t - center) / radius
            dy -= 0.1 * (drop + slope * u) * band * np.exp(-u * u)
        result[muscle] = np.column_stack((np.zeros_like(dy), dy, -0.72 * h * dy))
    if actor == "heartwing":
        return result

    # Raise the arch inside the tail. Include the resting adjustment in
    # the blink, but let brow lift and a full smile reshape it independently.
    center, rise, tail, inward, radius = (
        (0.94, 0.44, 0.51, 0.06, 0.48),
        (0.81, 0.395, 0.59, 0.12, 0.5),
    )[index]
    weights = {
        "Rest": (0.25, 1),
        "Wide": (0.21, -1.47),
        "Frown": (0.76, 0.17),
        "Lift": (-0.4, -1.17),
        "Grin": (0.56, -1.57),
        "Smile": (0.96, 0.19),
        "Knit": (-0.07, -0.33),
        "Blink": (0.63, 0.68),
    }
    mask = pack["skin"] * ramp(6.2, 8.4, z) * ramp(3.2, 2., h) * ramp(.62, 1.24, h) * ramp(2.6, 1.86, t)
    dx = -sign * inward * np.exp(-((t - center - .46) / 1.05)**2)
    dy = rise * np.exp(-((t - center) / radius)**2) - tail * np.exp(-((t - center - .77) / .58)**2)
    arch = 0.1 * mask[:, None] * np.column_stack((dx, dy, np.zeros_like(dx)))
    for muscle, gains in weights.items():
        result[muscle] = result.get(muscle, 0) + gains[index] * arch
    return result


def _fields(pack, index, actor):
    sign = 1 if index == 0 else -1
    x, y, z = pack["rest"].T
    cx, cy, _ = pack["eye_centers"][index]
    t, h = sign * (x - cx), y - cy
    zero = np.zeros_like(x)

    def bell(center, width):
        return np.exp(-(((t - center) / width) ** 2))

    def oval(tx, ty, sx, sy):
        return bell(tx, sx) * np.exp(-(((h - ty) / sy) ** 2))

    def vector(dx=0, dy=0, dz=0):
        return np.column_stack((zero + dx, zero + dy, zero + dz))

    def arc(dy, dx=0):
        # Tangent motion on a curved lid, independent of the rigid eyeball.
        return vector(dx, dy, 0.72 * (-h * dy - 0.76 * sign * t * dx))

    skin = pack["skin"] * ramp(0.16, 1.12, sign * x) * ramp(5.82, 8.6, z) * ramp(6.81, 5.58, sign * x)
    rim = skin * ramp(1.48, 0.6, abs(h)) * ramp(-1.92, -1.16, t) * ramp(2.0, 1.18, t)
    upper = rim * ramp(-0.16, 0.22, h) * ramp(1.04, 0.49, h)
    lower = rim * ramp(-0.11, -0.38, h)
    brow = skin * ramp(0.50, 1.11, h) * ramp(3.32, 2.05, h)
    inner, outer = bell(-1.27, 0.92), bell(1.39, 0.91)
    shape = {
        "rim_inner": arc(0.075 * rim * inner),
        "rim_middle": arc(0.061 * rim * bell(0, 0.96)),
        "rim_outer": arc(0.095 * rim * outer),
        "canthus": arc(0, sign * 0.084 * rim * (outer - inner)),
        "shift": arc(0, sign * 0.075 * rim),
        "dome": arc(0.070 * upper * bell(0, 1.1)),
        "tilt": arc(0.089 * upper * (bell(0.63, 0.68) - bell(-0.64, 0.65))),
        "lower": arc(0.083 * lower * bell(0, 1.02)),
        "lower_tilt": arc(0.083 * lower * (bell(0.74, 0.72) - bell(-0.71, 0.71))),
        "brow_inner": vector(dy=0.135 * brow * bell(-1.44, 1.02)),
        "brow_middle": vector(dy=0.129 * brow * bell(0.08, 1.22)),
        "brow_outer": vector(dy=0.156 * brow * bell(1.68, 1.07)),
        "tail": vector(dx=sign * 0.177 * brow * bell(1.28, 1.22)),
        "root": vector(dx=sign * 0.156 * brow * bell(-1.47, 0.96)),
        "arch": vector(dz=0.089 * brow * bell(0.15, 1.93)),
        "roll": vector(dz=0.076 * skin * oval(0, -1.10, 1.12, 0.35)),
    }
    arch = np.exp(-(((h - 1.64 - 0.13 * t + 0.10 * t * t) / 0.355) ** 2))
    crease = h - 0.55 + 0.15 * t * t - 0.099 * t
    tone = {
        "corner": oval(-1.42, 0.13, 0.75, 0.78),
        "socket": oval(0.06, 0.90, 1.61, 0.64),
        "upper": np.exp(-((crease / 0.24) ** 2)) * bell(0, 1.24),
        "wing": oval(1.44, 0.12, 0.75, 0.62),
        "cheek": oval(0.12, -0.8, 1.48, 0.64),
        "margin": np.exp(-(((h + 0.63 - 0.15 * t * t) / 0.20) ** 2)) * bell(0, 1.31),
        "fold": np.exp(-(((h + 1.23 - 0.18 * t * t) / 0.21) ** 2)) * bell(0, 1.34),
        "head": arch * bell(-1.44, 0.89),
        "crest": arch * bell(0, 1.26),
        "tip": arch * bell(1.46, 1.10),
        "temple": oval(1.83, 1.60, 0.76, 0.87),
        "bridge": oval(-1.28, 1.53, 1.17, 0.74),
        "forehead": oval(0.12, 2.14, 1.81, 0.61),
    }
    cover = 0.33 * skin * ramp(3.56, 2.39, h) * ramp(-2.37, -1.4, h)
    # The cheek compresses against the lower lid in a deep smile. Raise
    # the cushion and ease into a narrower contact below it.
    d = h + 1.61 - 0.21 * t * t
    span = skin * np.exp(-(((t - 0.06) / 1.18) ** 4))
    cushion = span * np.exp(-(((d - 0.39) / 0.40) ** 2))
    contact = span * np.exp(-((d / 0.24) ** 2))
    # Medial compression shifts the lowest part of the roll toward the
    # temple. Keep this on the cheek, clear of the mobile rim and globe.
    heart = actor == "heartwing"
    level = (0.057, 0.070)[index] if heart else (-0.045, -0.100)[index]
    tilt = (0.334, 0.355)[index] if heart else (0.405, 0.350)[index]
    arc_depth, width = (1.60, 0.65) if heart else (1.50, 0.79)
    weight = skin * np.exp(-(((t - 0.04) / 1.39) ** 4)) * ramp(-0.44, -1.05, h)
    weight *= np.exp(-((h + arc_depth - 0.18 * t * t) / width) ** 2)
    curvature = 0.09 if heart else (0.102, 0.087)[index]
    lift = {"Grin": weight * (level - tilt * t + curvature * t * t)}
    if actor == "skye":
        lift["Wide"] = weight * ((-0.05032, -0.05328)[index] - (-0.0147, 0.10535)[index] * t)
    return shape, {name: v * cover for name, v in tone.items()}, cushion, contact, lift


class OrbitFit:
    """Generate live responses from compact, character-specific muscle gains."""

    def __init__(self, pack, actor):
        with Path(__file__).with_name("orbit_fit.csv").open(newline="") as f:
            gains = {(r["side"], r["muscle"]): r for r in csv.DictReader(f) if r["actor"] == actor}
        self.keys = []
        self.neutral = np.ones_like(pack["rest"])
        self.contrast = {}
        for index, side in enumerate(("Left", "Right")):
            shape, tone, cushion, contact, lift = _fields(pack, index, actor)
            lid = _skye_lid_fields(pack, index, side) if actor == "skye" else {}
            relief = _orbit_relief(pack, index, actor)
            for muscle, channels, expression in _controls(side, actor):
                row = gains[side, muscle]
                name = "Art.Orbit" + muscle + side
                delta = sum(float(row[k]) * field for k, field in shape.items())
                shade = sum(float(row[k]) * field for k, field in tone.items())
                if muscle in lid:
                    delta += lid[muscle]
                if muscle in relief:
                    delta += relief[muscle]
                if muscle in lift:
                    delta[:, 1] += lift[muscle]
                    delta[:, 2] += 0.12 * lift[muscle]
                if muscle == "Grin":
                    delta[:, 2] += (1.32 if actor == "heartwing" else 0.77) * (0.066 * cushion - 0.035 * contact)
                    if actor == "heartwing":
                        shade += 0.135 * cushion - 0.385 * contact
                elif muscle == "Wide" and actor == "skye":
                    shade += (0.0203, 0.0174)[index] * cushion - (0.0594, 0.033)[index] * contact
                self.keys.append((name, channels, expression, delta))
                if muscle == "Rest":
                    # Hue is fixed to the neutral skin. Contraction changes
                    # only local contrast, never the colour of the eyeball.
                    mask = sum(field for k, field in tone.items() if k not in ("corner", "upper", "margin"))
                    hue = float(row["cool"]) * np.array([-0.7, 0.1, 1])
                    hue += float(row["green"]) * np.array([-0.3, 0.68, -0.3])
                    self.neutral += shade[:, None] + mask[:, None] * hue
                elif np.any(shade):
                    self.contrast[name] = shade
        apply_skin(pack, self, actor)
