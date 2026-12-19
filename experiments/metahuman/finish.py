"""Shared expression finishing controls; no per-character expression targets."""

import numpy as np

from _internal.rodin_hair import _ramp
from eyelashes import RIMS, lid_quads, upper_sections


class HeadRegions:
    """Neutral-space masks shared by the two fitted heads, in MH.6 centimetres."""

    def __init__(self, pack):
        self.rest = pack["rest"]
        self.x, self.y, self.z = self.rest.T
        self.u = abs(self.x)
        self.skin = pack["skin"]
        self.front = self.skin * _ramp(6.8, 9.26, self.z)
        self.jaw = pack["delta"][list(pack["names"]).index("jawOpen")]
        teeth = pack["material"] == 1
        top = pack["uv"].mean(axis=1)[:, 1] > 0.8
        self.upper = np.unique(pack["faces"][teeth & top])
        self.lower = np.unique(pack["faces"][teeth & ~top])
        y, z, u = self.y, self.z, self.u
        self.ramus = self.skin * _ramp(-0.7, 2.7, z) * _ramp(137.4, 139.6, y) * _ramp(149, 146.12, y)
        self.chin = self.skin * _ramp(141.24, 139.14, y) * _ramp(137, 138.63, y) * _ramp(0.65, 7, z)
        self.lip = self.skin * _ramp(8.1, 10, z) * _ramp(3.8, 2.55, u) * _ramp(144.9, 143.36, y) * _ramp(140.25, 141.87, y)
        self.span = self.skin * _ramp(6.4, 9.5, z) * _ramp(3.85, 2.31, u) * _ramp(145, 143.43, y) * _ramp(139.8, 141.28, y)
        self.width = self.span * _ramp(0, 2.27, u)
        self.corner = self.oval(2.1, 142.38, 0.47, 0.58)

    def oval(self, cx, cy, width, height):
        return np.exp(-((self.u - cx) / width) ** 2 - ((self.y - cy) / height) ** 2) * self.front


def _lid_keys(rest, eye_ids, actor, side, sign, center):
    """Deform the lid margins around a rigid globe in the fitted head's centimetres."""
    # Carry both margins and their lashes together as the lower lid
    # rises to meet the upper one. The eyeball itself stays on its pivot.
    x, y, z = rest.T
    orbit = _ramp(2.34, 1.36, abs(sign * x - 3.1)) * _ramp(6.6, 8.25, z)
    orbit *= _ramp(1.65, 0.60, abs(y - 149.0))
    orbit[eye_ids] = 0
    # The lower margin rounds below the iris, then rises towards the
    # tear duct. As the cheek lifts, bring it up before the full grin.
    lateral = sign * (x - center[0])
    lower = orbit * _ramp(-0.12, -0.48, y - center[1])
    lower *= np.exp(-((y - center[1] + 0.65) / 0.53) ** 2)
    arc = np.zeros_like(rest)
    rim = np.exp(-((lateral + 0.10) / 0.66) ** 2)
    medial = np.exp(-((lateral + 0.97) / 0.49) ** 2)
    outer_rim = np.exp(-((lateral - 1.03) / 0.58) ** 2)
    dip = 0.026 if actor == "heartwing" else 0.043
    heart = actor == "heartwing"
    arc[:, 1] = lower * ((0.057 if heart else 0.035) * medial + 0.044 * outer_rim - dip * rim)
    # Flatter upper arc, tapering into the outer corner. Carry the lash
    # roots with the same skin and release this correction as the eye shuts.
    upper = orbit * _ramp(-0.14, 0.18, y - center[1]) * _ramp(1.13, 0.46, y - center[1])
    arc[:, 1] -= upper * ((0.033 if heart else 0.040) * rim + (0.024 if heart else 0.029) * outer_rim)
    arc[:, 2] = upper * (0.024 * rim + 0.016 * outer_rim)
    # Tuck the medial end of the upper margin over the tear duct.
    hood = _ramp(-0.63, -0.26, y - center[1]) * _ramp(0.95, 0.11, y - center[1])
    hood *= orbit * np.exp(-((lateral + 1.26) / 0.57) ** 2)
    arc[:, 1] -= (0.039 if heart else 0.056) * hood
    arc[:, 0] = -sign * 0.021 * hood
    arc[:, 2] += 0.034 * (hood + medial * lower)
    yield "Art.LowerCurve" + side, ("eyeBlink" + side, "cheekSquint" + side), "(1-a)*(1-b)", arc
    # Limit scleral show in wide eyes, particularly at the inner corner.
    upper_lid = orbit * _ramp(-0.20, 0.25, y - center[1])
    wide = np.zeros_like(rest)
    lower_arc = 0.036 * rim if heart else -0.186 * np.exp(-(lateral / 1.24) ** 2)
    wide[:, 1] = lower * (lower_arc - 0.063 * medial)
    cap = upper_lid * np.exp(-(lateral / 0.85) ** 2)
    if not heart:
        # Expose sclera below, not just above. Descend along the sphere
        # and taper at the nasal bridge so the inner corner stays attached.
        wide[:, 1] -= orbit * _ramp(1.27, 0.28, y - center[1]) * (0.227 + 0.201 * outer_rim - 0.039 * medial)
        # The temporal apex rises before the canthus. Roll the outer lid
        # over the globe without lifting the tip or straightening the tail.
        arch = np.exp(-((lateral - 0.88) / 0.65) ** 2)
        outer_lid = orbit * _ramp(-0.26, 0.14, y - center[1])
        wide[:, 1] += 0.188 * outer_lid * arch - 0.037 * upper_lid * medial
        wide[:, 1] -= lower * 0.077 * arch
    wide[:, 2] = wide[:, 1] * (center[1] - y) * 0.78 + 0.042 * cap
    wide[:, 1] -= (0.119 if heart else 0.175) * cap
    yield "Art.WideRim" + side, ("eyeBlink" + side, "eyeWide" + side), "(1-a)*b", wide
    smile = np.zeros_like(rest)
    smile[:, 1] = lower * np.exp(-(lateral / 0.98) ** 2)
    smile[:, 2] = smile[:, 1] * 0.42
    lift = ".108" if actor == "heartwing" else ".285"
    yield (
        "Art.SmileLid" + side,
        ("eyeBlink" + side, "cheekSquint" + side, "mouthSmile" + side),
        f"{lift}*b*c*(1-b)**3*4*(1-a)",
        smile,
    )
    if heart:
        # Cheek lift and squint otherwise add up to an unintended blink.
        # Ease in only on a deep grin, with a bounded lift over the globe.
        # The left margin needs earlier clearance; both lifts reach
        # about 3 mm at the authored laugh peak without changing gaze.
        lift, knee = (0.41, 0.0033) if sign > 0 else (0.50, 0.01)
        clearance = np.zeros_like(rest)
        clearance[:, 1] = lift * upper * np.exp(-(lateral / 0.98) ** 2)
        clearance[:, 2] = 0.4 * (center[1] - y) * clearance[:, 1]
        yield (
            "Art.GrinClearance" + side,
            ("eyeBlink" + side, "cheekSquint" + side, "mouthSmile" + side, "eyeSquint" + side),
            f"(1-a)*(b*c*d)**3/({knee}+(b*c*d)**3)",
            clearance,
        )
    # Let the inner lid track an inner brow raise. Flatten the upper
    # arc on concentration without pulling up the outer canthus.
    tension = np.zeros_like(rest)
    follow = 0.62 if actor == "heartwing" else 1.0
    tension[:, 1] = follow * upper_lid * np.exp(-((lateral + 0.40) / 0.83) ** 2)
    tension[:, 2] = -0.12 * tension[:, 1]
    yield (
        "Art.InnerLid" + side,
        ("eyeBlink" + side, "eyeWide" + side, "browInnerUp", "browDown" + side),
        "(1-a)*(1-b)*(.223*c+.07*d)" if heart else "(1-a)*(1-b)*(.105*c+.069*d)",
        tension,
    )
    # The orbicularis lifts the outer corner as the eyebrows knit. Keep the
    # skin tangent to the globe; avoid dragging the inner brow down with it.
    squint = np.zeros_like(rest)
    sweep = _ramp(-1.01, 1.44, lateral)
    squint[:, 1] = orbit * _ramp(0.97, 0.48, y - center[1]) * (
        0.143 + 0.024 * sweep if heart else 0.111 * sweep
    )
    squint[:, 2] = (center[1] - y) * squint[:, 1] * 0.74
    lift = "(1-a)*(1-(1-b)**3)*(1-.31*b)" if heart else "(1-a)*(1-(1-b)**3)"
    yield "Art.OuterLid" + side, ("eyeBlink" + side, "browDown" + side), lift, squint
    rise = np.zeros_like(rest)
    # In a relaxed blink the upper lid travels farther than the lower.
    # Keep the tear duct level and let the centre close below the iris.
    outer = _ramp(0.32, 1.55, lateral)
    inner = _ramp(-0.52, -1.48, lateral)
    level = -0.017 if heart else -0.109
    rise[:, 1] = (level + (0.082 if heart else 0.119) * outer + (0.15 - level) * inner) * orbit
    # Pinch up the centre of the lower lid into a laughing crescent.
    arched = np.zeros_like(rest)
    bell = np.exp(-((sign * x - 3.14) / 1.01) ** 2)
    arched[:, 1] = ((0.162 if heart else 0.185) * bell - (0.127 if heart else 0.106)) * orbit
    arched[:, 1] -= (0.039 if heart else -0.052) * upper
    yield (
        "Art.LidArch" + side,
        ("eyeBlink" + side, "cheekSquint" + side, "mouthSmile" + side),
        "b*c*(2-b*c)*(1-a)",
        arched,
    )
    # Round over the most anterior corneal point even when the iris
    # rotates underneath the lower lid. Mesh coordinates are in cm.
    rise[:, 2] = 0.107 * orbit
    yield (
        "Art.LidRise" + side,
        ("eyeBlink" + side, "cheekSquint" + side, "mouthSmile" + side),
        "a*a+.79*b*c*(1-a)",
        rise,
    )


def _skye_upper_lid(pack, rest, side, sign, center):
    """Move the apex independently of the opening, rolling over a rigid globe."""
    x, y, z = rest.T
    lateral, height = sign * (x - center[0]), y - center[1]
    mask = _ramp(-0.25, 0.13, height) * _ramp(1.25, 0.65, height) * _ramp(6.9, 8.34, z)
    mask *= _ramp(-1.21, -0.78, lateral) * _ramp(1.49, 1.10, lateral)
    mask[pack["eye_ids"]] = 0

    def roll(dy):
        diff = np.zeros_like(rest)
        diff[:, 1] = dy
        diff[:, 2] = -0.78 * height * dy
        return diff

    # The two fitted canthi sit at different heights. Trade height between
    # the medial and temporal arcs, leaving both endpoints pinned.
    blink, wide = "eyeBlink" + side, "eyeWide" + side
    muscles = ("mouthSmile" + side, "browDown" + side, "cheekSquint" + side)
    sweep = 0.067 * np.exp(-((lateral - 0.77) / 0.62) ** 2) - 0.060 * np.exp(-((lateral + 0.28) / 0.58) ** 2)
    level = np.exp(-((lateral - 0.10) / 1.02) ** 2)
    if sign > 0:
        shift = "1.10+1.50*b*(1-c)-1.19*c+d*(.10*f-.475)+e*(2.798*e-1.798)"
        widen, smile = 0.052, 0.1005
        lift = ".159*e*(1.55-1.5*e)+.28*c+.238*(d*f)**2*(2-d*f)"
    else:
        shift = ".55+.98*b*(1-c)+.43*c+d*(.925+.10*f)-e*(.108+1.012*e)"
        widen, smile = 0.0325, 0.0978
        lift = ".044+.065*e*(1.55-1.5*e)+.08*c+.108*(d*f)**2*(2-d*f)"
    yield (
        "Art.LidSweep" + side, (blink, "browInnerUp", wide, *muscles),
        f"(1-a)*({shift})/4", roll(4 * mask * sweep),
    )
    # The squared smile/cheek term clears the glint in a deep squint
    # without lifting the entire margin during a small smile.
    # A partial brow knit should not fold the upper rim onto the iris.
    # Fade the relief at full effort and as eyeWide takes over.
    yield (
        "Art.LidLevel" + side, (blink, "browInnerUp", "eyeLookDown" + side, *muscles, wide),
        f"(1-a)*({lift}-.009+.011*b+d*(.10*f-{smile})-.009*e+.20*e*(1-e)*(1-g))", roll(mask * level),
    )

    # The lower lid tightens as the cheek rises. Keep its edge on the
    # globe and let the original blink take over the last part of closure.
    front = _ramp(6.4, 8.55, z) * _ramp(0.08, 1.10, sign * x) * pack["skin"]
    lower = front * _ramp(-0.11, -0.36, height) * _ramp(-1.14, -0.60, height)
    lower *= np.exp(-((lateral - 0.04) / 1.01) ** 2)
    rest_level = "-.02" if sign > 0 else ".12"
    yield (
        "Art.LidLower" + side, (blink, wide, "browInnerUp", *muscles),
        f"(1-a)*({rest_level}+.77*b-.14*c-.22*d-.11*e-.48*f)", roll(0.16 * lower),
    )
    outside = np.exp(-((lateral - 1.31) / 0.49) ** 2 - (height / 0.54) ** 2)
    inside = np.exp(-((lateral + 1.13) / 0.37) ** 2 - ((height + 0.31) / 0.44) ** 2)
    yield (
        "Art.Canthus" + side, (blink, "cheekSquint" + side, wide, "browDown" + side),
        "(1-a)*(1-b)*(1-.4*c)*(1-.62*d)", roll(-front * (.040 * outside + .021 * inside)),
    )
    yield "Art.LidWiden" + side, (blink, wide), "(1-a)*b", roll(-widen * mask * level)

    # Follow the fold through the upper-lid loops, not across the iris.
    quads = lid_quads(pack["faces"][pack["material"] == 0])
    rows = upper_sections(quads, rest, RIMS[side][0])
    t = np.linspace(0, 1, len(rows))
    arch = np.exp(-((t - 0.42) / 0.31) ** 2) * _ramp(0, 0.17, t) * _ramp(1, 0.90, t)
    profile = np.array([0, .02, .065, .13, .27, .44, .64, .78, .84, .80, .69, .44, .16, 0])
    fold = np.zeros_like(x)
    fold[rows] = (arch * -0.034 * 2.3)[:, None] * profile
    yield "Art.LidPleat" + side, (blink, wide, "browInnerUp"), "(1-a)*(1-b)**2*(.65+1.65*c)/2.3", roll(fold)
    skew = 0.068 * (0.82 - 0.18 * sign) * (t - 0.49) * 3.5
    fold[rows] = (arch * skew)[:, None] * profile
    yield "Art.LidFoldSweep" + side, (blink, wide), "(1-a)*(1-b)", roll(fold)


def tongue_pose(pack, rest, controls):
    """Reference extension for the bend and the colour falloff towards the throat."""
    tongue = np.unique(pack["faces"][(pack["material"] == 2) & (pack["uv"].mean(1)[:, 0] < 0.45)])
    opened = 0.4 * controls["jawOpen"] + 0.96 * controls["Mid.jawOpen"]
    pose = rest + controls["tongueOut"] + opened + 0.4 * controls["Mix.jawOpen.tongueOut"]
    x, y, z = pose[tongue].T
    return tongue, x, y, z, np.clip((z - 9.70) / 1.95, 0, 1.1)


def _tongue_travel(head, ids, x, z, reach, heart):
    """Pass the incisors before the blade rolls down. The path also runs in reverse."""
    channel = ("tongueOut",)
    rest = head.rest
    low = _ramp(-0.26, -1.55, head.jaw[:, 1])
    inner = _ramp(6.85, 8.76, z) * _ramp(11.45, 9.75, z)
    lateral = _ramp(0.28, 1.74, abs(head.x[ids]))
    top = _ramp(142.19, 142.99, head.y[ids])
    narrow = np.zeros_like(rest)
    narrow[ids, 0] = -(0.45 if heart else 0.621) * inner * lateral * head.x[ids]
    yield "Art.TongueSides", channel, "a", narrow

    # At rest the transferred tip reaches into the lower teeth. Release
    # the setback smoothly over the first part of the extension.
    setback = np.zeros_like(rest)
    setback[ids, 2] = -(0.46 if heart else 1.07) * _ramp(5.4, 9.5, head.z[ids])
    seat_end, advance_end = (0.45, 0.38) if heart else (0.56, 0.48)
    t = f"min(1,a/{seat_end})"
    yield "Art.TongueSeat", channel, f"1-{t}**2*(3-2*{t})", setback

    flatten = np.zeros_like(rest)
    flatten[ids, 1] = -inner * (0.495 - 0.047 * lateral) * top
    yield "Art.TongueCompression", ("tongueOut", "jawOpen"), "a*(1-b)**3", flatten

    front = _ramp(8.12, 10.45, z)
    underside = _ramp(142.79, 142.12, head.y[ids]) * front
    center = head.span * _ramp(2.74, 1.35, head.u)
    opening = np.zeros_like(rest)
    opening[ids, 1] = front * (
        0.28 * (0.44 + 0.56 * reach) + 0.126 * underside - 0.58 * (head.y[ids] - 142.4) * front
    )
    opening[:, 1] += 0.21 * center * (0.4 - low)
    yield "Art.LipClearance", channel, "117.6*a*a*(1-a)**7", opening

    bridge = np.zeros_like(rest)
    bridge[ids, 2] = 1.29 * front * (0.57 + 0.43 * reach)
    # Delay the forward push until the tip can pass the upper incisors.
    t = f"min(1,a/{advance_end})"
    yield "Art.TongueAdvance", channel, f"4*a*(1-a)*{t}**2*(3-2*{t})", bridge

    roll = np.zeros_like(rest)
    roll[ids, 1] = 0.35 * underside * (1 - reach) - 0.21 * reach**2
    arch = _ramp(8.19, 10.32, z) * _ramp(11.62, 10.23, z) * _ramp(142.15, 142.65, head.y[ids])
    roll[ids, 1] -= (0.103 if heart else 0.17) * arch
    roll[:, 1] -= 0.19 * center * low
    yield "Art.TongueRoll", channel, "16*a*a*(1-a)**2", roll

    # Beyond the lip, flare the blade, give it a rounded transverse
    # section and taper to the tip. Keep the central groove shallow.
    pad = np.zeros_like(rest)
    d = reach
    blade = _ramp(10.43, 11.37, z)
    crest = _ramp(0.015, 0.20, d) * _ramp(0.85, 0.30, d)
    dome = np.exp(-((x / 1.29) ** 2))
    outside = _ramp(0.36, 1.32, abs(x))
    high = _ramp(141.86, 142.46, head.y[ids])
    pad[ids, 0] = x * (
        (0.227 if heart else 0.301) * _ramp(0.10, 0.36, d) * _ramp(0.93, 0.38, d)
        - (0.11 if heart else 0.159) * d**2
    )
    pad[ids, 1] = (
        0.41 * underside * (1 - d) + 0.234 * inner * _ramp(142.46, 141.84, head.y[ids])
        + crest * ((0.33 if heart else 0.26) * dome - 0.15 * outside)
        - (0.09 if heart else 0.15) * _ramp(0.53, 0.20, d) * _ramp(8.96, 9.38, z)
    )
    pad[ids, 2] = (
        (0.35 if heart else 0.435) * dome * crest
        + 0.21 * (0.46 + 0.54 * high) * dome * _ramp(0.34, 0.67, d)
        - 0.046 * np.exp(-((x / 0.118) ** 2)) * blade * _ramp(1.04, 0.78, d)
    )
    upper = (1 - low) * head.lip
    pad[:, 0] -= (0.02 if heart else 0.01) * head.width * np.sign(head.x)
    pad[:, 1] -= (0.14 if heart else 0.065) * _ramp(10.1, 10.86, head.z) * upper
    pad[:, 1] -= (0.04 if heart else 0.05) * head.corner
    if heart:
        pad[ids, 0] += 0.18 * x * blade * (1 - 0.62 * d**2)
        pad[ids, 1] += blade * (0.2 * x**2 - 0.53 * d**1.35)
        pad[ids, 1] += 0.18 * _ramp(9.6, 10.97, z) * _ramp(11.70, 10.03, z)
        pad[ids, 1] += 0.06 * _ramp(9.66, 10.65, z) * _ramp(11.39, 10.46, z) * (1 - 0.6 * x**2)
        pad[ids, 2] += 0.09 * _ramp(9.41, 11.04, z) * _ramp(11.93, 11.08, z)
    else:
        # Skye has a narrower inner cheek. Defer the flare until the
        # sides have passed the corners of her mouth.
        edge = _ramp(0.15, 1.18, abs(x))
        zone = _ramp(0.032, 0.232, d) * _ramp(0.72, 0.29, d)
        pad[ids, 0] += x * (0.217 * zone - 0.22 * _ramp(9.3, 10.11, z) * _ramp(11.19, 10.23, z))
        pad[ids, 1] += zone * (0.057 + 0.33 * edge) - 0.32 * blade * d**1.35
        pad[ids, 1] += 0.48 * _ramp(0.35, 1.35, abs(head.x[ids])) * _ramp(7.3, 8.38, z) * _ramp(10.14, 9.21, z)
        pad[ids, 2] += zone * (0.19 + 0.29 * edge)
        pad[:, 1] += 0.155 * head.lip * (0.5 - low) - 0.064 * upper * _ramp(10.50, 10.89, head.z)
    yield "Art.TonguePad", channel, "a*a", pad


def _open_smile(head, tongue, heart):
    """Roll the lips over the incisors and support the tongue behind them."""
    x, y, u, lip = head.x, head.y, head.u, head.lip
    corner = head.front * np.exp(-((u - 2.04) / 0.74)**2 - ((y - 142.33) / 0.79)**2)
    low = _ramp(142.40, 142.16, y)
    arc = np.exp(-((u - 1.23) / 0.64)**2)
    shape = np.zeros_like(head.rest)
    if heart:
        shape[:, 1] = lip * ((0.141 - 0.043 * arc) * low - (0.135 - 0.086 * arc) * (1 - low)) - 0.086 * corner
        shape[:, 2] = lip * (0.09 * low - 0.18) + 0.072 * corner
        shape[head.lower, 1:] = (0.054, 0.048)
    else:
        shape[:, 0] = -0.037 * np.sign(x) * corner + 0.020 * head.span
        shape[:, 1] = lip * (0.041 + (0.034 + 0.074 * arc) * low) - 0.086 * corner + 0.031 * x * head.span
        shape[:, 2] = -0.19 * lip - 0.129 * corner
        shape[head.lower, 1:] = (0.071, 0.172)

    # The two fitted arches leave different space behind the lower teeth.
    # Lift the sides and base first, keeping the root fixed.
    tx, _, tz = head.rest[tongue].T
    blade = _ramp(3.54, 7.85, tz)
    back = _ramp(8.44, 6.90, tz)
    side = _ramp(0.32, 1.45, abs(tx))
    if heart:
        shape[tongue, 0] = tx * 0.081 * blade
        shape[tongue, 1] = blade * (0.132 + 0.144 * side + 0.222 * back)
        shape[tongue, 2] = -0.04 * blade
    else:
        shape[tongue, 1] = blade * (0.39 + 0.061 * side + 0.18 * back)
        shape[tongue, 2] = 0.69 * blade
    return shape


# Displacements in centimetres for smile, parting, frown and tongue support.
# The masks below are shared; the two dental arches need different clearances.
_LIP_MODES = {
    "heartwing": (
        (-0.0469, -0.0081, -0.0045,  0.0435,  0.0098,  0.0422, -0.0348,  0.0040,  0.0070, -0.0429,  0.0631,  0.0356),
        ( 0.1508, -0.0044,  0.0369, -0.0521, -0.2208,  0.0176,  0.0326, -0.0273,  0.0566, -0.0203,  0.0249, -0.0187),
        (-0.0292, -0.0093,  0.0627, -0.0135, -0.0599, -0.0122, -0.0481, -0.0864,  0.0315, -0.0021, -0.0091, -0.0083),
        (-0.0378,  0.0126,  0.0167,  0.0863,  0.0828, -0.0060,  0.0008,  0.0471, -0.0088,  0.0191, -0.0360, -0.0315),
    ),
    "skye": (
        ( 0.0157, -0.0121,  0.0041,  0.0184, -0.0175,  0.0018,  0.0001, -0.0356, -0.0068,  0.0057, -0.0088,  0.0511),
        ( 0.0522,  0.0218, -0.0052, -0.0364, -0.0362,  0.0286,  0.0290, -0.0106,  0.0961,  0.0248,  0.0100, -0.0403),
        ( 0.0921, -0.0196,  0.0713,  0.0354, -0.0563,  0.0622,  0.0530, -0.0655,  0.0782,  0.0134,  0.0449, -0.0279),
        (-0.0125,  0.0165,  0.0311,  0.0749,  0.0432,  0.0043, -0.0015,  0.0509,  0.0068, -0.0182,  0.0479, -0.0054),
    ),
}


def _lip_keys(head, tongue, actor):
    heart = actor == "heartwing"
    u, x, y, z = head.u, head.x, head.y, head.z
    low = _ramp(-.41, -1.60, head.jaw[:, 1])
    middle = np.exp(-(u / 1.21)**2)
    phi = head.span * _ramp(144.17, 143.25, y) * _ramp(140.32, 141.58, y)
    lower, upper = phi * low, phi * (1 - low)
    line = head.corner + .27 * phi * _ramp(.63, 1.9, u)
    cupid = np.exp(-((u - .51) / .44)**2)
    corner = head.oval(1.48, 142.38, .66, .49)
    width = np.sign(x) * head.width

    def roll(down, up, rim, center, spread, bow, pad, top, bottom, inner, edge, tuck):
        shape = np.zeros_like(head.rest)
        shape[:, 0] = width * spread + np.sign(x) * middle * phi * _ramp(0, .68, u) * inner
        shape[:, 1] = lower * (down + pad * middle) + rim * line + edge * corner
        shape[:, 1] += upper * (up + bow * cupid + middle * (center + tuck * _ramp(11.08, 10.11, z)))
        shape[:, 2] = top * upper + bottom * lower
        return shape

    smile, parted, frown, support = (roll(*mode) for mode in _LIP_MODES[actor])
    smile += _open_smile(head, tongue, heart)
    tx, _, tz = head.rest[tongue].T
    blade = _ramp(4.33, 7.82, tz)
    side = _ramp(.5, 1.44, abs(tx))
    strength = 1. if heart else .27
    lift, advance, spread, crease = (.139, .295, .06, .058) if heart else (.12, .261, .11, .025)
    smile[tongue, 0] += strength * np.sign(tx) * lift * .89 * blade * side
    smile[tongue, 1] += strength * lift * (.47 + .53 * side) * blade
    smile[tongue, 2] += strength * advance * blade
    smile[:, 0] += strength * spread * width
    smile[:, 1] += strength * crease * (head.corner - .41 * head.lip * low)
    smile[:, 2] += .17 * crease * head.lip
    opening = ("mouthSmileLeft", "mouthSmileRight", "jawOpen", "tongueOut")
    yield "Art.OpenSmile", opening, ".5*(a+b)*(1-(1-c)**3)*(1-d)**3", smile

    if heart:
        lift, advance, spread, crease = .1468, .30053, .1368, .02165
    parted[tongue, 1] += .25 * lift * blade
    parted[tongue, 2] += advance * blade * (1.04 if heart else .67)
    parted[:, 0] -= strength * .29 * spread * width
    parted[:, 1] += strength * crease * (head.corner - .31 * head.lip * low)
    parted[:, 1] += head.span * (.072 * low - .02) * _ramp(1.6, .39, u)
    parted[:, 2] += .1 * crease * head.lip

    # Partition a single aperture between relaxed and depressed corners.
    controls = opening + ("mouthFrownLeft", "mouthFrownRight")
    # Relinquish the tongue to the dental guides before it passes the incisors.
    op = "(1-(1-c)**5)*(1-.5*(a+b))**3*(1-min(1,7*d))**3"
    f = "min(1,max(0,(.5*(e+f)-.015)/.225))"
    amount = f"{f}**2*(3-2*{f})"
    yield "Art.PartLips", controls, f"{op}*(1-{amount})", parted
    yield "Art.Sigh", controls, f"{op}*{amount}", frown
    yield "Art.LipSupport", ("tongueOut",), "a*a*(3-2*a)", support


def art_keys(pack, rest, delta, actor):
    """Optional common art direction, additive to the sampled UE poses.

    The DNA tongue retracts behind the lower lip with the OC jaw range.
    Guide its tip over the lip rather than just scaling the jaw translation.
    All changes below are continuous functions of live controls, not cue IDs.
    """
    controls = dict(zip(pack["names"], delta, strict=True))
    tri = pack["faces"]
    mat = pack["material"]
    v = pack["uv"].mean(1)[:, 1]
    teeth = np.unique(tri[mat == 1])
    upper = np.unique(tri[(mat == 1) & (v > 0.8)])
    skin = np.unique(tri[mat == 0])

    def opened(amount):
        return controls["jawOpen"] * amount + controls["Mid.jawOpen"] * (4 * amount * (1 - amount))

    # A tracker may send tongueOut before jawOpen. Assist only the
    # missing opening; a fixed pulse snaps the chin on a short release.
    yield (
        "Art.Clearance", ("tongueOut", "jawOpen"),
        ".38*a*(1-b)**5+.77*max(0,a-1.95*b)**2/(a+.012)*(1-a)**3",
        opened(0.38) / 0.38,
    )

    tongue, x, y, z, d = tongue_pose(pack, rest, controls)
    front = _ramp(7.45, 10.4, z)
    # Bend along the centerline, rotating the transverse thickness too.
    center = y - (140.81 - 0.37 * d)
    angle = 1.44 * _ramp(0.14, 0.83, d)
    ridge = 0.10 * np.exp(-((x / 0.20) ** 2))
    change = np.zeros_like(rest)
    change[tongue, 0] = (0.26 * x + 0.53 * x * d * d) * front
    change[tongue, 1] = front * (0.68 + center * (np.cos(angle) - 1) - ridge) - 2.02 * d**1.74
    change[tongue, 2] = front * (0.94 - 0.50 * d * d + center * np.sin(angle) - ridge)
    if actor == "skye":
        # The fitted mouth is narrower at rest. Extend beyond the lip only
        # after the blade has cleared the lower teeth.
        change[tongue, 0] += front * (0.08 * x + 0.18 * x * d**2 - 0.101 * x * (1 - d))
        change[tongue, 1] += front * (0.33 * (1 - d) - (0.46 - 0.41 * d) * x**2) - 1.02 * d**1.74
        change[tongue, 2] += front * (0.20 - 0.16 * d**2 - 0.14 * (1 - d))
        # Round the oral opening around the blade, without increasing jawOpen.
        u, lip_y, lip_z = np.abs(rest[skin, 0]), rest[skin, 1], rest[skin, 2]
        corner = np.exp(-((u - 2.07) / 0.96) ** 2 - ((lip_y - 142.38) / 0.66) ** 2)
        lip = _ramp(8.1, 10, lip_z) * _ramp(3.8, 2.55, u) * _ramp(144.9, 143.36, lip_y) * _ramp(140.25, 141.87, lip_y)
        change[skin, 1] -= 0.19 * lip * _ramp(0.14, 2.17, u) + 0.147 * corner * _ramp(6.8, 9.26, lip_z)
    yield "Art.Reach", ("tongueOut",), "a*a", change
    head = HeadRegions(pack)
    yield from _tongue_travel(head, tongue, x, z, d, actor == "heartwing")
    yield from _lip_keys(head, tongue, actor)

    # Smile activates the upper lip and the cheek, even at partial jaw opening.
    for side, sign in [("Left", 1), ("Right", -1)]:
        # Gaze still rotates the globe under a closed lid. Cancel only the
        # sampled skin/eyelash motion (the globe is driven separately).
        for action in ("eyeLookUp", "eyeLookDown", "eyeLookIn", "eyeLookOut", "eyeWide"):
            channel = action + side
            # The upper lid should follow the eased downward gaze, not the
            # raw input, which would cover the iris during small glances.
            cancel = "a*b+.66*b*(1-b)*(1-a)" if action == "eyeLookDown" else "a*b"
            yield "Art.Close." + channel, ("eyeBlink" + side, channel), cancel, -controls[channel]

        # Lid exposure and smile response both fade at the two end stops.
        lid = ".16+.293*c*d" if actor == "heartwing" else ".166+.205*c*d"
        yield (
            "Art.RestLid" + side,
            ("eyeBlink" + side, "eyeWide" + side, "cheekSquint" + side, "mouthSmile" + side),
            f"({lid})*(1-a)*(1-b)",
            controls["eyeBlink" + side],
        )
        center = pack["eye_centers"][0 if sign > 0 else 1]
        yield from _lid_keys(rest, pack["eye_ids"], actor, side, sign, center)
        if actor == "skye":
            yield from _skye_upper_lid(pack, rest, side, sign, center)

        delta = np.zeros_like(rest)
        x, y, z = rest[skin].T
        half = _ramp(-0.6, 0.6, sign * x)
        lip = (
            _ramp(2.9, 1.2, abs(x))
            * _ramp(142.68, 143.43, y)
            * _ramp(145.25, 143.41, y)
            * _ramp(9.4, 10.7, z)
        )
        corner = np.exp(-((sign * x - 2.34) ** 2 / 0.98 + (y - 142.86) ** 2 / 0.74)) * _ramp(8.0, 10.0, z)
        delta[skin, 1] = 0.25 * lip * half + 0.32 * corner
        delta[skin, 0] = sign * 0.30 * corner
        # Lips lift independently, but each side contributes half to the same
        # dental arch. A one-sided smile must not bend or tilt the teeth.
        split = _ramp(-0.82, 0.82, sign * rest[:, 0])
        split[teeth] = 0.5
        delta[upper, 1] = -0.074
        delta -= (0.120 if actor == "heartwing" else 0.231) * split[:, None] * controls["jawOpen"]
        yield "Art.Lift" + side, ("mouthSmile" + side, "jawOpen"), "a*b*1.5", delta

        fold = np.zeros_like(rest)
        reach = _ramp(8.0, 9.75, z) * _ramp(141.40, 142.46, y) * _ramp(145.35, 144.38, y)
        groove = sign * x - (2.83 - 0.23 * (y - 142.4) - 0.110 * (y - 142.4) ** 2)
        mound = np.exp(-((sign * x - 3.35) ** 2 / 1.70 + (y - 145.25) ** 2 / 1.92)) * _ramp(7.5, 9, z)
        depth = 0.103 if actor == "skye" else 0.156
        fold[skin, 2] = 0.17 * mound - depth * reach * np.exp(-((groove / 0.225) ** 2))
        fold[skin, 1] = 0.17 * mound
        yield "Art.Cheek" + side, ("mouthSmile" + side, "cheekSquint" + side), "a*(.39+.61*b)", fold

        # Raise the lateral arch with the frontalis, without pulling up
        # the upper lid or distorting the eye beneath it.
        arch = np.zeros_like(rest)
        crest = np.exp(-((sign * x - 3.00) ** 2 / 4.64 + (y - 150.41) ** 2 / 1.54))
        # Stop before the mobile upper lid: pulling its margin upward
        # opens a slit when blinking with raised brows.
        crest *= _ramp(6.7, 9.3, z) * _ramp(0.68, 1.21, y - center[1])
        tail = np.exp(-((sign * x - 4.32) ** 2 / 2.16 + (y - 150.6) ** 2 / 2.5))
        tail *= _ramp(6.15, 8.8, z) * _ramp(0.72, 1.33, y - center[1])
        if actor == "heartwing":
            arch[skin, 1] = 0.60 * crest + 0.59 * tail
        else:
            arch[skin, 1] = 1.10 * crest + 0.14 * tail
        medial = np.exp(-((sign * x - 1.52) ** 2 / 2.67 + (y - 150.64) ** 2 / 1.21)) * _ramp(7, 9.45, z)
        medial *= _ramp(0.10, 1.24, y - center[1])
        if actor == "skye":
            arch[skin, 0] = 0.26 * sign * medial
            arch[skin, 1] += 0.074 * medial
        yield "Art.Arch" + side, ("browOuterUp" + side, "browInnerUp"), "a*(.86+.14*b)", arch

        frown = np.zeros_like(rest)
        if actor == "skye":
            # Keep an isolated medial raise light, without limiting the
            # coordinated lift of both inner and outer brow.
            concern = np.zeros_like(rest)
            concern[skin, 0] = 0.066 * sign * medial
            concern[skin, 1] = -0.16 * medial - 0.41 * crest + 0.159 * tail
            yield "Art.Concern" + side, ("browInnerUp", "browOuterUp" + side), "a*(1-b)**3", concern
        frown[skin, 1] = -0.637 * medial + 0.21 * crest
        if actor == "heartwing":
            frown[skin, 1] += 0.18 * tail
        frown[skin, 0] = -0.26 * sign * medial
        if actor == "skye":
            frown[skin, 1] += 0.157 * medial + 0.043 * crest + 0.057 * tail
            frown[skin, 0] -= 0.112 * sign * medial
        yield "Art.Knit" + side, ("browDown" + side, "eyeSquint" + side), "a*(.75+.25*b)", frown

        # An inner brow raise with depressed corners pinches the brow and
        # brings up the lower lids. Neither action alone should do this.
        grief = np.zeros_like(rest)
        flank = sign * x
        front = _ramp(6, 8.75, z)
        pinch = np.exp(-((flank - 1.38) ** 2 / 1.05 + (y - 150.67) ** 2 / 1.05)) * front
        outer = np.exp(-((flank - 3.83) ** 2 / 1.45 + (y - 150.63) ** 2 / 1.2)) * front
        crease = np.exp(-((flank - 0.87) ** 2 / 0.08 + (y - 150.6) ** 2 / 1.9)) * front
        grief[skin, 1] = 0.045 * pinch - 0.325 * outer
        grief[skin, 0] = -sign * 0.17 * (outer + pinch)
        grief[skin, 2] = -0.094 * crease
        grief += (0.57 if actor == "heartwing" else 0.265) * controls["cheekSquint" + side]
        lower = _ramp(8.25, 10.2, z) * np.exp(-((y - 142.4) ** 2 / 1.6))
        edge = np.exp(-((flank - 2.15) ** 2 / 0.95)) * lower
        grief[skin, 0] -= sign * 0.32 * edge
        grief[skin, 1] += 0.107 * lower * half - 0.14 * edge
        yield "Art.Gather" + side, ("browInnerUp", "mouthFrown" + side), "a*b*(2-a*b)", grief

        # A raised cheek rounds the nasolabial fold. Place the furrows on the
        # rest surface: the active shape then carries them with the expression.
        laugh = np.zeros_like(rest)
        cheek = sign * x
        skin_front = _ramp(7.2, 9.15, z)
        wing = np.exp(-((cheek - 1.64) ** 2 / 0.58 + (y - 144.93) ** 2 / 0.90)) * skin_front
        mouth_edge = np.exp(-((cheek - 2.35) ** 2 / 0.78 + (y - 142.80) ** 2 / 1.05)) * skin_front
        trough = cheek - (2.99 - 0.20 * (y - 142.6) - 0.11 * (y - 142.6) ** 2)
        w = _ramp(141.60, 142.31, y) * _ramp(145.53, 144.82, y) * skin_front
        bag = y - 147.78 - 0.29 * (cheek - 3.06) ** 2
        rim = skin_front * _ramp(1.44, 2.35, cheek) * _ramp(4.78, 3.60, cheek)
        crease = (np.exp(-((bag / 0.092) ** 2)) - 0.57 * np.exp(-(((bag - 0.19) / 0.22) ** 2))) * rim
        apple = np.exp(-((cheek - 3.58) ** 2 / 1.82 + (y - 146.44) ** 2 / 1.51)) * skin_front
        laugh[skin, 0] = sign * (0.19 * wing + 0.16 * mouth_edge)
        laugh[skin, 1] = 0.22 * wing + 0.26 * mouth_edge + 0.30 * apple
        ridge = np.exp(-((bag + 0.18) / 0.112) ** 2) * rim
        furrow = 0.076 if actor == "skye" else 0.157
        laugh[skin, 2] = 0.216 * apple - 0.217 * crease - 0.082 * ridge - furrow * w * np.exp(-((trough / 0.15) ** 2))
        laugh += 0.18 * controls["cheekSquint" + side] + 0.14 * controls["browOuterUp" + side]
        if actor == "skye":
            laugh[skin, 1] += 0.066 * (medial + crest) - 0.052 * tail
            laugh[skin, 0] += 0.115 * sign * medial
        yield "Art.Duchenne" + side, ("mouthSmile" + side, "cheekSquint" + side), "a*b*(2-a*b)", laugh
