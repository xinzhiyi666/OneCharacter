"""Compare a driven pose to a frozen copy of the exact same neutral rig."""

import numpy as np

from . import contours
from .camera import psnr
from .protocol import MODEL_HASH, dump, read, sha
from .references import detector, load_image
from .scores import LANDMARKS, landmark_errors
from .summary import avg


def response_image(row):
    return f"Media/images/{row['actor']}/{row['method']}/response/{row['cue'][:2]}.png"


def response_rows(scores):
    return [r for r in scores if r["mode"] == "joint" and not r["cue"].startswith("10")]


def landmark_cache(dest, scores, *, actors=()):
    # The normalized references are detected again after cropping. Record
    # their coordinates and those from both winning and fixed-camera frames.
    # An identity may have its first eligible rig in an external report.
    paths = {f"Media/images/{a}/ref/{i:02}.png" for a in actors for i in range(1, 12)}
    for r in scores:
        paths.add(r["image"])
        paths.add(f"Media/images/{r['actor']}/ref/{r['cue'][:2]}.png")
    displayed = paths.copy()
    paths.update(response_image(r) for r in response_rows(scores))
    if not paths:
        return
    detections = {}
    with detector() as predict:
        for name in sorted(paths):
            points, _ = predict(load_image(dest / name))
            detections[name] = {
                "sha256": sha(dest / name),
                "xy": points[LANDMARKS].round(5).tolist() if points is not None else None,
            }
            if name in displayed:
                detections[name]["jaw"] = points[contours.JAW].round(5).tolist() if points is not None else None
    dump(dest / "results/landmarks.json",
         dict(model=MODEL_HASH, indices=LANDMARKS, jaw_indices=contours.JAW, detections=detections))


def outlines(dest, scores, *, verify=False):
    """Replay shape measurements from the same archived pixels and independent jaw seeds."""
    cache = read(dest / "results/landmarks.json")
    if cache["jaw_indices"] != contours.JAW:
        raise ValueError("Wrong jaw landmark protocol")
    paths = {s["image"] for s in scores}
    paths.update(f"Media/images/{s['actor']}/ref/{s['cue'][:2]}.png" for s in scores)
    paths.update(p for p in cache["detections"] if "/ref/" in p)
    lines = {p: contours.trace(load_image(dest / p), cache["detections"][p]["jaw"]) for p in sorted(paths)}
    for row in scores:
        source = f"Media/images/{row['actor']}/ref/{row['cue'][:2]}.png"
        value = contours.distance(lines[source], lines[row["image"]])
        if verify:
            actual = row["contour_px"]
            if (actual == "") != (value == "") or (value != "" and not abs(actual - value) <= 1e-6):
                raise ValueError(f"Wrong contour distance for {row['image']}")
        else:
            row["contour_px"] = value
    return lines


def motion(rest, posed):
    a, b = np.asarray(rest), np.asarray(posed)
    span = np.linalg.norm(a[LANDMARKS.index(33)] - a[LANDMARKS.index(263)])
    if a.shape != b.shape or b.shape != (len(LANDMARKS), 2) or not span > 0:
        raise ValueError("Invalid landmarks")
    return (b - a) / span


def movement_error(ref_rest, ref_pose, rest, pose):
    if any(p is None for p in (ref_rest, ref_pose, rest, pose)):
        return None, None
    expected = motion(ref_rest, ref_pose)
    error = motion(rest, pose) - expected
    return tuple(float(np.linalg.norm(v, axis=1).mean()) for v in (error, expected))


def read_landmarks(dest):
    points = read(dest / "results/landmarks.json")
    if points["model"] != MODEL_HASH or points["indices"] != LANDMARKS:
        raise ValueError("Wrong landmark protocol")

    values = {}
    for path, record in points["detections"].items():
        if record["sha256"] != sha(dest / path):
            raise ValueError(f"Different landmark input: {path}")
        values[path] = record["xy"]
    return values


def viewer_landmarks(points, scores):
    # Embed just the displayed evidence so file:// browsing never has to fetch JSON.
    paths = {s["image"] for s in scores}
    paths.update(f"Media/images/{s['actor']}/ref/{s['cue'][:2]}.png" for s in scores)
    paths.update(p for p in points if "/ref/" in p)
    return {path: points[path] for path in sorted(paths)}


def verify_landmarks(dest, scores):
    points = read_landmarks(dest)
    for row in scores:
        source = f"Media/images/{row['actor']}/ref/{row['cue'][:2]}.png"
        errors = landmark_errors(points[source], points[row["image"]])
        for field, value in errors.items():
            if (row[field] == "") != (value is None) or (
                value is not None and not abs(row[field] - value) <= 1e-6
            ):
                raise ValueError(f"Wrong {field} for {row['image']}")
    return points


def responses(dest, scores, points=None):
    locked = response_rows(scores)
    if not locked:
        return
    if points is None:
        points = read_landmarks(dest)
    rest = {(r["actor"], r["method"]): response_image(r) for r in locked if r["cue"].startswith("01")}
    for r in locked:
        actor, method, cue = r["actor"], r["method"], r["cue"]
        if cue[:2] in {"01", "10"}:
            continue
        still = rest[actor, method]
        folder = f"Media/images/{actor}/ref"
        target = folder + "/" + cue[:2]
        ref = load_image(dest / (target + ".png"))
        mask = load_image(dest / (target + "-mask.png"), True)
        posed = response_image(r)
        driven = psnr(ref, load_image(dest / posed), mask)
        frozen = psnr(ref, load_image(dest / still), mask)
        error, baseline = movement_error(
            points[folder + "/01.png"], points[target + ".png"], points[still], points[posed]
        )
        yield dict(
            actor=actor,
            method=method,
            cue=cue,
            fixed_db=driven,
            frozen_db=frozen,
            gain_db=driven - frozen,
            delta_nme=error,
            frozen_nme=baseline,
        )


def response_table(samples):
    for actor, method in dict.fromkeys((s["actor"], s["method"]) for s in samples):
        items = [s for s in samples if (s["actor"], s["method"]) == (actor, method)]
        if len(items) != 9:
            raise ValueError("Expected nine common non-neutral poses")
        yield dict(
            actor=actor,
            method=method,
            count=len(items),
            detected=sum(s["delta_nme"] is not None for s in items),
            improved=sum(s["gain_db"] > 0 for s in items),
            **{k: avg(items, k) for k in ("fixed_db", "frozen_db", "gain_db", "delta_nme", "frozen_nme")},
        )
