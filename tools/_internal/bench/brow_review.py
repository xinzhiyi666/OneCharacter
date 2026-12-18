"""Reveal brows for tracing only, after the scored camera and color are frozen."""

from pathlib import Path

import numpy as np

from . import protocol as oc


def render(rig, out, hair, optix):
    """Re-render only the selected views, with the separate crown and bangs hidden."""
    import bpy
    from . import capture

    actor = out.parent.name
    index = oc.read(out / "frames/index.json")
    if (index["asset"] != oc.sha(rig.path) or index["controls"] != oc.sha(oc.FACE_CSV)
            or index["optix"] != optix or index["version"] != bpy.app.version_string
            or any(index[k] != v for k, v in capture.light_settings(actor).items())):
        raise ValueError(f"Use the same rig, controls and renderer for the {actor} brow review")
    if hair.hide_render:
        raise ValueError(f"Expected visible hair: {hair.name}")
    folder = out / "uncovered"
    folder.mkdir(exist_ok=True)
    capture.studio(rig.scene, optix, actor)
    rendered = {}
    hair.hide_render = True
    try:
        for row in oc.rows(out / "scores.csv"):
            first = index["first"][int(row["frame"])]
            view = int(row["yaw"]), int(row["pitch"])
            name = oc.stem(first, view) + ".png"
            if first != int(row["first"]) or not (out / "frames" / name).is_file():
                raise ValueError(f"Missing scored view: {name}")
            if name in rendered:
                continue
            rig.set(rig.values[first])
            capture.orbit(rig.scene.camera, *view)
            rig.scene.render.filepath = str(folder / name)
            bpy.ops.render.render(write_still=True)
            rendered[name] = oc.sha(folder / name)
    finally:
        hair.hide_render = False
    oc.dump(folder / "index.json", dict(render=oc.sha(out / "frames/index.json"), files=rendered))


def image(row):
    return f"Media/images/{row['actor']}/{row['method']}/uncovered/{row['cue'][:2]}.png"


def archive(out, dest, chosen):
    """Use the winner's exact camera and color transform. Never fit the bare brow."""
    from . import audit, camera
    from .photometry import lookup
    from .references import load_image, write_image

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
        write_image(dest / image(row), camera.project(load_image(raw), matrix, lut))


def traces(dest, scores):
    from . import eyebrows
    from .references import load_image

    cache = oc.read(dest / "results/landmarks.json")["detections"]
    views = {}
    for row in scores:
        path = image(row)
        record = cache[path]
        views[row["image"]] = dict(
            image=path, sha256=record["sha256"], points=record["xy"],
            trace=eyebrows.trace(load_image(dest / path), record["brows"]),
        )
    return views
