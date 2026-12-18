"""Camera sensitivity diagnostic. Never feed this selection back into a score table."""

import cv2
import numpy as np
from scipy.optimize import least_squares

from _internal.bench import camera, contours, eyelids, photometry, protocol, sheets
from _internal.bench.references import detector, load_image, write_image


PARAMS = ("dx", "dy", "zoom", "roll")
CANTHI = [33, 133, 362, 263]
MAX_LOSS_DB = 0.10
MAX_JAW_DRIFT = 0.25


def refine(base, params, points, truth):
    """Propose a single similarity from four corners. No local eye warp."""
    inverse = np.vstack([cv2.invertAffineTransform(camera.compose(base, params)), [0, 0, 1]])

    def residual(step):
        matrix = camera.compose(base, params + step) @ inverse
        delta = points[CANTHI] @ matrix[:, :2].T + matrix[:, 2] - truth[CANTHI]
        return np.r_[delta.ravel(), step * [0.25, 0.25, 55, 1]]

    bounds = np.array([2, 2, 0.008, 0.5])
    result = least_squares(residual, np.zeros(4), loss="soft_l1", bounds=(-bounds, bounds))
    for fraction in (0.25, 0.5, 0.75, 1):
        yield np.clip(params + result.x * fraction, -camera.LIMITS, camera.LIMITS)


def _search(out, base, lut, original, candidates, ref, mask, detect):
    truth, _ = detect(ref)
    ref_lids = eyelids.trace(ref, eyelids.seeds(truth))
    ref_jaw = contours.trace(ref, truth[contours.JAW].round(5))
    minimum = float(original["psnr"]) - MAX_LOSS_DB
    jaw_limit = float(original["contour_px"]) + MAX_JAW_DRIFT
    best = None
    seen = set()
    for row in [original, *candidates]:
        if row["cue"] != original["cue"] or float(row["psnr"]) < minimum:
            continue
        stem = protocol.stem(int(row["first"]), (int(row["yaw"]), int(row["pitch"])))
        if stem in seen:
            continue
        seen.add(stem)
        raw = load_image(out / "frames" / (stem + ".png"))
        params = np.array([float(row[k]) for k in PARAMS])

        def probe(p, *, raw=raw, row=row, stem=stem):
            nonlocal best
            image = camera.project(raw, camera.compose(base, p), lut)
            db = camera.psnr(ref, image, mask)
            if db < minimum:
                return None
            points, _ = detect(image)
            if points is None:
                return None
            jaw = contours.distance(ref_jaw, contours.trace(image, points[contours.JAW].round(5)))
            if jaw <= jaw_limit:
                trace = eyelids.trace(image, eyelids.seeds(points))
                error = eyelids.distance(ref_lids, trace)
                if best is None or error < best[0]["eye_contour_px"]:
                    record = dict(cue=row["cue"], frame=row["frame"], view=stem, psnr=db,
                                  contour_px=jaw, eye_contour_px=error, **dict(zip(PARAMS, p)))
                    best = record, image, trace
            return points

        points = probe(params)
        if row is original:
            expected = load_image(out / "chosen" / (row["cue"][:2] + "-joint.png"))
            if (best is None or not np.array_equal(best[1], expected)
                    or abs(best[0]["eye_contour_px"] - float(row["eye_contour_px"])) > 1e-6):
                raise ValueError("Original view or eye trace does not match this run; rescore before eye-fit")
            baseline = best
        if points is not None:
            for proposed in refine(base, params, points, truth):
                probe(proposed)
        if row is original:
            same_view = best
    return ref_lids, (baseline, same_view, best)


def diagnose(out):
    """Write whole-face selections and a trace plate only to the run cache."""
    cv2.setNumThreads(2)
    actor = out.parent.name
    dest = out / "eye-fit"
    calibration = protocol.read(out / "calibration.json")
    lut = photometry.lookup(calibration["color"])
    base = np.asarray(calibration["matrix"])
    candidates = protocol.rows(out / "candidates.csv")
    rows, traces = [], {}
    labels = {"original": "PSNR winner", "same-view": "Same frame and view", "bounded": "Across candidates"}
    with detector() as detect:
        for row in protocol.rows(out / "scores.csv"):
            if not row.get("eye_contour_px") or not row["contour_px"]:
                raise ValueError(f"Need both contours for {row['cue']}; check detections and rescore")
            number = row["cue"][:2]
            folder = out.parent / "ref"
            ref = load_image(folder / f"{number}.png")
            mask = load_image(folder / f"{number}-mask.png", True)
            truth, trials = _search(out, base, lut, row, candidates, ref, mask, detect)
            traces[f"Media/images/{actor}/ref/{number}.png"] = truth
            write_image(dest / actor / "ref" / f"{number}.png", ref)
            for label, (record, view, trace) in zip(labels, trials, strict=True):
                name = f"{label}/{number}.png"
                write_image(dest / name, view)
                traces[name] = trace
                rows.append(dict(selection=label, image=name, **record))
    protocol.save_csv(dest / "sensitivity.csv", rows)
    columns = []
    for label, title in labels.items():
        subset = {r["cue"]: r for r in rows if r["selection"] == label}
        columns.append((title, dest, subset))
        print(actor, label, np.mean([r["eye_contour_px"] for r in subset.values()]), "px")
    sheets.eyelid_sheet(dest, actor, protocol.targets()[2], columns, traces)
