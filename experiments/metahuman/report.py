"""Export evidence for the MetaHuman track without registering a global method."""

import json
import os
from pathlib import Path

import numpy as np

from common import RECIPE, ROOT, RIGS, neutral, provenance
from review import clip_hashes, sync_outputs, verify_clips
from _internal.characters import BOUND_BODY
from _internal.bench import (
    audit, brow_review, camera, contours, diagnostics, ears, eyelids, experiment_checks,
    protocol as oc, publish, readiness, regions, response, summary,
)
from _internal.bench.photometry import lookup
from _internal.bench.references import load_image
from _internal.bench.video import TITLES

NAME = "metahuman"
MAIN = ROOT / "benchmark"


def head_checks(out, dest):
    actor = out.parent.name
    pics = dest / "Media/images" / actor / NAME
    evidence = experiment_checks.evidence(out, pics)
    oc.dump(dest / "results" / actor / NAME / "readiness.json", evidence)
    return replay_head(dest, actor)


def replay_head(dest, actor):
    path = dest / "results" / actor / NAME
    meta = oc.read(path / "readiness.json")
    row = meta["geometry"]
    index = oc.read(path / "render.json")
    pics = dest / "Media/images" / actor / NAME
    mask, strip, probe = [pics / s for s in ("face-mask.png", "readiness.png", "mouth-probe.png")]
    if (
        row["asset"] != index["asset"]
        or meta["mask"] != oc.sha(mask)
        or meta["strip"] != oc.sha(strip)
        or meta["probe"] != oc.sha(probe)
        or row["method"] != NAME
        or row["actor"] != actor
    ):
        raise ValueError(f"Head check mismatch for {actor}")
    panels = np.hsplit(load_image(strip)[diagnostics.HEADER :], len(diagnostics.PANELS))
    lights = [pic[:, :, ::-1] for pic in panels[-3:]]
    stats = readiness.relight_metrics(*lights, load_image(mask, True) > 0)
    result = {k: v for k, v in row.items() if k not in ("asset", "engine", "optix")}
    result.update({k: round(v, 2) for k, v in stats.items()})
    result.update(readiness.evaluate_gates(result))
    return dict(**result, strip=strip.relative_to(dest).as_posix())


def references(actors):
    data = summary.main_comparison(actors, native_only=True)
    points = response.read_landmarks(MAIN)
    records = oc.rows(MAIN / "results/scores.csv")
    lines = response.outlines(MAIN, records)
    ear_lines = response.ear_outlines(MAIN, records)
    data["pictures"] = []
    for row in records:
        if row["actor"] in actors and row["method"] in ("manual", "rodin"):
            data["pictures"].append(
                dict(
                    actor=row["actor"],
                    method=row["method"],
                    cue=row["cue"],
                    frame=int(row["frame"]) if row["frame"] else None,
                    psnr=float(row["psnr"]),
                    eyes_psnr=float(row["eyes_psnr"]),
                    eyes_ssim=float(row["eyes_ssim"]),
                    eyes_lpips=float(row["eyes_lpips"]),
                    mouth_psnr=float(row["mouth_psnr"]),
                    mouth_ssim=float(row["mouth_ssim"]),
                    mouth_lpips=float(row["mouth_lpips"]),
                    ears_psnr=float(row["ears_psnr"]) if row["ears_psnr"] else "",
                    ears_ssim=float(row["ears_ssim"]) if row["ears_ssim"] else "",
                    ears_lpips=float(row["ears_lpips"]) if row["ears_lpips"] else "",
                    ear_contour_px=row["ear_contour_px"],
                    ear_count=row["ear_count"],
                    ear_ref_count=row["ear_ref_count"],
                    **{k: v for k, v in row.items() if k.startswith("ear_low_")},
                    ears=ear_lines[row["image"]],
                    ssim=float(row["ssim"]),
                    lpips=float(row["lpips"]),
                    contour_px=float(row["contour_px"]) if row["contour_px"] else "",
                    outline=lines[row["image"]],
                    supported=int(row["supported"]),
                    image=row["image"],
                    points=points[row["image"]],
                )
            )
    data["neck"] = []
    neck_file = MAIN / "results/neck.csv"
    if not neck_file.is_file():
        return data
    for row in oc.rows(neck_file):
        if row["action"] != "All" or row["actor"] not in actors:
            continue
        data["neck"].append(
            dict(
                actor=row["actor"],
                method=row["method"],
                action="All",
                sectors=int(row["sectors"]),
                skinned_p95_mm=float(row["skinned_p95_mm"]),
                rigid_p95_mm=float(row["rigid_p95_mm"]),
            )
        )
    return data


def eye_sheet_hashes(dest, actors):
    return {actor: oc.sha(dest / "Media/images" / f"{actor}-eyes.webp") for actor in actors}


def archive(root, dest, subjects, face_only):
    actors = {}
    source = provenance()
    rigs = {}
    scores, motion, neck, checks = [], [], [], []
    for actor in subjects:
        out = root / actor / NAME
        plan = publish.archive_references(out.parent, dest)
        model = RIGS / actor / "metahuman.blend"
        rigs[actor] = oc.sha(model)
        if (oc.read(out / "frames/index.json")["asset"] != rigs[actor]
                or oc.read(out / "origin.json") != dict(rig=rigs[actor], source=source)):
            raise ValueError("Wrong neutral rig or UE export for this run")
        chosen = list(publish.archive_scores(out, dest))
        brow_review.archive(out, dest, chosen)
        # Record tongue coverage from the measured response. Never drop a pose.
        channels = oc.rows(out / "channels.csv")
        tongue = next(c for c in channels if c["channel"] == "tongueOut")
        for r in chosen:
            if r["cue"].startswith("10"):
                r["supported"] = int(float(tongue["open_jaw_tongue_mm"]) >= 0.05)
        scores.extend(chosen)
        publish.archive_method(out, dest)
        checks.append(head_checks(out, dest))
        motion.extend(summary.temporal(out.parent, [NAME]))
        if not face_only:
            neck.extend(summary.body_table(out))
        drawing = oc.INPUTS / actor / "raw/expressions" / f"{actor}-expressions-v02-frontal.png"
        bust = neutral(actor)
        sources = [
            drawing,
            drawing.with_name("10-max-tongue.png"),
            drawing.with_name("11-closed-eyes.png"),
            bust,
            bust.with_name("selection-shaded.png"),
            BOUND_BODY[actor],
            oc.FACE_CSV,
            oc.ISO_CSV,
        ]
        # The fitted fields are authoring inputs too. Pin their interpretation
        # alongside the drawings, rather than relying on an ignored local rig.
        recipe = Path(__file__).resolve().parent
        sources.extend(recipe / file for file in (
            "build.py", "materials.py", "ear_fit.py", "portrait.py", "portrait_rgb.csv",
            "orbit.py", "orbit_fit.csv", "skin_fit.py", "skin_gain.csv", f"{actor}_skin.csv",
            "finish.py", "fringe.py", "tongue.py", "auricle.csv",
        ))
        if actor == "skye":
            sources.append(recipe / "skye_brow_contrast.csv")
            sources.append(bust.parents[1] / "body/selection-shaded.png")
        if not face_only:
            sources.append(oc.BODY_CSV)
        folder = dest / "results" / actor / NAME
        oc.dump(folder / "sources.json", {p.relative_to(ROOT).as_posix(): oc.sha(p) for p in sources})
        actors[actor] = dict(
            methods=[NAME],
            animated=[NAME],
            sources={NAME: [p.relative_to(ROOT).as_posix() for p in sources]},
            anchors=[r["anchor"] for r in plan["poses"]],
            traces={NAME: publish.release_trace(out, dest)},
        )
    # Distribute provenance and measured evidence, never the source face or pose mapping.
    oc.dump(dest / "results/rig-source.json", dict(
        source=source, rigs=rigs, clips=clip_hashes(dest, actors, not face_only),
        eye_sheets=eye_sheet_hashes(dest, actors),
    ))
    response.landmark_cache(dest, scores, diagnostics=map(brow_review.image, scores))
    points = response.read_landmarks(dest)
    lines = response.outlines(dest, scores)
    lids = response.eye_outlines(dest, scores)
    uncovered = brow_review.traces(dest, scores)
    brows = response.brow_outlines(dest, scores, uncovered)
    response.eye_details(scores, lids, brows)
    ear_lines = response.ear_outlines(dest, scores)
    samples = list(response.responses(dest, scores, points))
    oc.save_csv(dest / "results/response-poses.csv", samples)
    tables = dict(
        scores=scores,
        summary=list(summary.image_table(scores)),
        temporal=motion,
        neck=neck,
        readiness=checks,
        response=list(response.response_table(samples)),
    )
    for label, records in tables.items():
        if records:
            oc.save_csv(dest / "results" / (label + ".csv"), records)
    data = dict(
        suite=NAME,
        repo=Path(os.path.relpath(ROOT, dest)).as_posix() + "/",
        actors=actors,
        names=TITLES,
        source=source,
        cues=oc.targets()[2],
        archived=[],
        comparison=references(actors),
        landmarks=response.viewer_landmarks(points, scores),
        outlines=lines,
        eyelids=lids,
        brows=brows,
        ears=ear_lines,
        uncovered=uncovered,
        **tables,
    )
    text = json.dumps(data, separators=(",", ":"), allow_nan=False)
    (dest / "data.js").write_text("const DATA = " + text + ";\n", encoding="utf-8", newline="\n")
    from present import present

    present(dest, data)
    if dest == ROOT / "experiments/metahuman":
        sync_outputs(dest, actors)


def replay_cameras(out, dest):
    """Measure a fresh render at archived cameras without fitting it a second time."""
    actor = out.parent.name
    folder = dest / "results" / actor / NAME
    fixed = oc.read(folder / "render.json")
    fresh = oc.read(out / "frames/index.json")
    for key in ("controls", "first", "resolution", "width_m", "center_m", "views", "lighting"):
        if fresh[key] != fixed[key]:
            raise ValueError(f"Incompatible {actor} render: {key}")
    refs = audit.references(dest, actor)
    calibration = oc.read(folder / "calibration.json")
    base = np.asarray(calibration["matrix"])
    lut = lookup(calibration["color"])
    differences = {key: [] for key in (
        "psnr", "eyes_psnr", "mouth_psnr", "ears_psnr", "contour_px", "eye_contour_px", "ear_contour_px",
        "ear_low_left_dx", "ear_low_left_dy", "ear_low_right_dx", "ear_low_right_dy",
    )}
    cached = oc.read(dest / "results/landmarks.json")["detections"]
    for row in oc.rows(dest / "results/scores.csv"):
        if row["actor"] != actor:
            continue
        pose, ref, mask = refs[row["cue"]]
        matrix = camera.compose(base, [float(row[k]) for k in audit.PARAMS])
        native = load_image(out / "frames" / Path(row["render"]).name)
        view = camera.project(native, matrix, lut)
        fields = dict(psnr=camera.psnr(ref, view, mask), **regions.measure(ref, view, pose))
        ref_key = f"Media/images/{actor}/ref/{row['cue'][:2]}.png"
        fields["contour_px"] = contours.distance(
            contours.trace(ref, cached[ref_key]["jaw"]), contours.trace(view, cached[row["image"]]["jaw"])
        )
        if "eye_contour_px" in row:
            fields["eye_contour_px"] = eyelids.distance(
                eyelids.trace(ref, cached[ref_key]["lids"]), eyelids.trace(view, cached[row["image"]]["lids"])
            )
        if "ear_contour_px" in row:
            target, _ = ears.reference(ref, pose)
            traced, _ = ears.trace(view, cached[row["image"]]["jaw"])
            fields.update(ears.details(target, traced))
        for key, errors in differences.items():
            if key not in fields or key not in row:
                continue  # Older archives predate some regional scores.
            if (fields[key] == "") != (row[key] == ""):
                raise ValueError(f"Detection changed for {actor} {row['cue']}: {key}")
            if row[key] != "":
                errors.append(abs(fields[key] - float(row[key])))
    if len(differences["psnr"]) != len(refs):
        raise ValueError(f"Missing camera records for {actor}")
    values = [
        f"{key} {max(errors):.6f} ({len(errors)}/{len(refs)})"
        for key, errors in differences.items() if errors
    ]
    print(f"{actor}: {len(refs)} archived cameras, max absolute difference: " + ", ".join(values))


def verify(dest):
    from present import pose_sheets

    text = (dest / "data.js").read_text(encoding="utf-8").strip()
    data = json.loads(text.removeprefix("const DATA = ").removesuffix(";"))
    if data["suite"] != NAME or data["comparison"] != references(data["actors"]):
        raise ValueError("Benchmark comparison changed")
    record = oc.read(dest / "results/rig-source.json")
    source = record["source"]
    if (source != data["source"] or source["database"] != "MH.6" or source["recipe_sha256"] != oc.sha(RECIPE)
            or set(record["rigs"]) != set(data["actors"]) or data["names"][NAME] != TITLES[NAME]):
        raise ValueError("Unexpected MetaHuman export or recipe")
    if record["clips"] != clip_hashes(dest, data["actors"], bool(data["neck"])):
        raise ValueError("Review clips differ from the measured run")
    if record["eye_sheets"] != eye_sheet_hashes(dest, data["actors"]):
        raise ValueError("Blink close-ups differ from the measured run")
    if dest == ROOT / "experiments/metahuman":
        sync_outputs(dest, data["actors"], verify=True)
    scores = data["scores"]
    for label in ["scores", "summary", "response", "temporal", "readiness", "neck"]:
        audit.check_table(dest, label, data[label])
    audit.check_table(dest, "summary", summary.image_table(scores))
    points = response.verify_landmarks(dest, scores)
    if "uncovered" in data and data["uncovered"] != brow_review.traces(dest, scores):
        raise ValueError("Hair-hidden brow contours differ from the archived renders")
    response.verify_eye_outlines(dest, data)
    response.verify_ear_outlines(dest, data)
    if data["outlines"] != response.outlines(dest, scores, verify=True):
        raise ValueError("MetaHuman jaw outlines differ from the archived measurements")
    samples = list(response.responses(dest, scores, points))
    audit.check_table(dest, "response-poses", samples)
    audit.check_table(dest, "response", response.response_table(samples))
    motion, neck, checks = [], [], []
    for actor in data["actors"]:
        folder = dest / "results" / actor / NAME
        if record["rigs"][actor] != oc.read(folder / "render.json")["asset"]:
            raise ValueError(f"MetaHuman export does not match rendered rig: {actor}")
        for path, digest in oc.read(folder / "sources.json").items():
            if digest != oc.sha(ROOT / path):
                raise ValueError(f"Character input changed: {path}")
        selected = [s for s in scores if s["actor"] == actor]
        pose_sheets(dest, data, actor, selected, verify=True)
        audit.check_method(dest, actor, NAME, selected, audit.references(dest, actor))
        verify_clips(dest, actor, bool(data["neck"]))
        motion.extend(summary.temporal(folder.parent, [NAME]))
        checks.append(replay_head(dest, actor))
        if data["neck"]:
            neck.extend(summary.body_table(folder))
    audit.check_table(dest, "temporal", motion)
    audit.check_table(dest, "neck", neck)
    audit.check_table(dest, "readiness", checks)
    print(f"Replayed {len(scores)} winning views and {len(samples)} fixed comparisons; all tables match.")
