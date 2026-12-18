# SPDX-License-Identifier: MIT
"""Refresh diagnostic evidence in a run directory, without patching published reports."""

import argparse
from pathlib import Path

from _internal.bench.jobs import check_track
from _internal.bench.protocol import DEFAULTS, ROOT, suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--optix", action="store_true")
    parser.add_argument("--run-dir", type=Path)
    reports = parser.add_mutually_exclusive_group()
    reports.add_argument("--projected", action="store_true")
    reports.add_argument("--humanoit", action="store_true")
    parser.add_argument("--actor", choices=DEFAULTS)
    parser.add_argument("--method")
    args = parser.parse_args()
    name, tracks, _ = suite(projected=args.projected, humanoit=args.humanoit)
    root = args.run_dir or ROOT / "scratch" / f"{name}-v2"
    selected = [
        (actor, method)
        for actor, methods in tracks.items()
        if not args.actor or actor == args.actor
        for method in methods
        if method != "rodin" and (not args.method or args.method == method)
    ]
    if not selected:
        parser.error("Choose at least one animated method from this suite.")
    for actor, method in selected:
        print(f"Diagnostics: {actor}/{method}", flush=True)
        check_track(root.resolve() / actor / method, args.blender, args.optix)


if __name__ == "__main__":
    main()
