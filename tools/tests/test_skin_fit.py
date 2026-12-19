"""Check skin driver isolation without requiring the UE or Blender assets."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.metahuman.skin_fit import apply_skin


def sample(actor):
    centres = np.array([[3., 149., 8.5], [-3., 149., 8.5]])
    left = [[3., 149.4, 9.6], [3., 148.6, 9.6], [3., 147.8, 9.5]]
    right = [[-x, y, z] for x, y, z in left]
    lips = [[0., 142.75, 10.], [1.6, 143., 10.]]
    # Duplicate each sample off the skin to catch accidental spill onto the eye or teeth.
    rest = np.asarray((left + right + lips) * 2)
    skin = np.arange(len(rest)) < len(rest) // 2
    controls = {
        "Art.Orbit" + muscle + side: np.zeros(len(rest))
        for muscle in ("Smile", "Grin", "Blink", "Wide", "Lift", "Frown", "Knit")
        for side in ("Left", "Right")
    }
    fit = SimpleNamespace(neutral=np.ones_like(rest), contrast=controls)
    apply_skin(dict(rest=rest, skin=skin, eye_centers=centres), fit, actor)
    return fit


class SkinFit(unittest.TestCase):
    def test_non_skin_surfaces_are_unchanged(self):
        for actor in ("heartwing", "skye"):
            with self.subTest(actor=actor):
                fit = sample(actor)
                self.assertTrue(np.any(fit.neutral[:8] != 1))
                np.testing.assert_array_equal(fit.neutral[8:], 1)
                for field in fit.contrast.values():
                    np.testing.assert_array_equal(field[8:], 0)

    def test_skye_brow_shadow_does_not_follow_the_hair_or_tint_other_surfaces(self):
        # Two points under the tails, two at the same position off the skin.
        centers = np.array([[3., 149., 8.5], [-3., 149., 8.5]])
        rest = np.array([[4.9, 150.62, 9.2], [-4.9, 150.62, 9.2]] * 2)
        controls = {
            "Art.Orbit" + muscle + side: np.zeros(len(rest))
            for muscle in ("Smile", "Grin", "Blink", "Wide", "Lift", "Frown", "Knit")
            for side in ("Left", "Right")
        }
        fit = SimpleNamespace(neutral=np.ones_like(rest), contrast=controls)
        apply_skin(dict(rest=rest, skin=np.array([True, True, False, False]), eye_centers=centers), fit, "skye")
        self.assertGreater(fit.neutral[:2].min(), .58)
        self.assertLess(np.abs(fit.neutral[0] - fit.neutral[1]).max(), .10)
        np.testing.assert_array_equal(fit.neutral[2:], 1)
        for field in fit.contrast.values():
            self.assertLess(abs(field[:2]).max(), .04)
            np.testing.assert_array_equal(field[2:], 0)

    def test_orbit_response_is_local_and_mouth_does_not_read_blink(self):
        for actor in ("heartwing", "skye"):
            with self.subTest(actor=actor):
                c = sample(actor).contrast
                for side, active, other in (("Left", slice(3), slice(3, 6)), ("Right", slice(3, 6), slice(3))):
                    self.assertGreater(np.max(abs(c["Art.OrbitBlink" + side][active])), 1e-4)
                    for key, field in c.items():
                        if key.startswith("Art.Orbit") and key.endswith(side):
                            np.testing.assert_allclose(field[other], 0, atol=1e-10)
                            np.testing.assert_allclose(field[6:8], 0, atol=1e-10)
                for key in ("mouthSmile", "Art.Duchenne"):
                    np.testing.assert_array_equal(c[key + "Left"], c[key + "Right"])
                    np.testing.assert_array_equal(c[key + "Left"][:6], 0)
                    self.assertTrue(c[key + "Left"][6:8].any())
