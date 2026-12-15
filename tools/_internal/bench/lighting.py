"""Method-independent 2D-reference lighting estimation and Cycles studio builder.

Estimates one shared, neutral-white 5-light physical Cycles studio per actor strictly
from the actor's 01 Neutral 2D reference image and an untextured uniform Lambertian
clay head (albedo = 0.50 linear). Zero candidate textures, zero per-method tinting,
and zero per-pose lighting adjustments are used.
"""

import numpy as np

STUDIO_BACKDROP = (0.105, 0.115, 0.13)
AMB_BASE_STRENGTH = 0.35

# Five physical Cycles light bases: (name, location, area_size_m, base_energy_w).
LIGHT_BASIS = (
    ("amb", None, 0.0, AMB_BASE_STRENGTH),
    ("front", (0.0, -0.78, 1.78), 0.90, 12.0),
    ("left", (-0.52, -0.55, 2.02), 0.55, 14.0),
    ("right", (0.52, -0.55, 2.02), 0.55, 14.0),
    ("top", (0.0, -0.25, 2.42), 0.65, 14.0),
)

# Frozen per-actor studio weights solved by estimate_clay_weights() on 01 Neutral + clay head.
ACTOR_STUDIOS = {
    "heartwing": dict(amb=1.617, front=0.000, left=0.000, right=0.111, top=0.000),
    "skye": dict(amb=1.548, front=0.107, left=0.060, right=0.000, top=0.131),
}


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
