"""Bounded orthographic camera search. Never optimize the rig or its colors."""

import math
from functools import lru_cache

import cv2
import numpy as np
from scipy.optimize import minimize

from .protocol import DONORS, SIZE, VIEWS, dump, read, save_csv, stem, targets
from .references import detector, framing, load_image, write_image

ZERO = (0.0, 0.0, 0.0, 0.0)
LIMITS = np.array([12.0, 12.0, 0.06, 3.0])  # px, px, relative zoom, degrees
FRONT = (0, 0)


def compose(base, params):
    dx, dy, zoom, roll = params
    center = (SIZE * 0.5, SIZE * 0.5)
    mat = cv2.getRotationMatrix2D(center, float(roll), float(1 + zoom))
    mat[:, 2] += [dx, dy]
    return mat @ np.vstack([base, (0, 0, 1)])


def project(image, matrix):
    return cv2.warpAffine(image, matrix, (SIZE, SIZE), flags=cv2.INTER_LINEAR)


def psnr(a, b, mask):
    mse = cv2.norm(a, b, cv2.NORM_L2SQR, mask) / (3 * cv2.countNonZero(mask))
    return 10 * math.log10(255.0**2 / max(mse, 1e-12))


class CameraFit:
    def __init__(self, ref, mask):
        self.ref, self.mask = ref, mask
        # Deterministic subsampling for the proposal only. Accept and rank with
        # full-resolution masked PSNR, including the unchanged camera.
        y, x = np.nonzero(mask[::3, ::3])
        self.xy = np.array([3 * x, 3 * y, np.ones_like(x)], dtype=np.float32)
        self.colors = np.ascontiguousarray(ref[3 * y, 3 * x, :][:, None, :])

    def search(self, image, base):
        def objective(x):
            inv = cv2.invertAffineTransform(compose(base, x * LIMITS)).astype(np.float32)
            coords = np.ascontiguousarray((inv @ self.xy).T[:, None, :])
            prediction = cv2.remap(image, coords, None, cv2.INTER_LINEAR)
            return cv2.norm(prediction, self.colors, cv2.NORM_L2SQR) / len(coords)

        opt = minimize(
            objective,
            ZERO,
            method="Powell",
            bounds=[(-1, 1)] * 4,
            options={"xtol": 0.01, "ftol": 0.0002, "maxfev": 120},
        )

        def score(params):
            return psnr(self.ref, project(image, compose(base, params)), self.mask)

        locked = score(ZERO)
        proposal = opt.x * LIMITS
        best = score(proposal)
        return (best, proposal, locked) if best > locked else (locked, ZERO, locked)


def search(out):
    ref_dir = out.parent / "ref"
    plan = read(ref_dir / "plan.json")
    index = read(out / "frames/index.json")
    if index["controls"] != plan["controls"]:
        raise ValueError("Frame/reference controls mismatch")
    _, _, cues, _ = targets()

    @lru_cache(maxsize=12)
    def get(i, view):
        return load_image(out / "frames" / (stem(index["first"][i], view) + ".png"))

    with detector() as predict:
        points, _ = predict(get(0, FRONT))
        if points is None:
            raise ValueError("Neutral face not found; check camera framing")
    initial = framing(points)
    neutral = CameraFit(load_image(ref_dir / "01.png"), load_image(ref_dir / "01-mask.png", True))
    _, offset, _ = neutral.search(get(0, FRONT), initial)
    base = compose(initial, offset)
    dump(
        out / "calibration.json",
        dict(matrix=base.tolist(), initial=initial.tolist(), offset=list(offset), bounds=LIMITS.tolist()),
    )
    candidates, selected = [], []
    for i, pose in enumerate(plan["poses"]):
        cue = cues[i]
        ref = load_image(ref_dir / f"{i + 1:02d}.png")
        mask = load_image(ref_dir / f"{i + 1:02d}-mask.png", True)
        fit = CameraFit(ref, mask)
        cache = {}
        options = []
        for frame in sorted(pose["window"], key=lambda f: (abs(f - pose["anchor"]), f)):
            for view in VIEWS:
                key = (index["first"][frame], view)
                if key not in cache:
                    cache[key] = fit.search(get(frame, view), base)
                score, params, original = cache[key]
                row = dict(
                    cue=cue,
                    frame=frame,
                    first=key[0],
                    yaw=view[0],
                    pitch=view[1],
                    dx=params[0],
                    dy=params[1],
                    zoom=params[2],
                    roll=params[3],
                    psnr=score,
                    unadjusted_psnr=original,
                )
                candidates.append(row)
                options.append(row)

        winner = max(options, key=lambda r: r["psnr"])
        view = winner["yaw"], winner["pitch"]
        params = [winner[k] for k in ("dx", "dy", "zoom", "roll")]
        pred = project(get(winner["frame"], view), compose(base, params))
        write_image(out / "chosen" / f"{i + 1:02d}-joint.png", pred)
        selected.append(dict(**winner, subset="source" if i + 1 in DONORS else "other", mode="joint"))
        print(cue, "joint PSNR:", round(winner["psnr"], 3), flush=True)
    save_csv(out / "candidates.csv", candidates)
    save_csv(out / "chosen.csv", selected)


def search_scans(out):
    """No temporal search: independent head meshes have no common frame axis."""
    ref_dir = out.parent / "ref"
    poses = read(ref_dir / "plan.json")["poses"]
    selected, candidates, bases = [], [], {}
    with detector() as predict:
        for cue in sorted(DONORS):
            ref = load_image(ref_dir / f"{cue:02d}.png")
            mask = load_image(ref_dir / f"{cue:02d}-mask.png", True)
            fit = CameraFit(ref, mask)
            best = -np.inf
            for view in VIEWS:
                image = load_image(out / "frames" / (stem(cue, view) + ".png"))
                if view == FRONT:
                    xy, _ = predict(image)
                    if xy is None:
                        raise ValueError(f"Cannot find frontal face in donor {cue}")
                    base = framing(xy)
                    bases[str(cue)] = base.tolist()
                score, params, original = fit.search(image, base)
                row = dict(
                    cue=poses[cue - 1]["cue"],
                    frame=None,
                    first=cue,
                    yaw=view[0],
                    pitch=view[1],
                    dx=params[0],
                    dy=params[1],
                    zoom=params[2],
                    roll=params[3],
                    psnr=score,
                    unadjusted_psnr=original,
                )
                candidates.append(row)
                if score > best:
                    best, winner = score, row
                    pred = project(image, compose(base, params))
            write_image(out / "chosen" / f"{cue:02d}-scan.png", pred)
            selected.append(dict(**winner, subset="source", mode="scan"))
    save_csv(out / "chosen.csv", selected)
    save_csv(out / "candidates.csv", candidates)
    dump(out / "calibration.json", dict(matrices=bases, bounds=LIMITS.tolist()))
