"""Sample a portable Blender control rig from Epic's nonlinear solver."""

import argparse
import json

from common import ACTORS, DNA, METRES_PER_UNIT, RIGS, provenance
from conform import Conform, smooth
from epic import EpicRig
from materials import bake, eye_atlas, islands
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
    # Sculpt once, after subtracting the basis. Neither the upper crease nor
    # the lower roll should be subtracted again in each expression delta.
    x, y, z = rest[head].T
    dx = abs(x) - 3.16
    offset = y - 148.13 - 0.165 * dx**2
    band = smooth(1.6, 0.8, abs(dx)) * smooth(8.25, 9.5, z)
    rest[head, 2] += band * (
        0.034 * np.exp(-(offset / 0.196) ** 2) - 0.015 * np.exp(-((offset + 0.258) / 0.142) ** 2)
    )
    fold = y - 149.89 + 0.23 * dx**2
    rest[head, 1] -= band * 0.125 * np.exp(-(fold / 0.32) ** 2)
    args = {k: v for k, v in geo.items() if k != "used"}
    args.update(
        rest=rest,
        skin=head,
        names=list(keys),
        delta=np.stack(list(keys.values())),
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
        packet(actor, rig, warp, geo, values, directory, origin)
        bake(rig, warp, source, directory / "skin.png", chart)
        eye_atlas(directory / "iris.png", actor)


if __name__ == "__main__":
    main()
