# SPDX-License-Identifier: MIT
"""Convert all materials in one or more .blend files from Rodin Shaded/Emission to Principled PBR.

Run inside Blender:
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
        -P tools/convert_to_pbr.py -- scratch/heartwing-preview.blend ...
"""

import argparse
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from _internal.pbr import convert_scene_to_pbr


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blends", nargs="+", type=Path)
    args = parser.parse_args(argv)

    for raw in args.blends:
        path = raw.resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
        changed = convert_scene_to_pbr()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
        print(f"Converted {path.name}: {len(changed)} materials -> {changed}")


if __name__ == "__main__":
    main()
