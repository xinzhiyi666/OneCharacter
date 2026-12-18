"""Keep Epic's atlas boundaries while adapting texel shape to the target head."""

import numpy as np


def relax(points, faces, coords):
    """Reduce angular distortion inside each chart without moving seams."""
    from scipy.optimize import minimize

    uv, tid = np.unique(coords.reshape(-1, 2).astype(float), axis=0, return_inverse=True)
    ids = tid.reshape(-1, 3)
    edges = np.sort(np.column_stack((tid, np.roll(ids, -1, axis=1).ravel())), axis=1)
    edge, n = np.unique(edges, axis=0, return_counts=True)
    fixed = np.unique(edge[n != 2])
    a, b, c = points[faces].transpose(1, 0, 2)
    x, y = b - a, c - a
    size = np.maximum(np.sum(x * x, axis=1), 1e-12)
    area = np.linalg.norm(np.cross(x, y), axis=1)
    rot = (np.sum(y * x, axis=1) + 1j * area) / size
    start = uv[:, 0] + 1j * uv[:, 1]
    i, j, k = start[ids].T
    det = ((j - i).conj() * (k - i)).imag
    good = (area > 1e-10) & (det > 1.0e-11)
    fixed = np.union1d(fixed, np.unique(ids[~good]))
    free = np.setdiff1d(np.arange(len(uv)), fixed)
    ids = ids[good]
    r = rot[good]
    q = np.maximum(r.imag, 1e-6)
    scale = det[good]
    coef = np.column_stack((r - 1, -r, np.ones(len(r))))
    inv = np.sqrt(
        np.bincount(
            ids.ravel(), weights=(abs(coef) ** 2 / (scale * q)[:, None]).ravel(), minlength=len(start)
        )[free]
    )

    def change(params):
        z = start.copy()
        z[free] += params.view(np.complex128) / inv
        return z

    def loss(params):
        z = change(params)
        i, j, k = z[ids].T
        u, v = j - i, k - i
        d = (u.conj() * v).imag
        safe = np.maximum(d, 0.08 * scale)
        e = v - r * u
        # Barrier term is flat past 25% of the original signed area.
        small = np.minimum(d / scale - 0.25, 0)
        fit = (e.real * e.real + e.imag * e.imag) / (q * safe)
        grad = 2 * e / (q * safe)
        area_grad = -fit / safe * (d > 0.08 * scale) + 400 * small / scale
        du = -grad * r.conj() - 1j * v * area_grad
        dv = grad + 1j * u * area_grad
        vec = np.column_stack((-du - dv, du, dv)).ravel()
        out = np.bincount(ids.ravel(), vec.real, minlength=len(z)) + 1j * np.bincount(
            ids.ravel(), vec.imag, minlength=len(z)
        )
        return float((fit + 200 * small * small).sum() + 0.002 * (params @ params)), (out[free] / inv).view(
            float
        ) + 0.004 * params

    # A change to the orbit can leave a small triangle elsewhere in the
    # atlas inside the area barrier at the usual iteration limit.
    for budget in (46, 100):
        result = minimize(
            loss, np.zeros(len(free) * 2), method="L-BFGS-B", jac=True, options=dict(maxiter=budget, maxcor=6)
        )
        uv = change(result.x)
        i, j, k = uv[ids].T
        if (((j - i).conj() * (k - i)).imag > 0).all():
            return np.column_stack((uv.real, uv.imag))[tid.reshape(-1, 3)]
    raise ValueError("UV orientation changed")
