"""Heartwing corrections in fitted MH.6 centimetres, before the head is attached.

The neutral reference locates the masks. The joint solve still provides the
primary movement; these additive poses are functions of the live controls.
"""

import numpy as np
from _internal.rodin_hair import _ramp as ramp
from finish import HeadRegions, tongue_pose


class HeartwingSculpt(HeadRegions):
    def __init__(self, pack):
        super().__init__(pack)
        self.pack = pack
        self.sign = np.sign(self.x)

    def identity(self):
        x, y, z, u = self.x, self.y, self.z, self.u
        skin, oval, sign = self.skin, self.oval, self.sign
        delta = np.zeros_like(self.rest)
        back = ramp(5, -0.17, z) * ramp(-7.6, -4.4, z)
        neck = skin * ramp(144.8, 139.7, y) * ramp(134, 139, y)
        delta[:, 0] -= 0.0653 * (x / 5.25) * back * neck

        # Follow the ear roots under the short side locks, leaving the rim visible.
        ear = skin * ramp(5.6, 7.25, u) * ramp(5.1, 2.71, z) * ramp(-4.25, -1.89, z)
        ear *= ramp(151.85, 149.32, y) * ramp(142, 144.11, y)
        delta[:, 0] -= 0.061 * sign * ear
        delta[:, 1] += ear * (0.068 + 0.1032 * (147.4 - y))
        delta[:, 2] -= 0.1595 * ear

        arch = ramp(1.65, 5, u) * ramp(7.31, 6.09, u) * ramp(-0.71, 3.72, z) * skin
        edge = self.ramus * ramp(2.1, 5.29, u) * ramp(7.28, 5.79, u)
        flank = skin * ramp(2.11, 4.27, u) * ramp(145, 142, y) * ramp(138, 140.12, y)
        flank *= ramp(-1, 4.4, z) * ramp(9.22, 4.46, z)
        delta[:, 0] += sign * (
            arch
            * (0.007 * np.exp(-(((y - 145.15) / 2.1) ** 2)) + 0.065 * np.exp(-(((y - 142.1) / 2.1) ** 2)))
            + 0.022 * edge
            + 0.014 * flank
            + 0.018 * ramp(0, 2.65, u) * self.chin
        )
        delta[:, 0] -= edge * 0.0067
        delta[:, 1] += 0.124 * self.chin
        delta[:, 2] -= 0.107 * edge

        # Round the underside of the chin without pushing the lower lip or throat forward.
        offset = y - (138.81 + 0.142 * u**2)
        plane = skin * ramp(2.4, 5.64, z + 0.50 * u) * ramp(6.6, 5.21, u)
        underside = plane * ramp(1.31, -0.38, offset) * ramp(-3.09, -1.45, offset)
        border = plane * ramp(2.37, 0.65, offset) * ramp(-2.41, -0.34, offset)
        delta[:, 1] += 0.096 * underside - 0.04 * border
        delta[:, 2] += 0.29 * underside

        delta[:, 2] += 0.004 * oval(3.55, 145.76, 1.69, 1.79) - 0.019 * oval(2.8, 143.65, 0.88, 1.06)
        delta[:, 0] -= sign * (0.007 * self.width + 0.0671 * self.corner)
        delta[:, 1] += 0.027 * self.lip + 0.065 * self.corner + 0.058 * oval(0, 142.47, 0.5, 0.65)
        delta[:, 2] -= 0.023 * self.lip + 0.0105 * self.corner

        tip = oval(0.06, 145.46, 0.88, 0.96) * ramp(10.05, 11.92, z)
        ala = oval(1.01, 144.89, 0.61, 0.56)
        delta[:, 0] -= sign * (0.0019 * ala + 0.027 * ramp(0, 0.65, u) * tip)
        delta[:, 1] += 0.0057 * tip - 0.0277 * ala
        delta[:, 2] += (
            0.077 * tip
            - 0.0103 * ala
            - 0.0009 * oval(0.1, 144.48, 0.49, 0.57)
            - 0.0259 * oval(0, 147.35, 0.73, 1.34)
        )
        delta[:, 2] += 0.0135 * oval(3.16, 147.97, 1.42, 0.78) - 0.0143 * oval(3.2, 150.52, 2.3, 0.57)
        for ids in (self.upper, self.lower):
            delta[ids, 0] += 0.0969 * x[ids]
            delta[ids, 2] += 0.002 * ramp(4.6, 9.05, z[ids])
        delta[self.upper, 1] += 0.015
        delta[self.lower, 1] += 0.02
        return delta

    def mouth(self):
        x, y, z, u = self.x, self.y, self.z, self.u
        lip, oval, sign = self.lip, self.oval, self.sign
        # Separate upper and lower lip by jaw influence, not by screen height.
        low = ramp(-0.26, -1.55, self.jaw[:, 1])
        out = ramp(0.36, 2.46, u)
        tip = oval(2.1, 142.19, 0.55, 0.8)
        flank = self.ramus * ramp(1.42, 4.47, u) * ramp(7.03, 5.4, u) * ramp(148.25, 143.0, y)
        smile = ("mouthSmileLeft", "mouthSmileRight")
        part = np.zeros_like(self.rest)
        part[:, 0] = sign * (-0.25 * self.width + 0.047 * tip)
        part[:, 1] = lip * (0.256 * (1 - low) - 0.376 * low - 0.074 * out)
        part[:, 2] = -0.075 * lip
        yield (
            "Art.Part",
            ("jawOpen", *smile, "tongueOut", "mouthFrownLeft", "mouthFrownRight"),
            "a*(2-a)*(1-(b+c)/2)**2*(1-d)**2*(1-(e+f)/2)**3",
            part,
        )

        soft = np.zeros_like(self.rest)
        soft[:, 0] = sign * (0.12 * self.width + 0.023 * tip + 0.013 * flank)
        soft[:, 1] = 0.086 * tip - 0.07 * self.chin
        soft[:, 2] = -0.059 * oval(2.57, 143.16, 1.1, 1.17) + 0.08 * oval(3.78, 145.38, 1.54, 1.61)
        yield "Art.SmilePad", smile, "(a+b)*.5", soft

        controls = dict(zip(self.pack["names"], self.pack["delta"], strict=True))
        ids, tx, _, tz, d = tongue_pose(self.pack, self.rest, controls)
        inner = ramp(6.23, 9.22, z[ids])
        arc = oval(1.68, 142.22, 0.57, 0.89)
        center = oval(0.09, 142.34, 0.72, 0.85)
        nose = oval(0.64, 145.06, 1.25, 0.8)
        laugh = np.zeros_like(self.rest)
        laugh[:, 0] = (
            sign * (0.674 * self.width - 0.156 * tip + 0.111 * arc + 0.222 * flank) + 0.04 * self.span
        )
        laugh[:, 1] = lip * (0.486 * (1 - low) - 0.49 * low + 0.078 * out) + 0.24 * tip
        laugh[:, 1] += arc * (-0.018 * (1 - low) + 0.44 * low) + center * (0.047 * low + 0.298 * (1 - low))
        laugh[:, 1] -= 0.032 * self.span * x + 0.191 * self.chin + 0.101 * nose
        laugh[:, 2] = (
            lip * (-0.391 - 0.199 * low - 0.148 * out)
            + 0.031 * self.chin
            - 0.035 * oval(1.36, 144.68, 0.58, 0.81)
        )
        laugh[self.lower, 1:] = (0.261, 0.116)
        laugh[self.upper, 1:] = (0.068, 0.015)
        laugh[ids, 1] = 0.385 * inner
        laugh[ids, 2] = 0.543 * inner
        crease = u - 2.99 + 0.20 * (y - 142.6) + 0.11 * (y - 142.6) ** 2
        vertical = ramp(141.6, 142.31, y) * ramp(145.53, 144.82, y)
        laugh[:, 2] += 0.113 * self.front * vertical * np.exp(-((crease / 0.162) ** 2))
        laugh[:, 2] += 0.015 * oval(3.45, 143.7, 0.71, 1.65) + 0.011 * oval(0.12, 145.01, 0.91, 0.91)
        # The chin pad and the sides of the jaw compress differently when bracing.
        offset = y - (138.6 + 0.16 * u**2)
        plane = self.skin * ramp(2.2, 4.8, z + 0.43 * u) * ramp(6.7, 5.25, u)
        border = plane * ramp(2.6, 1.0, offset) * ramp(-2.25, -0.62, offset)
        wing = ramp(0.8, 3.52, u)
        cheek = self.ramus * ramp(2.25, 5.1, u) * ramp(7.43, 5.63, u) * ramp(147.74, 143.2, y)
        laugh[:, 0] -= sign * 0.04 * cheek
        laugh[:, 1] += border * (0.077 + 0.075 * wing)
        grin = (*smile, "jawOpen")
        yield "Art.SmileOpen", grin, ".5*(a+b)*c*(3-3*c+c*c)", laugh

        # Ease the lip back over the gum at full extension. This fades to zero
        # for a closed smile or an open jaw without a smile.
        peak = np.zeros_like(self.rest)
        peak[:, 0] = -0.09 * sign * self.width
        peak[:, 1] = lip * (-0.545 * (1 - low) + 0.298 * low) + 0.114 * (tip - center) + 0.028 * arc
        peak[:, 1] += 0.175 * oval(0.83, 145.19, 1.18, 0.94)
        peak[:, 2] = 0.322 * lip + 0.31 * tip - 0.133 * oval(2.87, 143.41, 0.68, 1.26)
        peak[self.lower, 1] = -0.05
        peak[self.upper, 1] = 0.061
        yield "Art.GrinRelease", grin, "((a+b)*.5*c)**2", peak

        clench = np.zeros_like(self.rest)
        pad = plane * ramp(1.67, 0.14, offset) * ramp(-2.87, -1.15, offset)
        clench[:, 0] = -sign * (0.02 * flank + 0.185 * cheek + 0.087 * border * wing)
        clench[:, 1] = 0.088 * self.chin + border * (0.235 + 0.15 * wing)
        clench[:, 2] = 0.05 * border - 0.18 * pad
        yield (
            "Art.Brace",
            ("mouthPressLeft", "mouthPressRight", "jawOpen"),
            "(1-(1-(a+b)*.5)**4)*(1-c)**4",
            clench,
        )

        yield from self.tongue_keys(ids, tx, tz, d, low)

    def tongue_keys(self, ids, tx, tz, d, low):
        """Clear the lip before bending down. The same path works in reverse."""
        lip, sign = self.lip, self.sign
        tongue = np.zeros_like(self.rest)
        blade = ramp(7.44, 10.41, tz)
        tongue[ids, 0] = (0.121 + 0.14 * d**2) * tx * blade
        tongue[ids, 1] = -2.067 * d**1.75 - 0.185 * tx**2 * d + 0.26 * blade * (1 - d)
        tongue[ids, 2] = 0.223 * blade * (1 - d) - 0.16 * d * d
        tongue[:, 1] += 0.171 * (0.5 - low) * lip - 0.35 * self.corner - 0.39 * self.chin
        tongue[:, 0] += 0.091 * self.width * sign
        channel = ("tongueOut",)
        yield "Art.Blade", channel, "a*a*(3-2*a)", tongue

        # Compress the portion inside the mouth; keep the free tip broad.
        x, y = self.x[ids], self.y[ids]
        root = ramp(6.85, 8.76, tz) * ramp(11.45, 9.75, tz)
        edge = ramp(0.28, 1.74, abs(x))
        top = ramp(142.19, 142.99, y)
        narrow = np.zeros_like(self.rest)
        narrow[ids, 0] = -0.45 * root * edge * x
        yield "Art.TongueSides", channel, "a", narrow

        # As the jaw opens it already provides some of the clearance.
        flatten = np.zeros_like(self.rest)
        flatten[ids, 1] = -root * (0.495 - 0.047 * edge) * top
        yield "Art.TongueCompression", ("tongueOut", "jawOpen"), "a*(1-b)**3", flatten

        front = ramp(8.12, 10.45, tz)
        underside = ramp(142.79, 142.12, y) * front
        pad = np.zeros_like(self.rest)
        pad[ids, 1] = 0.41 * underside * (1 - d) + 0.234 * root * ramp(142.46, 141.84, y)
        yield "Art.TonguePad", channel, "a*a", pad

        # An early, smooth lip opening peaks at 2/9 extension. The bridge and
        # roll vanish at either endpoint, preserving the full reach.
        center = self.span * ramp(2.74, 1.35, self.u)
        opening = np.zeros_like(self.rest)
        opening[ids, 1] = front * (
            0.28 * (0.44 + 0.56 * d) + 0.126 * underside - 0.58 * (y - 142.4) * front
        )
        opening[:, 1] += 0.21 * center * (0.4 - low)
        yield "Art.LipClearance", channel, "117.6*a*a*(1-a)**7", opening

        bridge = np.zeros_like(self.rest)
        bridge[ids, 2] = 1.29 * front * (0.57 + 0.43 * d)
        yield "Art.TongueAdvance", channel, "4*a*(1-a)*(1-max(0,1-3*a)**2*(1+6*a))", bridge

        roll = np.zeros_like(self.rest)
        roll[ids, 1] = 0.35 * underside * (1 - d) - 0.21 * d**2
        roll[:, 1] -= 0.19 * center * low
        yield "Art.TongueRoll", channel, "16*a*a*(1-a)**2", roll

    def lids(self, side, sign):
        """Each row is an additive muscle response, not an expression or a keyframe.
        The central lid travels on the globe; the two corners have their own arcs.
        """
        x, y, z, u = self.x, self.y, self.z, self.u
        w = sign * x
        center = self.pack["eye_centers"][0 if sign > 0 else 1]
        t = w - abs(center[0])
        skin = self.skin * ramp(6.28, 8.59, z) * ramp(0.25, 1.25, w) * ramp(5.96, 5.02, w)
        brow = skin * ramp(149.44, 150.13, y) * ramp(152.61, 150.97, y)
        lid = (
            skin
            * ramp(150.15, 149.57, y)
            * ramp(147.33, 148.37, y)
            * ramp(0.88, 1.32, u)
            * ramp(5.53, 4.35, u)
        )
        inner = np.exp(-(((t + 1.28) / 0.88) ** 2))
        middle = np.exp(-(((t + 0.083) / 0.845) ** 2))
        tail = np.exp(-(((t - 1.42) / 0.91) ** 2))
        arc = np.exp(-(((t + 0.03) / 1.245) ** 2))
        upper = ramp(148.86, 149.32, y)
        lower = ramp(148.93, 148.48, y)
        roll = skin * np.exp(-(((y - 147.87 - 0.16 * t**2) / 0.45) ** 2)) * arc

        blink, wide = "eyeBlink" + side, "eyeWide" + side
        smile, cheek = "mouthSmile" + side, "cheekSquint" + side
        controls = (
            ("Rest", (blink,), "1-a"),
            ("Smile", (smile, cheek, blink), "a*(2-a)*(1-b*b)*(1-c)"),
            ("Grin", (smile, cheek, blink), "a*b*(3-3*a*b+(a*b)**2)*(1-c)"),
            ("Blink", (blink,), "a*(2-a)"),
            ("Wide", (wide, blink), "a*(2-a)*(1-b)"),
            ("Raise", ("browInnerUp", wide, blink), "a*(2-a)*(1-b)**2*(1-c)"),
            ("Frown", ("browDown" + side, blink), "a*(1-b)"),
        )
        brow_motion = (
            # Brow: horizontal (root, tail), height (inner, middle, outer), depth (arch, tail).
            [-0.013, -0.16, 0, -0.016, -0.044, -0.076, -0.051],  # Rest
            [0.044, -0.193, -0.013, 0.069, -0.072, -0.082, -0.032],  # Smile
            [-0.081, -0.055, -0.065, -0.02, 0, 0.106, -0.065],  # Grin
            [-0.041, 0.021, 0.025, 0.118, 0, 0.097, -0.062],  # Blink
            [0.209, -0.124, 0.034, 0.021, 0.106, -0.054, 0.048],  # Wide
            [0, 0, -0.046, -0.06, 0.019, 0.021, -0.02],  # Raise
            [0.054, -0.062, 0.048, -0.02, -0.043, 0, -0.047],  # Frown
        )
        height = (
            # Inner, middle, outer for the full rim, followed by upper and lower margins.
            [0.008, 0, 0, -0.01, 0.002, -0.014, -0.009, 0.018, 0],  # Rest
            [0, 0, 0, 0.049, 0.085, 0, -0.048, -0.056, -0.027],  # Smile
            [0.005, 0, -0.028, -0.093, -0.086, -0.038, 0.063, 0.062, 0.018],  # Grin
            [0.041, 0.033, -0.085, 0, 0, 0, 0, 0, 0],  # Blink
            [0.037, 0, -0.009, -0.021, -0.059, -0.015, 0.009, 0, 0],  # Wide
            [0, 0.028, 0, 0, 0.027, 0, 0, 0.019, 0],  # Raise
            [0, 0, 0.018, 0, 0, 0, 0, 0.02, 0],  # Frown
        )
        wrap = (
            # Rim: horizontal, depth, then height and depth of the lower roll.
            [0.01, 0, -0.018, -0.042, 0, -0.012, 0, -0.008],  # Rest
            [0.011, 0, -0.021, 0.033, 0.04, 0, -0.03, 0.016],  # Smile
            [0.034, 0, 0.018, 0.028, 0, 0, 0.018, 0.069],  # Grin
            [-0.038, 0.034, 0.074, -0.121, 0.032, 0.032, -0.019, 0.035],  # Blink
            [0.051, -0.014, -0.058, -0.057, -0.069, -0.061, 0.011, -0.044],  # Wide
            [0.017, 0, 0, -0.021, 0, 0, 0, 0],  # Raise
            [0, 0, 0, -0.017, 0, 0, 0, 0],  # Frown
        )
        for (name, inputs, rule), b, h, r in zip(controls, brow_motion, height, wrap, strict=True):
            delta = np.zeros_like(self.rest)
            delta[:, 0] = sign * brow * (b[0] * inner + b[1] * tail)
            delta[:, 1] = brow * (b[2] * inner + b[3] * middle + b[4] * tail)
            delta[:, 2] = brow * (b[5] * arc + b[6] * tail)
            shift = lid * (h[0] * inner + h[1] * middle + h[2] * tail)
            shift += lid * (
                upper * (h[3] * inner + h[4] * middle + h[5] * tail)
                + lower * (h[6] * inner + h[7] * middle + h[8] * tail)
            )
            delta[:, 0] += sign * lid * (r[0] * inner + r[1] * middle + r[2] * tail)
            delta[:, 1] += shift + roll * r[6]
            delta[:, 2] += (
                0.61 * (center[1] - y) * shift
                + lid * (r[3] * inner + r[4] * arc + r[5] * tail)
                + r[7] * roll
            )
            yield "Art.Orbit" + name + side, inputs, rule, delta

    def keys(self):
        yield from self.mouth()
        yield from self.lids("Left", 1)
        yield from self.lids("Right", -1)

    def accents(self):
        """Multiplicative skin tints fixed to the same points as the deformations."""
        f = self.oval
        x, y, z, u = self.x, self.y, self.z, self.u
        base, grin, blink, wide, raise_brow, frown = layers = [np.ones_like(self.rest) for _ in range(6)]

        def add(values, weight, mask, tone):
            values += (weight * mask)[:, None] * tone

        add(base, -0.147, f(0.84, 142.34, 1.26, 0.671), [0.94, 0.51, 0.39])
        add(base, 0.063, f(1.07, 142.34, 1.22, 0.57), [0.21, 0.82, 1.0])
        add(base, -0.073, f(0.8, 142.3, 1.32, 0.28), [0.99, 0.91, 1.0])
        add(base, -0.306, f(0.15, 151.69, 2.02, 0.94), [0.84, 0.91, 1.0])
        add(base, 0.013, f(2.29, 151.73, 1.27, 1.12) * (x < 0), [1.0, 0.99, 0.95])
        add(base, 0.409, f(2.29, 151.73, 1.27, 1.12) * (x >= 0), [1.0, 0.99, 0.95])
        add(base, -0.092, f(0.5, 142.62, 1.92, 0.333), [0.74, 0.69, 0.69])
        add(base, 0.097, f(0.5, 141.96, 1.56, 0.37), [0.69, 0.68, 0.65])
        add(base, -0.019, f(1.16, 143.62, 1.17, 0.81), [0.7, 0.65, 0.64])
        add(base, -0.072, f(0.71, 144.94, 1.09, 0.412), [0.69, 0.91, 1.0])
        add(base, 0.04, f(0.2, 145.55, 0.67, 0.43), [1.0, 0.85, 0.74])
        add(base, -0.238, f(0.81, 144.87, 0.34, 0.21), [1.0, 0.99, 0.98])
        add(base, 0.156, f(0.7, 146.72, 0.92, 1.35), [0.86, 0.78, 0.72])
        add(base, 0.009, f(2.26, 143.32, 0.8, 1.36), [0.67, 0.81, 0.88])
        add(base, 0.047, f(3.17, 145.07, 1.91, 1.83), [1.0, 0.83, 0.8])
        add(base, -0.039, f(2.65, 141.6, 1.85, 1.35), [0.89, 0.84, 0.82])
        add(base, -0.017, f(0.8, 140.25, 1.47, 1.2), [0.84, 0.79, 0.72])

        # Keep a soft under-eye gradient as the brow lifts and exposes the upper lid.
        add(base, -0.014, f(1.47, 145.28, 1.6, 1.95) + 0.5 * f(3.3, 146.5, 2.2, 1.29), [1, 0.6, -0.42])
        add(base, -0.041, f(3.2, 150.85, 1.31, 0.62) + 0.57 * f(1.46, 150.72, 0.78, 0.55), [1, 1.1, 1])
        add(base, 0.018, f(2.85, 147.57, 1.14, 0.47), [1, 1.1, 1.2])
        add(wide, 0.153, f(3.1, 149.83, 1.65, 0.5) + 0.5 * f(3.14, 150.58, 1.5, 0.92), [0.89, 0.96, 1])

        # Order: rest, smile, blink, wide eyes, inner raise and furrow.
        def layer(weights, mask, tone):
            for values, weight in zip(layers, weights, strict=True):
                if weight:
                    add(values, weight, mask, tone)

        line = y - 147.53 - 0.21 * (u - 3.09) ** 2
        rim = ramp(1.34, 2.24, u) * ramp(5.03, 3.95, u) * self.skin * ramp(6.4, 8.9, z)
        layer(
            [-0.187, 0.222, 0.012, -0.17, -0.157, -0.125],
            rim * np.exp(-(((line - 0.24) / 0.26) ** 2)),
            [0.79, 0.92, 0.99],
        )
        layer([-0.01, -0.45, 0, -0.022, 0, -0.017], rim * np.exp(-((line / 0.152) ** 2)), [0.72, 1.0, 1.04])
        layer([0.018, 0.241, -0.041, 0.033, 0.107, 0.023], f(3.26, 147.72, 1.59, 0.76), [0.82, 0.92, 1.01])
        layer([0.067, 0.229, 0.097, 0.183, 0.042, 0.038], f(3.0, 149.78, 1.57, 0.47), [0.95, 1.0, 1.09])
        layer([-0.192, -0.196, -0.162, 0.06, -0.137, -0.178], f(1.56, 149.38, 0.73, 0.62), [0.89, 1, 1.04])
        layer([-0.12, 0.104, -0.182, 0.264, -0.095, -0.215], f(3.24, 150.57, 1.37, 0.45), [1.0, 1.0, 0.98])
        layer([-0.13, -0.255, -0.18, -0.138, -0.115, 0.064], f(4.76, 150.47, 0.85, 0.62), [1.0, 1.0, 0.95])
        layer([-0.031, 0.227, -0.182, 0.245, 0.087, -0.247], f(1.78, 150.27, 0.88, 0.44), [0.97, 1.0, 1.0])
        layer([-0.074, -0.21, -0.176, 0.048, 0, -0.071], f(4.62, 149.37, 0.98, 0.59), [0.84, 1.0, 1.01])
        layer([-0.115, 0.304, 0.155, 0.183, 0, -0.098], f(3.09, 149.28, 1.37, 0.3), [0.91, 0.99, 1.16])
        layer([0.177, -0.291, -0.305, 0.044, 0.102, 0.147], f(3.04, 148.6, 1.18, 0.285), [0.85, 0.95, 1.02])
        layer(
            [-0.11, -0.202, -0.278, -0.043, -0.062, -0.085], f(2.88, 148.18, 1.21, 0.33), [1.0, 0.99, 0.97]
        )
        layer([0.055, 0.082, -0.086, -0.048, -0.042, 0.097], f(3.41, 149.56, 1.24, 0.22), [0.81, 0.97, 1.2])
        layer([-0.013, -0.012, 0.065, -0.047, 0.023, -0.081], f(1.69, 148.82, 0.57, 0.43), [0.85, 1.0, 1.1])
        layer([-0.044, 0.127, 0.133, 0.135, 0.051, -0.179], f(3.1, 150.96, 1.62, 0.52), [0.9, 0.95, 1.04])
        fold = y - 148.16 + 0.21 * (u - 4.37)
        fan = np.exp(-((fold / 0.095) ** 2)) + 0.75 * np.exp(
            -(((fold + 0.34 - 0.10 * (u - 4.34)) / 0.116) ** 2)
        )
        add(grin, -0.21, fan * f(4.79, 148.05, 0.93, 0.76), [0.58, 1.0, 0.97])
        cheek = u - 2.98 + 0.20 * (y - 142.6) + 0.11 * (y - 142.6) ** 2
        smile = f(2.36, 143.54, 1.25, 1.57) * np.exp(-((cheek / 0.18) ** 2))
        add(grin, 0.025, smile, [1.0, 0.88, 0.92])
        add(grin, -0.028, f(2.8, 144.0, 1.1, 1.4), [0.32, 0.94, 0.99])
        add(grin, 0.02, f(1.59, 142.69, 1.42, 0.68), [0.71, 0.83, 1.0])
        add(grin, -0.08, f(3.16, 146.65, 1.3, 1.46), [0.56, 0.87, 0.97])
        add(grin, 0.122, f(0.78, 141.92, 1.51, 0.36), [0.72, 0.59, 0.51])

        add(base, 0.115, f(0.17, 146.74, 0.43, 1.22) + 0.55 * f(0.22, 145.76, 0.43, 0.37), [0.95, 0.98, 1.1])
        add(base, 0.057, f(2.04, 142.33, 0.43, 0.57), [1.0, 0.91, 0.8])
        add(blink, 0.052, f(3.06, 149.81, 2.11, 1.01), [0.99, 0.9, 0.68])
        add(blink, 0.12, f(3.23, 147.57, 1.63, 0.81), [0.99, 0.9, 0.68])

        yield "Base", base, (), "1"
        yield (
            "Smile",
            grin,
            ("mouthSmileLeft", "mouthSmileRight", "cheekSquintLeft", "cheekSquintRight"),
            "(a+b)*(.225+.1375*(c+d))",
        )
        for side, sign in (("Left", 1), ("Right", -1)):
            yield (
                "Blink" + side,
                1 + (blink - 1) * ramp(0, 0.9, sign * self.x)[:, None],
                ("eyeBlink" + side,),
                "a*a*(3-2*a)",
            )
        yield "Wide", wide, ("eyeWideLeft", "eyeWideRight"), ".5*(a+b)*(2-.5*(a+b))"
        yield "Concern", raise_brow, ("browInnerUp", "eyeWideLeft", "eyeWideRight"), "a*(1-(b+c)*.5)**2"
        yield "Tension", frown, ("browDownLeft", "browDownRight"), ".5*(a+b)*(2-.5*(a+b))"
