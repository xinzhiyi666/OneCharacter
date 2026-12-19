"""Check the localized tongue refinement and sweep without a DNA or Blender install."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.metahuman.tongue import RoundedTip, _sweep, dental_guides, support_delta


class BladeTests(unittest.TestCase):
    def setUp(self):
        # Two rows of transition triangles meet the refined central square.
        self.xy = np.indices((4, 4)).reshape(2, -1).T[:, ::-1].astype(float)
        self.faces = np.array([
            face for i in (0, 1, 2, 4, 5, 6, 8, 9, 10)
            for face in ((i, i + 1, i + 5), (i, i + 5, i + 4))
        ])
        self.ids = np.array([5, 6, 9, 10])
        self.tip = RoundedTip(self.faces, self.ids, np.full(4, 10.5), 16)

    def test_refinement_preserves_boundary_and_corner_uvs(self):
        def boundary(faces):
            edges = np.stack((faces, np.roll(faces, -1, axis=1)), axis=2)
            unique, n = np.unique(np.sort(edges.reshape(-1, 2)), axis=0, return_counts=True)
            self.assertLessEqual(n.max(), 2)
            return unique[n == 1]

        tip = self.tip
        np.testing.assert_array_equal(boundary(tip.faces), boundary(self.faces))
        # Deliberately discontinuous per-face UVs. Never average across a seam.
        uv = self.xy[self.faces] + np.arange(len(self.faces))[:, None, None] * 5
        pieces = tip.uv(uv)
        area = np.linalg.det(pieces[:, 1:] - pieces[:, :1])
        self.assertTrue(np.all(area > 0))
        np.testing.assert_allclose(np.bincount(tip.parents, area), 1)
        np.testing.assert_array_equal(pieces[:, 0, 0] // 5, tip.parents)
        np.testing.assert_array_equal(pieces[:len(tip.outer)], uv[tip.outer])

    def test_topology_rejects_a_split_across_an_open_edge(self):
        with self.assertRaisesRegex(ValueError, "manifold"):
            RoundedTip(self.faces, np.arange(16), np.full(16, 10.5), 16)

    def test_same_linear_operator_on_basis_deltas_and_material(self):
        tip = self.tip
        delta = np.sin(self.xy * 2)
        moved = tip.extend(self.xy + .63 * delta)
        np.testing.assert_allclose(moved, tip.extend(self.xy) + .63 * tip.extend(delta))
        np.testing.assert_allclose(tip.extend(self.xy[:, 0]), tip.extend(self.xy)[:, 0])
        np.testing.assert_array_equal(tip.extend(np.ones(16)), 1)
        rim = np.setdiff1d(np.arange(16), self.ids)
        np.testing.assert_array_equal(moved[rim], (self.xy + .63 * delta)[rim])

    def test_arc_carries_thickness_and_support_stays_behind_tip(self):
        t = np.linspace(0, 1, 101)
        guide = [(0, 0), (12, 0), (20, -8), (22, -24)]
        upper = _sweep(t, guide, np.full_like(t, 2))
        lower = _sweep(t, guide, np.full_like(t, -2))
        np.testing.assert_allclose(np.linalg.norm(upper - lower, axis=1), 4)
        mid = (upper + lower) / 2
        np.testing.assert_allclose(mid[[0, -1]], [guide[0], guide[-1]])
        src = np.array([[0, 140, 7], [0, 140, 9.4], [0, 140, 11.5]]).T
        for heart in (True, False):
            motion = support_delta(src, 10., heart)
            np.testing.assert_array_equal(motion[[0, 2]], 0)
            self.assertLess(motion[1, 1], 0)

    def test_dental_guides_preserve_symmetry_and_throat(self):
        # Opposite sides of the tongue must rise together and widen in
        # opposite directions, without pulling the throat along with them.
        x, y, z = np.meshgrid([0., .65, 1.6], [140.7, 141.2], [3., 6., 8., 9.3, 10.6])
        source = np.stack([a.ravel() for a in (x, y, z)])
        mirrored = source * np.array([-1, 1, 1])[:, None]
        for heart in (False, True):
            left = dental_guides(source, heart)
            right = dental_guides(mirrored, heart)
            for (name, driver, height, width), opposite in zip(left, right, strict=True):
                with self.subTest(heart=heart, guide=name):
                    self.assertEqual((name, driver), opposite[:2])
                    self.assertTrue(np.isfinite(height).all())
                    np.testing.assert_allclose(height, opposite[2])
                    np.testing.assert_array_equal(height[source[2] == 3], 0)
                    if width is not None:
                        np.testing.assert_allclose(width, -opposite[3])
                        np.testing.assert_array_equal(width[source[2] == 3], 0)
