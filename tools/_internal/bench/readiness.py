"""3D asset readiness & anti-proxy diagnostics (pure NumPy, no Blender required)."""

import numpy as np

# Fixed pilot thresholds, not a test of rigging quality or engine compatibility.
MIN_HEAD_DEPTH_MM = 150.0
MIN_BACK_FRONTFACE_PCT = 60.0
MIN_PROFILE_FRONTFACE_PCT = 60.0
MAX_UV_ANISOTROPY_P95 = 3.5
MAX_UV_SMEAR_PCT = 15.0
MIN_ORAL_CAVITY_PCT = 25.0
MAX_MOUTH_STRETCH_P99 = 25.0
MIN_TEETH_MOVE_MM = 2.0
MIN_EYE_MOVE_MM = 3.0
MAX_DARK_LUMA = 25.0
MIN_RELIGHT_LR_RMS = 25.0
MIN_RELIGHT_LR_ASYM = 20.0

GATE_LABELS = (
    ("gate_closure", "3D Closure"),
    ("gate_uv", "UV Unwrap"),
    ("gate_oral", "Oral Cavity"),
    ("gate_parts", "Teeth & Eyes"),
    ("gate_relight", "Direct light response"),
)


# Measurements and the close-up overlay share the same physical dimensions.
MOUTH_PANEL_M = 0.14
MOUTH_HALF_WIDTH_M = 0.018
RIM_OFFSETS_M = (0.006, -0.008)


def mouth_box(landmarks, view):
    """Unproject the two inner lips in the rig's own frontal orthographic render."""
    size = view["resolution"]
    x, _, z = view["center_m"]
    px = np.array([landmarks[str(i)] for i in (78, 13, 14, 308)])
    if px.shape != (4, 2) or not np.isfinite(px).all() or np.any((px < 0) | (px >= size)):
        raise ValueError("Invalid 03 Laugh landmarks")
    left, top, bottom, right = (px / size - 0.5) * view["width_m"] * [1, -1] + [x, z]
    mid = (top[0] + bottom[0]) / 2
    if top[1] <= bottom[1] or min(mid - left[0], right[0] - mid) < MOUTH_HALF_WIDTH_M:
        # A detected but closed/narrow mouth cannot support the prescribed probe.
        # Keep the panel centered on it, with zero height denoting no samples.
        z = float((top[1] + bottom[1]) / 2)
        return float(mid), z, z
    return float(mid), float(top[1]), float(bottom[1])


def oral_metrics(rim, depths, registered, overlay):
    # Camera Y = -1 m. A missing surface or a hit behind the head origin (Y >= 0)
    # cannot earn credit. Keep every ray in the denominator, even through a hole.
    valid_rim = (rim > 0) & (rim < 1)
    if not valid_rim.any(axis=1).all():
        raise ValueError("Missing upper or lower rim in 03 Laugh")
    valid = (depths > 0) & (depths < 1)
    recess = np.where(valid, np.maximum(0, depths - np.median(rim[valid_rim])) * 1000, 0)
    return dict(
        oral_cavity_pct=round(float(np.mean(valid & (registered | (recess >= 8)))) * 100, 2),
        oral_depth_mm=round(float(np.percentile(recess, 75)), 2),
        oral_samples=int(depths.size),
        oral_registered_hits=int((registered & valid).sum()),
        oral_overlay_hits=int((overlay & valid).sum()),
    )


def _missing_uv():
    return dict(median=0.0, p95=0.0, smear_pct=100.0, oob_pct=100.0, count=0,
                area_p95=100.0, area_smear_pct=100.0)


def uv_anisotropy(verts_3d, uv_2d, tris, area_floor=1e-10, *, texture_size=(1, 1)):
    """Compute the per-triangle 3D-to-texel Jacobian singular value ratio.

    Args:
        verts_3d: (N, 3) float array of 3D positions in meters.
        texture_size: active atlas (width, height); uniform resolution cancels out.
        uv_2d: (M, 2) float array of UV coordinates (indexed by ``uv_tris`` or same as ``tris``).
        tris: (T, 3) integer vertex indices into ``verts_3d`` (or tuple ``(v_tris, uv_tris)``).
    Returns:
        Surface-weighted ``area_p95`` and ``area_smear_pct`` (ratio > 4 or UV
        outside [0, 1]). Keep the original triangle-count statistics for audit.
    """
    if isinstance(tris, tuple):
        v_tris, uv_tris = np.asarray(tris[0], dtype=np.int64), np.asarray(tris[1], dtype=np.int64)
    else:
        v_tris = uv_tris = np.asarray(tris, dtype=np.int64)
    verts_3d = np.asarray(verts_3d, dtype=np.float64)
    uv_2d = np.asarray(uv_2d, dtype=np.float64)
    if len(v_tris) == 0:
        return _missing_uv()

    p0 = verts_3d[v_tris[:, 0]]
    p1 = verts_3d[v_tris[:, 1]]
    p2 = verts_3d[v_tris[:, 2]]
    e1 = p1 - p0
    e2 = p2 - p0
    cross = np.cross(e1, e2)
    area2 = np.linalg.norm(cross, axis=1)
    valid = area2 > 2.0 * area_floor

    if not np.any(valid):
        return _missing_uv()

    e1, e2, area2 = e1[valid], e2[valid], area2[valid]
    u0 = uv_2d[uv_tris[valid, 0]]
    u1 = uv_2d[uv_tris[valid, 1]]
    u2 = uv_2d[uv_tris[valid, 2]]
    # A two-tile atlas can halve U and double texture width without stretching
    # a single texel. Scale derivatives only; the out-of-bounds test stays in UV.
    extent = np.asarray(texture_size, dtype=np.float64)
    if extent.shape != (2,) or not np.isfinite(extent).all() or np.any(extent <= 0):
        raise ValueError(f"Invalid texture extent: {texture_size}")
    aspect = extent / extent.max()
    du1 = (u1 - u0) * aspect
    du2 = (u2 - u0) * aspect

    # Orthonormal 2D tangent frame (t1, t2) in each triangle plane:
    # e1 = (len1, 0), e2 = (x2, y2) with y2 = area2 / len1.
    len1 = np.linalg.norm(e1, axis=1)
    good = len1 > 1e-9
    e1, e2, area2, len1 = e1[good], e2[good], area2[good], len1[good]
    du1, du2 = du1[good], du2[good]
    u0, u1, u2 = u0[good], u1[good], u2[good]
    if len(len1) == 0:
        return _missing_uv()

    x2 = np.einsum("ij,ij->i", e2, e1) / len1
    y2 = area2 / len1

    # Jacobian J maps tangent coords (s, t) -> (u, v):
    # J[:, 0] = du1 / len1
    # J[:, 1] = (du2 - (x2 / len1) * du1) / y2
    j00 = du1[:, 0] / len1
    j10 = du1[:, 1] / len1
    scale = x2 / len1
    j01 = (du2[:, 0] - scale * du1[:, 0]) / y2
    j11 = (du2[:, 1] - scale * du1[:, 1]) / y2

    # Singular values of 2x2 matrix J:
    # ||J||_F^2 = s1^2 + s2^2, |det(J)| = s1 * s2
    frob2 = j00 * j00 + j01 * j01 + j10 * j10 + j11 * j11
    det = np.abs(j00 * j11 - j01 * j10)
    disc = np.sqrt(np.maximum(0.0, frob2 * frob2 - 4.0 * det * det))
    s1 = np.sqrt(np.maximum(0.0, 0.5 * (frob2 + disc)))
    s2 = np.sqrt(np.maximum(0.0, 0.5 * (frob2 - disc)))

    ratios = np.where(s2 > 1e-12, s1 / np.maximum(s2, 1e-12), 100.0)
    ratios = np.clip(ratios, 1.0, 100.0)

    # Check UV coordinates outside canonical [0, 1]^2 (clamped/extended projection border).
    tri_uvs = np.stack([u0, u1, u2], axis=1)
    oob = np.any((tri_uvs < -1e-4) | (tri_uvs > 1.0 + 1e-4), axis=(1, 2))
    smeared = (ratios > 4.0) | oob

    # A split triangle has more votes by count, but covers the same skin.
    # Use the neutral 3D area, never the UV area that collapses at a bad projection.
    weights = area2
    return dict(
        area_p95=float(np.percentile(ratios, 95, weights=weights, method="inverted_cdf")),
        area_smear_pct=float(100.0 * np.average(smeared, weights=weights)),
        median=float(np.median(ratios)),
        p95=float(np.percentile(ratios, 95)),
        smear_pct=float(100.0 * np.mean(smeared)),
        oob_pct=float(100.0 * np.mean(oob)),
        count=int(len(ratios)),
    )


def triangle_stretch(verts_rest, verts_posed, tris, area_floor=1e-9):
    """Area stretch ratio A_posed / A_rest across mesh triangles."""
    tris = np.asarray(tris, dtype=np.int64)
    if len(tris) == 0:
        return dict(p95=1.0, p99=1.0, max_ratio=1.0, count=0)
    v0 = np.asarray(verts_rest, dtype=np.float64)
    v1 = np.asarray(verts_posed, dtype=np.float64)
    a0 = 0.5 * np.linalg.norm(
        np.cross(v0[tris[:, 1]] - v0[tris[:, 0]], v0[tris[:, 2]] - v0[tris[:, 0]]), axis=1
    )
    a1 = 0.5 * np.linalg.norm(
        np.cross(v1[tris[:, 1]] - v1[tris[:, 0]], v1[tris[:, 2]] - v1[tris[:, 0]]), axis=1
    )
    valid = a0 > area_floor
    if not np.any(valid):
        return dict(p95=1.0, p99=1.0, max_ratio=1.0, count=0)
    ratio = a1[valid] / a0[valid]
    return dict(
        p95=float(np.percentile(ratio, 95)),
        p99=float(np.percentile(ratio, 99)),
        max_ratio=float(np.max(ratio)),
        count=int(np.sum(valid)),
    )


def relight_metrics(dark_rgb, left_rgb, right_rgb, mask):
    """Quantify unlit emission and directional shading response over ``mask``.

    Images are RGB uint8 or float arrays in [0, 255]; ``mask`` is boolean (H, W).
    """
    m = np.asarray(mask, dtype=bool)
    if not np.any(m):
        return dict(dark_luma=0.0, relight_lr_rms=0.0, relight_lr_asym=0.0)

    weights = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
    dark = np.asarray(dark_rgb, dtype=np.float64)
    left = np.asarray(left_rgb, dtype=np.float64)
    right = np.asarray(right_rgb, dtype=np.float64)

    dark_luma = float(np.mean(dark[m] @ weights))
    diff = left[m] - right[m]
    lr_rms = float(np.sqrt(np.mean(diff * diff)))

    # Signed left-vs-right directional shading flip across the mask's horizontal midpoint.
    ys, xs = np.nonzero(m)
    mid_x = float(np.mean(xs))
    left_half = m & (np.arange(m.shape[1])[None, :] < mid_x)
    right_half = m & (np.arange(m.shape[1])[None, :] >= mid_x)
    if np.any(left_half) and np.any(right_half):
        l_left = float(np.mean(left[left_half] @ weights))
        l_right = float(np.mean(left[right_half] @ weights))
        r_left = float(np.mean(right[left_half] @ weights))
        r_right = float(np.mean(right[right_half] @ weights))
        lr_asym = 0.5 * ((l_left - l_right) + (r_right - r_left))
    else:
        lr_asym = 0.0

    return dict(dark_luma=dark_luma, relight_lr_rms=lr_rms, relight_lr_asym=float(lr_asym))


def evaluate_gates(row):
    """Five head diagnostics, not a whole-character deployment verdict."""
    gate_closure = int(
        float(row["head_depth_mm"]) >= MIN_HEAD_DEPTH_MM
        and float(row["back_frontface_pct"]) >= MIN_BACK_FRONTFACE_PCT
        and float(row["profile_frontface_pct"]) >= MIN_PROFILE_FRONTFACE_PCT
    )
    if "uv_area_p95" not in row or "uv_area_smear_pct" not in row:
        raise ValueError("Missing surface-weighted UV measurements; rerun head diagnostics")
    gate_uv = int(
        float(row["uv_area_p95"]) <= MAX_UV_ANISOTROPY_P95
        and float(row["uv_area_smear_pct"]) <= MAX_UV_SMEAR_PCT
    )
    gate_oral = int(
        float(row["oral_cavity_pct"]) >= MIN_ORAL_CAVITY_PCT
        and float(row["mouth_stretch_p99"]) <= MAX_MOUTH_STRETCH_P99
    )
    gate_parts = int(
        float(row["teeth_move_mm"]) >= MIN_TEETH_MOVE_MM and float(row["eye_move_mm"]) >= MIN_EYE_MOVE_MM
    )
    gate_relight = int(
        float(row["dark_luma"]) <= MAX_DARK_LUMA
        and float(row["relight_lr_rms"]) >= MIN_RELIGHT_LR_RMS
        and float(row.get("relight_lr_asym", 0.0)) >= MIN_RELIGHT_LR_ASYM
    )

    gates = dict(
        gate_closure=gate_closure,
        gate_uv=gate_uv,
        gate_oral=gate_oral,
        gate_parts=gate_parts,
        gate_relight=gate_relight,
    )
    passed = sum(gates.values())
    failed = [label for key, label in GATE_LABELS if not gates[key]]
    verdict = f"{passed}/5"

    return dict(
        **gates,
        gates_passed=passed,
        verdict=verdict,
        failed_gates="; ".join(failed),
    )
