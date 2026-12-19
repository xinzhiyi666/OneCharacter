"""Sample a portable Blender control rig from Epic's nonlinear solver."""

import argparse
import json

from common import ACTORS, DNA, METRES_PER_UNIT, RIGS, provenance
from conform import Conform, smooth
from epic import EpicRig
from eyelashes import RIMS, lid_quads, upper_sections
from materials import bake, enamel_atlas, eye_atlas, islands
from surface import source_mesh
from unwrap import relax

import numpy as np


# Use anatomical interactions, not targets fitted to the measured drawings.
def interactions():
    yield "jawOpen", "mouthClose"
    for side in ("Left", "Right"):
        for name in ("mouthSmile", "mouthLowerDown", "mouthUpperUp", "mouthFrown", "mouthPress"):
            yield "jawOpen", name + side
        yield "browInnerUp", "browOuterUp" + side
        yield "browInnerUp", "eyeWide" + side
        yield "browInnerUp", "mouthFrown" + side
        for a, b in (
            ("mouthSmile", "mouthUpperUp"),
            ("eyeBlink", "cheekSquint"),
            ("eyeBlink", "eyeSquint"),
            ("eyeSquint", "cheekSquint"),
            ("browDown", "eyeSquint"),
            ("mouthSmile", "cheekSquint"),
            ("eyeWide", "browOuterUp"),
        ):
            yield a + side, b + side
    for name in (
        "mouthSmile",
        "mouthLowerDown",
        "mouthUpperUp",
        "mouthPress",
        "mouthFrown",
        "browDown",
        "browOuterUp",
        "eyeWide",
    ):
        yield name + "Left", name + "Right"
    for name in ("mouthPucker", "tongueOut", "mouthFunnel"):
        yield "jawOpen", name


def samples(rig):
    buttons = dict(zip(rig.names, np.eye(52), strict=True))
    yield "Basis", (), np.zeros(52)
    for n, w in buttons.items():
        yield n, (n,), w
    for n, w in buttons.items():
        yield "Mid." + n, (n, n), 0.5 * w
    for a, b in interactions():
        yield "Mix." + a + "." + b, (a, b), buttons[a] + buttons[b]


def topology(rig):
    faces, uv, ids = [], [], []
    for name, sl in rig.ranges.items():
        f = rig.faces[name]
        if name == "head":
            label = np.zeros(len(f), int)
        elif name == "teeth":
            # The MH.6 UV charts separate upper/lower teeth, tongue and palate.
            label = np.choose(islands(rig, name), [1, 2, 1, 2, 3, 3])
        else:
            label = np.full(len(f), 4)
        faces.append(f + sl.start)
        uv.append(rig.uv[name])
        ids.append(label)
    used, remap = np.unique(np.concatenate(faces), return_inverse=True)
    return dict(
        faces=remap.reshape(-1, 3).astype(np.int32),
        uv=np.concatenate(uv).astype(np.float32),
        material=np.concatenate(ids).astype(np.int32),
        used=used,
    )


def sculpt_outline(actor, points):
    """Shape the neutral mandibular envelope, leaving the lips, ears and neck free."""
    x, y, z = points.T
    flank = abs(x)
    front = smooth(-0.9, 2.3, z)
    jaw = front * smooth(137.2, 140.0, y) * smooth(150.0, 146.0, y)
    if actor == "skye":
        # Follow the change in width down the ramus, fading into the chin.
        cheek = smooth(2.2, 5.37, flank) * (1 - 0.71 * smooth(6.4, 7.4, flank))
        lower = smooth(145.0, 141.3, y)
        x -= jaw * cheek * (np.sign(x) * (0.382 + 0.176 * lower) + 0.070)
        y += 0.215 * jaw * smooth(142.55, 140.1, y) * smooth(1.0, 3.1, flank)
        y += 0.119 * front * smooth(141.5, 139.1, y) * smooth(137.6, 138.96, y)
    else:
        # Round the flat underside, without pushing the chin forwards.
        pad = np.exp(-((y - 138.92) / 1.36) ** 2) * smooth(4.7, 8.2, z)
        y -= 0.228 * pad * np.exp(-((x - 0.38) / 2.12) ** 2)
        edge = jaw * smooth(1.8, 4.7, flank) * smooth(7.2, 5.5, flank)
        x += edge * smooth(145.5, 142.2, y) * (0.067 - 0.154 * np.sign(x))


def soften_folds(actor, triangles, rest, delta):
    """Fair the return of the upper fold without crossing the eyelid margin."""
    quads = lid_quads(triangles)
    for upper, _ in RIMS.values():
        # Leave the lash roots at row 0 and the orbital skin at row 13.
        rows = upper_sections(quads, rest, upper)[:, 1:]
        s = np.linspace(0, 1, len(rows))
        fade = smooth(-0.08, 0.14, s) * smooth(1.08, 0.78, s)
        medial = smooth(0.54, 0.08, s)
        # Ease the fold towards the lash line in height, keeping a soft
        # indentation in depth which tapers away towards the tear duct.
        crown = np.exp(-((s - 0.43) / 0.24) ** 2)
        depth = (0.176 if actor == "heartwing" else 0.19) + 0.26 * medial + 0.117 * crown
        blend = fade[:, None] * np.column_stack((0.4 * depth, 0.88 + 0.10 * medial, depth))
        t = np.repeat(np.linspace(0, 1, rows.shape[1])[:, None], 3, axis=1)
        t[:, 1] = [0, 0.058, 0.112, 0.164, 0.214, 0.263, 0.308, 0.325, 0.366, 0.451, 0.589, 0.77, 1]
        t = np.tile(t, (len(rows), 1, 1))
        bias = 0.038 * medial + (0.088 if actor == "heartwing" else 0.044) * crown
        bias -= 0.063 * smooth(0.50, 0.79, s) * smooth(1.02, 0.76, s)
        t[:, :, 1] -= bias[:, None] * np.sin(np.pi * t[:, :, 1])
        # A linear operation on vertex positions commutes with blending.
        # Apply it to all sampled deltas too, including half blinks.
        for p in (rest, delta):
            strip = p[..., rows, :]
            start = strip[..., :1, :]
            bridge = start + t * (strip[..., -1:, :] - start)
            p[..., rows, :] += blend[:, None, :] * (bridge - strip)


def smooth_brow_motion(rest, delta, names, skin):
    """Distribute the brow lift over the arch instead of kinking its medial end."""
    from scipy.spatial import cKDTree

    x, y, z = rest.T
    region = np.flatnonzero(skin & (abs(x) < 6) & (y > 149.57) & (y < 152.5) & (z > 6.0))
    local = rest[region]
    distance, neighbor = cKDTree(local).query(local, k=64)
    weights = np.exp(-(distance / 0.49) ** 2)
    weights /= weights.sum(axis=1, keepdims=True)
    strength = smooth(149.70, 150.13, y[region]) * smooth(152.33, 151.06, y[region])
    for i, name in enumerate(names):
        if "brow" not in name:
            continue
        lift = delta[i, region, 1]
        average = np.sum(lift[neighbor] * weights, axis=1)
        delta[i, region, 1] += 0.86 * strength * (average - lift)


def sculpt_skye_orbits(rest, head, eyes, centers):
    """Fit the neutral socket without scaling the globe or remapping any controls."""
    x, y, z = rest[head].T
    drop = 0.019
    # Reduce the broad infraorbital bulge, retaining the convex roll on the mobile skin.
    for sign, (cx, cy, cz) in zip((1, -1), centers, strict=True):
        lateral, height = sign * (x - cx), y - cy
        front = smooth(7.0, 8.5, z) * smooth(0.08, 1.10, sign * x)
        pad = smooth(-0.48, -1.0, height) * smooth(-2.05, -1.32, height)
        pad *= np.exp(-(lateral / 1.44) ** 4)
        arc = height + 1.08 - 0.143 * (lateral - 0.03) ** 2
        roll = smooth(-0.52, -0.83, height) * np.exp(-((lateral - 0.05) / 1.18) ** 4)
        roll *= np.exp(-((arc - 0.06) / 0.234) ** 2)
        bridge = np.exp(-((height - 0.15) / 1.6) ** 2 - ((lateral + 1.88) / 0.73) ** 2)
        ridge = np.exp(-((height - 1.65) / 0.63) ** 2 - ((lateral - 0.06) / 1.6) ** 4)
        rest[head, 2] += front * (0.028 * ridge - 0.115 * bridge - 0.178 * pad + 0.059 * roll)

        # Round the recessed temporal return into the sclera. Apply a smooth
        # depth falloff across the UV seam, including the shared rim vertices.
        recess = smooth(0.38, 0.86, lateral) * smooth(-0.82, -0.34, z - cz) * smooth(1.0, 0.02, z - cz)
        rest[head, 2] += 0.292 * recess * np.exp(-((lateral - 0.86) / 0.38) ** 2 - ((height + 0.29) / 0.76) ** 4)

        # Move the aperture, globe and optical pivot together, not the brow.
        radius = np.hypot((lateral - 0.10) / 1.23, height)
        rest[head, 1] -= drop * front * smooth(2.25, 1.23, radius) * smooth(1.66, 0.90, height)
    rest[eyes, 1] -= drop
    centers[:, 1] -= drop

    # Seat the whole brow including the tail on the fitted forehead.
    # The lower falloff ends above the moving crease.
    flank = abs(x)
    arch = smooth(6.4, 8.55, z) * smooth(0.08, 1.1, flank)
    arch *= smooth(149.62, 150.21, y) * smooth(152.48, 150.66, y)
    inner = arch * np.exp(-((flank - 1.53) / 1.26) ** 2)
    peak = arch * np.exp(-((flank - 2.92) / 1.19) ** 2)
    tail = arch * np.exp(-((flank - 4.32) / 1.37) ** 2)
    rest[head, 0] += 0.036 * inner * np.sign(x)
    rest[head, 1] -= 0.090 * inner + 0.030 * peak + 0.045 * tail - np.sign(x) * (0.025 * peak - 0.038 * tail)


def center_tongue(geo, rest, delta, names):
    """Pair the fitted tongue before converting its forward travel into a downward bend."""
    from scipy.optimize import linear_sum_assignment

    # The palate shares this material. Use only the blade's UV island.
    ids = np.unique(geo["faces"][(geo["material"] == 2) & (geo["uv"].mean(1)[:, 0] < 0.45)])
    points = rest[ids]
    mirror = np.array([-1.0, 1.0, 1.0])
    cost = np.sum((points[:, None] - points[None] * mirror) ** 2, axis=-1)
    _, pair = linear_sum_assignment(cost)
    if not len(ids) or not np.array_equal(ids[pair[pair]], ids):
        raise ValueError("Check the tongue chart: expected reciprocal pairs across the sagittal plane")

    # Preserve the root attachment and deliberate lateral jaw controls.
    front = smooth(5.25, 7.94, points[:, 2])
    amount = 0.25 * (front + front[pair])[:, None]

    def center(field):
        field[ids] += amount * (field[ids[pair]] * mirror - field[ids])

    center(rest)
    for name, field in zip(names, delta, strict=True):
        if name in {"jawOpen", "tongueOut", "Mid.jawOpen", "Mid.tongueOut", "Mix.jawOpen.tongueOut"}:
            center(field)


def packet(actor, rig, warp, geo, values, directory, origin):
    used = geo["used"]
    head = used < rig.ranges["head"].stop
    eyes = [np.flatnonzero((used >= rig.ranges[k].start) & (used < rig.ranges[k].stop))
            for k in ("left", "right")]
    centers = warp.centers.copy()
    keys = {}
    driver = {}
    for name, operands, pos in values:
        data = warp.apply(pos[used])
        if not operands:
            rest = data
            # Center each optical axis. Subsequent gaze is a rotation about
            # this pivot, not a blend of deformed copies of the eye surface.
            for j, ids in enumerate(eyes):
                local = pos[used[ids]] - warp.pivots[j]
                yaw = (-1 if j == 0 else 1) * 0.042
                c, s = np.cos(yaw), np.sin(yaw)
                local[:, [0, 2]] = local[:, [0, 2]] @ np.array([[c, -s], [s, c]])
                # The socket can follow a wider canthus span than the globe.
                # Preserve corneal depth, move the pivot with the eye, and
                # apply only one uniform scale in physical units.
                diameter = 0.0256 if actor == "heartwing" else 0.0252
                scale = diameter / (np.ptp(local[:, 0]) * METRES_PER_UNIT[actor])
                centers[j, 2] += local[:, 2].max() * (warp.socket_scale - scale)
                rest[ids] = centers[j] + local * scale
            continue
        diff = data - rest
        diff[eyes] = 0
        if len(operands) == 2:
            a, b = operands
            diff -= 0.5 * keys[a] if a == b else keys[a] + keys[b]
            if np.linalg.norm(diff, axis=1).max() < 0.006:
                continue
            driver[name] = operands
        keys[name] = diff.astype(np.float32)
    sculpt_outline(actor, rest[: np.count_nonzero(head)])
    delta = np.stack(list(keys.values()))
    soften_folds(actor, geo["faces"][geo["material"] == 0], rest, delta)
    smooth_brow_motion(rest, delta, keys, head)
    center_tongue(geo, rest, delta, keys)
    if np.any(delta[:, eyes]):
        raise ValueError("Skin correctives must not displace the rigid eyes")
    # The lower roll follows the skin rather than an additional painted line.
    x, y, z = rest[head].T
    dx = abs(x) - 3.16
    offset = y - 148.05 - 0.128 * dx**2
    band = smooth(1.6, 0.8, abs(dx)) * smooth(8.25, 9.5, z)
    rest[head, 2] += band * (
        0.023 * np.exp(-(offset / 0.203) ** 2) - 0.010 * np.exp(-((offset + 0.212) / 0.156) ** 2)
    )
    if actor == "skye":
        sculpt_skye_orbits(rest, head, eyes, centers)
    args = {k: v for k, v in geo.items() if k != "used"}
    args.update(
        rest=rest,
        skin=head,
        names=list(keys),
        delta=delta,
        drivers=json.dumps(driver),
        origin=warp.origin,
        depth=warp.depth,
        eye_ids=eyes,
        eye_centers=centers,
        actor=actor,
        export=json.dumps(origin, sort_keys=True),
    )
    np.savez(directory / "mesh.npz", **args)
    print(actor, "controls", len(rig.names), "correctives", len(driver), flush=True)
    return args


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--actor", choices=ACTORS, nargs="+", default=ACTORS)
    args = parser.parse_args()
    origin = provenance()
    rig = EpicRig(DNA)
    geo = topology(rig)
    values = [(n, p, rig.evaluate(w)) for n, p, w in samples(rig)]
    print("Epic LOD0 solve complete", flush=True)
    for actor in args.actor:
        directory = RIGS / actor
        directory.mkdir(exist_ok=True, parents=True)
        source = source_mesh(actor)
        warp = Conform(actor, rig, source)
        fitted = warp.apply(rig.rest[rig.ranges["head"]])
        chart = relax(fitted, rig.faces["head"], rig.uv["head"]).astype(np.float32)
        geo["uv"][geo["material"] == 0] = chart
        fitted_head = packet(actor, rig, warp, geo, values, directory, origin)
        bake(rig, warp, source, directory / "skin.png", chart, fitted_head["rest"])
        enamel_atlas(directory / "enamel.png", fitted_head)
        eye_atlas(directory / "iris.png", actor)


if __name__ == "__main__":
    main()
