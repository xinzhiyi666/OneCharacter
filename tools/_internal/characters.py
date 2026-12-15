"""Character files shared by the Blender builders and the evaluation adapters."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "inputs"
BOUND_BODY = {
    actor: INPUTS / actor / "intermediate/accurig" / f"{actor}-accurig-body.blend"
    for actor in ("heartwing", "skye")
}
RIG_NAMES = {actor: f"{actor.title()} | AccuRIG" for actor in ("heartwing", "skye")}
BODY_BASELINE = ROOT / "baselines/body/heartwing-27-accurig.blend"
