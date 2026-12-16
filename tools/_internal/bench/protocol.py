"""Benchmark conventions shared by Blender and the external Python process."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from ..characters import BODY_BASELINE, INPUTS, ROOT

FACE_CSV = INPUTS / "controls/face/expressions-24fps.csv"
ISO_CSV = INPUTS / "controls/face/isolated-52-24fps.csv"
BODY_CSV = INPUTS / "controls/body/accurig-mixamo-24fps.csv"
MANUAL = ROOT / "baselines/face/heartwing-animation-v02.blend"
# Native baselines only. The public leaderboard merges the verified MH.6
# experiment per character, including Skye, who has no manual baseline.
DEFAULTS = {"heartwing": ("manual", "rodin"), "skye": ("rodin",)}
EXPERIMENT = ROOT / "experiments/projected-controls"
PROJECTED_FILES = {"tps": "tps.blend", "proxy": "puppet-25d.blend"}
PROJECTED = {actor: tuple(PROJECTED_FILES) for actor in DEFAULTS}
MOTION = {("heartwing", "manual"): ROOT / "local" / BODY_BASELINE.name}
NECK_SECTORS = 72
MODELS = json.loads((ROOT / "tools/benchmark-models.json").read_text(encoding="utf-8"))
MODEL_HASH = MODELS["face_landmarker"]["sha256"]
SIZE = 384
OUTER_EYE_SPAN_PX = SIZE * 0.375
EYE_LINE_PX = SIZE * 0.42
SCANS = {1: "neutral", 3: "laugh", 5: "surprise", 10: "tongue", 11: "blink"}
DONORS = set(SCANS)
FPS = 24
# A camera orbit, not a planar deformation. The remaining parameters are
# the exact in-plane degrees of freedom of an orthographic camera.
VIEWS = [(0, 0), (-5, 0), (5, 0), (0, -5), (0, 5)]
RADIUS = 3


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def save_csv(path, records):
    records = list(records)
    if not records:
        raise ValueError(f"No rows for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def expression_clip(out):
    if out.name == "manual":
        return ROOT / "baselines/face/expression-review.mp4"
    if out.name == "metahuman":
        return ROOT / "outputs/face" / f"{out.parent.name}-metahuman-expressions.mp4"
    raise ValueError(f"No archived clip for {out}")


def scan_paths(actor):
    """Only real expression busts are still references; the body GLB is not a pose."""
    folder = INPUTS / actor / "intermediate/rodin/3d-modeling"
    paths = {}
    for cue, name in SCANS.items():
        pose = folder / name
        if not pose.is_dir():
            continue
        files = list(pose.glob("*.glb"))
        if len(files) != 1:
            raise ValueError(f"Expected one approved scan in {pose}, found {len(files)}")
        paths[cue] = files[0]
    if not paths:
        raise ValueError(f"No Rodin scans found for {actor}")
    return paths


def source_paths(actor, method):
    if method in PROJECTED_FILES:
        return [
            ROOT / "benchmark/Media/images/calibration/metahuman.png",
            ROOT / "benchmark/calibration.json",
            ROOT / "benchmark/Media/images" / actor / "ref/01.png",
            INPUTS / "controls/face/anatomy.json",
            Path(__file__).with_name("anatomy.py"),
            EXPERIMENT / "surface.py",
            Path(__file__).with_name("guide.py"),
            EXPERIMENT / ("tps_template.py" if method == "tps" else "puppet_25d.py"),
        ]
    if method == "rodin":
        return list(scan_paths(actor).values())
    if method == "manual" and actor == "heartwing":
        return [MANUAL]
    raise ValueError(f"No source for {actor}/{method}")


def render_dependencies(actor, method):
    """Pin the public dependencies; local template identity is checked during assembly."""
    code = Path(__file__).parent
    paths = [code / "capture.py"]
    if method == "rodin":
        paths.extend([code / "donors.py", code.parent / "pbr.py"])
    else:
        paths.append(code / "rig.py")
    if method in PROJECTED_FILES:
        paths.extend(source_paths(actor, method))
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}


def controls(path=FACE_CSV):
    data = rows(path)
    names = list(data[0])[3:]
    if len(set(names)) != 52 or any(int(r["frame"]) != i for i, r in enumerate(data)):
        raise ValueError(f"Expected 52 unique channels and zero-based frames: {path}")
    values = np.array([[float(r[n]) for n in names] for r in data])
    if not np.isfinite(values).all() or np.any((values < 0) | (values > 1)):
        raise ValueError(f"Invalid controls in {path}")
    return names, values, [r["cue"] for r in data]


def targets():
    names, values, cues = controls()
    if len(cues) != 12 * FPS or any(not cues[i * FPS].startswith(f"{i + 1:02d} ") for i in range(11)):
        raise ValueError("Expected eleven one-second poses and a neutral return")
    return names, values, cues[::FPS][:-1], values[FPS - 1 : -FPS : FPS]


def candidates(values, cue, estimate):
    """Locate the cue's expression, never an unrelated segment of the clip."""
    start = cue * FPS
    target = values[start + FPS - 1]
    if cue == 0:
        return 0, [0]
    # Bound weak estimates (e.g. a closed smile read as neutral) to the
    # target half of this transition. No use of scores or method outputs.
    prev = values[start - 1]
    delta = target - prev
    t = (values[start : start + FPS] - prev) @ delta / (delta @ delta)
    valid = start + np.flatnonzero(t >= 0.5 - 1e-6)
    # A prior is not ground truth. Limit the anchor to within 125 ms of
    # first reaching full strength, so the actual peak is always eligible.
    peak = int(valid[np.flatnonzero(t[valid - start] >= 1 - 1e-6)[0]])
    possible = valid[(valid >= peak - RADIUS) & (valid <= peak)]
    anchor = int(possible[np.square(values[possible] - estimate).sum(axis=1).argmin()])
    window = [int(i) for i in valid if abs(i - anchor) <= RADIUS]
    return anchor, window


def stem(index, view):
    return f"{index:03d}_{view[0]:+d}_{view[1]:+d}"
