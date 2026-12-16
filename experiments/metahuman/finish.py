"""Shared expression finishing controls; no per-character expression targets."""

import numpy as np

from _internal.rodin_hair import _ramp


def art_keys(pack, rest, delta, actor):
    """Optional common art direction, additive to the sampled UE poses.

    The DNA tongue retracts behind the lower lip with the OC jaw range.
    Guide its tip over the lip rather than just scaling the jaw translation.
    All changes below are continuous functions of live controls, not cue IDs.
    """
    controls = dict(zip(pack["names"], delta, strict=True))
    tri = pack["faces"]
    mat = pack["material"]
    u, v = pack["uv"].mean(1).T
    tongue = np.unique(tri[(mat == 2) & (u < 0.45)])
    upper = np.unique(tri[(mat == 1) & (v > 0.8)])
    skin = np.unique(tri[mat == 0])

    def opened(amount):
        return controls["jawOpen"] * amount + controls["Mid.jawOpen"] * (4 * amount * (1 - amount))

    # A little clearance when a tracker only sends tongueOut.
    yield "Art.Clearance", ("tongueOut", "jawOpen"), ".38*a*(1-b)**5", opened(0.38) / 0.38

    t = rest + controls["tongueOut"] + opened(0.4) + 0.4 * controls["Mix.jawOpen.tongueOut"]
    x, y, z = t[tongue].T
    front = _ramp(7.45, 10.4, z)
    # Bend along the centerline, rotating the transverse thickness too.
    d = np.clip((z - 9.70) / 1.95, 0, 1.1)
    center = y - (140.81 - 0.37 * d)
    angle = 1.44 * _ramp(0.14, 0.83, d)
    ridge = 0.10 * np.exp(-(((x + 0.08) / 0.20) ** 2))
    change = np.zeros_like(rest)
    change[tongue, 0] = (0.082 + 0.26 * x + 0.53 * x * d * d) * front
    change[tongue, 1] = front * (0.68 + center * (np.cos(angle) - 1) - ridge) - 2.02 * d**1.74
    change[tongue, 2] = front * (0.94 - 0.50 * d * d + center * np.sin(angle) - ridge)
    yield "Art.Reach", ("tongueOut", "jawOpen"), "a*a", change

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
        lid = ".165+.27*c*d" if actor == "heartwing" else ".19+.089*c*d"
        yield (
            "Art.RestLid" + side,
            ("eyeBlink" + side, "eyeWide" + side, "cheekSquint" + side, "mouthSmile" + side),
            f"({lid})*(1-a)*(1-b)",
            controls["eyeBlink" + side],
        )
        # Carry both margins and their lashes together as the lower lid
        # rises to meet the upper one. The eyeball itself stays on its pivot.
        x, y, z = rest.T
        orbit = _ramp(2.34, 1.36, abs(sign * x - 3.1)) * _ramp(6.6, 8.25, z)
        orbit *= _ramp(1.65, 0.60, abs(y - 149.0))
        rise = np.zeros_like(rest)
        # A closed eye is a shallow crescent, not a horizontal slit.
        outer = _ramp(0.32, 1.55, sign * x - 3.10)
        rise[:, 1] = (0.156 + 0.109 * outer) * orbit
        # Pinch up the centre of the lower lid into a laughing crescent.
        arched = np.zeros_like(rest)
        bell = np.exp(-((sign * x - 3.14) / 1.01) ** 2)
        arched[:, 1] = (0.226 * bell - 0.098) * orbit
        arched[pack["eye_ids"]] = 0
        yield (
            "Art.LidArch" + side,
            ("eyeBlink" + side, "cheekSquint" + side, "mouthSmile" + side),
            "b*c*(2-b*c)*(1-a)",
            arched,
        )
        # Round over the most anterior corneal point even when the iris
        # rotates underneath the lower lid. Mesh coordinates are in cm.
        rise[:, 2] = 0.107 * orbit
        rise[pack["eye_ids"]] = 0
        yield (
            "Art.LidRise" + side,
            ("eyeBlink" + side, "cheekSquint" + side, "mouthSmile" + side),
            "a*a+.79*b*c*(1-a)",
            rise,
        )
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
        delta[upper, 1] = -0.148 * _ramp(-0.65, 0.65, sign * rest[upper, 0])
        # When a grin opens, keep the upper incisors in view and round the
        # cheeks. The jaw channel alone still covers its original range.
        split = _ramp(-0.82, 0.82, sign * rest[:, 0])
        delta -= (0.120 if actor == "heartwing" else 0.231) * split[:, None] * controls["jawOpen"]
        yield "Art.Lift" + side, ("mouthSmile" + side, "jawOpen"), "a*b*1.5", delta

        fold = np.zeros_like(rest)
        reach = _ramp(8.0, 9.75, z) * _ramp(141.40, 142.46, y) * _ramp(145.35, 144.38, y)
        groove = sign * x - (2.83 - 0.23 * (y - 142.4) - 0.110 * (y - 142.4) ** 2)
        mound = np.exp(-((sign * x - 3.35) ** 2 / 1.70 + (y - 145.25) ** 2 / 1.92)) * _ramp(7.5, 9, z)
        fold[skin, 2] = 0.17 * mound - 0.156 * reach * np.exp(-((groove / 0.225) ** 2))
        fold[skin, 1] = 0.17 * mound
        yield "Art.Cheek" + side, ("mouthSmile" + side, "cheekSquint" + side), "a*(.39+.61*b)", fold

        # Raise the lateral arch with the frontalis, without pulling up
        # the upper lid or distorting the eye beneath it.
        arch = np.zeros_like(rest)
        crest = np.exp(-((sign * x - 3.01) ** 2 / 3.91 + (y - 150.63) ** 2 / 0.83))
        arch[skin, 1] = (0.58 if actor == "heartwing" else 0.54) * crest * _ramp(6.7, 9.3, z)
        yield "Art.Arch" + side, ("browOuterUp" + side, "browInnerUp"), "a*(.56+.44*b)", arch

        frown = np.zeros_like(rest)
        medial = np.exp(-((sign * x - 1.50) ** 2 / 2.6 + (y - 150.7) ** 2 / 1.20)) * _ramp(7, 9.45, z)
        frown[skin, 1] = -0.47 * medial
        frown[skin, 0] = -0.26 * sign * medial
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
        grief += 0.24 * controls["cheekSquint" + side]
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
        laugh[skin, 2] = 0.216 * apple - 0.217 * crease - 0.082 * ridge - 0.157 * w * np.exp(-((trough / 0.15) ** 2))
        laugh += 0.18 * controls["cheekSquint" + side] + 0.14 * controls["browOuterUp" + side]
        yield "Art.Duchenne" + side, ("mouthSmile" + side, "cheekSquint" + side), "a*b*(2-a*b)", laugh
