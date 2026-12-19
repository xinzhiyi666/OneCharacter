"""Compare a driven pose to a frozen copy of the exact same neutral rig."""

import numpy as np

from . import contours, ears, eyebrows, eyelids
from .camera import psnr
from .protocol import MODEL_HASH, dump, read, sha
from .references import detector, load_image
from .scores import LANDMARKS, landmark_errors
from .summary import avg


def response_image(row):
    return f"Media/images/{row['actor']}/{row['method']}/response/{row['cue'][:2]}.png"


def response_rows(scores):
    return [r for r in scores if r["mode"] == "joint" and not r["cue"].startswith("10")]


def landmark_cache(dest, scores, *, actors=(), diagnostics=()):
    # The normalized references are detected again after cropping. Record
    # their coordinates and those from both winning and fixed-camera frames.
    # An identity may have its first eligible rig in an external report.
    paths = {f"Media/images/{a}/ref/{i:02}.png" for a in actors for i in range(1, 12)}
    paths.update(diagnostics)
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
                detections[name]["lids"] = eyelids.seeds(points)
                detections[name]["iris"] = points[eyelids.IRIS_INDICES].round(5).tolist() if points is not None else None
                detections[name]["brows"] = eyebrows.seeds(points)
    dump(dest / "results/landmarks.json",
         dict(model=MODEL_HASH, indices=LANDMARKS, jaw_indices=contours.JAW,
              lids_indices=eyelids.INDICES, iris_indices=eyelids.IRIS_INDICES,
              brows_indices=eyebrows.INDICES, detections=detections))


def outlines(dest, scores, *, verify=False):
    return _outlines(dest, scores, "jaw", contours, contours.JAW, "contour_px", verify)


def eye_outlines(dest, scores, *, verify=False):
    return _outlines(dest, scores, "lids", eyelids, eyelids.INDICES, "eye_contour_px", verify)


def ear_outlines(dest, scores, *, verify=False):
    """Use the atlas seeds on the drawing and each render's own cheek anchors."""
    cache = read(dest / "results/landmarks.json")
    traces = {}
    # A sparse scan may be the only local method for this actor. Include
    # every drawing so external rigs have the same 11 reference contours.
    for actor in sorted({r["actor"] for r in scores}):
        for pose in read(dest / "results" / actor / "ref/plan.json")["poses"]:
            key = f"Media/images/{actor}/ref/{pose['cue'][:2]}.png"
            traces[key], _ = ears.reference(load_image(dest / key), pose)
    for row in scores:
        actor, cue, view = row["actor"], row["cue"][:2], row["image"]
        source = f"Media/images/{actor}/ref/{cue}.png"
        traces[view], _ = ears.trace(load_image(dest / view), cache["detections"][view]["jaw"])
        fields = ears.details(traces[source], traces[view])
        if verify:
            if any(row.get(k) != v for k, v in fields.items()):
                raise ValueError(f"Wrong ear detail for {view}")
        else:
            row.update(fields)
    return traces


def brow_outlines(dest, scores, uncovered=None):
    # Hair-hidden renders can reveal an outline but not evidence for a hidden tip.
    traces = _trace_images(dest, scores, "brows", eyebrows, eyebrows.INDICES)
    for path, view in (uncovered or {}).items():
        traces[path] = eyebrows.with_hair(load_image(dest / path), load_image(dest / view["image"]), view["trace"])
    return traces


def eye_details(scores, lids, brows, *, verify=False):
    """Keep signed peak errors and independent drawing/render visibility per screen side."""
    has_glints = any(t and "glints" in t for t in lids.values())
    for row in scores:
        ref = f"Media/images/{row['actor']}/ref/{row['cue'][:2]}.png"
        view = row["image"]
        fields = {"brow_contour_px": eyebrows.distance(brows[ref], brows[view])}
        tracks = [(lids[name] or {}) for name in (ref, view)]
        peaks = [[b and b.get("peak") for b in (brows[name] or [None, None])] for name in (ref, view)]
        distances = []
        for i, side in enumerate(("left", "right")):
            left, right = (t.get("rolls", [None, None])[i] for t in tracks)
            if left and right:
                distances.append(contours.distance(left, right))
            for name, points in (
                ("apex", [t.get("apices", [None, None]) for t in tracks]),
                ("lid_low", [t.get("lid_lows", [None, None]) for t in tracks]),
                ("brow_peak", peaks),
                ("roll_low", [t.get("lows", [None, None]) for t in tracks]),
            ):
                p, q = (pair[i] for pair in points)
                valid = p is not None and q is not None
                # Only the drawing sets eligibility and scale. A flat or
                # hidden rendered rim must not lower the average by vanishing.
                limit = ""
                if p is not None:
                    rim = tracks[0]["rims"][2 * i]
                    limit = round(abs(rim[-1][0] - rim[0][0]) / 2, 3)
                fields[f"{name}_{side}_limit_px"] = limit
                fields[f"{name}_{side}_dx"] = round((q[0] - p[0]) * (2 * i - 1), 2) if valid else ""
                fields[f"{name}_{side}_dy"] = round(q[1] - p[1], 2) if valid else ""
            if has_glints:
                fields[f"glint_{side}"] = "/".join(
                    lids[name]["glints"][i] if lids[name] else "unclear" for name in (ref, view)
                )
        fields["roll_contour_px"] = float(np.mean(distances)) if distances else ""
        fields["roll_count"] = len(distances)
        if verify:
            if any(row.get(key) != value for key, value in fields.items()):
                raise ValueError(f"Wrong eye detail for {view}")
        else:
            row.update(fields)


def _trace_images(dest, scores, region, tracer, indices):
    """Replay from archived pixels and each image's independent landmark seeds."""
    cache = read(dest / "results/landmarks.json")
    if cache.get(region + "_indices") != indices:
        raise ValueError(f"Wrong {region} landmark protocol")
    records = viewer_landmarks(cache["detections"], scores)
    if region == "lids" and "iris_indices" in cache:
        if cache["iris_indices"] != eyelids.IRIS_INDICES:
            raise ValueError("Wrong iris landmark protocol")
        for record in records.values():
            if "iris" not in record or (record["iris"] is None) != (record["lids"] is None):
                raise ValueError("Missing paired iris and eyelid seeds")
        return {p: eyelids.trace(load_image(dest / p), record["lids"], record["iris"]) for p, record in records.items()}
    return {p: tracer.trace(load_image(dest / p), record[region]) for p, record in records.items()}


def _outlines(dest, scores, region, tracer, indices, field, verify):
    lines = _trace_images(dest, scores, region, tracer, indices)
    for row in scores:
        source = f"Media/images/{row['actor']}/ref/{row['cue'][:2]}.png"
        value = tracer.distance(lines[source], lines[row["image"]])
        if verify:
            actual = row[field]
            if (actual == "") != (value == "") or (value != "" and not abs(actual - value) <= 1e-6):
                raise ValueError(f"Wrong {field} for {row['image']}")
        else:
            row[field] = value
    return lines


def verify_ear_outlines(dest, data):
    if data.get("ears") != ear_outlines(dest, data["scores"], verify=True):
        raise ValueError("Report ear outlines differ from the archived images")


def verify_eye_outlines(dest, data):
    if "brows" in data and data["brows"] != brow_outlines(dest, data["scores"], data.get("uncovered")):
        raise ValueError("Report brow traces differ from the archived images")
    # Older archives have neither eye loops nor an eye-contour column.
    if "eyelids" in data or any("eye_contour_px" in row for row in data["scores"]):
        if data.get("eyelids") != eye_outlines(dest, data["scores"], verify=True):
            raise ValueError("Report eye outlines differ from the archived measurements")
        if "brows" in data:
            eye_details(data["scores"], data["eyelids"], data["brows"], verify=True)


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
