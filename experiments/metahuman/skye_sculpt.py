"""Skye's neutral sculpt and additive controls, in the fitted MH.6 head space.

All weights are evaluated on the same pre-correction surface. The fitted eyes,
eyelash attachments and UVs therefore stay in correspondence as the lids move.
"""

import numpy as np
from _internal.rodin_hair import _ramp as ramp
from finish import HeadRegions


class SkyeSculpt(HeadRegions):
    def __init__(self, pack):
        super().__init__(pack)
        y, z, u = self.y, self.z, self.u
        # The fitted surface under the screen-right lock bulges back out
        # beyond the socket. Blend into the temple outside the mobile lid.
        cx, cy, _ = pack["eye_centers"][0]
        lateral, h = self.x - cx, y - cy
        self.temple = self.skin * ramp(1.62, 2.63, lateral) * ramp(4.13, 2.73, lateral)
        self.temple *= ramp(2.65, 6.66, z) * ramp(1.58, .27, h) * ramp(-1.11, -.11, h)
        # A slight offset of the cheek pad at rest disappears as it lifts.
        cheek = self.skin * ramp(148.8, 145.05, y) * ramp(136, 139, y) * ramp(-3, 1.47, z)
        cheek *= ramp(1.6, 4.95, u) * ramp(7.28, 5.93, u)
        self.cheek_bias = cheek * (
            0.064 * ramp(140, 143, y) * ramp(147.3, 143.5, y)
            + 0.067 * ramp(145.85, 142.68, y) * ramp(1.5, 4.81, self.x)
        )

    def identity(self):
        """Taper the neck *behind* the jaw; retain the mass over the cheekbone."""
        x, y, z, u = self.x, self.y, self.z, self.u
        skin, oval = self.skin, self.oval
        sign = np.sign(x)
        delta = np.zeros_like(self.rest)
        delta[:, 2] -= .62 * self.temple
        back = ramp(4.96, -0.12, z) * ramp(-8, -4.3, z)
        neck = skin * ramp(144.63, 139.74, y) * ramp(135.24, 138.60, y)
        delta[:, 0] -= (x / 5.25) * back * neck + self.cheek_bias
        ear = skin * ramp(5.86, 7.27, u) * ramp(4.83, 2.62, z) * ramp(-5, -2.8, z)
        ear *= ramp(151.93, 149.30, y) * ramp(142, 143.61, y)
        delta[:, 0] -= 0.26 * sign * ear
        delta[:, 1] += ear * (0.12 + 0.115 * (147.4 - y))
        delta[:, 2] -= 0.16 * ear
        arch = ramp(1.67, 4.94, u) * ramp(6.14, 4.99, u) * ramp(-0.83, 4.5, z) * skin
        shelf = skin * ramp(2.3, 5, u) * ramp(144, 142, y) * ramp(139, 140.3, y)
        shelf *= ramp(-1.1, 4, z) * ramp(8.8, 4.66, z)
        edge = ramp(2.27, 5.3, u) * ramp(6.8, 5.63, u) * self.ramus
        point = skin * ramp(136.8, 139.2, y) * ramp(142.4, 140.22, y) * ramp(-0.4, 4, z) * ramp(5.7, 3.34, u)
        delta[:, 0] += sign * (
            arch * (0.08 * np.exp(-((y - 145.35) / 2.24) ** 2) - 0.02 * np.exp(-((y - 142.25) / 1.70) ** 2))
            + 0.12 * shelf + 0.02 * edge - 0.04 * ramp(0, 1.93, u) * point
        )
        delta[:, 1] -= self.chin * (0.04 + 0.02 * ramp(1.4, 3.6, u))
        delta[:, 2] -= 0.27 * self.chin + 0.03 * arch * np.exp(-((y - 143.2) / 2.76) ** 2)
        delta[:, 2] += 0.12 * oval(3.27, 145.14, 1.64, 1.76) + 0.10 * oval(2.88, 143.86, 0.76, 0.96)

        # The commissures sit inside the lip volume. Set the incisors back
        # before opening the mouth so the enamel cannot break through the lip.
        delta[:, 0] += sign * (0.04 * self.corner - 0.14 * self.width)
        delta[:, 1] += 0.04 * self.lip + 0.056 * self.corner + 0.06 * oval(0, 142.33, 0.54, 0.54)
        delta[:, 2] += 0.07 * oval(0.83, 142.78, 1.57, 0.6) - 0.12 * self.corner
        for ids in (self.upper, self.lower):
            delta[ids, 0] += 0.08 * x[ids]
            delta[ids, 2] -= 0.28 * ramp(5.1, 9, z[ids])
        delta[self.lower, 1] += 0.03
        delta[:, 0] -= 0.02 * sign * oval(0.89, 144.84, 0.61, 0.51)
        delta[:, 1] -= 0.04 * oval(1.08, 145.36, 0.58, 0.87)
        delta[:, 2] += (
            0.06 * oval(0, 145.84, 0.97, 1.60) * ramp(9.88, 11.68, z)
            + 0.05 * oval(0.17, 143.32, 0.42, 0.66) + 0.06 * oval(0.08, 145.01, 0.76, 0.43)
            - 0.05 * oval(0.38, 144.79, 0.97, 0.81) - 0.05 * oval(0.72, 144.83, 0.49, 0.47)
            - 0.04 * oval(0.09, 144.06, 0.82, 0.98) - 0.07 * oval(0.66, 144, 1.31, 1.07)
        )
        return delta

    def lids(self, side, sign):
        # Three overlapping bows move the inner corner, apex and tail rather
        # than raising the whole brow or stretching the eyeball. Left/right
        # refer to the character, not the observer.
        x, y, z, u = self.x, self.y, self.z, self.u
        lateral = u - 3.05
        strip = self.skin * ramp(6, 8.43, z) * ramp(0.36, 1.46, u) * ramp(5.69, 4.6, u)
        active = ramp(0.25, 1.32, sign * x)
        side_mask = (sign * x > 0)
        brow = strip * ramp(149.48, 150.28, y) * ramp(152.87, 150.84, y)
        lid = strip * ramp(150.06, 149.64, y) * ramp(147.57, 148.23, y)
        inner = np.exp(-((lateral + 1.14) / 0.83) ** 2)
        middle = np.exp(-((lateral + 0.06) / 0.77) ** 2)
        tip = np.exp(-((lateral - 1.31) / 0.88) ** 2)
        high = ramp(148.75, 149.42, y) * np.exp(-((lateral + 0.04) / 1.25) ** 2)
        low = ramp(148.91, 148.50, y) * np.exp(-((lateral + 0.04) / 1.25) ** 2)
        rim = self.skin * ramp(1.18, 2.01, u) * ramp(4.97, 3.89, u) * ramp(7.43, 9.01, z)
        blink = "eyeBlink" + side
        wide = "eyeWide" + side

        def arch(inner_y, mid_y, end_y, inner_x, end_x, depth=0, tail=0):
            result = np.zeros_like(self.rest)
            result[:, 0] = sign * brow * active * (inner_x * inner + end_x * tip)
            result[:, 1] = brow * active * (inner_y * inner + mid_y * middle + end_y * tip)
            result[:, 2] = brow * active * (depth * np.exp(-((lateral + 0.04) / 1.25) ** 2) + tail * tip)
            return result

        # The closed margin is a continuous arc. Both rims receive the
        # same shift; the lash roots inherit it through their usual binding.
        if sign > 0:
            close = arch(0, 0.09, 0.08, -0.12, 0.11)
            close[:, 1] += lid * active * (0.05 * inner + 0.04 * tip)
            close[:, 2] -= lid * active * 0.02 * (middle + tip)
        else:
            close = arch(-0.11, 0, -0.03, -0.05, -0.09)
            close[:, 1] += lid * active * (0.06 * inner + 0.04 * middle - 0.02 * tip)
            close[:, 2] += lid * active * 0.05 * middle
        close[:, 0] += sign * side_mask * (0.07 * brow + lid * (0.03 * (u - 3.01) + (-0.02 if sign > 0 else 0.04) * active))
        close[:, 1] += side_mask * lid * (0.02 - 0.06 * np.exp(-(lateral / 0.9) ** 2) - 0.03 * ramp(0.15, 1.47, lateral))
        close[:, 2] += (0.08 if sign > 0 else 0.06) * active * brow
        inner_lid = self.oval(1.86, 149, 0.57, 0.70)
        outer_lid = self.oval(4.38, 149, 0.68, 0.63)
        center_lid = self.oval(3.12, 148.97, 0.91, 0.67)
        tail = self.oval(4.51, 150.63, 0.97, 0.79)
        stem = self.oval(1.75, 150.52, 0.84, 0.71)
        pad = self.oval(3.12, 147.69, 1.42, 0.40)
        close[:, 0] += side_mask * (sign * (-0.035 * outer_lid - 0.068 * stem) - 0.06 * tail)
        close[:, 1] += side_mask * (
            (0.072 * tail if sign > 0 else 0.05 * inner_lid - 0.05 * outer_lid)
            - 0.022 * center_lid
        )
        close[:, 2] += side_mask * (
            0.134 * stem + 0.06 * self.oval(3.26, 150.6, 1.08, 0.75)
            - (0.083 * tail if sign > 0 else 0.059 * pad)
        )
        yield "Art.LidContact" + side, (blink,), "a*a", close

        # Roll the lower cushion forward with cheek contraction. Taper the effect
        # before the canthi so that the visible lid margins still meet.
        if sign > 0:
            cheek = arch(-0.05, -0.04, -0.09, 0.07, 0.07)
            cheek[:, 1] += lid * active * (0.02 * inner + 0.02 * middle - 0.07 * tip)
        else:
            cheek = arch(0, 0.03, 0.11, 0.06, 0.16)
            cheek[:, 1] += lid * active * (0.04 * inner + 0.03 * middle)
        cheek[:, 0] += sign * side_mask * 0.12 * lid * (u - 3.01)
        cheek[:, 1] += side_mask * (lid * (
            -0.10 + 0.02 * np.exp(-(lateral / 0.87) ** 2) + 0.08 * ramp(0.06, 1.41, lateral)
        ) - 0.03 * brow)
        cheek[:, 1] += (0.04 if sign > 0 else 0.03) * active * strip * ramp(148.51, 148.24, y) * ramp(147, 147.82, y)
        cheek[:, 2] += (0.03 if sign > 0 else -0.04) * active * strip * ramp(148.59, 148.31, y) * ramp(147, 147.79, y)
        level = y - 147.84 - 0.236 * (u - 3.14) ** 2
        cheek[:, 1] += side_mask * (
            -0.06 * rim * np.exp(-((level + 0.12) / 0.58) ** 2)
            + 0.04 * self.oval(1.98, 148.65, 0.82, 0.68)
            + 0.07 * rim * ramp(148.29, 147.8, y) * ramp(147.03, 147.4, y)
            - 0.05 * rim * ramp(148.44, 147.58, y) * ramp(146.45, 147.33, y)
        )
        cheek[:, 2] += side_mask * (
            0.09 * rim * np.exp(-((level - 0.065) / 0.25) ** 2)
            + 0.04 * rim * ramp(0.33, 1.42, lateral) * np.exp(-((level + 0.016) / 0.31) ** 2)
            + 0.15 * self.oval(3.18, 147.60, 1.2, 0.42) - 0.06 * self.oval(3.14, 147.13, 1.53, 0.27)
            + 0.12 * rim * np.exp(-((y - 147.56 - 0.178 * (u - 3.09) ** 2) / 0.42) ** 2)
        )
        yield "Art.Cushion" + side, ("cheekSquint" + side, blink), "a*(1-b)", cheek

        # The smile moves the outer corner before the tight squint. Only
        # the latter rolls the outer cushion back under the lid.
        half = np.zeros_like(self.rest)
        half[:, 0] = sign * (0.084 * stem - 0.08 * tail)
        half[:, 1] = (
            0.026 * self.oval(2.89, 148.25, 1.33, 0.51) + 0.017 * center_lid
            + 0.021 * self.oval(3.2, 149.51, 1.44, 0.25)
        )
        half[:, 2] = (
            0.067 * self.oval(3.10, 147.84, 1.36, 0.29) + 0.052 * self.oval(3.39, 147.48, 1.33, 0.24)
            + 0.061 * self.oval(3.02, 147.24, 1.31, 0.29) + 0.077 * stem
            - 0.047 * self.oval(3.26, 150.6, 1.08, 0.75)
            + 0.024 * self.oval(3.2, 149.51, 1.44, 0.25)
        )
        if sign > 0:
            half[:, 1] -= 0.067 * outer_lid + 0.026 * inner_lid
            half[:, 2] -= 0.044 * tail
        else:
            half[:, 2] += 0.038 * tail
        yield "Art.HalfSmile" + side, ("mouthSmile" + side, blink), "a*(1-b)", half * side_mask[:, None]

        if sign > 0:
            knit = arch(0.04, 0.1, 0.17, 0, -0.07, 0, 0.15)
            knit[:, 0] += sign * lid * active * (0.04 - 0.04 * lateral)
            knit[:, 1] -= lid * active * 0.06 * low
            lift = arch(0.1, -0.04, -0.08, 0.12, -0.12, 0.1, -0.15)
            lift[:, 0] -= sign * lid * active * 0.07 * lateral
            lift[:, 1] -= lid * active * 0.07 * high
            inner_up = arch(-0.17, -0.04, 0.04, 0, -0.12, 0.19)
            inner_up[:, 1] -= lid * active * (0.1 * tip + 0.07 * low)
        else:
            knit = arch(0, -0.11, 0.06, -0.19, 0.08, 0.19, 0.07)
            knit[:, 0] += sign * lid * active * (-0.11 + 0.06 * lateral)
            knit[:, 1] += lid * active * (0.06 * inner - 0.12 * high)
            lift = arch(0, 0, 0.12, 0.19, 0.04, -0.19, 0.12)
            lift[:, 1] += lid * active * 0.06 * inner
            inner_up = arch(0, 0, 0, 0, 0, 0.1, 0.19)
            inner_up[:, 1] += lid * active * 0.04 * (inner + middle)
        # Ease the medial brow back as the lid opens. The two inner
        # corners do not rise together on this asymmetric brow ridge.
        lift[:, 0] += sign * side_mask * 0.13 * stem
        lift[:, 1] -= side_mask * 0.08 * self.oval(3.26, 150.6, 1.08, 0.75)
        lift[:, 2] -= side_mask * (0.2 * stem + 0.15 * tail)
        if sign > 0:
            lift[:, 0] += side_mask * 0.09 * inner_lid
            lift[:, 1] -= side_mask * (0.048 * outer_lid + 0.04 * center_lid)
        else:
            lift[:, 0] -= sign * side_mask * 0.07 * outer_lid
            lift[:, 1] += side_mask * (0.07 * inner_lid - 0.036 * self.oval(3.11, 148.22, 1.2, 0.51))
            lift[:, 2] -= side_mask * 0.12 * self.oval(3.26, 150.6, 1.08, 0.75)
        yield "Art.Focus" + side, ("browDown" + side,), "a*a*a", knit
        yield "Art.Alert" + side, (wide, blink), "a*(1-b)", lift
        yield "Art.InnerTilt" + side, ("browInnerUp", wide), "a*(1-b)", inner_up

    def mouth(self):
        x, y, z, u = self.x, self.y, self.z, self.u
        skin, oval, lip = self.skin, self.oval, self.lip
        sign = np.sign(x)
        outer = ramp(0.36, 2.36, u)
        # The jaw response partitions the upper and lower lip continuously.
        lower = ramp(-0.25, -1.51, self.jaw[:, 1])
        clench = np.zeros_like(self.rest)
        flank = self.ramus * ramp(0.86, 3.92, u) * ramp(6.5, 5.21, u) * ramp(146.33, 142.36, y)
        clench[:, 0] = -0.73 * sign * flank
        # Compress the outer pad with lip pressure; saturation keeps a hard
        # press from moving the jaw hinge. The relaxed jaw does not move.
        brace = np.zeros_like(self.rest)
        tissue = self.ramus * ramp(1.6, 4.95, u) * ramp(7.28, 5.93, u) * ramp(148.1, 143, y)
        brace[:, 0] = tissue * np.where(x < 0, 0.65, -0.17)
        press = ("mouthPressLeft", "mouthPressRight", "jawOpen")
        yield "Art.Brace", press, ".65*(1-(1-.5*(a+b))**5)*(1-c)**4", brace
        clench[:, 1] = 0.52 * self.chin
        clench[:, 2] = 0.1 * self.chin
        yield "Art.Clench", press, ".42*(1-(1-.5*(a+b))**4)*(1-c)**4", clench

        opening = np.zeros_like(self.rest)
        opening[:, 0] = -0.31 * sign * self.width
        opening[:, 1] = lip * (0.115 * (1 - outer) - 0.35 * outer)
        yield (
            "Art.Part",
            ("jawOpen", "mouthSmileLeft", "mouthSmileRight", "tongueOut", "mouthFrownLeft", "mouthFrownRight"),
            "a*(2-a)*(1-(b+c)/2)**2*(1-d)**2*(1-(e+f)/2)**3",
            opening,
        )

        smile = np.zeros_like(self.rest)
        smile[:, 0] = sign * (0.49 * self.width + 0.03 * self.corner) + 1.12 * self.cheek_bias
        smile[:, 1] = lip * (0.1 + 0.02 * outer) + 0.06 * oval(0, 142.33, 0.54, 0.54) + 0.062 * self.corner
        smile[:, 1] += 0.05 * lip - 0.03 * oval(1.08, 145.36, 0.58, 0.87)
        smile[:, 2] = (
            0.05 * oval(2.97, 142.85, 0.49, 0.87)
            - 0.06 * oval(0.38, 144.79, 0.97, 0.81) - 0.07 * oval(0.72, 144.83, 0.49, 0.47)
            + 0.06 * oval(1.6, 145, 0.69, 0.95) + 0.03 * oval(2.45, 144.18, 0.79, 1.06)
        )
        smile[:, 2] += 0.051 * oval(1.78, 144.5, 0.59, 0.71)
        laugh = np.zeros_like(self.rest)
        tip = oval(2.13, 142.33, 0.54, 0.76)
        arc = oval(1.63, 142.22, 0.56, 0.93)
        pad = ramp(7.1, 10.05, z) * ramp(139.65, 141.68, y) * ramp(144, 143.18, y) * ramp(3.76, 1.17, u)
        chin = ramp(141.3, 140.22, y) * ramp(136.9, 139.1, y) * self.front
        laugh[:, 0] = sign * (
            -0.18 * self.width + 0.03 * tip - 0.11 * arc
            + 0.14 * self.ramus * ramp(1.9, 4.75, u) * ramp(6.7, 5.52, u)
            - 0.10 * oval(1.27, 145.06, 0.75, 0.86)
        ) + 0.03 * self.span
        laugh[:, 1] = (
            lip * (-0.433 + 0.71 * (1 - lower) * (1 - outer) + 0.14 * outer)
            + 0.14 * pad * skin * lower + 0.07 * tip + (0.10 - 0.14 * lower) * arc
            - 0.12 * lip * (1 - lower) * np.exp(-(u / 0.6) ** 2)
            + lip * lower * (0.17 * np.exp(-(u / 0.81) ** 2) - 0.09 * ramp(1.8, 0.6, u))
            + 0.016 * x * self.span + 0.06 * chin
            - 0.15 * ramp(147.38, 145.72, y) * ramp(143.30, 144.93, y) * ramp(2.4, 1.14, u) * self.front
            - 0.06 * oval(1.03, 144.86, 1.37, 0.77)
        )
        laugh[:, 2] = (
            -lip * (0.21 * outer + 0.08 * (1 - lower) + 0.18 * ramp(0.9, 2.32, u))
            - 0.18 * pad * skin * lower - 0.15 * chin
            + 0.07 * oval(2.83, 143.47, 0.75, 1.02) - 0.06 * oval(1.27, 145.08, 0.66, 0.76)
            - 0.19 * oval(0.81, 144.53, 1.23, 1.46) + 0.07 * oval(0.06, 143.27, 0.43, 0.67)
            + 0.12 * oval(0.83, 142.78, 1.57, 0.60) - 0.12 * self.corner
            - 0.1 * oval(2.45, 144.18, 0.79, 1.06)
        )
        contract = np.zeros_like(self.rest)
        contract[:, 0] = -0.56 * sign * flank + 0.64 * tissue * (x < 0)
        for side, direction in (("Left", 1), ("Right", -1)):
            half = ramp(-0.9, 0.9, direction * x)[:, None]
            yield "Art.Tension" + side, ("mouthFrown" + side,), "1.5*a*a/(1+2*a*a)", contract * half
            yield "Art.LipArc" + side, ("mouthSmile" + side,), "a", smile * half
            yield "Art.Grin" + side, ("mouthSmile" + side, "jawOpen"), "a*b", laugh * half

        # The upper and lower arches are rigid, including on asymmetric smiles.
        teeth = np.zeros_like(self.rest)
        teeth[self.lower] = -0.41 * self.jaw[self.lower]
        teeth[self.upper, 1] = 0.137
        yield "Art.Incisors", ("mouthSmileLeft", "mouthSmileRight", "jawOpen"), "0.5*(a+b)*c", teeth

    def accents(self):
        """Linear RGB multipliers on moving skin, not on lashes or eyes."""
        u, y = self.u, self.y
        face = self.skin * ramp(6.78, 9.03, self.z)
        grin = np.ones_like(self.rest)
        close = np.ones_like(self.rest)

        def tint(dst, cx, cy, width, height, color):
            weight = np.exp(-((u - cx) / width) ** 2 - ((y - cy) / height) ** 2)
            dst += (face * weight)[:, None] * color

        # The raised lower lid catches light above the crease. The two short
        # lines at the outer canthus spread out toward the temple.
        rim = ramp(1.34, 2.24, u) * ramp(5.03, 3.95, u) * face
        line = y - 147.21 - 0.21 * (u - 3.09) ** 2
        grin += (rim * np.exp(-((line - 0.285) / 0.31) ** 2))[:, None] * [0.13, 0.18, 0.22]
        grin -= (rim * np.exp(-(line / 0.162) ** 2))[:, None] * [0.46, 0.63, 0.67]
        fold = y - 148.28 + 0.245 * (u - 4.31)
        fan = np.exp(-(fold / 0.084) ** 2) + 0.65 * np.exp(-((fold + 0.35 - 0.10 * (u - 4.31)) / 0.096) ** 2)
        grin -= (fan * self.oval(4.76, 148.22, 0.63, 0.76))[:, None] * [0.35, 0.59, 0.58]
        tint(grin, 3.17, 147.91, 1.37, 0.42, [0.08, 0.11, 0.14])
        tint(grin, 3.03, 149.86, 1.56, 0.50, [0.25, 0.23, 0.22])
        tint(grin, 3.42, 150.42, 1.93, 0.45, [0.44, 0.55, 0.53])
        tint(grin, 4.28, 150.56, 0.72, 0.47, [0.30, 0.28, 0.29])
        tint(grin, 1.94, 150.22, 0.84, 0.41, [-0.04, -0.04, -0.05])
        tint(grin, 3.56, 149.50, 1.15, 0.54, [-0.08, -0.07, -0.06])
        tint(grin, 4.68, 148.82, 0.83, 0.49, [-0.09, -0.08, -0.09])

        # Nasolabial curve follows the lip corners, fading at the ala.
        crease = u - 2.88 + 0.25 * (y - 142.5) + 0.14 * (y - 142.5) ** 2
        dimple = self.oval(2.4, 143.43, 1.25, 1.47) * np.exp(-(crease / 0.18) ** 2)
        dimple *= 1 - 0.85 * ramp(142.46, 143.87, y)
        grin -= dimple[:, None] * [0.21, 0.41, 0.36]
        tint(grin, 1.96, 142.28, 0.63, 0.62, [-0.21, -0.15, -0.12])
        tint(grin, 0.25, 141.73, 1.74, 0.89, [-0.17, -0.08, -0.08])
        tint(grin, 1.20, 145.31, 1.10, 0.77, [-0.17, -0.17, -0.13])
        tint(grin, 0.09, 142.11, 2.10, 0.22, [0.68, 0.53, 0.44])
        tint(grin, 1.87, 142.94, 0.60, 0.44, [-0.24, -0.30, -0.30])
        tint(grin, 0.07, 143.70, 0.64, 0.91, [-0.17, -0.16, -0.15])
        tint(grin, 1.86, 141.73, 0.85, 0.50, [-0.15, -0.18, -0.21])
        tint(grin, 0.12, 142.54, 0.54, 0.47, [0.13, 0.15, 0.17])
        tint(grin, 2.52, 142.74, 0.51, 0.79, [-0.14, -0.15, -0.15])
        tint(grin, 2.58, 145.42, 1.08, 1.51, [-0.10, -0.12, -0.12])
        yield "Smile", grin, ("mouthSmileLeft", "mouthSmileRight", "cheekSquintLeft", "cheekSquintRight"), "(a+b)*(.225+.1375*(c+d))"

        # Unfolding the upper lid changes its pigment and the contact shadow.
        tint(close, 3.45, 148.08, 1.38, 0.72, [0.15, 0.14, 0.13])
        tint(close, 3.02, 149.35, 1.59, 0.56, [-0.01, -0.13, -0.23])
        tint(close, 3.13, 149.03, 1.48, 0.24, [-0.09, -0.13, -0.15])
        tint(close, 3.02, 149.21, 1.83, 0.18, [0.15, 0.14, 0.15])
        tint(close, 3.13, 147.53, 1.96, 0.54, [0.07, 0.08, 0.08])
        tint(close, 1.60, 148.81, 0.53, 0.68, [0.08, 0.09, 0.09])
        tint(close, 2.17, 149.18, 0.94, 0.33, [-0.14, -0.14, -0.16])
        tint(close, 3.17, 149.74, 1.32, 0.34, [0.05, 0.05, 0.05])
        tint(close, 1.88, 150.23, 0.64, 0.43, [-0.07, -0.06, -0.05])
        tint(close, 4.23, 150.56, 0.91, 0.49, [-0.25, -0.28, -0.30])
        tint(close, 3.02, 150.34, 0.92, 0.41, [0.14, 0.15, 0.16])
        tint(close, 3.43, 148.52, 1.43, 0.31, [-0.14, -0.17, -0.21])
        tint(close, 4.96, 149.62, 1.0, 0.86, [-0.19, -0.26, -0.33])
        tint(close, 3.22, 148.23, 1.47, 0.26, [-0.27, -0.26, -0.30])
        for side, sign in (("Left", 1), ("Right", -1)):
            local = 1 + (close - 1) * ramp(0, 0.9, self.x * sign)[:, None]
            yield "Blink" + side, local, ("eyeBlink" + side,), "a*a*(3-2*a)"

    def keys(self):
        yield from self.mouth()
        yield from self.lids("Left", 1)
        yield from self.lids("Right", -1)
