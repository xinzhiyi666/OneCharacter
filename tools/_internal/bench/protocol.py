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
# The main report also merges qualified experimental rigs per character.
DEFAULTS = {"heartwing": ("manual", "rodin"), "skye": ("rodin",)}
EXPERIMENT = ROOT / "experiments/projected-controls"
PROJECTED_FILES = {"tps": "tps.blend", "proxy": "puppet-25d.blend"}
PROJECTED = {actor: tuple(PROJECTED_FILES) for actor in DEFAULTS}
HUMANOIT_ROOT = ROOT / "experiments/humanoit"
HUMANOIT = {actor: ("humanoit-2d", "humanoit-3d") for actor in DEFAULTS}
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


def suite(*, projected=False, humanoit=False):
    if projected and humanoit:
        raise ValueError("Choose one experimental report")
    if humanoit:
        return "humanoit", HUMANOIT, HUMANOIT_ROOT
    if projected:
        return "projected", PROJECTED, EXPERIMENT
    return "benchmark", DEFAULTS, ROOT / "benchmark"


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
    if method in HUMANOIT[actor]:
        neutral = scan_paths(actor)[1] if method == "humanoit-3d" else None
        inputs = (
            [neutral, ROOT / "benchmark/Media/images" / actor / "rodin/native/001_+0_+0.png"]
            if neutral
            else [INPUTS / actor / f"intermediate/rodin/3d-modeling/neutral/{actor}-v02-neutral-source.png"]
        )
        return [
            *inputs,
            *([Path(__file__).parents[1] / "rodin_hair.py"] if neutral else []),
            HUMANOIT_ROOT / "hair-study" / ("prepare_wig.py" if neutral else "portrait.mjs"),
            HUMANOIT_ROOT / "fit.mjs",
            HUMANOIT_ROOT / "adapter.py",
            Path(__file__).with_name("experiment_checks.py"),
            Path(__file__).with_name("blender_task.py"),
        ]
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


def humanoit_asset(actor, method):
    if method not in HUMANOIT[actor]:
        raise ValueError(f"Unexpected experiment: {actor}/{method}")
    return ROOT / "local/humanoit" / f"{actor}-{method.removeprefix('humanoit-')}.glb"


def check_humanoit(actor, method, origin, asset):
    """Verify native fit receipts without fetching the private character pack."""
    groom = origin.get("groom", {})
    scan = method == "humanoit-3d"
    recipe = HUMANOIT_ROOT / "hair-study" / ("prepare_wig.py" if scan else "portrait.mjs")
    # Only the mesh solver can estimate offsets. If it declines an ambiguous
    # placement, require the same untouched defaults as Hair Studio.
    fit = groom.get("fit", {})
    defaults = dict(scale=100, height=100, depth=100, x=0, y=0, z=0, pitch=0, yaw=0,
                    parting=0, follow=scan, comb=False, bangs=False)
    estimated_keys = set()
    if scan:
        mesh = groom.get("mesh", {})
        automatic = mesh.get("automaticPlacement")
        if (
            not isinstance(automatic, bool) or not 0 < mesh.get("triangles", 0) <= 200_000
            or mesh.get("flow") != [1024, 1024]
        ):
            raise ValueError(f"Invalid Humanoit placement or texture flow: {actor}")
        defaults["up"] = "y"
        if automatic:
            estimated_keys = {"scale", "x", "y", "z", "yaw"}
    if (fit.keys() != defaults.keys()
            or any(fit[k] != defaults[k] for k in defaults.keys() - estimated_keys)):
        raise ValueError(f"Non-native Humanoit hair settings: {actor}/{method}")
    refs = {p.name: sha(p) for p in source_paths(actor, method) if p.suffix in (".glb", ".png")}
    if (
        origin["actor"] != actor
        or method != "humanoit-" + origin["dimension"]
        or origin["inputs"] != refs
        or origin["sha256"] != asset
        or origin["recipe"] != sha(HUMANOIT_ROOT / "fit.mjs")
        or groom.get("kind") != ("mesh" if scan else "safe-hair")
        or groom.get("recipe") != sha(recipe)
        or len(groom.get("input", "")) != 64
        or groom.get("edits") != 0
        or groom.get("strandOnly") != (not scan)
        or groom.get("strands") != 20_000
        or groom.get("vertices", 0) <= 0
        or origin["revision"] != "577032eaa47d7a0e7d3e17f314a07f1b88553ba8"
        or scan != ("scan" in origin)
        or (scan and (not origin["scan"].get("autoSolve")
                      or origin["scan"]["refined"] or origin["scan"]["keypoints"] != 19))
    ):
        raise ValueError(f"Wrong Humanoit fit or neutral reference: {actor}/{method}")


def render_dependencies(actor, method):
    """Pin the public dependencies; local template identity is checked during assembly."""
    code = Path(__file__).parent
    paths = [code / "capture.py"]
    if method == "rodin":
        paths.extend([code / "donors.py", code.parent / "pbr.py"])
    else:
        paths.append(code / "rig.py")
    if method in PROJECTED_FILES or method in HUMANOIT[actor]:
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
