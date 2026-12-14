"""Motion-compensated image residuals; the fitted camera never moves in this pass."""

import cv2
import numpy as np

from .camera import FRONT, project
from .protocol import INPUTS, ROOT, SIZE, controls, read, save_csv, stem
from .references import detector, framing, load_image, oval


def residual(prev, cur, mask):
    """Backward-check optical flow to limit newly occluded pixels."""
    a, b = [cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) for im in (prev, cur)]

    def flow(src, dst):
        return cv2.calcOpticalFlowFarneback(src, dst, None, 0.5, 4, 19, 4, 7, 1.5, 0)

    fwd, back = flow(a, b), flow(b, a)
    grid = np.indices(a.shape, np.float32)[::-1].transpose(1, 2, 0) + fwd
    error = np.linalg.norm(fwd + cv2.remap(back, grid, None, cv2.INTER_LINEAR), axis=2)
    keep = (
        (mask > 0)
        & (error <= 1.0)
        & (grid.min(axis=2) >= 0)
        & (grid[..., 0] < a.shape[1] - 1)
        & (grid[..., 1] < a.shape[0] - 1)
    )
    diff = cv2.absdiff(prev, cv2.remap(cur, grid, None, cv2.INTER_LINEAR)).mean(axis=2)
    if not keep.any():
        raise ValueError("No forward/backward-consistent pixels")
    return dict(
        retained=float(keep.sum() / np.count_nonzero(mask)),
        mean=float(diff[keep].mean()),
        p95=float(np.percentile(diff[keep], 95)),
        p99=float(np.percentile(diff[keep], 99)),
        raw=float(cv2.absdiff(prev, cur)[mask > 0].mean()),
    )


def pairs(images, values, cues, mask):
    moving = np.any(np.diff(values, axis=0) != 0, axis=1)
    prev, count = None, 0
    for i, cur in enumerate(images):
        if i >= len(values):
            raise ValueError("More frames than control samples")
        if i and moving[i - 1]:
            yield dict(frame=i, cue=cues[i], **residual(prev, cur, mask))
        prev = cur
        count += 1
    if count != len(values):
        raise ValueError(f"Decoded {count}, expected {len(values)} frames")


def fixed(out):
    index = read(out / "frames/index.json")
    base = np.asarray(read(out / "calibration.json")["matrix"])
    _, values, cues = controls()
    mask = load_image(out.parent / "ref/01-mask.png", True)
    frames = (project(load_image(out / "frames" / (stem(i, FRONT) + ".png")), base) for i in index["first"])
    save_csv(out / "render-residual.csv", pairs(frames, values, cues, mask))


def archived(out):
    manual = out.name == "manual"
    path = ROOT / "baselines/face/expression-review.mp4"
    _, values, cues = controls(INPUTS / "controls/face/expressions-24fps.csv")
    video = cv2.VideoCapture(str(path))
    try:
        ok, first = video.read()
        if not ok or abs(video.get(cv2.CAP_PROP_FPS) - 24) > 0.001:
            raise ValueError(f"Cannot decode 24 fps video: {path}")
        with detector() as predict:
            xy, _ = predict(first[:SIZE, :SIZE])
        if xy is None:
            raise ValueError("No face in first frame")
        base = framing(xy)
        mask = oval(xy @ base[:, :2].T + base[:, 2])

        def frames():
            image = first
            while image is not None:
                yield project(image[:SIZE, :SIZE], base)
                _, image = video.read()

        # Per-edit diagnostic only: the two cuts and timings are not matched.
        save_csv(out / "mp4-residual.csv", pairs(frames(), values, cues, mask))
    finally:
        video.release()
