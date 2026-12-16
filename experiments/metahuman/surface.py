"""Barycentric surface queries in the native DNA frame (+Y up, +Z forward)."""

from common import neutral
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene
import numpy as np
import trimesh


class Surface:
    def __init__(self, positions, faces):
        self.scene = EmbreeScene()
        self.mesh = TriangleMesh(
            self.scene,
            vertices=np.ascontiguousarray(positions, np.float32),
            indices=np.ascontiguousarray(faces, np.int32),
        )

    def shoot(self, points, direction=(0, 0, -1)):
        hit = self.scene.run(
            np.ascontiguousarray(points, np.float32),
            np.ascontiguousarray(direction, np.float32).reshape(-1, 3),
            output=1,
        )
        a, b = hit["u"], hit["v"]
        return hit["primID"], np.column_stack((1 - a - b, a, b)), hit["tfar"]


def source_mesh(actor):
    mesh = trimesh.load(neutral(actor), process=False, force="mesh")
    if len(mesh.faces) != 500000 or mesh.visual.kind != "texture":
        raise ValueError(f"Unexpected source: {mesh}")
    return mesh


def grid(width, height, box):
    x0, y0, x1, y1 = box
    y, x = np.indices((height, width), dtype=np.float32)
    return np.column_stack(
        (x0 + (x.ravel() + 0.5) / width * (x1 - x0), y1 - (y.ravel() + 0.5) / height * (y1 - y0))
    )


def ortho(p, t, box, width, height):
    plane = grid(width, height, box)
    z = p[:, 2].max() + 1
    idx, bary, d = Surface(p, t).shoot(np.column_stack((plane, np.full(len(plane), z))))
    return idx, bary, np.where(idx < 0, np.nan, z - d).reshape(height, width)


def interpolate(data, ids, w):
    return np.einsum("ijk,ij->ik", data[ids], w)


def sample(texture, coords):
    a = np.asarray(texture)
    h, w = a.shape[:2]
    s = np.clip(coords * (w, -h) + (-0.5, h - 0.5), [0, 0], [w - 1.001, h - 1.001])
    x, y = s.astype(np.int32).T
    u, v = (s - np.column_stack((x, y))).T[..., None]
    return (a[y, x] * (1 - u) + a[y, x + 1] * u) * (1 - v) + (a[y + 1, x] * (1 - u) + a[y + 1, x + 1] * u) * v
