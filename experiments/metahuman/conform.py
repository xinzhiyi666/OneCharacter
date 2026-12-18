"""Warp the same MetaHuman cage for all poses. No expression art or scores are read."""

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates

from surface import ortho

# Neutral-only correspondences: 800 px orthographic template and two Rodin busts.
# Rows are landmarks in the geometric projections, NOT in the benchmark illustrations.
MARKS = np.array(
    [
        # UE MH.6    Heartwing     Skye
        [220, 278, 222, 374, 230, 337],  # lateral canthus
        [335, 285, 341, 378, 355, 347],
        [275, 255, 282, 347, 287, 306],
        [275, 291, 282, 383, 290, 351],
        [465, 285, 481, 377, 496, 347],
        [580, 278, 591, 368, 611, 337],
        [525, 256, 532, 345, 548, 309],
        [525, 291, 532, 380, 548, 352],
        [249, 208, 259, 292, 280, 254],  # brow
        [551, 208, 554, 291, 560, 254],
        [400, 298, 411, 387, 422, 351],
        [400, 405, 413, 508, 424, 475],
        [325, 426, 337, 531, 360, 497],
        [475, 426, 485, 532, 487, 496],
        [400, 456, 412, 551, 423, 522],
        [299, 550, 316, 641, 336, 607],  # oral commissures and lip seam
        [501, 550, 505, 641, 504, 609],
        [357, 542, 366, 633, 381, 600],
        [443, 542, 454, 633, 461, 599],
        [400, 544, 411, 636, 421, 604],
        [400, 502, 411, 608, 421, 578],
        [400, 585, 411, 672, 421, 644],
        # Match the steep depth drop under the jaw, not the earlier shading edge.
        [400, 732, 409, 800, 422, 764],
        [270, 688, 284, 758, 292, 714],
        [530, 690, 542, 758, 543, 721],
        [160, 549, 189, 635, 200, 608],
        [640, 549, 630, 635, 641, 608],
        [125, 395, 155, 484, 163, 452],
        [675, 395, 665, 484, 680, 452],
        [108, 225, 150, 304, 157, 274],
        [692, 225, 670, 304, 681, 274],
        [400, 78, 410, 152, 420, 123],
        [89, 348, 95, 435, 105, 395],
        [711, 348, 726, 435, 734, 395],
        [400, 833, 410, 918, 420, 883],
    ],
    float,
)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def look(field, x, y):
    return map_coordinates(field, (y, x), order=1, mode="nearest")


class Conform:
    def __init__(self, actor, rig, mesh):
        self.actor = actor
        heart = actor == "heartwing"
        self.origin = np.array((410, 365) if heart else (420, 330))
        self.depth = -1.00 if heart else 0.68
        # Sample a single face cage, then constrain each orbit in 3D.
        src = MARKS[:, :2]
        dst = MARKS[:, 2:4] if heart else MARKS[:, 4:6]
        rbf = RBFInterpolator(src, dst - src, smoothing=80, kernel="thin_plate_spline")
        y, x = np.indices((800, 800))
        self.dx, self.dy = rbf(np.column_stack((x.ravel(), y.ravel()))).T.reshape(2, 800, 800)
        face = rig.rest[rig.ranges["head"]]
        _, _, base = ortho(face, rig.faces["head"], (-10, 136, 10, 156), 800, 800)
        _, _, depth = ortho(mesh.vertices, mesh.faces, (-0.55, 0.46, 0.55, 1.56), 800, 800)
        dz = look(depth / 0.055, x + self.dx, y + self.dy) - base - self.depth
        weight = (np.isfinite(dz) & (np.abs(dz) < 1.85) & (base > 4)).astype(float)
        weight *= smooth(148, 245, y) * smooth(699, 656, y) * smooth(665, 619, 400 + abs(x - 400))
        weight *= 0.2 + 0.8 * smooth(26, 66, np.hypot(abs(x - 400) - 125, (y - 280) * 1.7))
        # Low frequencies constrain the scan profile. Keep eyelid and lip
        # clearance from the template, even when the source has a sealed mouth.
        self.dz = gaussian_filter(np.nan_to_num(dz) * weight, 14) / (gaussian_filter(weight, 14) + 0.04)

        # The canthi constrain the face, NOT the aspect ratio of an eyeball.
        # Register the eye joints as a pair; carry the near lid skin, tear ducts
        # and moving rim through the same local similarity as each globe.
        joints = [rig.reader.getJointName(i) for i in range(rig.reader.getJointCount())]
        self.pivots = np.array([
            np.linalg.inv(rig.bind_inv[joints.index(f"FACIAL_{side}_EyeParallel")])[:3, 3]
            for side in ("L", "R")
        ])
        self.socket_scale = 1.076 if heart else 1.087
        poles = self.face_cage(self.pivots + [0, 0, 1.35])
        centers = poles.copy()
        side = np.array([1, -1])
        centers[:, 0] = poles[:, 0].mean() - (0.068 if heart else 0.035) + side * (3.041 if heart else 2.923)
        centers[:, 1] = poles[:, 1].mean() + side * (0.052 if heart else 0.020) - (0.111 if heart else 0.228)
        centers[:, 2] -= 1.35 * self.socket_scale + (0.052 if heart else 0.078)
        self.centers = centers

    def face_cage(self, p):
        x, y, z = p.T
        u, v = 400 + 40 * x, (156 - y) * 40
        front = smooth(-2, 5, z) * smooth(133, 138, y)
        dx = (look(self.dx, u, v) + 400 - self.origin[0]) / 40
        dy = (look(self.dy, u, v) + 280 - self.origin[1]) / 40
        dz = look(self.dz, u, v)
        return np.column_stack((x + front * dx, y - front * dy, z + front * dz))

    def apply(self, p):
        mapped = self.face_cage(p)
        for side, (pivot, center) in enumerate(zip(self.pivots, self.centers)):
            local = p - pivot
            radius = np.linalg.norm(local, axis=1)
            ids = radius < 2.94
            q = local[ids] * self.socket_scale
            # Roll the socket, without shearing it, toward the outer canthus.
            sign = 1 if side == 0 else -1
            roll = (0.025 if self.actor == "heartwing" else 0.009) * sign
            c, s = np.cos(roll), np.sin(roll)
            q[:, :2] = q[:, :2] @ np.array([[c, s], [-s, c]])
            # Shape the skin in an eye-local frame. Carry the tear duct and
            # both margins together at each corner, even through a full blink.
            heart = self.actor == "heartwing"
            outward = sign * q[:, 0]
            height = q[:, 1]
            duct = smooth(0.42, 1.43, -outward) * smooth(1.18, 0.38, abs(height))
            tail = smooth(0.36, 1.45, outward) * smooth(1.18, 0.37, abs(height))
            height -= (0.107 if heart else 0.184) * duct
            height -= (0.035 if heart else 0.066) * tail
            # Narrow the aperture in the outer fifth without closing the
            # centre. The same smooth map applies above and below the rim.
            narrowing = np.exp(-((outward - 0.89) / 0.61) ** 2) * smooth(1.45, 0.66, abs(height))
            height -= (0.061 if heart else 0.112) * (height + 0.263) * narrowing
            # Extend the lateral sweep without tipping up the outer end.
            q[:, 0] *= 1 + (0.025 if heart else 0.086) * tail
            # Carry the inner rim towards the nose more than the tip itself:
            # a longer aperture, without a longer strip of exposed caruncle.
            inner = np.exp(-((outward + 1.00) / 0.41) ** 2) * smooth(1.04, 0.39, abs(height))
            q[:, 0] += sign * ((0.018 if heart else 0.071) * duct - (0.044 if heart else 0.064) * inner)
            # Near the tear duct, blend across the nasal bridge rather than
            # along depth: the latter can fold one corner back onto itself.
            w = smooth(2.28, 1.51, radius[ids])
            bridge = smooth(0.86, 1.39, -outward) * smooth(1.85, 0.78, abs(height))
            bridge *= smooth(2.94, 2.27, radius[ids])
            w += bridge * (smooth(2.86, 1.08, -outward) - w)
            mapped[ids] += w[:, None] * (center + q - mapped[ids])
        return mapped

    def to_source(self, p):
        return p * np.array([0.055, 0.055, 0.055]) + np.array(
            [
                (self.origin[0] - 400) * 0.001375,
                1.56 - self.origin[1] * 0.001375 - 149 * 0.055,
                self.depth * 0.055,
            ]
        )
