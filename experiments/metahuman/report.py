"""Export evidence for the MetaHuman track without registering a global method."""

import json
import os
from pathlib import Path

import cv2
import numpy as np

from common import RECIPE, ROOT, RIGS, neutral, provenance
from review import clip_hashes, sync_outputs, verify_clips
from _internal.characters import BOUND_BODY
from _internal.bench import audit, camera, contours, diagnostics, eyebrows, eyelids, protocol as oc, publish, readiness, regions, response, summary
from _internal.bench.sheets import brow_sheet, eyelid_sheet
from _internal.bench.photometry import lookup
from _internal.bench.references import load_image, write_image
from _internal.bench.video import TITLES

NAME = "metahuman"
MAIN = ROOT / "benchmark"


def head_checks(out, dest):
    actor = out.parent.name
    folder = out / "readiness"
    pics = dest / "Media/images" / actor / NAME
    front, box = diagnostics.locate_aperture(out)
    if box != oc.read(out / "aperture.json"):
        raise ValueError("Laugh measurement and panel use different rays")
    head = oc.read(folder / "geometry_readiness.json")
    if head["asset"] != oc.read(out / "frames/index.json")["asset"]:
        raise ValueError("Different rigs in render and head checks")
    # Use the original, unscaled diagnostic pixels, with a label above each.
    panels = []
    for filename, label in diagnostics.PANELS:
        panel = load_image(folder / filename)
        panel = cv2.copyMakeBorder(
            panel, diagnostics.HEADER, 0, 0, 0, cv2.BORDER_CONSTANT, value=(24, 24, 24)
        )
        cv2.putText(panel, label, (8, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (238, 240, 236), 1, cv2.LINE_AA)
        panels.append(panel)
    strip = pics / "readiness.png"
    write_image(strip, np.hstack(panels))
    mask = pics / "face-mask.png"
    write_image(mask, np.load(folder / "face_mask.npy", allow_pickle=False))
    probe = pics / "mouth-probe.png"
    write_image(probe, diagnostics.probe_panel(front, load_image(folder / "04_mouth.png"), box["box_m"]))
    evidence = dict(aperture=box, geometry=head, strip=oc.sha(strip), mask=oc.sha(mask), probe=oc.sha(probe))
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
    lines = response.outlines(MAIN, oc.rows(MAIN / "results/scores.csv"))
    data["pictures"] = []
    for row in oc.rows(MAIN / "results/scores.csv"):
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
    return {actor: oc.sha(dest / "Media/images" / f"{actor}-eyes.png") for actor in actors}


def uncovered_path(row):
    return f"Media/images/{row['actor']}/{NAME}/uncovered/{row['cue'][:2]}.png"


def archive_uncovered(out, dest, chosen):
    """Use the winner's exact camera and color transform. Never fit the bare brow."""
    folder = out / "uncovered"
    rendered = oc.read(folder / "index.json")
    if rendered["render"] != oc.sha(out / "frames/index.json"):
        raise ValueError(f"Stale hair-hidden renders: rerun review for {out.parent.name}")
    calibration = oc.read(out / "calibration.json")
    lut = lookup(calibration["color"])
    for row in chosen:
        raw = folder / Path(row["render"]).name
        if rendered["files"].get(raw.name) != oc.sha(raw):
            raise ValueError(f"Missing or stale hair-hidden camera: rerun review for {raw}")
        matrix = camera.compose(np.asarray(calibration["matrix"]), [row[k] for k in audit.PARAMS])
        write_image(dest / uncovered_path(row), camera.project(load_image(raw), matrix, lut))


def uncovered_brows(dest, scores):
    cache = oc.read(dest / "results/landmarks.json")["detections"]
    views = {}
    for row in scores:
        path = uncovered_path(row)
        record = cache[path]
        views[row["image"]] = dict(
            image=path, sha256=record["sha256"], points=record["xy"],
            trace=eyebrows.trace(load_image(dest / path), record["brows"]),
        )
    return views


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
        archive_uncovered(out, dest, chosen)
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
        if actor == "skye":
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
    response.landmark_cache(dest, scores, diagnostics=map(uncovered_path, scores))
    points = response.read_landmarks(dest)
    lines = response.outlines(dest, scores)
    lids = response.eye_outlines(dest, scores)
    uncovered = uncovered_brows(dest, scores)
    brows = response.brow_outlines(dest, scores, uncovered)
    response.eye_details(scores, lids, brows)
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
    differences = {"psnr": [], "eyes_psnr": [], "contour_px": [], "eye_contour_px": []}
    cached = oc.read(dest / "results/landmarks.json")["detections"]
    for row in oc.rows(dest / "results/scores.csv"):
        if row["actor"] != actor:
            continue
        pose, ref, mask = refs[row["cue"]]
        matrix = camera.compose(base, [float(row[k]) for k in audit.PARAMS])
        native = load_image(out / "frames" / Path(row["render"]).name)
        view = camera.project(native, matrix, lut)
        fields = dict(psnr=camera.psnr(ref, view, mask), **regions.measure(ref, view, pose["points"]))
        ref_key = f"Media/images/{actor}/ref/{row['cue'][:2]}.png"
        fields["contour_px"] = contours.distance(
            contours.trace(ref, cached[ref_key]["jaw"]), contours.trace(view, cached[row["image"]]["jaw"])
        )
        if "eye_contour_px" in row:
            fields["eye_contour_px"] = eyelids.distance(
                eyelids.trace(ref, cached[ref_key]["lids"]), eyelids.trace(view, cached[row["image"]]["lids"])
            )
        for key, errors in differences.items():
            if key not in fields:
                continue  # Legacy camera archives have no eye contour.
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
    if "uncovered" in data and data["uncovered"] != uncovered_brows(dest, scores):
        raise ValueError("Hair-hidden brow contours differ from the archived renders")
    response.verify_eye_outlines(dest, data)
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
        if "eyelids" in data:
            columns = [(TITLES[NAME], dest, {r["cue"]: r for r in selected})]
            eyelid_sheet(dest / "Media/images", actor, data["cues"], columns, data["eyelids"], verify=True)
            if "brows" in data:
                brow_sheet(dest / "Media/images", actor, data["cues"], columns, data["brows"],
                           uncovered=data.get("uncovered"), verify=True)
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
