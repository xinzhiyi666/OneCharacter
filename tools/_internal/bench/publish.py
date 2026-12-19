"""Curate the scored pixels, metadata and synchronized evidence for a paper run."""

import json
import os
import re
from pathlib import Path
from shutil import copyfile

import cv2
import numpy as np

from . import brow_review, photometry, portrait_scores, regions, roster
from .camera import compose, project, psnr
from .diagnostics import archive as archive_diagnostics
from .diagnostics import inputs as diagnostic_inputs
from .protocol import (
    FACE_CSV,
    FPS,
    ROOT,
    check_humanoit,
    dump,
    expression_clip,
    read,
    render_dependencies,
    rows,
    save_csv,
    sha,
    source_paths,
    stem,
    suite,
    targets,
)
from .references import load_image, write_image
from .response import (
    brow_outlines, ear_outlines, eye_details, eye_outlines, landmark_cache, outlines, read_landmarks, response_table, responses, viewer_landmarks,
)
from .scores import lpips_metric
from .summary import avg, body_table, image_table, main_comparison, pct, temporal
from .video import TITLES, comparison, fixed_image, synced_playback

MEASURES = ("psnr", "ssim", "lpips", "nme", "lids_error", "lips_error")


def archive_references(root, dest):
    plan = read(root / "ref/plan.json")
    if plan["controls"] != sha(FACE_CSV):
        raise ValueError(f"Stale references in {root}")
    directory = dest / "results" / root.name / "ref"
    pictures = dest / "Media/images" / root.name / "ref"
    directory.mkdir(parents=True, exist_ok=True)
    pictures.mkdir(parents=True, exist_ok=True)
    for name in ("priors.csv", "detected.csv"):
        copyfile(root / "ref" / name, directory / name)
    for i, pose in enumerate(plan["poses"], 1):
        for ext in (".png", "-mask.png"):
            filename = f"{i:02d}" + ext
            copyfile(root / "ref" / filename, pictures / filename)
        pose["reference_sha256"] = sha(pictures / f"{i:02d}.png")
        pose["mask_sha256"] = sha(pictures / f"{i:02d}-mask.png")
    references = (load_image(pictures / f"{pose['cue'][:2]}.png") for pose in plan["poses"])
    write_image(pictures / "regions.png", regions.atlas(plan["poses"], references))
    dump(directory / "plan.json", plan)
    return plan


def archive_scores(out, dest):
    actor, method = out.parent.name, out.name
    base = dest / "Media/images" / actor / method
    base.mkdir(parents=True, exist_ok=True)
    calibration = read(out / "calibration.json")
    records = rows(out / "scores.csv")
    ref = out.parent / "ref"
    poses = read(ref / "plan.json")["poses"]
    mode = "scan" if method == "rodin" else "joint"
    if any(row["mode"] != mode for row in records):
        raise ValueError(f"Rescore {actor}/{method} with the current protocol.")
    (base / "native").mkdir(exist_ok=True)
    # Front calibration inputs are needed even when the selected camera is oblique.
    profiles = calibration["colors"] if mode == "scan" else {"1": calibration["color"]}
    renders = {}
    for color in profiles.values():
        anchor = base / "native" / color["native"]
        copyfile(out / "frames" / anchor.name, anchor)
        if sha(anchor) != color["sha256"]:
            raise ValueError(f"Frontal render changed: {anchor}")
        renders[anchor.name] = color["sha256"]
    metric = lpips_metric()
    for r in records:
        cue, mode = int(r["cue"][:2]), r["mode"]
        color = profiles[str(cue) if mode == "scan" else "1"]
        image = out / "chosen" / f"{cue:02d}-{mode}.png"
        target = base / image.name
        copyfile(image, target)
        digest = sha(target)
        rel = target.relative_to(dest).as_posix()
        record = dict(
            actor=actor,
            method=method,
            cue=r["cue"],
            subset=r["subset"],
            mode=mode,
            supported=int(cue != 10 or method != "proxy"),
            frame=int(r["frame"]) if r["frame"] else None,
        )
        for name in ("first", "yaw", "pitch"):
            record[name] = int(r[name])
        filename = stem(record["first"], (record["yaw"], record["pitch"])) + ".png"
        native = base / "native" / filename
        if filename not in renders:
            copyfile(out / "frames" / filename, native)
            renders[filename] = sha(native)
        record["render"] = native.relative_to(dest).as_posix()
        record["render_sha256"] = renders[filename]
        for name in ("dx", "dy", "zoom", "roll", *MEASURES):
            record[name] = float(r[name]) if r[name] else ""
        # Raw and calibrated comparisons must share the exact same frame and camera.
        reference = load_image(ref / f"{cue:02d}.png")
        mask = load_image(ref / f"{cue:02d}-mask.png", True)
        pose = poses[cue - 1]
        matrix = calibration["matrices"][str(cue)] if method == "rodin" else calibration["matrix"]
        transform = compose(np.asarray(matrix), [record[k] for k in ("dx", "dy", "zoom", "roll")])
        raw = project(load_image(native), transform)
        scored = load_image(target)
        if not np.array_equal(scored, photometry.apply(raw, photometry.lookup(color))):
            raise ValueError(f"Rescore stale color or camera selection: {image}")
        record.update(zip(photometry.CHANNELS, color["gain_rgb"], strict=True))
        record.update(raw_psnr=psnr(reference, raw, mask), raw_ssim=regions.ssim(reference, raw, mask),
                      raw_lpips=metric(reference, raw, mask))
        raw_local = regions.measure(reference, raw, pose, metric=metric)
        record.update({"raw_" + k: v for k, v in raw_local.items()})
        local = regions.measure(reference, scored, pose, metric=metric)
        yield dict(**record, image=rel, sha256=digest, **local)


def archive_method(out, dest):
    folder = dest / "results" / out.parent.name / out.name
    folder.mkdir(parents=True, exist_ok=True)
    for name in (
        "candidates.csv",
        "calibration.json",
        "channels.csv",
        "transitions.csv",
        "laugh-release.csv",
        "clip-motion.csv",
        "render-residual.csv",
        "mp4-residual.csv",
        "contact.csv",
        "neck.csv",
    ):
        if (out / name).exists():
            copyfile(out / name, folder / name)
        elif name in ("contact.csv", "neck.csv", "mp4-residual.csv"):
            (folder / name).unlink(missing_ok=True)
    copyfile(out / "frames/index.json", folder / "render.json")
    if out.name == "rodin":
        return
    copyfile(out / "geometry.npz", folder / "geometry.npz")
    geometry = read(out / "geometry.json")
    geometry["trace_sha256"] = sha(folder / "geometry.npz")
    dump(folder / "geometry.json", geometry)
    copyfile(out / "release/controls.csv", folder / "release-controls.csv")
    pictures = dest / "Media/images" / out.parent.name / out.name
    calibration = read(out / "calibration.json")
    matrix = np.asarray(calibration["matrix"])
    lut = photometry.lookup(calibration["color"])
    # Fixed-camera movement checks are separate from the single fidelity selection.
    index = read(out / "frames/index.json")["first"]
    for cue in (*range(1, 10), 11):
        frame = index[cue * FPS - 1]
        write_image(pictures / "response" / f"{cue:02d}.png", fixed_image(out, frame, matrix, lut))
    for side in ("before", "after"):
        image = load_image(out / "release" / (side + ".png"))
        write_image(pictures / f"release-{side}.png", project(image, matrix, lut))
    worst = max(rows(out / "render-residual.csv"), key=lambda r: float(r["mean"]))
    for delta, name in ((-1, "before"), (0, "after")):
        frame = int(worst["frame"]) + delta
        write_image(pictures / f"residual-{name}.png", fixed_image(out, index[frame], matrix, lut))


def release_trace(out, dest):
    with np.load(out / "geometry.npz") as geometry:
        i = geometry["pairs"].tolist().index([0, 2])
        probe = geometry["probes"].tolist().index("mouthSmileLeft")
        xyz = geometry["traces"][i, :, probe]
        fps = int(geometry["rate"])
    distance = np.linalg.norm(xyz - xyz[-1], axis=1)
    step = np.linalg.norm(np.diff(xyz, axis=0, prepend=xyz[:1]), axis=1)
    path = dest / "results" / out.parent.name / out.name / "release-trace.csv"
    save_csv(
        path,
        (dict(sample=j, seconds=j / fps, distance_mm=d, step_mm=step[j]) for j, d in enumerate(distance)),
    )
    return {"distance": distance.round(6).tolist(), "step": step.round(6).tolist()}


def archived_diagnostics(out, dest):
    data = rows(out / "mp4-residual.csv")
    worst = max(data, key=lambda r: float(r["mean"]))
    source = expression_clip(out)
    capture = cv2.VideoCapture(str(source))
    try:
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(worst["frame"]) - 1)
        for side in ("before", "after"):
            ok, image = capture.read()
            if not ok:
                raise ValueError(source)
            write_image(
                dest / "Media/images" / out.parent.name / out.name / f"edit-{side}.png", image[:384, :384]
            )
    finally:
        capture.release()
    return dict(
        actor=out.parent.name,
        method=out.name,
        pairs=len(data),
        warp_mean=avg(data, "mean"),
        warp_p95=pct(data, "mean"),
        warp_max=float(worst["mean"]),
        worst_frame=int(worst["frame"]),
    )


def remove_obsolete_selections(dest, previous, scores):
    # Repeated runs can pick a different frame or deduplicate a different pair.
    # Only retire unchanged scored images from the previous manifest.
    keep = {s[k] for s in scores for k in ("image", "render")}
    for row in scores:
        anchor = stem(row["first"] if row["method"] == "rodin" else 0, (0, 0)) + ".png"
        keep.add(Path(row["render"]).with_name(anchor).as_posix())
    root = (dest / "Media/images").resolve()
    if not root.is_relative_to(dest.resolve()):
        return
    for row in previous:
        for field, digest in (("image", "sha256"), ("render", "render_sha256")):
            rel = row.get(field, "")
            if not rel or rel in keep:
                continue
            path = dest / rel
            if not re.fullmatch(
                r"Media/images/(heartwing|skye)/[a-z0-9-]+/"
                r"(?:[0-9]{2}-(?:joint|scan|locked|time|camera|oracle|prior)|native/[0-9]{3}_[+-]\d_[+-]\d)\.png",
                rel,
            ):
                continue
            if path.is_file() and path.resolve().is_relative_to(root) and sha(path) == row.get(digest):
                path.unlink()


def publish(run, dest, ffmpeg, *, projected=False, humanoit=False):
    from .audit import check_inputs, verify
    from .lighting import verify_studios

    suite_name, subjects, canonical = suite(projected=projected, humanoit=humanoit)
    verify_studios()
    portrait = None
    if humanoit and dest == canonical:
        # Build and verify both fits privately first. Never even stage restricted
        # images, traces, hair-hidden views or combined clips in the public tree.
        private = portrait_scores.PRIVATE
        if not all((run / a / m / "scores.csv").is_file() for a, ms in subjects.items() for m in ms):
            raise ValueError("Both native routes are required for each character")
        publish(run, private, ffmpeg, humanoit=True)
        portrait = portrait_scores.measurements(roster.load_report(private))
        subjects = {a: ("humanoit-3d",) for a in subjects}
    elif humanoit and not dest.resolve().is_relative_to((ROOT / "local").resolve()):
        raise ValueError("Use an ignored local/ directory for a full research report")
    # Validate before touching a previously good report, even for partial runs.
    selected = [
        run / a / m
        for a, methods in subjects.items()
        for m in methods
        if (run / a / m / "scores.csv").exists()
    ]
    if not selected:
        raise ValueError(f"No completed benchmark scores in {run}")
    if dest == canonical and len(selected) != sum(map(len, subjects.values())):
        raise ValueError("Incomplete canonical report. Use a separate --dest for a subset.")
    if dest == ROOT / "benchmark":
        for actor in subjects:
            if not (run / actor / "ref/plan.json").is_file():
                raise ValueError(f"Missing reference set for {actor}. Run both identities before publishing.")
    for out in selected:
        if not (out.parent / "ref/plan.json").is_file():
            raise ValueError(f"Missing references for {out}")
        render = read(out / "frames/index.json")
        check_inputs(out.parent.name, out.name, render)
        if humanoit:
            check_humanoit(out.parent.name, out.name, read(out / "origin.json"), render["asset"])
        if out.name != "rodin":
            diagnostic = read(out / "readiness/readiness.json")
            if diagnostic["geometry"]["asset"] != render["asset"] or diagnostic[
                "inputs"
            ] != diagnostic_inputs(out.parent.name, out.name):
                raise ValueError(f"Stale diagnostics for {out}")
    readiness = []
    previous = dest / "results/scores.csv"
    old = rows(previous) if previous.exists() else []
    scores, motion, neck, clips, actors = [], [], [], [], {}
    for actor, allowed in subjects.items():
        root = run / actor
        methods = [m for m in allowed if root / m in selected]
        if (allowed and not methods) or not (root / "ref/plan.json").exists():
            continue
        plan = archive_references(root, dest)
        animated = [m for m in methods if m != "rodin"]
        actors[actor] = dict(
            methods=methods,
            animated=animated,
            sources={m: [p.relative_to(ROOT).as_posix() for p in source_paths(actor, m)] for m in methods},
            anchors=[r["anchor"] for r in plan["poses"]],
            traces={m: release_trace(root / m, dest) for m in animated},
        )
        for method in methods:
            out = root / method
            chosen = list(archive_scores(out, dest))
            scores.extend(chosen)
            archive_method(out, dest)
            if humanoit:
                brow_review.archive(out, dest, chosen)
                copyfile(out / "origin.json", dest / "results" / actor / method / "origin.json")
            if method in animated:
                readiness.append(archive_diagnostics(out, dest))
            if (out / "mp4-residual.csv").exists():
                clips.append(archived_diagnostics(out, dest))
            if (out / "neck.csv").exists():
                neck.extend(body_table(out))
        if animated:
            motion.extend(temporal(root, animated))
            comparison(root, animated, dest / "Media", ffmpeg)
    diagnostics = map(brow_review.image, scores) if humanoit else ()
    landmark_cache(dest, scores, actors=actors, diagnostics=diagnostics)
    lines = outlines(dest, scores)
    lids = eye_outlines(dest, scores)
    uncovered = brow_review.traces(dest, scores) if humanoit else None
    brows = brow_outlines(dest, scores, uncovered)
    eye_details(scores, lids, brows)
    ears = ear_outlines(dest, scores)
    points = read_landmarks(dest)
    samples = list(responses(dest, scores, points))
    if samples:
        save_csv(dest / "results/response-poses.csv", samples)
    else:
        (dest / "results/response-poses.csv").unlink(missing_ok=True)
    tables = dict(
        scores=scores,
        summary=list(image_table(scores)),
        temporal=motion,
        neck=neck,
        archived=clips,
        response=list(response_table(samples)),
        readiness=readiness,
    )
    for label, records in tables.items():
        if records:
            save_csv(dest / "results" / (label + ".csv"), records)
        else:
            (dest / "results" / (label + ".csv")).unlink(missing_ok=True)
    if dest == ROOT / "benchmark":
        from .calibrate import calibrate

        calibrate(run, dest)
    else:
        copyfile(ROOT / "benchmark/index.html", dest / "index.html")
        if humanoit and dest != canonical:
            # The local report has an extra route and a different directory depth.
            protocol = Path(os.path.relpath(canonical / "README.md", dest)).as_posix()
            (dest / "README.md").write_text(
                "# Humanoit: local research review\n\n"
                "[Comparison](index.html) | [Measurements](RESULTS.md) | "
                f"[Method and reproduction]({protocol})\n\n"
                "For internal noncommercial research only. Keep the portrait hair, images and "
                f"videos local. See [terms and attribution]({protocol}#portrait-hair).\n",
                encoding="utf-8", newline="\n",
            )
        elif dest != canonical:
            copyfile(canonical / "README.md", dest / "README.md")
    data = dict(
        suite=suite_name,
        repo=Path(os.path.relpath(ROOT, dest)).as_posix() + "/",
        actors=actors,
        names={m: TITLES[m] for m in dict.fromkeys(r["method"] for r in scores)},
        cues=targets()[2],
        landmarks=viewer_landmarks(points, scores),
        outlines=lines,
        eyelids=lids,
        brows=brows,
        ears=ears,
        **tables,
    )
    if portrait:
        data["numbers"] = portrait
        data["portrait_inputs"] = {a: render_dependencies(a, portrait_scores.METHOD) for a in subjects}
        data["names"][portrait_scores.METHOD] = TITLES[portrait_scores.METHOD]
        portrait_scores.review(dest, data)
    if uncovered:
        data["uncovered"] = uncovered
    if projected or humanoit:
        data["comparison"] = main_comparison(actors)
    write_report(dest, data, ffmpeg)
    verify(dest, projected=projected, humanoit=humanoit)
    remove_obsolete_selections(dest, old, scores)
    if dest == canonical and (projected or humanoit):
        refresh_summary(ffmpeg)


def write_report(dest, data, ffmpeg):
    """Refresh the two views of the same report without recomputing any measurements."""
    from .markdown import tables_md

    if dest == ROOT / "benchmark":
        previous = roster.load_report(dest) if (dest / "data.js").exists() else {}
        old = previous.get("comparison", {}).get("scores", [])
        data["comparison"] = roster.collect(data)
        data["names"] = {m: TITLES[m] for info in data["actors"].values() for m in info["methods"]}
        data["names"].update(data["comparison"]["names"])
        synced_playback(dest, data, ffmpeg=ffmpeg)
        roster.publish_tables(dest, data)
        remove_obsolete_selections(dest, old, data["scores"] + data["comparison"]["scores"])
    elif "comparison" in data:
        if data["suite"] == "humanoit":
            roster.experiment_plates(dest, data)
        data["names"].update({r["method"]: TITLES[r["method"]] for r in data["comparison"]["summary"]})
    text = json.dumps(data, allow_nan=False, separators=(",", ":"))
    (dest / "data.js").write_text("const DATA = " + text + ";\n", encoding="utf-8", newline="\n")
    (dest / "RESULTS.md").write_text(tables_md(data), encoding="utf-8", newline="\n")


def refresh_summary(ffmpeg):
    dest = ROOT / "benchmark"
    write_report(dest, roster.load_report(dest), ffmpeg)
