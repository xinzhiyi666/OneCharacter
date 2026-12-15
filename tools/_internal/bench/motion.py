"""Geometry continuity at increasing sample rates and realized motion coverage."""

from itertools import combinations

import numpy as np

from .protocol import FPS, save_csv, targets

MIN_TRAVEL = 0.5  # mm between endpoints
RATES = (24, 48, 96, 192)


def jerk(points):
    """Discrete, duration- and distance-normalized squared jerk integral."""
    distance = np.linalg.norm(points[-1] - points[0])
    if distance < MIN_TRAVEL:
        return None
    return float((len(points) - 1) ** 5 * np.square(np.diff(points, n=3, axis=0)).sum() / distance**2)


def describe(points, rate):
    travel = np.linalg.norm(points[-1] - points[0])
    steps = {hz: np.linalg.norm(np.diff(points[:: rate // hz], axis=0), axis=1) for hz in RATES}
    # Deviation from the linear interpolation of adjacent samples; unlike step
    # length this vanishes at constant velocity. Smooth curvature can still contribute.
    residual = np.linalg.norm(np.diff(points, n=2, axis=0), axis=1) / 2.0
    active = travel >= MIN_TRAVEL
    return dict(
        residual_mm=float(residual.max()),
        residual_sample=int(residual.argmax()) + 1,
        travel_mm=travel,
        active=int(active),
        **{f"peak{hz}_mm": steps[hz].max() for hz in RATES},
        ratio=steps[192].max() / steps[24].max() if active and steps[24].max() > 0 else None,
        jerk24=jerk(points[:: rate // FPS]),
        jerk192=jerk(points),
        worst_t=(int(steps[192].argmax()) + 0.5) / rate,
    )


def metrics(source):
    rate = int(source["rate"])
    if rate != RATES[-1]:
        raise ValueError(f"Expected {RATES[-1]} Hz")
    _, values, cues, peaks = targets()
    pairs, traces, clip = source["pairs"], source["traces"], source["clip"]
    probes, supported = source["probes"], source["supported"]
    if not np.array_equal(pairs, list(combinations(range(11), 2))):
        raise ValueError("Expected each of the 55 cue pairs exactly once, in protocol order")
    if list(probes) != [
        "mouthSmileLeft",
        "mouthSmileRight",
        "eyeBlinkLeft",
        "eyeBlinkRight",
        "jawOpen",
        "browInnerUp",
    ]:
        raise ValueError("Missing or reordered motion probes")
    if supported.shape != (len(peaks[0]),) or supported.dtype != np.bool_:
        raise ValueError("Expected a boolean support flag for every control")
    if (
        traces.shape != (55, rate + 1, 6, 3)
        or clip.shape != (len(values), 6, 3)
        or not np.isfinite(traces).all()
        or not np.isfinite(clip).all()
    ):
        raise ValueError("Expected 55 complete transitions and a 288-frame probe sequence")
    records = []
    for (end, start), trace in zip(pairs, traces, strict=True):
        unsupported = (peaks[start] != peaks[end]) & ~supported
        for idx, probe in enumerate(probes):
            records.append(
                dict(
                    start=cues[start],
                    end=cues[end],
                    probe=probe,
                    supported=int(not unsupported.any()),
                    **describe(trace[:, idx], rate),
                )
            )
    # The review clip includes holds and intentionally different onset lengths.
    # Keep it distinct from the controlled, one-second, minimum-jerk probes.
    steps = np.linalg.norm(np.diff(clip, axis=0), axis=2)
    moving = np.any(np.diff(values, axis=0) != 0, axis=1)
    frames = [
        dict(frame=i + 1, moving=int(moving[i]), max_mm=row.max(), **dict(zip(probes, row, strict=True)))
        for i, row in enumerate(steps)
    ]
    return records, frames


def summarize(out):
    with np.load(out / "geometry.npz") as source:
        records, frames = metrics(source)
    save_csv(out / "transitions.csv", records)
    save_csv(out / "clip-motion.csv", frames)
