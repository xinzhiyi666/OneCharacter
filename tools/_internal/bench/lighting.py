"""Method-independent 2D-reference lighting estimation and Cycles studio builder.

Estimates one shared, neutral-white 5-light physical Cycles studio per actor strictly
from the actor's 01 Neutral 2D reference image and an untextured uniform Lambertian
clay head (albedo = 0.50 linear). Zero candidate textures, zero per-method tinting,
and zero per-pose lighting adjustments are used.
"""

from pathlib import Path

import numpy as np

from .protocol import DEFAULTS, EYE_LINE_PX, INPUTS, MODEL_HASH, OUTER_EYE_SPAN_PX, SIZE, dump, read, sha

STUDIO_BACKDROP = (0.105, 0.115, 0.13)
AMB_BASE_STRENGTH = 0.35
# Only the calibration passes are attenuated. Unit light response can exceed 1.0.
BASIS_SCALE = 0.25

# Five physical Cycles light bases: (name, location, area_size_m, base_energy_w).
LIGHT_BASIS = (
    ("amb", None, 0.0, AMB_BASE_STRENGTH),
    ("front", (0.0, -0.78, 1.78), 0.90, 12.0),
    ("left", (-0.52, -0.55, 2.02), 0.55, 14.0),
    ("right", (0.52, -0.55, 2.02), 0.55, 14.0),
    ("top", (0.0, -0.25, 2.42), 0.65, 14.0),
)

STUDIO = INPUTS / "controls/lighting"
MANIFEST = STUDIO / "studios.json"


def studios():
    return read(MANIFEST)["weights"]


def settings(actor):
    return dict(studio_lights=studios()[actor], lighting=sha(MANIFEST))


def srgb_to_linear(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * (x ** (1.0 / 2.4)) - 0.055)


def estimate_clay_weights(clay_basis_luma, ref_luma, mask, skin_quantile=35.0):
    """Solve non-negative physical light weights from clay-head shading vs 2D neutral skin luma.

    Args:
        clay_basis_luma: (5, H, W) linear luminance renders of the untextured 0.50-albedo clay head.
        ref_luma: (H, W) linear luminance of the actor's 01 Neutral 2D reference.
        mask: (H, W) face oval mask (> 0 inside face).
        skin_quantile: lower luma percentile excluded inside the face oval (eyes, brows, lips).
    Returns:
        dict mapping each basis name to its non-negative scalar weight.
    """
    from scipy.optimize import least_squares

    m = np.asarray(mask) > 0
    ref_luma = np.asarray(ref_luma, dtype=np.float64)
    basis = np.asarray(clay_basis_luma, dtype=np.float64)
    thresh = float(np.percentile(ref_luma[m], skin_quantile))
    skin = m & (ref_luma >= thresh) & (basis[0] > 0.05)
    if not np.any(skin):
        raise ValueError("No valid skin pixels found for clay-head lighting fit")

    B = basis[:, skin]
    target = linear_to_srgb(ref_luma[skin])

    def resid(w):
        return linear_to_srgb(w @ B) - target

    res = least_squares(resid, np.array([1.2, 0.5, 0.2, 0.2, 0.1]), bounds=(0.0, 5.0))
    return {name: round(float(val), 4) for (name, *_), val in zip(LIGHT_BASIS, res.x, strict=True)}


def decode_basis(plane):
    """Recover linear, full-power irradiance without accepting clipped highlights."""
    if plane is None or plane.shape != (SIZE, SIZE) or plane.dtype != np.uint16:
        raise ValueError("Expected a 16-bit monochrome clay pass")
    limit = np.iinfo(plane.dtype).max
    if not plane.any() or plane.max() == limit:
        raise ValueError("Empty or saturated clay pass: check BASIS_SCALE and regenerate lighting")
    return plane.astype(np.float64) / (limit * BASIS_SCALE)


def _fit(points):
    import cv2

    from .references import framing, images, oval

    basis = []
    paths = [Path(__file__), Path(__file__).with_name("clay.py"), Path(__file__).with_name("capture.py")]
    for name, *_ in LIGHT_BASIS:
        path = STUDIO / f"{name}.png"
        plane = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        basis.append(decode_basis(plane))
        paths.append(path)
    weights = {}
    for actor in DEFAULTS:
        path, crop = next(images(actor))
        paths.append(path)
        landmarks = np.asarray(points[actor])
        frame = framing(landmarks)
        neutral = cv2.warpAffine(crop, frame, (SIZE, SIZE), flags=cv2.INTER_LINEAR)
        mask = oval(landmarks @ frame[:, :2].T + frame[:, 2])
        luma = srgb_to_linear(neutral / 255.0) @ [0.0722, 0.7152, 0.2126]
        weights[actor] = estimate_clay_weights(basis, luma, mask)
    return dict(
        model=MODEL_HASH,
        basis_scale=BASIS_SCALE,
        outer_eye_span_px=OUTER_EYE_SPAN_PX,
        eye_line_px=EYE_LINE_PX,
        files={p.name: sha(p) for p in paths},
        landmarks=points,
        weights=weights,
    )


def solve(blender):
    """Fit using the first raw cell only. The worker never opens a candidate asset."""
    import subprocess

    import cv2

    from .references import detector, images

    STUDIO.mkdir(parents=True, exist_ok=True)
    worker = Path(__file__).with_name("clay.py")
    subprocess.run(
        [
            blender,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            "6",
            "--python-exit-code",
            "1",
            "-P",
            str(worker),
        ],
        check=True,
    )
    # Blender includes the render time in the PNG. Archive only the 16-bit samples.
    for name, *_ in LIGHT_BASIS:
        path = STUDIO / f"{name}.png"
        plane = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        ok, encoded = cv2.imencode(".png", plane)
        if not ok:
            raise ValueError(f"Cannot encode clay basis {path}")
        encoded.tofile(path)
    with detector() as predict:
        points = {actor: predict(next(images(actor))[1])[0].tolist() for actor in DEFAULTS}
    fit = _fit(points)
    dump(MANIFEST, fit)
    print(fit["weights"])


def verify_studios():
    fit = read(MANIFEST)
    if fit != _fit(fit["landmarks"]):
        raise ValueError("Stale lighting inputs or weights. Re-run benchmark.py lighting.")
