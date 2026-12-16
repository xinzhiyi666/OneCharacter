"""Private character builds and the public body/controls shared by all adapters."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "inputs"
ACTORS = ("heartwing", "skye")
FULL_BODY = {
    actor: ROOT / "outputs" / f"{actor}-metahuman-fullbody.blend"
    for actor in ACTORS
}
BOUND_BODY = {
    actor: INPUTS / actor / "intermediate/accurig" / f"{actor}-accurig-body.blend"
    for actor in ACTORS
}
BODY_MOTION = {actor: ROOT / "local" / master.name for actor, master in BOUND_BODY.items()}
RIG_NAMES = {actor: f"{actor.title()} | AccuRIG" for actor in ACTORS}
BODY_BASELINE = ROOT / "baselines/body/heartwing-27-accurig.blend"
