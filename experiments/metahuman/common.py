"""Paths for this experiment. Only the canonical report refreshes the benchmark summary."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "local/metahuman"
WORK = ROOT / "scratch/metahuman"
RIGS = WORK / "mh6"
RECIPE = Path(__file__).resolve().parent / "Source/RigProbe/RigProbe.cpp"
DNA = LOCAL / "oc-neutral-mh6.dna"
ORIGIN = LOCAL / "oc-neutral-mh6.json"
MAPPING = WORK / "arkit-ue56.json"
CONTROLS = ROOT / "inputs/controls/face"
ACTORS = ("heartwing", "skye")
METRES_PER_UNIT = {"heartwing": 0.0103, "skye": 0.0108}

sys.path.insert(0, str(ROOT / "tools"))
if "bpy" not in sys.modules:
    sys.path.insert(0, str(LOCAL / "deps"))
    sys.path.insert(0, str(LOCAL / "sdk/lib"))


def provenance():
    from _internal.bench.protocol import sha

    if not ORIGIN.is_file():
        raise FileNotFoundError("No local MH.6 export. Run bootstrap.py --ue <UE_5.6> first.")
    record = json.loads(ORIGIN.read_text(encoding="utf-8"))
    if record["database"] != "MH.6" or any(
        record[key] != sha(path)
        for key, path in (("dna_sha256", DNA), ("mapping_sha256", MAPPING), ("recipe_sha256", RECIPE))
    ):
        raise ValueError("Local face, mapping or recipe changed. Re-run bootstrap.py --ue <UE_5.6>.")
    return record


def neutral(actor):
    folder = ROOT / "inputs" / actor / "intermediate/rodin/3d-modeling/neutral"
    (file,) = folder.glob("*.glb")
    return file
