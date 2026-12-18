"""Full-resolution scores on the *same* selected images, without refitting."""

from functools import cache

import cv2
import numpy as np

from . import contours, eyelids, regions
from .models import cached_model
from .protocol import SIZE, read, rows, save_csv
from .references import detector, load_image
from .regions import ssim

# Eyes/lids, eyebrows, nose, mouth, jaw; fixed indices for each identity.
LANDMARKS = [
    33,
    133,
    159,
    145,
    362,
    263,
    386,
    374,
    70,
    105,
    107,
    336,
    334,
    300,
    168,
    1,
    98,
    327,
    61,
    291,
    13,
    14,
    0,
    17,
    234,
    454,
    172,
    397,
    152,
]


def landmark_errors(ref, pred):
    """Coordinates in LANDMARKS order, also used by the offline audit."""
    if ref is None or pred is None:
        return dict(nme=None, lids_error=None, lips_error=None)
    a, b = np.asarray(ref), np.asarray(pred)
    if a.shape != (len(LANDMARKS), 2) or b.shape != a.shape:
        raise ValueError("Expected the 29 diagnostic landmarks")

    def distance(xy, i, j):
        return np.linalg.norm(xy[LANDMARKS.index(i)] - xy[LANDMARKS.index(j)])

    def aperture(xy, pairs):
        return np.mean([distance(xy, i, j) for i, j in pairs]) / distance(xy, 33, 263)

    error = float(np.linalg.norm(a - b, axis=1).mean() / distance(a, 33, 263))
    result = {"nme": error}
    for name, pairs in [("lids", [(159, 145), (386, 374)]), ("lips", [(13, 14)])]:
        result[name + "_error"] = abs(aperture(a, pairs) - aperture(b, pairs))
    return result


@cache
def lpips_metric():
    import lpips
    import torch

    torch.hub.set_dir(str(cached_model("alexnet").parents[1]))
    torch.set_num_threads(4)
    net = lpips.LPIPS(net="alex", version="0.1", verbose=False).eval()

    def tensor(bgr, mask):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        rgb[mask == 0] = 127
        return torch.from_numpy(rgb).permute(2, 0, 1)[None].float() / 127.5 - 1

    @torch.no_grad()
    def distance(a, b, mask):
        return float(net(tensor(a, mask), tensor(b, mask)).item())

    return distance


def evaluate(out):
    data = rows(out / "chosen.csv")
    ref_dir = out.parent / "ref"
    poses = read(ref_dir / "plan.json")["poses"]
    metric = lpips_metric()
    with detector() as predict:
        for r in data:
            cue = r["cue"][:2]
            ref = load_image(ref_dir / (cue + ".png"))
            mask = load_image(ref_dir / (cue + "-mask.png"), True)
            pred = load_image(out / "chosen" / (cue + "-" + r["mode"] + ".png"))
            if ref.shape != pred.shape or ref.shape[:2] != (SIZE, SIZE):
                raise ValueError(cue)
            a, _ = predict(ref)
            b, _ = predict(pred)
            errors = landmark_errors(*(xy[LANDMARKS] if xy is not None else None for xy in (a, b)))
            r.update(ssim=ssim(ref, pred, mask), lpips=metric(ref, pred, mask), **errors)
            r.update(regions.measure(ref, pred, poses[int(cue) - 1]["points"], metric=metric))
            jaws = [contours.trace(img, pts[contours.JAW].round(5) if pts is not None else None)
                    for img, pts in ((ref, a), (pred, b))]
            r["contour_px"] = contours.distance(*jaws)
            r["eye_contour_px"] = eyelids.distance(
                eyelids.trace(ref, eyelids.seeds(a)), eyelids.trace(pred, eyelids.seeds(b))
            )
    save_csv(out / "scores.csv", data)
