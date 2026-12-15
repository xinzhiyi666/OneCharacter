"""Freeze neutral correspondence inputs, not per-expression scores or cameras."""

from shutil import copyfile

import numpy as np

from .lighting import studios
from .protocol import MODEL_HASH, dump, sha, stem
from .references import detector, framing, load_image


def calibrate(run, dest):
    folder = dest / "Media/images/calibration"
    folder.mkdir(parents=True, exist_ok=True)
    data = dict(model=MODEL_HASH, studios=studios())
    for actor, stem_name in (("heartwing", "gray-card"),):
        card = folder / f"{stem_name}.png"
        copyfile(run / actor / "manual/gray-card.png", card)
        patch = load_image(card)[206:306, 206:306] / 255.0
        mean = float(np.mean(((patch + 0.055) / 1.055) ** 2.4))
        if not (0.08 <= mean <= 0.45):
            raise ValueError(f"Unexpected studio gray-card reflectance: {mean:.5f}")
        data[stem_name.replace("-", "_")] = dict(sha256=sha(card), mean_linear=mean)
    with detector() as predict:
        for method, frame in (("rodin", 1),):
            path = run / "heartwing" / method / "frames" / (stem(frame, (0, 0)) + ".png")
            target = folder / (method + ".png")
            copyfile(path, target)
            xy, _ = predict(load_image(target))
            if xy is None:
                raise ValueError(path)
            data[method] = dict(sha256=sha(target), matrix=framing(xy).tolist())
    dump(dest / "calibration.json", data)
