"""Build read-only evidence from a matching Blender run, then replay it without Blender."""

import subprocess
from pathlib import Path
from shutil import copyfile

import cv2
import numpy as np

from .lighting import MANIFEST
from .protocol import (
    FACE_CSV,
    FPS,
    INPUTS,
    MODEL_HASH,
    PROJECTED_FILES,
    ROOT,
    dump,
    read,
    render_dependencies,
    sha,
    source_paths,
    stem,
)
from .readiness import (
    MOUTH_HALF_WIDTH_M,
    MOUTH_PANEL_M,
    RIM_OFFSETS_M,
    evaluate_gates,
    mouth_box,
    relight_metrics,
)
from .references import detector, load_image, write_image

CODE = Path(__file__).parent
PANELS = (
    ("01_front.png", "0 deg Front"),
    ("02_profile.png", "+90 deg Profile"),
    ("03_back.png", "180 deg Back"),
    ("04_mouth.png", "03 Laugh (Mouth)"),
    ("05_dark.png", "Dark (No Lights)"),
    ("06_left.png", "Left Light"),
    ("07_right.png", "Right Light"),
)
HEADER, WIDTH = 28, 256


def inputs(actor, method):
    paths = [FACE_CSV, MANIFEST, INPUTS / "controls/face/anatomy.json", *source_paths(actor, method)]
    paths.extend(
        CODE / f"{module}.py"
        for module in ("anatomy", "visibility", "readiness_blender", "readiness", "references", "diagnostics")
    )
    return render_dependencies(actor, method) | {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}


def locate_aperture(out):
    # Always use the first original render of the authored peak, not the PSNR winner.
    view = read(out / "frames/index.json")
    first = view["first"][3 * FPS - 1]
    frame = out / "frames" / (stem(first, (0, 0)) + ".png")
    image = load_image(frame)
    with detector() as predict:
        xy, _ = predict(image)
    if xy is None:
        raise ValueError(f"No face for 03 Laugh aperture: {frame}")
    points = {str(i): xy[i].tolist() for i in (78, 13, 14, 308)}
    box = mouth_box(points, view)
    return image, dict(frame=first, model=MODEL_HASH, pixels=points, box_m=list(box))


def probe_panel(front, closeup, box):
    """Leave the frontal input intact and mark the exact sampling area on a copy of the close-up."""
    size = front.shape[0]
    marked = cv2.resize(closeup, (size, size), interpolation=cv2.INTER_NEAREST)
    _, high, low = box
    offset = (high - low) / 2
    if offset <= 0:
        cv2.drawMarker(marked, (size // 2, size // 2), (30, 30, 240), cv2.MARKER_TILTED_CROSS, 30, 2)
        return np.hstack((front, marked))
    scale = size / MOUTH_PANEL_M
    left, right = [round(size / 2 + sign * MOUTH_HALF_WIDTH_M * scale) for sign in (-1, 1)]
    top, bottom = [round(size / 2 - dz * scale) for dz in (offset, -offset)]
    cv2.rectangle(marked, (left, top), (right, bottom), (235, 235, 0), 2)
    for dz in np.array([offset, -offset]) + RIM_OFFSETS_M:
        y = round(size / 2 - dz * scale)
        cv2.line(marked, (left, y), (right, y), (0, 212, 255), 2)
    return np.hstack((front, marked))


def run_track(out, blender, optix):
    actor, method = out.parent.name, out.name
    folder = out / "readiness"
    rigs = out.parents[1] / "rigs"
    source = (
        rigs / actor / PROJECTED_FILES[method]
        if method in PROJECTED_FILES
        else source_paths(actor, method)[0]
    )
    fingerprint = inputs(actor, method)
    marker = folder / "readiness.json"
    marker.unlink(missing_ok=True)
    front, aperture = locate_aperture(out)
    cmd = [
        blender,
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "-t",
        "6",
        "--python-exit-code",
        "1",
        "-P",
        str(CODE / "readiness_blender.py"),
        "--",
        "--actor",
        actor,
        "--method",
        method,
        "--out-dir",
        str(folder),
        "--mouth-box",
        *map(str, aperture["box_m"]),
        "--experiment-root",
        str(rigs),
    ]
    subprocess.run(cmd + (["--optix"] if optix else []), check=True)
    geom = read(folder / "geometry_readiness.json")
    if geom["asset"] != sha(source) or fingerprint != inputs(actor, method):
        raise ValueError(f"Diagnostic inputs changed during render: {out}")
    # Do not draw dividers over panel pixels: the strip is also raw evidence.
    strip = np.full((WIDTH + HEADER, WIDTH * len(PANELS), 3), 24, np.uint8)
    for i, (filename, label) in enumerate(PANELS):
        x = i * WIDTH
        strip[HEADER:, x : x + WIDTH] = load_image(folder / filename)
        cv2.putText(strip, label, (x + 8, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (238, 240, 236), 1, cv2.LINE_AA)
    write_image(folder / "readiness.png", strip)
    write_image(folder / "face-mask.png", np.load(folder / "face_mask.npy", allow_pickle=False))
    probe = folder / "mouth-probe.png"
    write_image(probe, probe_panel(front, load_image(folder / "04_mouth.png"), aperture["box_m"]))
    dump(
        marker,
        dict(
            inputs=fingerprint,
            aperture=aperture,
            probe=sha(probe),
            geometry=geom,
            strip=sha(folder / "readiness.png"),
            mask=sha(folder / "face-mask.png"),
        ),
    )


def archive(out, dest):
    base = Path(out.parent.name) / out.name
    folder = out / "readiness"
    copyfile(folder / "readiness.json", dest / "results" / base / "readiness.json")
    for file in ("readiness.png", "face-mask.png", "mouth-probe.png"):
        copyfile(folder / file, dest / "Media/images" / base / file)
    return replay(dest, out.parent.name, out.name)


def replay(dest, actor, method):
    meta = dest / "results" / actor / method
    manifest = meta / "readiness.json"
    evidence = read(manifest)
    render = read(meta / "render.json")
    geom = evidence["geometry"]
    if (
        evidence["inputs"] != inputs(actor, method)
        or geom["asset"] != render["asset"]
        or geom["actor"] != actor
        or geom["method"] != method
        or geom["engine"] != render["version"]
        or geom["optix"] != render["optix"]
    ):
        raise ValueError(f"Stale diagnostic measurements: {actor}/{method}")
    if geom["eye_move_mm"] != min(geom["eye_left_mm"], geom["eye_right_mm"]):
        raise ValueError(f"Inconsistent bilateral eye measurement: {manifest}")
    folder = dest / "Media/images" / actor / method
    strip, mask = folder / "readiness.png", folder / "face-mask.png"
    if evidence["strip"] != sha(strip) or evidence["mask"] != sha(mask):
        raise ValueError(f"Changed diagnostic pixels: {folder}")
    pixels = load_image(strip)
    area = load_image(mask, True)
    if (
        pixels.shape != (WIDTH + HEADER, WIDTH * len(PANELS), 3)
        or area.shape != (WIDTH, WIDTH)
        or not np.any(area)
        or not np.isin(area, [0, 255]).all()
    ):
        raise ValueError(f"Incomplete diagnostic panels or mask: {folder}")
    aperture = evidence["aperture"]
    box = mouth_box(aperture["pixels"], render)
    probe = folder / "mouth-probe.png"
    if (
        aperture["model"] != MODEL_HASH
        or aperture["frame"] != render["first"][3 * FPS - 1]
        or list(box) != aperture["box_m"]
        or geom["oral_samples"] != (32 * 24 if box[1] > box[2] else 0)
        or (not geom["oral_samples"] and geom["oral_cavity_pct"] != 0)
        or evidence["probe"] != sha(probe)
    ):
        raise ValueError(f"Changed 03 Laugh aperture: {manifest}")
    panels = np.hsplit(pixels[HEADER:], len(PANELS))
    pair = load_image(probe)
    size = render["resolution"]
    if pair.shape != (size, 2 * size, 3) or not np.array_equal(
        pair, probe_panel(pair[:, :size], panels[3], box)
    ):
        raise ValueError(f"Wrong 03 Laugh sampling region: {probe}")
    dark, left, right = [p[:, :, ::-1] for p in panels[-3:]]
    relight = relight_metrics(dark, left, right, area > 0)
    row = {k: v for k, v in geom.items() if k not in ("asset", "engine", "optix")}
    row.update({k: round(v, 2) for k, v in relight.items()})
    row.update(evaluate_gates(row))
    return dict(
        **row,
        strip=strip.relative_to(dest).as_posix(),
        strip_sha256=evidence["strip"],
        evidence_sha256=sha(manifest),
    )
