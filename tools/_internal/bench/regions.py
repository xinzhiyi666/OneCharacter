"""Reference-only local regions. Never refit a camera or frame here."""

from functools import cache

import cv2
import numpy as np
from skimage.metrics import structural_similarity

from . import ears
from .camera import psnr
from .protocol import SIZE, targets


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


def _landmarks(points):
    xy = np.asarray(points)
    if xy.shape != (478, 2) or not np.isfinite(xy).all():
        raise ValueError("Expected 478 finite reference landmarks")
    return np.rint(xy).astype(np.int32)


# Outer lip loop in the same Face Landmarker topology. Include the
# contents of the aperture, not just the vermilion or an inner ring.
LIPS = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]
MOUTH_PAD = 10
MOUTH_CROP = np.s_[218:382, 100:292]


@cache
def _tongue_cues():
    names, _, cues, peaks = targets()
    return {cue for cue, row in zip(cues, peaks, strict=True) if row[names.index("tongueOut")] > 0}


def mouth_mask(pose):
    xy = _landmarks(pose["points"])
    width = int(np.ptp(xy[LIPS, 0]))
    if not width:
        raise ValueError("Invalid mouth mask")
    mask = cv2.fillPoly(np.zeros((SIZE, SIZE), np.uint8), [xy[LIPS]], 255)
    if pose["cue"] in _tongue_cues():
        # The lower-lip landmark falls partway down the protruding tongue.
        # Use the drawing's chin as a distal bound for every compared rig.
        depth = int(xy[152, 1] - xy[17, 1])
        if depth > 0:
            cv2.ellipse(mask, tuple(xy[17]), (round(width * 0.30), depth), 0, 0, 180, 255, -1)
    return _dilate(mask, MOUTH_PAD)


def eye_mask(points):
    """Rasterize in the normalized 384 px reference, even for closed eyes."""
    xy = _landmarks(points)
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


def ear_scores(ref, image, pose, *, metric=None):
    _, mask = ears.reference(ref, pose)
    visible = [crop for crop in ears.CROPS if mask[crop].any()]
    if sum(cv2.countNonZero(mask[crop]) for crop in visible) != cv2.countNonZero(mask):
        raise ValueError("Ear mask extends outside the benchmark crops")
    result = dict(ears_psnr="", ears_ssim="")
    if visible:
        result.update(ears_psnr=psnr(ref, image, mask), ears_ssim=ssim(ref, image, mask))
    if metric is not None:
        parts = [metric(ref[crop], image[crop], mask[crop]) for crop in visible]
        result["ears_lpips"] = float(np.mean(parts)) if parts else ""
    return result


def measure(ref, image, pose, *, metric=None):
    """Local scores share a reference, winning view and calibration."""
    if ref.shape != (SIZE, SIZE, 3) or image.shape != ref.shape:
        raise ValueError("Region scores require the original registered RGB images")
    result = {}
    for name, mask, crop in (
        ("eyes", eye_mask(pose["points"]), EYE_CROP),
        ("mouth", mouth_mask(pose), MOUTH_CROP),
    ):
        area = mask[crop]
        if cv2.countNonZero(area) != cv2.countNonZero(mask):
            raise ValueError(f"{name} mask extends outside the benchmark crop")
        a, b = ref[crop], image[crop]
        result[name + "_psnr"] = psnr(ref, image, mask)
        result[name + "_ssim"] = ssim(a, b, area)
        if metric is not None:
            result[name + "_lpips"] = metric(a, b, area)
    result.update(ear_scores(ref, image, pose, metric=metric))
    return result


def atlas(poses, references):
    """One lossless BGRA strip per identity. Each tile is the exact scored support."""
    tiles = []
    for pose, image in zip(poses, references, strict=True):
        tile = np.zeros((SIZE, SIZE, 4), np.uint8)
        tile[eye_mask(pose["points"]) != 0] = (232, 202, 0, 255)
        tile[mouth_mask(pose) != 0] = (139, 114, 248, 255)
        tile[ears.reference(image, pose)[1] != 0] = (98, 219, 139, 255)
        tiles.append(tile)
    return np.hstack(tiles)
