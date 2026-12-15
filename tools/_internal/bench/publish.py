"""Curate the scored pixels, metadata and synchronized evidence for a paper run."""

import json
import os
import re
from pathlib import Path
from shutil import copyfile

import cv2
import numpy as np

from .camera import project
from .diagnostics import archive as archive_diagnostics
from .diagnostics import inputs as diagnostic_inputs
from .protocol import (
    DEFAULTS,
    EXPERIMENT,
    FACE_CSV,
    FPS,
    PROJECTED,
    ROOT,
    dump,
    read,
    rows,
    save_csv,
    sha,
    source_paths,
    stem,
    targets,
)
from .references import load_image, write_image
from .response import landmark_cache, read_landmarks, response_table, responses, viewer_landmarks
from .summary import avg, body_table, image_table, main_comparison, pct, temporal
from .video import TITLES, comparison, fixed_image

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
    dump(directory / "plan.json", plan)
    return plan


def archive_scores(out, dest):
    actor, method = out.parent.name, out.name
    base = dest / "Media/images" / actor / method
    base.mkdir(parents=True, exist_ok=True)
    renders = {}
    records = rows(out / "scores.csv")
    mode = "scan" if method == "rodin" else "joint"
    if any(row["mode"] != mode for row in records):
        raise ValueError(f"Rescore {actor}/{method} with the current protocol.")
    (base / "native").mkdir(exist_ok=True)
    for r in records:
        cue, mode = int(r["cue"][:2]), r["mode"]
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
            supported=int(cue != 10 or method in {"manual", "rodin"}),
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
        yield dict(**record, image=rel, sha256=digest)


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
    matrix = np.asarray(read(out / "calibration.json")["matrix"])
    # Fixed-camera movement checks are separate from the single fidelity selection.
    index = read(out / "frames/index.json")["first"]
    for cue in (*range(1, 10), 11):
        frame = index[cue * FPS - 1]
        write_image(pictures / "response" / f"{cue:02d}.png", fixed_image(out, frame, matrix))
    for side in ("before", "after"):
        image = load_image(out / "release" / (side + ".png"))
        write_image(pictures / f"release-{side}.png", project(image, matrix))
    worst = max(rows(out / "render-residual.csv"), key=lambda r: float(r["mean"]))
    for delta, name in ((-1, "before"), (0, "after")):
        frame = int(worst["frame"]) + delta
        write_image(pictures / f"residual-{name}.png", fixed_image(out, index[frame], matrix))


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
    source = ROOT / "baselines/face/expression-review.mp4"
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
                r"Media/images/(heartwing|skye)/[a-z-]+/"
                r"(?:[0-9]{2}-(?:joint|scan|locked|time|camera|oracle|prior)|native/[0-9]{3}_[+-]\d_[+-]\d)\.png",
                rel,
            ):
                continue
            if path.is_file() and path.resolve().is_relative_to(root) and sha(path) == row.get(digest):
                path.unlink()


def publish(run, dest, ffmpeg, *, projected=False):
    from .audit import check_inputs, verify
    from .lighting import verify_studios

    subjects = PROJECTED if projected else DEFAULTS
    verify_studios()
    # Validate before touching a previously good report, even for partial runs.
    selected = [
        run / a / m
        for a, methods in subjects.items()
        for m in methods
        if (run / a / m / "scores.csv").exists()
    ]
    if not selected:
        raise ValueError(f"No completed benchmark scores in {run}")
    if dest == (EXPERIMENT if projected else ROOT / "benchmark") and len(selected) != sum(
        map(len, subjects.values())
    ):
        raise ValueError("Incomplete canonical report. Use a separate --dest for a subset.")
    for out in selected:
        if not (out.parent / "ref/plan.json").is_file():
            raise ValueError(f"Missing references for {out}")
        render = read(out / "frames/index.json")
        check_inputs(out.parent.name, out.name, render)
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
        if not methods or not (root / "ref/plan.json").exists():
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
            scores.extend(archive_scores(out, dest))
            archive_method(out, dest)
            if method in animated:
                readiness.append(archive_diagnostics(out, dest))
            if (out / "mp4-residual.csv").exists():
                clips.append(archived_diagnostics(out, dest))
            if (out / "neck.csv").exists():
                neck.extend(body_table(out))
        if animated:
            motion.extend(temporal(root, animated))
            comparison(root, animated, dest / "Media", ffmpeg)
    landmark_cache(dest, scores)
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
        if dest != EXPERIMENT:
            copyfile((EXPERIMENT if projected else ROOT / "benchmark") / "README.md", dest / "README.md")
    data = dict(
        suite="projected" if projected else "benchmark",
        repo=Path(os.path.relpath(ROOT, dest)).as_posix() + "/",
        actors=actors,
        names={m: TITLES[m] for m in dict.fromkeys(r["method"] for r in scores)},
        cues=targets()[2],
        landmarks=viewer_landmarks(points, scores),
        **tables,
    )
    if projected:
        data["comparison"] = main_comparison(actors)
        data["names"].update({r["method"]: TITLES[r["method"]] for r in data["comparison"]["summary"]})
    text = json.dumps(data, allow_nan=False, separators=(",", ":"))
    (dest / "data.js").write_text("const DATA = " + text + ";\n", encoding="utf-8", newline="\n")
    from .markdown import tables_md

    (dest / "RESULTS.md").write_text(tables_md(data), encoding="utf-8", newline="\n")
    verify(dest, projected=projected)
    remove_obsolete_selections(dest, old, scores)
