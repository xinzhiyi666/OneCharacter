"""Review crease continuity without fitting a camera or changing benchmark scores."""

import cv2
import numpy as np

from _internal.bench import camera, eyelids, flicker, photometry, protocol
from _internal.bench.references import detector, load_image


def bend(fold):
    """Largest departure from the midpoint of neighbours two arc pixels away."""
    points = np.asarray(fold)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    centers = np.arange(2, arc[-1] - 2, 0.25)
    if not len(centers):
        raise ValueError("Eyelid curve too short to check")
    samples = np.stack([centers - 2, centers, centers + 2])
    left, mid, right = np.stack([np.interp(samples, arc, axis) for axis in points.T], axis=-1)
    deviation = np.linalg.norm(mid - (left + right) / 2, axis=1)
    i = deviation.argmax()
    return dict(bend_px=float(deviation[i]), x=float(mid[i, 0]), y=float(mid[i, 1]))


def _height(trace, side, x):
    upper = np.asarray(trace["rims"][2 * side])
    fold = np.asarray(trace["folds"][side])
    return np.interp(x, *upper.T) - np.interp(x, *fold.T)


def motion(previous, current, side, forward, backward):
    """Follow the underlying pixels. Compare only the shared, resolved branch."""
    def advect(points, flow):
        delta = cv2.remap(flow, points[:, None].astype(np.float32), None, cv2.INTER_LINEAR)
        return points + delta[:, 0]

    p = np.asarray(previous["folds"][side])
    q = np.asarray(current["folds"][side])
    mapped = advect(p, forward)
    consistent = np.linalg.norm(p - advect(mapped, backward), axis=1) <= 1
    x, y = mapped.T
    valid = consistent & (q[0, 0] <= x) & (x <= q[-1, 0])
    valid &= (_height(previous, side, p[:, 0]) > 1) & (_height(current, side, x) > 1)
    tip = 0 if side == 0 else -1
    # A retreating endpoint can reflect a fold merging with the lash.
    # Keep it separate even if the shared region is empty.
    return dict(
        shared=int(valid.sum()),
        drift_px=float(np.max(np.abs(y[valid] - np.interp(x[valid], *q.T)))) if valid.any() else "",
        tip_px=float(np.linalg.norm(mapped[tip] - q[tip])) if consistent[tip] else "",
    )


def check(out):
    """Rank locations for review. No temporal filtering of the measured curves."""
    cv2.setNumThreads(2)
    index = protocol.read(out / "frames/index.json")
    names, values, cues = protocol.controls()
    if index["controls"] != protocol.sha(protocol.FACE_CSV) or len(index["first"]) != len(cues):
        raise ValueError("Re-render with the current expression controls before checking eyelids")
    moving = np.flatnonzero(np.any(np.diff(values, axis=0), axis=1)) + 1
    calibration = protocol.read(out / "calibration.json")
    base, lut = np.asarray(calibration["matrix"]), photometry.lookup(calibration["color"])
    dest = out / "eye-check"
    stills, transitions = [], []
    sides = ("screen-left", "screen-right")
    with detector() as detect:
        def trace(image, name):
            result = eyelids.trace(image, eyelids.seeds(detect(image)[0]))
            if result is None:
                raise ValueError(f"Missing face for {name}")
            return result

        for cue in protocol.rows(out / "scores.csv"):
            number = cue["cue"][:2]
            for name, path in (("reference", out.parent / "ref" / f"{number}.png"),
                               ("selected", out / "chosen" / f"{number}-joint.png")):
                curves = trace(load_image(path), path)
                for side, fold in zip(sides, curves["folds"], strict=True):
                    stills.append(dict(cue=cue["cue"], image=name, eye=side, **bend(fold)))

        def frame(i):
            stem = protocol.stem(index["first"][i], camera.FRONT)
            image = camera.project(load_image(out / "frames" / (stem + ".png")), base, lut)
            return image, trace(image, stem)

        previous, before = frame(0)
        for i in moving:
            image, current = frame(i)
            forward, backward = flicker.flow_pair(previous, image)
            for j, side in enumerate(sides):
                channel = names.index("eyeBlinkRight" if j == 0 else "eyeBlinkLeft")
                blink = max(values[i - 1:i + 1, channel]) >= 0.5
                transitions.append(dict(
                    frame=int(i), cue=cues[i], eye=side, blink=int(blink),
                    **bend(current["folds"][j]), **motion(before, current, j, forward, backward),
                ))
            previous, before = image, current

    protocol.save_csv(dest / "stills.csv", stills)
    protocol.save_csv(dest / "transitions.csv", transitions)
    for metric in ("bend_px", "drift_px", "tip_px"):
        rows = [r for r in transitions if not r["blink"] and r[metric] != ""]
        if rows:
            peak = max(rows, key=lambda r: r[metric])
            print(out.parent.name, metric, len(rows), "samples; peak", round(peak[metric], 3),
                  "at frame", peak["frame"], peak["eye"])
