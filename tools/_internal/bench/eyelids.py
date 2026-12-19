"""Visible lid margins measured independently in each registered 384px image."""

import cv2
import numpy as np

from . import contours
from .protocol import SIZE
from .regions import EYES

INDICES = list(EYES)
IRIS_INDICES = [list(range(468, 473)), list(range(473, 478))]
SAMPLES = 65


def _arc_filter():
    # Penalize sudden changes of curvature, not curvature itself. The canthi
    # remain fixed and a parabolic arch is reproduced without flattening.
    identity = np.eye(SAMPLES)
    third = np.diff(identity, n=3, axis=0)
    system = identity + 4800 * third.T @ third
    system[[0, -1]] = identity[[0, -1]]
    return np.linalg.solve(system, identity)


ARC_FILTER = _arc_filter()


def _flat_patch(y, position):
    # Look for a level run containing the candidate before fitting rounds
    # its shoulders. The trimmed traces retain the same sample spacing.
    span = (SAMPLES - 1) // 4
    window = np.lib.stride_tricks.sliding_window_view(y, span + 1)
    start = np.arange(len(window))
    near = (start <= position) & (position <= start + span)
    return np.any(np.ptp(window[near], axis=1) < 0.05)


def _upper_arch(upper):
    """Estimate a continuous upper margin from the lash ridge, not the fold."""
    # The eye can be only ~33 source pixels wide. Fitting a cubic Bezier in
    # screen x shares evidence across a flat crown but still permits skew.
    t = np.linspace(0, 1, len(upper))
    shoulder = np.minimum(t, 1 - t)
    basis = np.stack(((1 - t)**3, 3 * t * (1 - t)**2, 3 * t**2 * (1 - t), t**3), axis=1)
    w = np.clip((shoulder - 0.025) / 0.075, 0, 1)
    y = upper[:, 1]
    ctrl = np.linalg.lstsq(basis * w[:, None], y * w, rcond=None)[0]
    fit = basis @ ctrl
    # Keep the independent tips and reject a cubic that would erase a real
    # change of shape. A horizontal or monotone margin has no isolated crest.
    middle = shoulder >= 0.15
    if np.max(np.abs(fit[middle] - y[middle])) > 1.25:
        return None
    b, c, d = np.diff(ctrl)
    roots = np.roots([b - 2 * c + d, 2 * (c - b), b])
    for root in roots:
        u = float(root.real)
        if not np.isreal(root) or not 0.15 < u < 0.85:
            continue
        if (1 - u) * (c - b) + u * (d - c) <= 0:
            continue
        h = (1 - u)**3 * ctrl[0] + 3 * u * (1 - u)**2 * ctrl[1] + 3 * u**2 * (1 - u) * ctrl[2] + u**3 * ctrl[3]
        if min(fit[0], fit[-1]) - h < 0.5 or y.min() < h - 1.25:
            continue
        if _flat_patch(y, u * (len(y) - 1)):
            return None
        blend = np.clip(shoulder / 0.15, 0, 1)
        y += blend**2 * (3 - 2 * blend) * (fit - y)
        return [round(float(np.interp(u, t, upper[:, 0])), 2), round(float(h), 2)]
    return None


def _lower_low(lower):
    """Locate the bottom of the visible lower rim, not the tear duct or the roll."""
    # Exclude both canthi from the fit itself. Post-filtering the root alone
    # still lets a low inner corner pull the entire cubic towards the nose.
    x, y = lower.T
    t = (x - x[0]) / (x[-1] - x[0])
    keep = (t >= 0.15) & (t <= 0.85)
    t, x, y = t[keep], x[keep], y[keep]
    if np.ptp(y) < 0.5:
        return None
    arc = np.polynomial.Polynomial.fit(t, y, 3)
    if np.max(np.abs(arc(t) - y)) > 1.25:
        return None
    for root in arc.deriv().roots():
        u = float(root.real)
        if not np.isreal(root) or not t[0] < u < t[-1] or arc.deriv(2)(u) >= 0:
            continue
        # The lower arc is much flatter than the upper lash line. Require
        # a turn on both sides and reject a shallow ripple far above the low.
        h = arc(u)
        if h - max(arc(t[t < u]).min(), arc(t[t > u]).min()) < 0.1 or y.max() - h > 0.5:
            continue
        if _flat_patch(y, np.interp(u, t, np.arange(len(t)))):
            return None
        return [round(float(np.interp(u, t, x)), 2), round(float(np.interp(u, t, y)), 2)]
    return None


def seeds(points):
    return points[INDICES].round(5).tolist() if points is not None else None


def _smooth(values, sigma):
    # Keep the sample axis explicit: OpenCV treats 1D vectors as rows.
    return cv2.GaussianBlur(values[:, None], (1, 0), sigma, borderType=cv2.BORDER_REPLICATE).ravel()


def _corner(gray, point, side, outer):
    """Prefer a dark tip with skin outside it, not a long lash extension."""
    dy, dx = np.mgrid[-3:3.1:0.5, -3:3.1:0.5]
    if outer:
        dy, dx = np.mgrid[-4:3.1:0.5, -2:6.1:0.5]
        dx = dx * side
    query = point + np.stack((dx, dy), axis=-1)

    def sample(x, y):
        return cv2.remap(gray, (query + [x * side, y]).astype(np.float32), None,
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    tip = sample(0, 0)
    along = sample(1.85, 0) - sample(-0.85, 0)
    across = (sample(0, 2) + sample(0, -2)) / 2 - tip
    strength = np.clip(0.54 * along + 0.46 * across, 0, 60)
    score = strength / 9 - 0.14 * dx**2 - 0.30 * dy**2
    if outer:
        # Wide-aperture landmarks can sit in bright sclera rather than at
        # the root of the temporal lash. Keep a prior against long eyeliner.
        score = strength / 10 - 0.078 * dx**2 - 0.15 * dy**2
        score += np.clip((cv2.getRectSubPix(gray, (1, 1), tuple(point))[0, 0] - tip) / 13, -3, 4)
    weights = np.exp(score)
    return (weights[:, :, None] * query).sum(axis=(0, 1)) / weights.sum()


def _line(image, arc, side):
    # A lash root is a dark ridge; the lower rim can also be just a small
    # change in colour where sclera meets skin. Avoid seeking the upper crease.
    offset = np.arange(-4.5 if side < 0 else -3, 3.1, 0.5)
    xy = arc[:, None, :] + offset[None, :, None] * [0, 1]

    def sample(delta):
        return cv2.remap(image, (xy + [0, delta]).astype(np.float32), None, cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REPLICATE)

    dark = sample(0)
    top, bottom = sample(-1.65), sample(1.65)
    ridge = np.maximum(0, ((top + bottom) * 0.5 - dark).mean(2))
    if side == 0:
        contrast = ridge
    elif side < 0:
        contrast = 0.28 * ridge + 0.72 * np.maximum(0, (top - dark).mean(2))
    else:
        contrast = 0.38 * ridge + 0.62 * np.linalg.norm(bottom - top, axis=2) / np.sqrt(3)
    strength = contrast / (22 + contrast)
    # Bounded subpixel update. Weak or ambiguous edges stay near the seed.
    score = 7 * strength - 0.245 * offset**2
    if side < 0:
        # Prefer the dark root to a seed in white sclera. Near the iris
        # the brow-facing edge is more reliable than the absolute minimum.
        contrast_to_seed = (dark[:, offset == 0] - dark).mean(2)
        score = 12 * strength - 0.13 * offset**2 + np.clip(contrast_to_seed / 22, -1.5, 2.4)
        score += np.clip((top - dark).mean(2), 0, 54) / 12
    weight = np.exp(score)
    shift = (weight @ offset) / weight.sum(1)
    return _smooth(shift, 1.85)


def _arcs(image, gray, eye, outer_left):
    # The 16-point loop starts at screen left; indices 0 and 8 are the
    # canthi. Sample both lids at the same abscissas so they cannot cross.
    eye = eye.copy()
    eye[0] = _corner(gray, eye[0], -1, outer_left)
    eye[8] = _corner(gray, eye[8], 1, not outer_left)
    x = np.linspace(eye[0, 0], eye[8, 0], SAMPLES)
    if x[-1] - x[0] < 2:
        raise ValueError("Invalid canthus span")
    lines = []
    for ids in ([0, 15, 14, 13, 12, 11, 10, 9, 8], list(range(9))):
        points = eye[ids]
        pts = points[np.argsort(points[:, 0])]
        y = np.interp(x, pts[:, 0], pts[:, 1])
        y = _smooth(y, 1.55)
        y[[0, -1]] = eye[[0, 8], 1]
        lines.append(np.column_stack((x, y)))
    upper, lower = lines
    if np.median(lower[16:49, 1] - upper[16:49, 1]) < 1.5:
        # A blink is one lash line, not a search for two neighboring creases.
        line = (upper + lower) / 2
        line[:, 1] = ARC_FILTER @ (line[:, 1] + _line(image, line, 0))
        return line, line, True, None
    for curve, side in zip(lines, (-1, 1), strict=True):
        curve[:, 1] += _line(image, curve, side)
    corners = (upper[[0, -1], 1] + lower[[0, -1], 1]) / 2
    for curve in lines:
        curve[[0, -1], 1] = corners
        curve[:, 1] = ARC_FILTER @ curve[:, 1]
    apex = _upper_arch(upper)
    mid = (upper[:, 1] + lower[:, 1]) / 2
    half = np.maximum(0, (lower[:, 1] - upper[:, 1]) / 2)
    half[[0, -1]] = 0
    upper[:, 1], lower[:, 1] = mid - half, mid + half
    return upper, lower, False, apex


def _branch_path(signal, offsets, y):
    """Follow a continuous ridge in image coordinates, not a fixed lid offset."""
    cost = -np.clip(signal, 0, 16)
    cost[~np.isfinite(signal)] = 1e5
    back = np.zeros_like(cost, dtype=int)
    step = offsets[:, None] - offsets[None, :]
    for i in range(1, len(y)):
        total = cost[i - 1, :, None] + 2.6 * (y[i] - y[i - 1] + step) ** 2
        back[i] = total.argmin(0)
        cost[i] += total.min(0)
    path = np.empty(len(y), int)
    path[-1] = cost[-1].argmin()
    for i in range(len(y) - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def _roll(gray, lower, closed):
    """Trace the dark groove delimiting the lower-lid roll, below the lashes."""
    if closed:
        return None, None
    # Avoid both canthi. At 384 px the open eye spans about 50 px and
    # a laugh can raise the lid well above a still-visible roll.
    arc = lower[7:-7].copy()
    offsets = np.arange(1, 21.25, 0.25)
    coords = arc[:, None, :] + offsets[:, None] * [0, 1]
    samples = cv2.remap(gray, coords.astype(np.float32), None, cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)
    top, mid, base = samples[:, :-24], samples[:, 12:-12], samples[:, 24:]
    # Require recovery on both sides. A monotone cheek shadow or a
    # single edge just below a dark lash must not create a second line.
    valley = np.minimum(top, base) - mid
    response = cv2.GaussianBlur(valley, (0, 0), sigmaX=1.4, sigmaY=1.7)
    dz = offsets[12:-12]
    path = _branch_path(response, dz, arc[:, 1])
    strength = response[np.arange(len(arc)), path]
    if np.median(strength[6:-6]) < 1.3:
        return None, None
    sample = np.arange(len(arc))
    c = path + 12
    p, q, r = (samples[sample, c + step] for step in (-6, 0, 6))
    # Subpixel minimum of a quadratic through the intensity samples.
    # The path otherwise snaps to 1/4 px plateaus on shallow crescents.
    offset = 0.75 * (p - r) / np.maximum(p + r - 2 * q, 1.0)
    y = arc[:, 1] + dz[path] + np.clip(offset, -0.9, 0.9)
    measured = _smooth(y, 2.6)
    arc[:, 1] = -measured
    apex = _upper_arch(arc)
    arc[:, 1] *= -1
    if apex is not None and np.interp(apex[0], arc[:, 0], strength) >= 1.3:
        return arc.round(2).tolist(), [apex[0], -apex[1]]
    # Under strong compression the lowest visible patch can lie near
    # one end. Use its subpixel centroid rather than assuming an arch.
    support = strength >= 1.3
    depth = np.where(support, arc[:, 1], -np.inf)
    index = depth.argmax()
    low = None
    if depth[index] - np.min(depth[support]) >= 0.75:
        w = np.maximum(depth - depth[index] + 0.4, 0)
        w[np.abs(np.arange(len(w)) - index) > 11] = 0
        x = np.average(arc[:, 0], weights=w)
        if not _flat_patch(measured, np.interp(x, arc[:, 0], sample)):
            low = [round(float(x), 2), round(float(np.interp(x, arc[:, 0], arc[:, 1])), 2)]
    return arc.round(2).tolist(), low


def _fold(gray, upper, outer_left, closed):
    """Trace the visible branch from temple to nose, including merged sections."""
    # Fold and aperture have different endpoints. Look slightly beyond the
    # temporal canthus, but keep this extension only if a ridge continues.
    rim = upper if outer_left else upper[::-1]
    pad = 10
    t = np.arange(-pad, len(rim))
    arc = rim[np.maximum(0, t)].copy()
    arc[:pad, 0] += t[:pad] * (rim[1, 0] - rim[0, 0])
    offset = np.arange(0, 17.25, 0.25)
    coords = arc[:, None, :] - offset[:, None] * [0, 1]
    samples = cv2.remap(gray, coords.astype(np.float32), None, cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)
    below, center, above = samples[:, :-12], samples[:, 6:-6], samples[:, 12:]
    # Require a second dark ridge or shoulder, separated by lighter skin
    # from the lash. The first dark edge need not be at the landmarker seed.
    offsets = offset[6:-6]
    signal = np.minimum(above + below - 2 * center, above - center)
    rise = samples - np.minimum.accumulate(samples, axis=1)
    separation = np.maximum.accumulate(rise, axis=1)[:, 6:-6]
    evidence = np.minimum(signal, separation * 0.58)
    signal = cv2.GaussianBlur(evidence, (0, 0), sigmaX=1.25, sigmaY=1.9)
    # The aperture slopes down towards the outer corner while the crease
    # may continue almost horizontally above it, especially in a wide eye.
    reach = 10 if closed else 7.5 + 6.5 * np.clip(1 - t[:, None] / 18, 0, 1)
    signal = np.where((offsets >= (5.25 if closed else 2.5)) & (offsets <= reach), signal, -np.inf)
    path = _branch_path(signal, offsets, arc[:, 1])
    strength = np.clip(signal[np.arange(len(t)), path], 0, 11)
    support = _smooth(strength, 3.4)
    # Follow the second ridge past the outer corner. Sample within half a
    # pixel of the path so resampling it does not cut a faint tip short.
    peak = evidence[np.arange(len(t))[:, None], path[:, None] + np.arange(-2, 3)].max(axis=1)
    local = _smooth(np.clip(peak, -2, 10), 1.35)
    if not closed:
        support = np.maximum(support, _smooth(local, 3.4))
    threshold = 5.5 if closed else 2.2
    visible = np.clip((support - threshold) / 2.5, 0, 1)
    # Limit the outward extension by the supported length just inside
    # the corner: an isolated dark lash on the outside is not a crease.
    inside = local[pad + 1:2 * pad + 1]
    length = np.clip((inside - threshold) / 3 + 0.5, 0, 1).sum()
    start = pad
    if not closed or support[pad:2 * pad].mean() > threshold:
        for j in range(pad - 1, pad - 1 - round(length), -1):
            if local[j] < threshold:
                break
            if peak[j] >= threshold:
                start = j
            elif start - j > 1:
                break
    if start < pad:
        # Stay on the ridge while it continues inside the corner; do not
        # taper it across a fixed distance if the fold remains visible.
        continuity = np.minimum.accumulate(local[pad:])
        weight = np.clip(2 * continuity / threshold - 1, 0, 1)
        weight = _smooth(np.r_[np.ones(pad), weight], 2.6) * min(length / 5, 1)
        visible += weight * (1 - visible)
    # Bridge only short dips in visibility along the same tracked ridge.
    # Padding keeps closing from extending a ridge across an unsupported end.
    radius = 5
    kernel = np.ones((2 * radius + 1, 1), np.uint8)
    padded = np.pad(visible, radius)[:, None]
    visible = cv2.morphologyEx(padded, cv2.MORPH_CLOSE, kernel)[radius:-radius, 0]
    visible = _smooth(visible, 4.2)
    visible = np.clip((visible - 0.04) / 0.96, 0, 1)
    # Merge tangentially towards the inner corner.
    nasal = np.clip((len(rim) - 1 - t) / 17, 0, 1)
    visible *= nasal ** 2 * (3 - 2 * nasal)
    # The fold merges locally with this image's own upper margin. An
    # unsupported segment must not create a parallel synthetic eyelid.
    branch = arc.copy()
    y = _smooth(arc[:, 1] - offsets[path], 2.6)
    branch[:, 1] -= visible * np.maximum(arc[:, 1] - y, 0)
    branch = branch[start:]
    return branch if outer_left else branch[::-1]


def _catchlight(image, upper, lower, iris):
    """Look for a compact, near-white peak inside the exposed iris, in scored pixels."""
    center = iris[0]
    radius = np.linalg.norm(iris[1:] - center, axis=1).mean()
    if radius < 3 or radius > (upper[-1, 0] - upper[0, 0]) / 2:
        return "unclear"
    span = max(2, round(0.4 * radius))
    x0, y0 = np.floor(center - radius).astype(int) - span
    x1, y1 = np.ceil(center + radius).astype(int) + span + 1
    if x0 < 0 or y0 < 0 or x1 > image.shape[1] or y1 > image.shape[0]:
        return "unclear"
    # Use all three channels: a warm iris ridge or adjacent sclera is not a glint.
    patch = image[y0:y1, x0:x1].astype(np.float32)
    light = patch.min(axis=2)
    y, x = np.mgrid[span:len(patch)-span, span:patch.shape[1]-span]
    top = np.interp(x + x0, *upper.T) - y0
    bottom = np.interp(x + x0, *lower.T) - y0
    core = np.hypot(x + x0 - center[0], y + y0 - center[1]) < 0.82 * radius
    if not (core & (y >= top) & (y < bottom - 0.9)).any():
        return "unclear"
    peak = light[y, x]
    # A subpixel lid error is significant in a squint. Accept a peak on the
    # margin only when it continues into the aperture, not out onto the lid.
    reaches_inside = (y + 1 < bottom) & (light[y + 1, x] >= 0.55 * peak)
    exposed = (y >= top) | ((y > top - 0.7) & reaches_inside)
    brightest = patch[y, x].max(axis=2)
    white = (peak >= 56) & (peak >= 0.70 * brightest) & (brightest - peak <= 32)
    maximum = peak == cv2.dilate(light, None)[y, x]
    # Require darker neighbours on both horizontal sides and at least one
    # vertical side to reject the long bright edge of an eyelid.
    sides = [np.minimum.reduce([light[y, x + sign * k] for k in range(2, span + 1)])
             for sign in (-1, 1)]
    surround = np.maximum(np.maximum(*sides), np.minimum(light[y - 2, x], light[y + 2, x]))
    contrast = peak - surround
    # Low-contrast peaks must also stand out at one-pixel scale, unlike
    # broad bands of iris shading. A strong reflection can have a flat top.
    compact = (contrast >= 20) | (peak - cv2.blur(light, (3, 3))[y, x] >= 6)
    hit = core & exposed & (y < bottom - 0.9) & white & maximum & (peak >= 1.2 * surround) & compact
    return "on" if hit.any() else "off"


def trace(image, seeds, irises=None):
    """Return screen-left upper/lower, then screen-right upper/lower."""
    if seeds is None:
        return None
    loops = np.asarray(seeds, np.float64)
    if loops.shape != (len(EYES), 16, 2) or not np.isfinite(loops).all() or image.shape != (SIZE, SIZE, 3):
        raise ValueError("Expected two lid loops and their registered BGR image")
    pixels = cv2.GaussianBlur(image.astype(np.float32), (0, 0), 0.6)
    gray = cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY)
    if irises is not None:
        irises = np.asarray(irises, np.float64)
        if irises.shape != (2, 5, 2) or not np.isfinite(irises).all():
            raise ValueError("Expected two iris centres and their four boundary points")
    rims, folds, apices, glints = [], [], [], []
    lid_lows, rolls, lows = [], [], []
    for i, eye in enumerate(loops):
        upper, lower, closed, apex = _arcs(pixels, gray, eye, i == 0)
        fold = _fold(gray, upper, i == 0, closed)
        rims.extend((upper.round(2).tolist(), lower.round(2).tolist()))
        folds.append(fold.round(2).tolist())
        apices.append(apex)
        lid_lows.append(None if closed else _lower_low(lower))
        roll, low = _roll(gray, lower, closed)
        rolls.append(roll)
        lows.append(low)
        if irises is not None:
            glints.append("closed" if closed else _catchlight(image, upper, lower, irises[i]))
    result = dict(rims=rims, folds=folds, apices=apices, lid_lows=lid_lows, rolls=rolls, lows=lows)
    if glints:
        result["glints"] = glints
    return result


def distance(a, b):
    """Mean symmetric distance over upper/lower rims and fold of both eyes."""
    if a is None or b is None:
        return ""
    return float(np.mean([contours.distance(left, right) for k in ("rims", "folds")
                          for left, right in zip(a[k], b[k], strict=True)]))
