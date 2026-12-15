"""Build an editable local motion library from separately obtained Mixamo FBXs."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from _internal.apply_curves import apply_body
from _internal.characters import BODY_BASELINE, BOUND_BODY, RIG_NAMES
from _internal.retarget import load_rokoko, retarget


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fbx_dir", type=Path, help="Directory of the 27 named, licensed FBX files")
    parser.add_argument("--actor", choices=BOUND_BODY, default="heartwing")
    parser.add_argument("--target", choices=("body", "baseline"), default="body")
    parser.add_argument("--replace", action="store_true", help="Replace the generated local copy")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.target == "baseline" and args.actor != "heartwing":
        parser.error("Only Heartwing has a manual baseline.")
    master = {"body": BOUND_BODY[args.actor],
              "baseline": BODY_BASELINE}[args.target]
    rig_name = RIG_NAMES[args.actor]
    output = ROOT / "local" / master.name
    if output.exists() and not args.replace:
        parser.error(f"{output} exists; move it aside or use --replace")
    controls = ROOT / "inputs/controls/body"
    with (controls / "accurig-mixamo-24fps.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    motions = json.loads((controls / "mixamo-motions.json").read_text(encoding="utf-8"))
    paths = [args.fbx_dir.resolve() / m["file"] for m in motions]
    missing = [p.name for p in paths if not p.is_file()]
    if missing:
        parser.error("Missing Mixamo FBXs: " + ", ".join(missing))
    names = ["Mixamo | " + p.stem for p in paths]
    if len(set(names)) != len(paths) or set(names) != {row["action"] for row in rows}:
        parser.error("The motion manifest does not match the body control CSV")
    for path, motion in zip(paths, motions):
        if sha256(path.read_bytes()).hexdigest() != motion["sha256"]:
            print(f"Note: {path.name} differs from the reference FBX. "
                  f"Check for '{motion['description']}', {motion['frames_30fps']} frames at 30 fps.")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    plugin = load_rokoko()
    with bpy.data.libraries.load(str(master)) as (_, data):
        data.objects = [rig_name]
    template, = data.objects
    template.use_fake_user = True
    baseline = args.target == "baseline"
    actions = []
    for i, path in enumerate(paths, 1):
        print(f"[{i}/{len(paths)}] {path.name}", flush=True)
        take = retarget(plugin, template, path)
        needed = max(int(row["source_frame"]) for row in rows if row["action"] == take.name)
        if take.frame_range[1] < needed:
            raise ValueError(f"{path.name} needs frame {needed}; check the take, speed and trim.")
        actions.append(take)

    # Only the retargeted Actions cross into the clean character scene.
    with TemporaryDirectory() as directory:
        library = str(Path(directory) / "actions.blend")
        bpy.data.libraries.write(library, set(actions), fake_user=True)
        bpy.ops.wm.open_mainfile(filepath=str(master))
        with bpy.data.libraries.load(library) as (_, data):
            data.actions = names
        for action in data.actions:
            action.use_fake_user = True
    scene = bpy.context.scene
    if baseline:
        scene.frame_start, scene.frame_end = 1, len(rows)
        apply_body(scene, rows)
        scene.objects[rig_name].animation_data.nla_tracks[0].name = "Review | 24 fps"
        scene.frame_set(1)
    output.parent.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=False)
    print(f"Restored {len(names)} Actions: {output}")


if __name__ == "__main__":
    main()
