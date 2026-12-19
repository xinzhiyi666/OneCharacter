"""Freeze reference-only masks, pose priors and eligible frame windows."""

from contextlib import contextmanager

import cv2
import numpy as np

from . import ears
from .models import cached_model
from .protocol import (
    EYE_LINE_PX,
    FACE_CSV,
    INPUTS,
    MODEL_HASH,
    OUTER_EYE_SPAN_PX,
    SIZE,
    candidates,
    dump,
    save_csv,
    sha,
    targets,
)


@contextmanager
def detector():
    import mediapipe as mp

    model_file = cached_model("face_landmarker")
    opts = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model_file.read_bytes()),
        output_face_blendshapes=True,
        num_faces=1,
    )
    with mp.tasks.vision.FaceLandmarker.create_from_options(opts) as model:

        def predict(bgr):
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            result = model.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            if not result.face_landmarks:
                return None, {}
            xy = np.array([(p.x, p.y) for p in result.face_landmarks[0]]) * rgb.shape[1::-1]
            return xy, {p.category_name: p.score for p in result.face_blendshapes[0]}

        yield predict


def load_image(path, gray=False):
    data = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
    if data is None:
        raise ValueError(f"Not an image: {path}. Did you run git lfs pull?")
    return data


def write_image(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".png", data)
    if not ok:
        raise ValueError(path)
    encoded.tofile(path)


def images(actor):
    folder = INPUTS / actor / "raw/expressions"
    source = folder / f"{actor}-expressions-v02-frontal.png"
    sheet = load_image(source)
    if sheet.shape[:2] != (1312, 1199):
        raise ValueError(f"Check grid boundaries for {source}")
    for i in range(9):
        x, y = (i % 3) * 400, 109 + (i // 3) * 400
        yield source, sheet[y : y + 400, x : x + 400]
    for name in ["10-max-tongue.png", "11-closed-eyes.png"]:
        source = folder / name
        yield source, load_image(source)


def framing(points):
    # Normalize unequal illustration framing without fitting any rendered pixels.
    left, right = points[[33, 263]]
    scale = OUTER_EYE_SPAN_PX / np.linalg.norm(right - left)
    shift = np.array([SIZE * 0.5, EYE_LINE_PX]) - 0.5 * (left + right) * scale
    return np.column_stack([np.eye(2) * scale, shift])


def oval(points):
    # MediaPipe FACE_LANDMARKS_FACE_OVAL in contour order. Keep this explicit
    # so the offline audit can rasterize masks without loading MediaPipe.
    ids = [
        10,
        338,
        297,
        332,
        284,
        251,
        389,
        356,
        454,
        323,
        361,
        288,
        397,
        365,
        379,
        378,
        400,
        377,
        152,
        148,
        176,
        149,
        150,
        136,
        172,
        58,
        132,
        93,
        234,
        127,
        162,
        21,
        54,
        103,
        67,
        109,
    ]
    mask = np.zeros((SIZE, SIZE), np.uint8)
    cv2.fillPoly(mask, [np.rint(points[ids]).astype(np.int32)], 255)
    return cv2.erode(mask, np.ones((7, 7), np.uint8))


def face_mask(image, points):
    """Freeze scoring support on the illustration, not on a predicted silhouette."""
    _, visible = ears.reference(image, {"points": points})
    return oval(points) | visible


def coefficients(names, cue, scores, neutral):
    # tongueOut is the cue annotation, not a detector output.
    return np.array(
        [
            float(cue == 9) if n == "tongueOut" else max(0.0, float(scores[n]) - float(neutral[n]))
            for n in names
        ]
    )


def prepare(out, actor):
    names, values, cues, _ = targets()
    plan = []
    raw_scores, priors = [], []
    files = {}
    with detector() as predict:
        for i, (source, crop) in enumerate(images(actor)):
            files.setdefault(source.name, sha(source))
            points, scores = predict(crop)
            if points is None:
                raise ValueError(f"Reference detection failed for {actor} {cues[i]}")
            missing = set(names) - set(scores)
            if missing != {"tongueOut"}:
                raise ValueError(f"Unexpected blendshape names: {missing}")
            frame = framing(points)
            image = cv2.warpAffine(crop, frame, (SIZE, SIZE), flags=cv2.INTER_LINEAR)
            points = points @ frame[:, :2].T + frame[:, 2]
            mask = face_mask(image, points)
            write_image(out / f"{i + 1:02d}.png", image)
            write_image(out / f"{i + 1:02d}-mask.png", mask)
            raw_scores.append({"cue": cues[i], **scores})
            if i == 0:
                neutral = scores
            prior = coefficients(names, i, scores, neutral)
            priors.append({"cue": cues[i], **dict(zip(names, prior, strict=True))})
            anchor, window = candidates(values, i, prior)
            plan.append(
                dict(
                    cue=cues[i],
                    anchor=anchor,
                    window=window,
                    points=points.tolist(),
                    framing=frame.tolist(),
                    mask_pixels=int(np.count_nonzero(mask)),
                )
            )
            print(f"{actor} | {cues[i]}: anchor {anchor}, window {window}")
    save_csv(out / "detected.csv", raw_scores)
    save_csv(out / "priors.csv", priors)
    dump(
        out / "plan.json",
        dict(actor=actor, sources=files, model=MODEL_HASH, controls=sha(FACE_CSV), poses=plan),
    )
