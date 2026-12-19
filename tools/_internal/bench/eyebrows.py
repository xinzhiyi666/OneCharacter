"""Visible brow envelopes. Never used to move a camera or define a score mask."""

import cv2
import numpy as np

from . import contours
from .protocol import SIZE
from .regions import BROWS

INDICES = list(BROWS)


def seeds(points):
    return None if points is None else points[INDICES].round(5).tolist()


def _smooth(a, sigma):
    return cv2.GaussianBlur(a[:, None], (1, 0), sigma, borderType=cv2.BORDER_REPLICATE).ravel()


def _ridge(sample, prior):
    # Follow a continuous dark ridge between two lighter flanks. A crossing
    # lock can be darker than the brow but rarely follows the same tangent.
    shifts = np.arange(-10, 10.1, 0.5)
    heights = prior[:, None] + shifts
    line = sample(heights)

    def contrast(step):
        a = sample(heights - step)
        b = sample(heights + step)
        return 0.325 * (a + b) + 0.35 * np.minimum(a, b) - line

    signal = 0.60 * contrast(6) + 0.40 * contrast(9)
    cost = -np.clip(signal, 0, 65) + 0.24 * shifts**2
    back = np.zeros_like(cost, dtype=int)
    for i in range(1, len(prior)):
        penalty = cost[i - 1, :, None] + 28 * (heights[i - 1, :, None] - heights[i, None, :]) ** 2
        back[i] = penalty.argmin(0)
        cost[i] += penalty.min(0)
    pick = np.empty(len(prior), int)
    pick[-1] = cost[-1].argmin()
    for i in range(len(pick) - 1, 0, -1):
        pick[i - 1] = back[i, pick[i]]
    return _smooth(heights[np.arange(len(pick)), pick], 3.1)


def _profile(gray, loop):
    # Parametrize both brows from nose to temple, independent of image side.
    sign = np.sign(loop[0, 0] - loop[4, 0])
    knots = 0.5 * (loop[4::-1] + loop[5:])
    u = sign * knots[:, 0]
    if np.any(np.diff(u) <= 0) or u[-1] - u[0] < 12:
        return None
    x = np.arange(u[0] - 10, u[-1] + 15, 0.75)
    prior = _smooth(np.interp(x, u, knots[:, 1]), 5.0)

    def sample(y):
        xx = np.broadcast_to(sign * x[:, None], y.shape).astype(np.float32)
        return cv2.remap(gray, xx, y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    center = _ridge(sample, prior)
    pos = (x - u[0]) / (u[-1] - u[0])
    values = sample(center[:, None] + np.arange(-11, 11.01, 0.25))
    above = values[:, 4:18].mean(1)
    below = values[:, -18:-4].mean(1)
    low = values[:, 40:49].mean(1)
    flank = np.minimum(above, below)
    contrast = 0.35 * (above + below) + 0.30 * flank - low
    level = np.percentile(contrast[(pos > 0.14) & (pos < 0.77)], 68)
    support = _smooth(contrast, 2.5)
    good = (support > max(11, level * 0.25)) & (pos > -0.11) & (pos < 1.05)
    hits = np.flatnonzero(good)
    groups = np.split(hits, np.flatnonzero(np.diff(hits) > 12) + 1)
    core = max(groups, key=lambda p: np.minimum(support[p], 60).sum())
    if len(core) < 15:
        return None

    # Fine hairs cannot seed a brow but can continue an existing arc.
    # Only project a short tip when coverage ends; mark it as inferred.
    lo, end = core[0], core[-1]
    last = end
    while last + 1 < len(x) and last - end < 9 and support[last + 1] > max(4, 0.077 * level):
        last += 1
    skin = np.percentile(np.maximum(above, below), 80)
    hidden = (flank < 0.59 * skin) | (support < 0.20 * level)
    hi = last
    if (flank[end - 4:last + 1] < 0.64 * skin).mean() > 0.28:
        hi = min(last + 14, max(last + 3, np.searchsorted(x, u[-1] + 7)), len(x) - 1)
    elif support[last] > level * 0.20:
        hi = min(last + 3, len(x) - 1)
    hidden[last + 1:] = True
    visible = np.flatnonzero(~hidden & good)
    if len(visible) < 8 or visible[-1] < lo:
        return None
    slope = np.clip((center[end] - center[end - 12]) / 12, -0.05, 0.355)
    center[end + 1:hi + 1] = center[end] + slope * np.arange(1, hi - end + 1)
    center[:hi + 1] = _smooth(center[:hi + 1], 2.4)

    # The head is rounded, but the two edges meet in a fine, tapered tip.
    index = np.arange(len(x))
    head = np.clip((index - lo) / 9, 0, 1)
    feather = min(27, (hi - lo) // 4)
    span = np.clip((hi - index) / feather, 0, 1)
    taper = span * (0.94 + 0.06 * span)
    mix = (1 - span) ** 2 * (1 + 2 * span)

    def edge(table, background):
        found = table >= (low + 0.52 * np.maximum(background - low, 10))[:, None]
        width = np.where(found.any(1), found.argmax(1) * 0.25, 6)
        w = _smooth(np.interp(index, visible, np.clip(width[visible], 0.6, 7)), 4.0)
        return (w * (1 - mix) + mix * w[hi - feather] * taper) * np.sqrt(head * (2 - head))

    section = slice(lo, hi + 1)
    # Low contrast can simply mean the brow ended on clear skin. Dark flanks
    # instead indicate an obstruction, so the other brow must stop here too.
    tip = lo + np.flatnonzero(~hidden[section])[-1]
    tip_clear = not np.any(flank[tip:hi + 1] < 0.59 * skin)
    top = np.column_stack((sign * x, center - edge(values[:, 44::-1], above)))
    bottom = np.column_stack((sign * x, center + edge(values[:, 44:], below)))
    return dict(
        top=top[section].round(2).tolist(),
        bottom=bottom[section].round(2).tolist(),
        hidden=hidden[section].tolist(),
        tip_clear=tip_clear,
    )


def _peak(brow):
    """Locate the highest exposed upper edge; never score a hair-clipped tip."""
    if brow is None:
        return None
    arc = np.asarray(brow["top"])
    x, y = arc.T
    hidden = np.asarray(brow["hidden"], dtype=bool)
    visible = y[~hidden]
    if not len(visible) or np.ptp(visible) < 0.5:
        return None

    # Adjacent samples can swap order after rounding to 0.01 px. Locate
    # the crest before testing visibility, without picking the first tie.
    height = y - y.min()
    weights = np.maximum(0.1 - height, 0)
    band = np.flatnonzero(weights > 1e-8)
    if np.ptp(x[band]) > np.ptp(x) / 4 or height[band[0]:band[-1] + 1].max() > 0.4:
        return None  # No unique peak on a wide plateau or two distinct arches.
    point = np.average(arc, axis=0, weights=weights)
    distance = np.abs(x - point[0])
    if min(distance[0], distance[-1]) < 2 or np.any(hidden[distance <= 2]):
        return None
    return point.round(2).tolist()


def _peaks(brows):
    for brow in brows:
        if brow is not None:
            brow["peak"] = _peak(brow)
    return brows


def trace(image, loops):
    if loops is None:
        return None
    points = np.asarray(loops)
    if image.shape != (SIZE, SIZE, 3) or points.shape != (2, 10, 2) or not np.isfinite(points).all():
        raise ValueError("Expected a registered BGR image and two brow loops")
    gray = cv2.cvtColor(cv2.GaussianBlur(image.astype(np.float32), (0, 0), 1.0), cv2.COLOR_BGR2GRAY)
    return _peaks([_profile(gray, loop) for loop in points])


def with_hair(image, bare, trace):
    """Keep the same arc in a registered pair. Only flag occlusion or hair shadow."""
    if trace is None:
        return None
    if image.shape != bare.shape or image.shape != (SIZE, SIZE, 3):
        raise ValueError("Expected a registered pair of brow views")
    diff = cv2.cvtColor(cv2.absdiff(image, bare), cv2.COLOR_BGR2GRAY)
    marked = []
    for brow in trace:
        if brow is None:
            marked.append(None)
            continue
        # Sample across the strip, not only its dark centre. Hair laid over a
        # dark brow is often distinguishable only at the lighter margins.
        samples = np.linspace(brow["top"], brow["bottom"], 5, dtype=np.float32)
        change = cv2.remap(diff, samples, None, cv2.INTER_LINEAR)
        shaded = _smooth(np.percentile(change, 75, axis=0), 1.2) > 14
        tip = np.flatnonzero(~np.asarray(brow["hidden"]))[-1]
        marked.append(dict(brow, hidden=(shaded | brow["hidden"]).tolist(),
                           tip_clear=brow["tip_clear"] and not np.any(shaded[tip:])))
    return _peaks(marked)


def _runs(brow):
    """Return observed arcs in screen order. Occlusion clips both images; a real end does not."""
    hidden = np.asarray(brow["hidden"])
    visible = np.flatnonzero(~hidden)
    if not len(visible):
        return
    points = np.column_stack((brow["top"], np.asarray(brow["bottom"])[:, 1]))
    for run in np.split(visible, np.flatnonzero(np.diff(visible) > 1) + 1):
        if len(run) < 2:
            continue
        arc = points[run]
        clear_start = run[0] == 0
        clear_end = run[-1] == visible[-1] and brow["tip_clear"]
        if arc[0, 0] > arc[-1, 0]:
            arc = arc[::-1]
            clear_start, clear_end = clear_end, clear_start
        yield arc, -np.inf if clear_start else arc[0, 0], np.inf if clear_end else arc[-1, 0]


def _clip(arc, lo, hi):
    x = np.unique(np.clip(arc[:, 0], lo, hi))
    return [np.column_stack((x, np.interp(x, arc[:, 0], y))) for y in arc[:, 1:].T]


def distance(a, b):
    """Symmetric 2D point-to-curve distance on matching upper and lower brow edges."""
    if a is None or b is None:
        return ""
    errors = []
    for ref, view in zip(a, b, strict=True):
        if ref is None or view is None:
            continue
        distances, weights = [], []
        for p, p0, p1 in _runs(ref):
            for q, q0, q1 in _runs(view):
                lo, hi = max(p0, q0), min(p1, q1)
                # A clear tip can extend past the other curve. Never count a projected
                # taper or compare across a hidden gap, even on a hair-hidden preview.
                if min(p[-1, 0], q[-1, 0]) - max(p[0, 0], q[0, 0]) < 7:
                    continue
                for u, v in zip(_clip(p, lo, hi), _clip(q, lo, hi), strict=True):
                    distances.append(contours.distance(u, v))
                    weights.append(np.ptp(u[:, 0]) + np.ptp(v[:, 0]))
        if distances:
            errors.append(np.average(distances, weights=weights))
    return float(np.mean(errors)) if errors else ""
