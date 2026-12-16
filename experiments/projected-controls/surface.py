# SPDX-License-Identifier: MIT
"""Prepare neutral landmark correspondence for TPS template and 2.5D puppet experiments.

Run with ordinary Python (not Blender Python) from the repository root:
    python experiments/projected-controls/surface.py --actor heartwing
"""

import argparse
from contextlib import contextmanager
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import Delaunay

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from _internal.bench.models import cached_model
from _internal.bench.protocol import MODEL_HASH, ROOT, SIZE, read, sha
from _internal.bench.references import load_image


@contextmanager
def detector_with_depth():
    import mediapipe as mp

    model_file = cached_model("face_landmarker")
    opts = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model_file.read_bytes()),
        output_face_blendshapes=False,
        num_faces=1,
    )
    with mp.tasks.vision.FaceLandmarker.create_from_options(opts) as model:

        def predict(bgr, *, depth=False):
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            result = model.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            if not result.face_landmarks:
                return None
            xy = np.array([(p.x, p.y) for p in result.face_landmarks[0]]) * rgb.shape[1::-1]
            if depth:
                xy = np.column_stack((xy, [p.z * rgb.shape[1] for p in result.face_landmarks[0]]))
            return xy

        yield predict


def neutral_guide(predict):
    calibration = read(ROOT / "benchmark/calibration.json")
    if calibration["model"] != MODEL_HASH:
        raise ValueError("Calibration does not match the neutral template. Recalibrate explicitly.")
    guide_img = ROOT / "benchmark/Media/images/calibration/metahuman.png"
    if calibration["metahuman"]["sha256"] != sha(guide_img):
        raise ValueError("Calibration image hash mismatch for metahuman.png")
    guide_xy = predict(load_image(guide_img))
    if guide_xy is None:
        raise ValueError("Cannot detect landmarks on calibration metahuman.png")
    return np.asarray(calibration["metahuman"]["matrix"]), guide_xy[:468]


def prepare_actor(actor, out_root):
    out = out_root / actor
    out.mkdir(parents=True, exist_ok=True)
    ref_path = ROOT / "benchmark/Media/images" / actor / "ref/01.png"
    reference = load_image(ref_path)
    with detector_with_depth() as predict:
        base, guide_xy = neutral_guide(predict)
        points = predict(reference, depth=True)
        if points is None:
            raise ValueError(f"Neutral illustration not detected for {actor}: {ref_path}")

    # 1. 2.5D depth sheet: single open surface with no teeth, separate eyes, tongue or backside.
    # Omit iris centers (keep 468 mesh points) and pad the exterior with a static border.
    pts468 = points[:468]
    u = np.linspace(0.5, SIZE - 0.5, 13)
    border = np.array([[x, y, 0.0] for x in u for y in u if x in u[[0, -1]] or y in u[[0, -1]]])
    border[:, 2] = np.median(pts468[:, 2])
    sheet = np.vstack([pts468, border])
    tris = Delaunay(sheet[:, :2]).simplices
    np.savez(out / "surface.npz", sheet=sheet, tris=tris, guide=guide_xy)

    # 2. 2D thin-plate spline from neutral template to neutral target landmarks.
    # Units: one outer-canthal distance (144 px). One smoothing constant for all identities.
    source = guide_xy @ base[:, :2].T + base[:, 2]
    field = RBFInterpolator(source / 144.0, pts468[:, :2] - source, kernel="thin_plate_spline", smoothing=0.002)
    grid = np.indices((SIZE, SIZE))[::-1].reshape(2, -1).T
    offsets = field(grid / 144.0).reshape(SIZE, SIZE, 2)
    np.savez(out / "tps.npz", offsets=offsets, base=base)
    print(f"Prepared {actor}: {out / 'tps.npz'} and {out / 'surface.npz'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", choices=("heartwing", "skye"), default="heartwing")
    parser.add_argument("--out", type=Path, default=ROOT / "scratch/experiments/projected-controls")
    args = parser.parse_args()
    prepare_actor(args.actor, args.out.resolve())


if __name__ == "__main__":
    main()
