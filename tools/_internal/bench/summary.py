"""Aggregate per-identity evidence. Never treat correlated frames as subjects."""

from itertools import groupby

import numpy as np

from .photometry import CHANNELS
from .protocol import BODY_CSV, DONORS, NECK_SECTORS, ROOT, rows


def avg(data, key):
    x = [float(r[key]) for r in data if r[key] not in ("", None)]
    return float(np.mean(x)) if x else None


def pct(data, key, p=95):
    return float(np.percentile([float(r[key]) for r in data], p)) if data else None


def _point_details(rows, keys):
    # Keep true displacements separate from the capped error on all reference points.
    result = {}
    for key in keys:
        if f"{key}_left_dx" not in rows[0]:
            continue
        matched, eligible = [], []
        for r in rows:
            for side in ("left", "right"):
                prefix = f"{key}_{side}_"
                limit = r[prefix + "limit_px"]
                if limit in (None, ""):
                    continue
                limit = float(limit)
                if r[prefix + "dx"] in (None, ""):
                    eligible.append((limit, limit))
                else:
                    error = np.abs([float(r[prefix + "dx"]), float(r[prefix + "dy"])])
                    matched.append(error)
                    eligible.append(np.minimum(error, limit))
        result[key + "_count"] = len(matched)
        result[key + "_ref_count"] = len(eligible)
        result[key + "_misses"] = len(eligible) - len(matched)
        for suffix, points in (("", matched), ("_capped", eligible)):
            dx, dy = np.mean(points, axis=0).tolist() if points else (None, None)
            result[key + suffix + "_x_px"], result[key + suffix + "_y_px"] = dx, dy
    return result


def _eye_details(rows):
    if "apex_left_dx" not in rows[0]:
        return {}
    result = _point_details(rows, ("apex", "lid_low", "brow_peak", "roll_low"))
    result["brow_contour_px"] = avg(rows, "brow_contour_px")
    if "roll_count" in rows[0]:
        count = sum(r["roll_count"] for r in rows)
        total = sum(r["roll_count"] * r["roll_contour_px"] for r in rows if r["roll_count"])
        result.update(roll_contour_px=total / count if count else None, roll_count=count)
    if "glint_left" in rows[0]:
        # Score both sides independently of apex visibility. A rig that
        # closes an eye in an open reference cannot escape the denominator.
        matches = count = closed = 0
        for r in rows:
            for side in ("left", "right"):
                ref, view = r[f"glint_{side}"].split("/")
                if ref == "closed":
                    closed += 1
                elif "unclear" not in (ref, view):
                    matches += ref == view
                    count += 1
        result.update(glint_matches=matches, glint_count=count, glint_closed=closed,
                      glint_unresolved=2 * len(rows) - closed - count)
    return result


def _ear_details(rows):
    if "ear_ref_count" not in rows[0]:
        return {}
    total = sum(r["ear_ref_count"] for r in rows)
    weighted = sum(r["ear_contour_px"] * r["ear_ref_count"] for r in rows if r["ear_ref_count"])
    return dict(ear_count=sum(r["ear_count"] for r in rows), ear_ref_count=total,
                ear_contour_px=weighted / total if total else None,
                **_point_details(rows, ("ear_low",)))


def image_table(data):
    all_ids = set(range(1, 12))
    sets = {
        "all11": all_ids,
        "shared10": all_ids - {10},
        "other6": all_ids - DONORS,
        "source5": DONORS,
        "nonneutral10": all_ids - {1},
    }
    for (actor, method, mode), group in groupby(sorted(data, key=image_key), image_key):
        group = list(group)
        if mode != "scan" and any(len({r[k] for r in group}) != 1 for k in CHANNELS):
            raise ValueError(f"Nonconstant color gains for {actor}/{method}")
        # Only independent scans may cover part of a split. Never relax rig coverage.
        available = {int(r["cue"][:2]) for r in group} if mode == "scan" else all_ids
        for split, scope in sets.items():
            ids = scope & available
            selected = [r for r in group if int(r["cue"][:2]) in ids]
            if not selected or {int(r["cue"][:2]) for r in selected} != ids:
                continue
            if len(selected) != len(ids):
                raise ValueError(f"Repeated image score for {actor} {method} {mode}")
            yield dict(
                actor=actor,
                method=method,
                mode=mode,
                split=split,
                count=len(selected),
                detected=sum(r["nme"] != "" for r in selected),
                supported=sum(r["supported"] for r in selected),
                **{
                    k: avg(selected, k)
                    for k in (
                        "psnr",
                        "raw_psnr",
                        "ssim",
                        "lpips",
                        "nme",
                        "lids_error",
                        "lips_error",
                        "eyes_psnr",
                        "eyes_ssim",
                        "eyes_lpips",
                        "mouth_psnr",
                        "mouth_ssim",
                        "mouth_lpips",
                        "ears_psnr",
                        "ears_ssim",
                        "ears_lpips",
                        "contour_px",
                        "eye_contour_px",
                    )
                    if k != "eye_contour_px" or k in selected[0]
                },
                **_eye_details(selected),
                **_ear_details(selected),
            )


def image_key(r):
    return r["actor"], r["method"], r["mode"]


def main_comparison(actors, *, native_only=False):
    folder = ROOT / "benchmark/results"
    if not native_only:
        folder = folder / "comparison"
    methods = ("manual", "rodin") if native_only else ("manual", "metahuman")
    fields = {
        "summary": ("psnr", "ssim", "lpips", "nme", "eyes_psnr", "eyes_ssim", "eyes_lpips", "contour_px",
                    "raw_psnr", "eye_contour_px", "mouth_psnr", "mouth_ssim", "mouth_lpips",
                    "ears_psnr", "ears_ssim", "ears_lpips", "ear_contour_px"),
        "response": ("gain_db", "delta_nme"),
        "temporal": ("residual_p95_mm", "warp_max"),
        "readiness": ("gates_passed",),
    }
    tables = {}
    for name, columns in fields.items():
        table = []
        for row in rows(folder / f"{name}.csv"):
            if row["actor"] not in actors or row["method"] not in methods:
                continue
            record = dict(actor=row["actor"], method=row["method"])
            if name == "summary":
                record["split"] = row["split"]
                if row["method"] == "rodin":
                    record["count"] = int(row["count"])
            for key in columns:
                if key == "eye_contour_px" and key not in row:
                    continue
                record[key] = float(row[key]) if row[key] else None
            table.append(record)
        tables[name] = table
    return tables


def movement_key(r):
    return r["start"], r["end"], r["probe"]


def continuity(records):
    """One worst sample per pair, not one value per vertex or video frame."""
    peaks = []
    for _, group in groupby(records, lambda r: (r["start"], r["end"])):
        probes = list(group)
        if len(probes) != 6:
            raise ValueError("Expected six probe traces per transition")
        peaks.append(max(probes, key=lambda r: float(r["residual_mm"])))
    if len(peaks) != 55:
        raise ValueError("Incomplete transition sequence")
    worst = max(peaks, key=lambda r: float(r["residual_mm"]))
    shared = [r for r in peaks if "10" not in (r["start"][:2], r["end"][:2])]
    return dict(
        residual_p95_mm=pct(peaks, "residual_mm"),
        residual_shared45_p95_mm=pct(shared, "residual_mm"),
        residual_max_mm=float(worst["residual_mm"]),
        residual_pair=f"{worst['start'][:2]} to {worst['end'][:2]}",
        residual_probe=worst["probe"],
        residual_sample=int(worst["residual_sample"]),
        supported_pairs=sum(int(r["supported"]) for r in peaks),
    )


def temporal(root, methods):
    data = {m: rows(root / m / "transitions.csv") for m in methods}
    # Compare the exact same moving patches of the same transitions.
    # A missing tongue or a static face cannot masquerade as a smooth one.
    common = set.intersection(
        *[
            {
                movement_key(r)
                for r in items
                if r["active"] == "1"
                and r["supported"] == "1"
                and r["start"][:2] != "10"
                and r["end"][:2] != "10"
            }
            for items in data.values()
        ]
    )
    for m, items in data.items():
        out = root / m
        shared = [r for r in items if movement_key(r) in common]
        channels = rows(out / "channels.csv")
        stress = rows(out / "laugh-release.csv")
        release = [r for r in stress if r["relief_muted"] == "0"]
        muted = next((r for r in stress if r["relief_muted"] == "1"), None)
        diffs = rows(out / "render-residual.csv")
        worst = max(diffs, key=lambda r: float(r["mean"]))
        yield dict(
            actor=root.name,
            method=m,
            channels=sum(int(c["named"]) for c in channels),
            isolated=sum(int(c["responds"]) for c in channels),
            tongue_open_mm=float(
                next(c["open_jaw_tongue_mm"] for c in channels if c["channel"] == "tongueOut")
            ),
            **continuity(items),
            active=sum(int(r["active"]) for r in items),
            total=len(items),
            common=len(shared),
            travel_median_mm=pct(shared, "travel_mm", 50),
            jerk24_median=pct(shared, "jerk24", 50),
            jerk24_p95=pct(shared, "jerk24"),
            jerk192_p95=pct(shared, "jerk192"),
            step_ratio_p95=pct(shared, "ratio"),
            left24_mm=float(release[0]["left_max_step_mm"]),
            left192_mm=float(release[-1]["left_max_step_mm"]),
            epsilon_mm=float(release[0]["left_epsilon_jump_mm"]),
            muted_epsilon_mm=float(muted["left_epsilon_jump_mm"]) if muted else None,
            pairs=len(diffs),
            warp_mean=avg(diffs, "mean"),
            warp_p95=pct(diffs, "mean"),
            warp_max=float(worst["mean"]),
            worst_frame=int(worst["frame"]),
            retained=avg(diffs, "retained"),
        )


def body_table(out):
    samples = rows(out / "neck.csv")
    contacts = rows(out / "contact.csv")
    sectors = [int(r["sector"]) for r in contacts]
    if not sectors or sorted(set(sectors)) != sectors or not 0 <= sectors[0] <= sectors[-1] < NECK_SECTORS:
        raise ValueError(f"Invalid neck sector IDs: {out}")
    if [(r["action"], r["frame"]) for r in samples] != [(r["action"], r["frame"]) for r in rows(BODY_CSV)]:
        raise ValueError(f"Neck samples do not match the body timeline: {out}")
    rest = pct(contacts, "rest_mm")
    for name, clip in [("All", samples), *[(k, list(g)) for k, g in groupby(samples, lambda r: r["action"])]]:
        peak = max(clip, key=lambda r: float(r["skinned_slip_p95_mm"]))
        yield dict(
            actor=out.parent.name,
            method=out.name,
            action=name,
            frames=len(clip),
            sectors=len(sectors),
            rest_p95_mm=rest,
            skinned_p95_mm=pct(clip, "skinned_slip_p95_mm"),
            rigid_p95_mm=pct(clip, "rigid_slip_p95_mm"),
            stretch_p95_mm=pct(clip, "skinned_stretch_p95_mm"),
            worst_frame=int(peak["frame"]),
            worst_mm=float(peak["skinned_slip_p95_mm"]),
        )
