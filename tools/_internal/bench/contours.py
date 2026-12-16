"""Independent lower-face outlines on the registered images, never used for search."""

import cv2
import numpy as np

from .protocol import SIZE

# Right of the image to left via the chin. No segment closes across the face.
JAW = [454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234]


def _sample(curve):
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    if not np.all(np.isfinite(distance)) or distance[-1] < 1:
        raise ValueError("Invalid jaw arc")
    t = np.linspace(0, distance[-1], 129)
    return np.column_stack([np.interp(t, distance, c) for c in curve.T])


def _smooth(x, sigma):
    # Only along the arc, never across candidate offsets.
    return cv2.GaussianBlur(x, (1, 0), sigma, borderType=cv2.BORDER_REPLICATE).reshape(x.shape)


def trace(image, seeds):
    """Refine this image's own landmarker seeds without seeing its paired image."""
    if seeds is None:
        return None
    seeds = np.asarray(seeds, np.float64)
    if seeds.shape != (len(JAW), 2) or image.shape != (SIZE, SIZE, 3):
        raise ValueError("Expected one lower jaw and its registered BGR image")
    arc = _smooth(_sample(seeds), 1.45)
    normals = np.gradient(arc, axis=0)[:, ::-1] * [1, -1]
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-8)

    # Compare opposing colours across the normal at three scales. Saturate
    # contrast: a dark hair must not outweigh a long run of softer jaw edge.
    radius, pad = 14, 4
    offsets = np.arange(-radius, radius + 1, dtype=float)
    probe = np.arange(-radius - pad, radius + pad + 1)
    coords = arc[:, None] + normals[:, None] * probe[:, None]
    samples = cv2.remap(
        cv2.GaussianBlur(image.astype(np.float32), (0, 0), 0.8),
        coords.astype(np.float32), None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE,
    )
    strength = np.zeros((len(arc), len(offsets)))
    center = pad + np.arange(len(offsets))
    for span, weight in ((1, 0.35), (2, 0.4), (4, 0.25)):
        gradient = samples[:, center - span] - samples[:, center + span]
        contrast = np.linalg.norm(gradient, axis=2) / (31 + 4 * span)
        # A neck shadow is common but a bright background is valid too.
        strength += weight * (contrast / (1 + contrast)) * np.where(gradient.mean(2) >= 0, 1, 0.84)

    # Dynamic programming: prefer a continuous path near the seeds where
    # image evidence is weak. Do not align the two outlines after tracing.
    strength = _smooth(strength, 0.85)
    cost = 0.00185 * offsets**2 - strength
    transition = 0.082 * (offsets[:, None] - offsets[None, :]) ** 2
    prev = np.empty_like(cost, dtype=int)
    for i in range(1, len(cost)):
        total = cost[i - 1][:, None] + transition
        prev[i] = total.argmin(0)
        cost[i] += total.min(0)
    path = np.empty(len(arc), int)
    path[-1] = cost[-1].argmin()
    for i in range(len(arc) - 1, 0, -1):
        path[i - 1] = prev[i, path[i]]
    # A sharp boundary often lies midway between samples. Refine the
    # selected normal offset using the local peak of the image evidence,
    # not the seed penalty or a distance to the reference curve.
    i = np.arange(len(path))
    mid = strength[i, path]
    lo = strength[i, np.maximum(path - 1, 0)]
    hi = strength[i, np.minimum(path + 1, len(offsets) - 1)]
    curv = 2 * mid - lo - hi
    shift = np.divide(hi - lo, 2 * curv, out=np.zeros_like(mid), where=curv > 1e-5)
    offset = offsets[path] + np.clip(shift, -0.5, 0.5)
    curve = arc + normals * _smooth(offset, 2.6)[:, None]
    return _sample(curve).round(2).tolist()


def distance(a, b):
    """Symmetric mean point-to-segment distance in normalized image pixels."""
    if a is None or b is None:
        return ""

    def directed(p, q):
        segment = np.diff(q, axis=0)
        delta = p[:, None] - q[:-1]
        u = (delta * segment).sum(2) / np.maximum((segment * segment).sum(1), 1e-10)
        dist = np.linalg.norm(delta - np.clip(u, 0, 1)[:, :, None] * segment, axis=2)
        return dist.min(1).mean()

    a, b = _sample(np.asarray(a)), _sample(np.asarray(b))
    return float(0.5 * (directed(a, b) + directed(b, a)))
