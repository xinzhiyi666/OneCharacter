# SPDX-License-Identifier: MIT
"""Run 3D asset readiness & anti-proxy diagnostics across benchmark and projected-control tracks.

Run from the repository root with the project Python venv (not Blender Python):
    python tools/check_readiness.py --optix --blender "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _internal.bench.audit import verify
from _internal.bench.markdown import tables_md
from _internal.bench.protocol import ROOT, read, save_csv, sha
from _internal.bench.readiness import evaluate_gates, parse_readiness_rows, relight_metrics

BENCHMARK_TRACKS = (
    ("heartwing", "manual"),
)
EXPERIMENT_TRACKS = (
    ("heartwing", "tps"),
    ("heartwing", "proxy"),
    ("skye", "tps"),
    ("skye", "proxy"),
)
PANELS = (
    ("01_front.png", "0 deg Front"),
    ("02_profile.png", "+90 deg Profile"),
    ("03_back.png", "180 deg Back"),
    ("04_mouth.png", "03 Laugh (Mouth)"),
    ("05_dark.png", "Dark (No Lights)"),
    ("06_left.png", "Left Light"),
    ("07_right.png", "Right Light"),
)
HEADER_H = 28


def _read_rgb(path):
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def compose_strip(panel_dir, out_path):
    images = [(label, _read_rgb(panel_dir / fname)) for fname, label in PANELS]
    h, w = images[0][1].shape[:2]
    canvas = np.full((h + HEADER_H, w * len(images), 3), 24, dtype=np.uint8)
    for i, (label, rgb) in enumerate(images):
        x0 = i * w
        canvas[HEADER_H:, x0 : x0 + w] = rgb
        cv2.putText(
            canvas,
            label,
            (x0 + 8, 19),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.50,
            (236, 240, 238),
            1,
            cv2.LINE_AA,
        )
        if i > 0:
            canvas[:, x0 : x0 + 1] = 68
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR))


def run_track(actor, method, track_kind, args):
    worker = ROOT / "tools/_internal/bench/readiness_blender.py"
    work_dir = args.work_dir / actor / method
    if not args.reuse:
        cmd = [
            args.blender,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            "6",
            "--python-exit-code",
            "1",
            "-P",
            str(worker),
            "--",
            "--actor",
            actor,
            "--method",
            method,
            "--out-dir",
            str(work_dir),
            "--experiment-root",
            str(args.experiment_root),
        ]
        if args.optix:
            cmd.append("--optix")
        subprocess.run(cmd, check=True)

    geom = read(work_dir / "geometry_readiness.json")
    mask = np.load(work_dir / "face_mask.npy") > 0
    dark_rgb = _read_rgb(work_dir / "05_dark.png")
    left_rgb = _read_rgb(work_dir / "06_left.png")
    right_rgb = _read_rgb(work_dir / "07_right.png")
    relight = relight_metrics(dark_rgb, left_rgb, right_rgb, mask)

    if track_kind == "benchmark":
        strip_dest = args.benchmark_dest / "Media/images" / actor / method / "readiness.png"
        strip_rel = strip_dest.relative_to(args.benchmark_dest).as_posix()
    else:
        strip_dest = args.experiment_dest / "Media" / actor / f"{method}-readiness.png"
        strip_rel = strip_dest.relative_to(args.experiment_dest).as_posix()

    compose_strip(work_dir, strip_dest)

    row = dict(
        actor=actor,
        method=method,
        head_depth_mm=float(geom["head_depth_mm"]),
        back_frontface_pct=float(geom["back_frontface_pct"]),
        profile_frontface_pct=float(geom["profile_frontface_pct"]),
        uv_anisotropy_p95=float(geom["uv_anisotropy_p95"]),
        uv_smear_pct=float(geom["uv_smear_pct"]),
        oral_cavity_pct=float(geom["oral_cavity_pct"]),
        oral_depth_mm=float(geom["oral_depth_mm"]),
        mouth_stretch_p99=float(geom["mouth_stretch_p99"]),
        teeth_move_mm=float(geom["teeth_move_mm"]),
        eye_move_mm=float(geom["eye_move_mm"]),
        tongue_move_mm=float(geom["tongue_move_mm"]),
        dark_luma=round(relight["dark_luma"], 2),
        relight_lr_rms=round(relight["relight_lr_rms"], 2),
        relight_lr_asym=round(relight["relight_lr_asym"], 2),
        has_3d_hair=int(geom["has_3d_hair"]),
    )
    row.update(evaluate_gates(row))
    row["strip"] = strip_rel
    row["strip_sha256"] = sha(strip_dest)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--optix", action="store_true")
    parser.add_argument("--reuse", action="store_true", help="Reuse cached panels/json in --work-dir")
    parser.add_argument("--scope", choices=("all", "benchmark", "experiments"), default="all")
    parser.add_argument("--work-dir", type=Path, default=ROOT / "scratch/readiness")
    parser.add_argument("--experiment-root", type=Path, default=ROOT / "scratch/experiments/projected-controls")
    parser.add_argument("--benchmark-dest", type=Path, default=ROOT / "benchmark")
    parser.add_argument("--experiment-dest", type=Path, default=ROOT / "experiments/projected-controls")
    args = parser.parse_args()
    args.work_dir = args.work_dir.resolve()
    args.experiment_root = args.experiment_root.resolve()
    args.benchmark_dest = args.benchmark_dest.resolve()
    args.experiment_dest = args.experiment_dest.resolve()

    bench_rows = []
    exp_rows = []

    if args.scope in ("all", "benchmark"):
        for actor, method in BENCHMARK_TRACKS:
            print(f"[Readiness] benchmark: {actor}/{method}", flush=True)
            bench_rows.append(run_track(actor, method, "benchmark", args))
        save_csv(args.benchmark_dest / "results/readiness.csv", bench_rows)
        data_js = args.benchmark_dest / "data.js"
        if data_js.is_file():
            text = data_js.read_text(encoding="utf-8").strip()
            data = json.loads(text.removeprefix("const DATA = ").removesuffix(";"))
            data["readiness"] = parse_readiness_rows(bench_rows)
            payload = json.dumps(data, allow_nan=False, separators=(",", ":"))
            data_js.write_text("const DATA = " + payload + ";\n", encoding="utf-8", newline="\n")
            (args.benchmark_dest / "RESULTS.md").write_text(tables_md(data), encoding="utf-8", newline="\n")
            verify(args.benchmark_dest)

    if args.scope in ("all", "experiments"):
        for actor, method in EXPERIMENT_TRACKS:
            print(f"[Readiness] experiment: {actor}/{method}", flush=True)
            exp_rows.append(run_track(actor, method, "experiment", args))
        save_csv(args.experiment_dest / "results/readiness.csv", exp_rows)

    all_rows = bench_rows + exp_rows
    print("\n=== 3D Asset Readiness Summary ===")
    hdr = (
        f"{'Track':24s} {'Depth':>6s} {'Back%':>6s} {'UVp95':>6s} {'Smear%':>6s} "
        f"{'Oral%':>6s} {'ODep':>5s} {'Str99':>6s} {'Teeth':>5s} {'Eye':>5s} {'Tong':>5s} "
        f"{'Dark':>5s} {'LRrms':>5s} {'Verdict':22s} {'Failed'}"
    )
    print(hdr)
    print("-" * len(hdr))
    for r in all_rows:
        print(
            f"{r['actor'] + '/' + r['method']:24s} "
            f"{r['head_depth_mm']:6.1f} {r['back_frontface_pct']:6.1f} "
            f"{r['uv_anisotropy_p95']:6.2f} {r['uv_smear_pct']:6.1f} "
            f"{r['oral_cavity_pct']:6.1f} {r['oral_depth_mm']:5.1f} {r['mouth_stretch_p99']:6.2f} "
            f"{r['teeth_move_mm']:5.1f} {r['eye_move_mm']:5.1f} {r['tongue_move_mm']:5.1f} "
            f"{r['dark_luma']:5.1f} {r['relight_lr_rms']:5.1f} "
            f"{r['verdict']:22s} {r['failed_gates']}"
        )


if __name__ == "__main__":
    main()
