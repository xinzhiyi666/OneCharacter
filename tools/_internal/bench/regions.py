"""Reference-only face and brow/eye regions. Never refit a camera or frame here."""

import cv2
import numpy as np
from skimage.metrics import structural_similarity

from .camera import psnr
from .protocol import SIZE


# Closed upper/lower lid loops in the archived Face Landmarker topology.
EYES = (
    [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
    [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398],
)
# Follow each lower brow chain out to in, then reverse the upper chain to close it.
BROWS = (
    [46, 53, 52, 65, 55, 107, 66, 105, 63, 70],
    [276, 283, 282, 295, 285, 336, 296, 334, 293, 300],
)
EYE_PAD = 8
BROW_PAD = 4
# Original registered pixels, also used for the paper eye plates.
EYE_CROP = np.s_[100:192, 88:296]


def _dilate(mask, radius):
    y, x = np.ogrid[-radius : radius + 1, -radius : radius + 1]
    return cv2.dilate(mask, np.uint8(x * x + y * y <= radius * radius))


def eye_mask(points):
    """Rasterize in the normalized 384 px reference, even for closed eyes."""
    xy = np.asarray(points)
    if xy.shape != (478, 2) or not np.isfinite(xy).all():
        raise ValueError("Expected 478 finite reference landmarks")
    xy = np.rint(xy).astype(np.int32)
    blank = np.zeros((SIZE, SIZE), np.uint8)
    eyes = cv2.fillPoly(blank.copy(), [xy[ids] for ids in EYES], 255)
    brows = cv2.fillPoly(blank.copy(), [xy[ids] for ids in BROWS], 255)
    # One RGB error over the union. A low brow can overlap the upper lid.
    eyes = _dilate(eyes, EYE_PAD) | _dilate(brows, BROW_PAD)

    if not eyes.any() or any(np.ptp(xy[ids, 0]) == 0 for ids in EYES):
        raise ValueError("Invalid eye mask")
    return eyes


def ssim(ref, pred, mask):
    _, field = structural_similarity(
        ref,
        pred,
        data_range=255,
        gaussian_weights=True,
        sigma=1.5,
        use_sample_covariance=False,
        channel_axis=2,
        full=True,
    )
    # Use only windows entirely contained in the scored region.
    valid = cv2.erode(mask, np.ones((11, 11), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
    if not valid.any():
        raise ValueError("Mask has no complete 11 x 11 SSIM windows")
    return float(field[valid].mean())


def measure(ref, image, points, *, metric=None):
    if ref.shape != (SIZE, SIZE, 3) or image.shape != ref.shape:
        raise ValueError("Region scores require the original registered RGB images")
    mask = eye_mask(points)
    area = mask[EYE_CROP]
    if cv2.countNonZero(area) != cv2.countNonZero(mask):
        raise ValueError("Eye or brow mask extends outside the benchmark crop")
    a, b = ref[EYE_CROP], image[EYE_CROP]
    result = dict(eyes_psnr=psnr(ref, image, mask), eyes_ssim=ssim(a, b, area))
    if metric is not None:
        result["eyes_lpips"] = metric(a, b, area)
    return result


def atlas(poses):
    """One lossless BGRA strip per identity. Each tile is the exact scored support."""
    tiles = []
    for pose in poses:
        tile = np.zeros((SIZE, SIZE, 4), np.uint8)
        tile[eye_mask(pose["points"]) != 0] = (232, 202, 0, 255)
        tiles.append(tile)
    return np.hstack(tiles)
