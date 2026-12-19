"""Rebuild the scored pixels from archived renders. No Blender, ML weights or video sources."""

import math
from collections import defaultdict

import cv2
import numpy as np

from . import photometry, regions, roster
from .camera import LIMITS, compose, project, psnr
from .diagnostics import replay
from .lighting import settings, studios, verify_studios
from .markdown import tables_md
from .motion import metrics
from .protocol import (
    HUMANOIT,
    FACE_CSV,
    FPS,
    ISO_CSV,
    MODEL_HASH,
    PROJECTED_FILES,
    ROOT,
    VIEWS,
    candidates,
    check_humanoit,
    read,
    render_dependencies,
    rows,
    sha,
    scan_paths,
    source_paths,
    stem,
    suite,
    targets,
)
from .references import coefficients, face_mask, images, load_image
from .response import outlines, response_table, responses, verify_ear_outlines, verify_eye_outlines, verify_landmarks, viewer_landmarks
from .scores import ssim
from .summary import body_table, image_table, main_comparison, temporal
from .video import synced_playback

PARAMS = ("dx", "dy", "zoom", "roll")


def check_table(dest, name, records, *, numeric=False):
    expected = list(records)
    path = dest / "results" / (name + ".csv")
    if not expected:
        if path.exists():
            raise ValueError(f"Unexpected table for empty evidence: {path}")
        return
    actual = rows(path)
    if len(actual) != len(expected):
        raise ValueError(f"Wrong row count: {name}")
    for n, (row, entry) in enumerate(zip(actual, expected, strict=True), 2):
        if row.keys() != entry.keys():
            raise ValueError(f"Wrong columns: {name}")
        for key, value in entry.items():
            if row[key] == ("" if value is None else str(value)):
                continue
            if (
                numeric
                and isinstance(value, (float, np.floating))
                and math.isclose(float(row[key]), value, rel_tol=1e-8, abs_tol=1e-10)
            ):
                continue
            raise ValueError(f"CSV mismatch at {name}:{n} {key}")


def check_motion(dest, actor, method, render):
    base = f"{actor}/{method}/"
    folder = dest / "results" / actor / method
    info = read(folder / "geometry.json")
    source = folder / "geometry.npz"
    if (
        info["trace_sha256"] != sha(source)
        or info["rig"] != render["asset"]
        or info["isolated"] != sha(ISO_CSV)
        or info["controls"] != render["controls"]
    ):
        raise ValueError(f"Probe inputs changed: {base}")
    with np.load(source, allow_pickle=False) as geometry:
        transitions, clip = metrics(geometry)
        if list(geometry["probes"]) != [p["name"] for p in info["probes"]]:
            raise ValueError(f"Changed probes: {base}")
    check_table(dest, base + "transitions", transitions, numeric=True)
    check_table(dest, base + "clip-motion", clip, numeric=True)


def references(dest, actor):
    folder = dest / "results" / actor / "ref"
    pics = dest / "Media/images" / actor / "ref"
    plan = read(folder / "plan.json")
    if plan["controls"] != sha(FACE_CSV) or plan["model"] != MODEL_HASH or plan["actor"] != actor:
        raise ValueError(f"Reference inputs changed: {actor}")
    names, values, cues, _ = targets()
    refs = {}
    detected = rows(folder / "detected.csv")
    for i, (cue, (src, crop), pose, prior, raw) in enumerate(
        zip(cues, images(actor), plan["poses"], rows(folder / "priors.csv"), detected, strict=True)
    ):
        base = pics / cue[:2]
        image = base.with_suffix(".png")
        mask = pics / (cue[:2] + "-mask.png")
        if (
            plan["sources"][src.name] != sha(src)
            or sha(image) != pose["reference_sha256"]
            or sha(mask) != pose["mask_sha256"]
        ):
            raise ValueError(f"Reference hash mismatch: {actor}/{cue}")
        ref, area = load_image(image), load_image(mask, True)
        if not np.array_equal(project(crop, np.asarray(pose["framing"])), ref):
            raise ValueError(f"Different illustration crop: {image}")
        points = np.asarray(pose["points"])
        if (
            points.shape != (478, 2)
            or not np.isfinite(points).all()
            or not np.array_equal(face_mask(ref, points), area)
        ):
            raise ValueError(f"Archived landmarks do not reproduce mask: {actor}/{cue}")
        if not np.any(area) or cv2.countNonZero(area) != pose["mask_pixels"]:
            raise ValueError(f"Mask mismatch: {actor}/{cue}")
        estimate = coefficients(names, i, raw, detected[0])
        if raw["cue"] != cue or not np.array_equal(estimate, [float(prior[n]) for n in names]):
            raise ValueError(f"Inconsistent expression prior: {actor}/{cue}")
        anchor, window = candidates(values, i, estimate)
        if (prior["cue"], pose["cue"], pose["anchor"], pose["window"]) != (cue, cue, anchor, window):
            raise ValueError(f"Bad candidate window: {actor}/{cue}")
        refs[cue] = (pose, ref, area)
    atlas = cv2.imdecode(np.fromfile(pics / "regions.png", np.uint8), cv2.IMREAD_UNCHANGED)
    if not np.array_equal(atlas, regions.atlas(plan["poses"], (v[1] for v in refs.values()))):
        raise ValueError(f"Regional overlay differs from scored masks for {actor}")
    return refs


def check_search(group, eligible, pose, first, scan):
    """Confirm the unique winner against the complete recorded search grid."""
    cue = pose["cue"]
    window = [None] if scan else pose["window"]
    grid = {(frame, yaw, pitch) for frame in window for yaw, pitch in VIEWS}
    lookup = {}
    for row in eligible:
        f = int(row["frame"]) if row["frame"] else None
        key = f, int(row["yaw"]), int(row["pitch"])
        if key not in grid or key in lookup:
            raise ValueError(f"Unexpected or repeated proposal: {cue} {key}")
        if int(row["first"]) != (int(cue[:2]) if scan else first[f]):
            raise ValueError(f"Wrong render index: {cue} {f}")
        params = np.array([float(row[k]) for k in PARAMS])
        if not np.all(np.abs(params) <= LIMITS + 1e-9):
            raise ValueError(f"Invalid camera bounds: {cue}")
        if (
            not np.isfinite(float(row["psnr"]))
            or not float(row["psnr"]) >= float(row["unadjusted_psnr"]) - 1e-7
        ):
            raise ValueError(f"Invalid camera score: {cue}")
        lookup[key] = row
    if set(lookup) != grid:
        raise ValueError(f"Incomplete search grid: {cue}")

    mode = "scan" if scan else "joint"
    if set(group) != {mode}:
        raise ValueError(f"Expected one {mode} selection for {cue}")
    item = group[mode]
    winner = lookup.get((item["frame"], item["yaw"], item["pitch"]))
    if (
        not winner
        or int(winner["first"]) != item["first"]
        or any(float(winner[k]) != item[k] for k in PARAMS)
    ):
        raise ValueError(f"Camera not found in recorded search: {cue} {mode}")
    if (
        abs(float(winner["psnr"]) - item["psnr"]) > 1e-7
        or not abs(item["psnr"] - max(float(r["psnr"]) for r in eligible)) <= 1e-7
    ):
        raise ValueError(f"Not the recorded winner: {cue} {mode}")


def check_method(dest, actor, method, records, refs):
    folder = dest / "results" / actor / method
    camera = read(folder / "calibration.json")
    metadata = read(folder / "render.json")
    scan = method == "rodin"
    first = metadata.get("first")
    if not scan and metadata["controls"] != sha(FACE_CSV):
        raise ValueError(f"Render/control mismatch: {folder}")
    if not scan:
        check_motion(dest, actor, method, metadata)
    expected = set(refs)
    if scan:
        available = scan_paths(actor)
        expected = {cue for cue in refs if int(cue[:2]) in available}
    # A rig has one neutral fit; each static pose has its own physical mesh and fit.
    profiles = camera["colors"] if scan else {"1": camera["color"]}
    if set(profiles) != ({str(k) for k in available} if scan else {"1"}):
        raise ValueError(f"Unexpected color calibration set: {folder}")
    for key, color in profiles.items():
        initial = np.asarray(camera["matrices"][key] if scan else camera["initial"])
        anchor = stem(int(key) if scan else first[0], (0, 0)) + ".png"
        source = dest / "Media/images" / actor / method / "native" / anchor
        _, reference, area = refs[targets()[2][int(key) - 1]]
        proof = photometry.fit(reference, project(load_image(source), initial), area)
        if color != dict(**proof, cue=int(key), native=anchor, sha256=sha(source)):
            raise ValueError(f"Frontal color calibration mismatch: {source}")
    selected, offers = defaultdict(dict), defaultdict(list)
    for proposal in rows(folder / "candidates.csv"):
        offers[proposal["cue"]].append(proposal)
    for r in records:
        cue, mode = r["cue"], r["mode"]
        if mode in selected[cue]:
            raise ValueError(f"Repeated {actor}/{method}/{cue}/{mode}")
        selected[cue][mode] = r
        image, native = dest / r["image"], dest / r["render"]
        index = int(cue[:2]) if scan else first[r["frame"]]
        if index != r["first"] or native.name != stem(index, (r["yaw"], r["pitch"])) + ".png":
            raise ValueError(f"Wrong source frame: {native}")
        if sha(image) != r["sha256"] or sha(native) != r["render_sha256"]:
            raise ValueError(f"Different pixels for {image}")
        base = camera["matrices"][str(index)] if scan else camera["matrix"]
        matrix = compose(np.asarray(base), [r[k] for k in PARAMS])
        scored = load_image(image)
        raw = project(load_image(native), matrix)
        color = profiles[str(index) if scan else "1"]
        if [r[k] for k in photometry.CHANNELS] != color["gain_rgb"]:
            raise ValueError(f"Per-pose gain change: {image}")
        if not np.array_equal(photometry.apply(raw, photometry.lookup(color)), scored):
            raise ValueError(f"Cannot reproduce the scored PNG from this camera: {image}")
        pose, ref, mask = refs[cue]
        for prefix, view in (("", scored), ("raw_", raw)):
            values = regions.measure(ref, view, pose)
            values.update(psnr=psnr(ref, view, mask), ssim=ssim(ref, view, mask))
            for field, value in values.items():
                stored = r[prefix + field]
                matches = value == stored if "" in (value, stored) else abs(value - stored) <= 1e-7
                if not matches:
                    raise ValueError(f"Wrong {prefix}{field} for {image}")
            for field in ("lpips", "eyes_lpips", "mouth_lpips", "ears_lpips"):
                stored = r[prefix + field]
                hidden = field == "ears_lpips" and values["ears_psnr"] == ""
                if (stored == "") != hidden or (not hidden and not np.isfinite(stored)):
                    raise ValueError(f"Invalid {prefix}{field} for {image}")
    if set(selected) != expected or set(offers) != expected:
        raise ValueError(f"Incomplete pose set: {actor}/{method}")
    for cue, modes in selected.items():
        check_search(modes, offers[cue], refs[cue][0], first, scan)


def check_video(path, count, methods):
    video = cv2.VideoCapture(str(path))
    try:
        frames = 0
        while video.read()[0]:
            frames += 1
        if (
            frames != count
            or video.get(cv2.CAP_PROP_FPS) != FPS
            or video.get(cv2.CAP_PROP_FRAME_WIDTH) != 384 * methods
        ):
            raise ValueError(f"Missing or inconsistent video: {path} ({frames} frames)")
    finally:
        video.release()


def check_diagnostics(dest, data, expected):
    animated = {(a, m) for a, m in expected if m != "rodin"}
    readiness = data["readiness"]
    keys = [(r["actor"], r["method"]) for r in readiness]
    if set(keys) != animated or len(keys) != len(animated):
        raise ValueError("Missing, unrelated or duplicate diagnostic rows")
    check_table(dest, "readiness", readiness)
    for row in readiness:
        if row != replay(dest, row["actor"], row["method"]):
            raise ValueError(f"Diagnostic replay differs: {row['actor']}/{row['method']}")
    return readiness


def check_inputs(actor, method, metadata):
    if any(metadata.get(k) != v for k, v in settings(actor).items()):
        raise ValueError(f"Stale studio: {actor}/{method}")
    paths = source_paths(actor, method)
    if metadata["inputs"] != render_dependencies(actor, method):
        raise ValueError(f"Stale render inputs: {actor}/{method}")
    if method == "rodin":
        if list(metadata["sources"].values()) != [sha(p) for p in paths]:
            raise ValueError("Changed scan assets")
        return
    if method not in PROJECTED_FILES and method not in HUMANOIT[actor] and metadata["asset"] != sha(paths[0]):
        raise ValueError(f"Source hash mismatch for {actor}/{method}")


def verify(dest, *, projected=False, humanoit=False):
    data = roster.load_report(dest)
    name, subjects, canonical = suite(projected=projected, humanoit=humanoit)
    if data["suite"] != name:
        raise ValueError("Report belongs to a different evaluation suite")
    if humanoit and dest.resolve() == canonical:
        from . import portrait_scores

        subjects = {a: ("humanoit-3d",) for a in subjects}
        portrait_scores.review(dest, data, verify=True)
    expected = main_comparison(data["actors"]) if projected or humanoit else None
    if dest == ROOT / "benchmark":
        expected = roster.collect(data)
    if data.get("comparison") != expected:
        raise ValueError("Stale or misplaced comparison. Refresh the report from its source tables.")
    if (dest / "index.html").read_bytes() != (ROOT / "benchmark/index.html").read_bytes():
        raise ValueError("Viewer does not match the current report template")
    verify_studios()
    for name in ("scores", "summary", "temporal", "neck", "archived", "response"):
        check_table(dest, name, data[name])
    check_table(dest, "summary", image_table(data["scores"]))
    points = verify_landmarks(dest, data["scores"])
    if humanoit:
        from . import brow_review

        if data.get("uncovered") != brow_review.traces(dest, data["scores"]):
            raise ValueError("Brow review does not match the hair-hidden frames")
    verify_eye_outlines(dest, data)
    verify_ear_outlines(dest, data)
    if data["outlines"] != outlines(dest, data["scores"], verify=True):
        raise ValueError("Report contours do not match the archived jaw traces")
    if data["landmarks"] != viewer_landmarks(points, data["scores"]):
        raise ValueError("Report overlays do not match the archived landmarks")
    samples = list(responses(dest, data["scores"], points))
    check_table(dest, "response-poses", samples)
    check_table(dest, "response", response_table(samples))
    tracks = defaultdict(list)
    for r in data["scores"]:
        tracks[r["actor"], r["method"]].append(r)
    expected = {(a, m) for a, info in data["actors"].items() for m in info["methods"]}
    allowed = {(a, m) for a, methods in subjects.items() for m in methods}
    if not expected <= allowed or (dest.resolve() == canonical and expected != allowed):
        raise ValueError("Missing or incompatible actor/method in viewer")
    if dest.resolve() == ROOT / "benchmark":
        calibration = read(dest / "calibration.json")
        if (
            len(bytes.fromhex(calibration["guide"])) != 32
            or calibration["model"] != MODEL_HASH
            or calibration["studios"] != studios()
        ):
            raise ValueError("Stale neutral calibration inputs")
        for label, name in [
            ("gray_card", "gray-card"),
            ("gray_card_skye", "gray-card-skye"),
            ("rodin", "rodin"),
            ("metahuman", "metahuman"),
        ]:
            if sha(dest / "Media/images/calibration" / (name + ".png")) != calibration[label]["sha256"]:
                raise ValueError(f"Wrong calibration image: {name}")
    if set(tracks) != expected or not tracks:
        raise ValueError("Incomplete benchmark")
    motion, neck = [], []
    for actor, info in data["actors"].items():
        if info["animated"] != [m for m in info["methods"] if m != "rodin"] or len(info["methods"]) != len(
            set(info["methods"])
        ):
            raise ValueError(f"Inconsistent method roster: {actor}")
        refs = references(dest, actor)
        root = dest / "results" / actor
        for method in info["methods"]:
            paths = source_paths(actor, method)
            if info["sources"][method] != [p.relative_to(ROOT).as_posix() for p in paths]:
                raise ValueError(f"Incorrect source for {actor}/{method}")
            metadata = read(root / method / "render.json")
            check_inputs(actor, method, metadata)
            if humanoit:
                check_humanoit(actor, method, read(root / method / "origin.json"), metadata["asset"])
            check_method(dest, actor, method, tracks[actor, method], refs)
            if any(r["method"] == method and r["actor"] == actor for r in data["neck"]):
                neck.extend(body_table(root / method))
        if info["animated"]:
            motion.extend(temporal(root, info["animated"]))
            for name, count in (("expressions", 288), ("release", 100)):
                path = dest / "Media/videos" / f"{actor}-{name}.mp4"
                check_video(path, count, len(info["animated"]))
    check_table(dest, "temporal", motion, numeric=True)
    check_table(dest, "neck", neck, numeric=True)
    readiness = check_diagnostics(dest, data, expected)
    if humanoit:
        roster.experiment_plates(dest, data, verify=True)
    if dest == ROOT / "benchmark":
        roster.publish_tables(dest, data, verify=True)
        synced_playback(dest, data)
        report = roster.view(data)
        print(f"Verified 5/5 comparison: {len(report['readiness'])} rigs, "
              f"{len(report['scores'])} selections including static references, synchronized clips.")
    if (dest / "RESULTS.md").read_text(encoding="utf-8").strip() != tables_md(data).strip():
        raise ValueError("Published Markdown tables do not match the evidence")
    print(
        f"Verified {len(data['scores'])} selections, camera transforms, PSNR, readiness ({len(readiness)} tracks) and playback for {len(tracks)} tracks."
    )
