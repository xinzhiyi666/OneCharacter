"""Assemble the local UE 5.6 MH.6 bake and Rodin / AccuRIG body in Blender."""

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/metahuman"))
from build import build
from common import RIGS
from _internal.characters import FULL_BODY


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", choices=FULL_BODY, default="heartwing")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--head-only", type=Path, metavar="NEW_FILE.blend")
    modes.add_argument("--output", type=Path, metavar="NEW_FILE.blend")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = FULL_BODY[args.actor]
    if args.head_only or args.output:
        output = (args.head_only or args.output).resolve()
        if output.suffix.lower() != ".blend" or output.exists():
            parser.error("Choose a new .blend path.")
    if not (RIGS / args.actor / "mesh.npz").is_file():
        parser.error("First prepare the local UE bake with experiments/metahuman/run.py build --ue <UE_5.6>.")
    build(args.actor, output=output, head_only=bool(args.head_only))


if __name__ == "__main__":
    main()
