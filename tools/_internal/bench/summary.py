"""Aggregate per-identity evidence. Never treat correlated frames as subjects."""

from itertools import groupby

import numpy as np

from .protocol import DONORS, rows


def avg(data, key):
    x = [float(r[key]) for r in data if r[key] not in ("", None)]
    return float(np.mean(x)) if x else None


def pct(data, key, p=95):
    return float(np.percentile([float(r[key]) for r in data], p)) if data else None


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
        for split, ids in sets.items():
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
                        "ssim",
                        "lpips",
                        "nme",
                        "lids_error",
                        "lips_error",
                    )
                },
            )


def image_key(r):
    return r["actor"], r["method"], r["mode"]


def movement_key(r):
    return r["start"], r["end"], r["probe"]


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
    rest = pct(rows(out / "contact.csv"), "rest_mm")
    for name, clip in [("All", samples), *[(k, list(g)) for k, g in groupby(samples, lambda r: r["action"])]]:
        peak = max(clip, key=lambda r: float(r["skinned_slip_p95_mm"]))
        yield dict(
            actor=out.parent.name,
            method=out.name,
            action=name,
            frames=len(clip),
            rest_p95_mm=rest,
            skinned_p95_mm=pct(clip, "skinned_slip_p95_mm"),
            rigid_p95_mm=pct(clip, "rigid_slip_p95_mm"),
            stretch_p95_mm=pct(clip, "skinned_stretch_p95_mm"),
            worst_frame=int(peak["frame"]),
            worst_mm=float(peak["skinned_slip_p95_mm"]),
        )
