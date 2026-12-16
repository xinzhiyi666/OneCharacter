"""One bounded frontal color balance per physical asset, after the shared studio."""

from functools import cache

import cv2
import numpy as np

from .lighting import linear_to_srgb, srgb_to_linear

# One stop either way. Starting at unity breaks ties toward the smallest correction.
GAINS = np.arange(500, 2001)
GAINS = GAINS[np.argsort(abs(GAINS - 1000), kind="stable")] / 1000
PROTOCOL = "front-linear-rgb-v1"
CHANNELS = ("gain_r", "gain_g", "gain_b")


@cache
def _curves():
    linear = srgb_to_linear(np.arange(256) / 255.0)
    return np.rint(255 * linear_to_srgb(GAINS[:, None] * linear)).astype(np.int64)


def fit(ref, front, mask):
    """Minimize full-oval RGB error on a registered frontal render. Never use a winning view."""
    if ref.shape != front.shape or ref.shape[:2] != mask.shape or not mask.any():
        raise ValueError("Invalid frontal pair or empty color calibration mask")
    source, target = front[mask != 0], ref[mask != 0]
    curves = _curves()
    gains = []
    for channel in (2, 1, 0):  # BGR pixels, RGB metadata
        x, y = source[:, channel], target[:, channel]
        if not x.any() or not y.any():
            raise ValueError("Empty color calibration channel")
        # Exact masked SSE for every allowed LUT, omitting the constant sum(y^2).
        count = np.bincount(x, minlength=256)
        total = np.bincount(x, weights=y, minlength=256).astype(np.int64)
        error = (curves * curves) @ count - 2 * (curves @ total)
        gains.append(float(GAINS[error.argmin()]))
    return dict(protocol=PROTOCOL, gain_rgb=gains, mask_pixels=int(len(source)))


def lookup(color):
    """Make the three-channel OpenCV table once, not once per frame or proposal."""
    if color["protocol"] != PROTOCOL:
        raise ValueError("Different color calibration protocol")
    rgb = np.asarray(color["gain_rgb"])
    if rgb.shape != (3,) or not np.isin(rgb, GAINS).all():
        raise ValueError("Invalid linear RGB gains")
    values = srgb_to_linear(np.arange(256)[:, None] / 255.0) * rgb[::-1]
    return np.rint(255 * linear_to_srgb(values)).astype(np.uint8).reshape(256, 1, 3)


def apply(image, lut):
    return cv2.LUT(image, lut) if lut is not None else image
