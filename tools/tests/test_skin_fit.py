"""Check skin driver isolation without requiring the UE or Blender assets."""

import sys
import unittest
from itertools import product
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.metahuman.ear_fit import auricle, clear_hair, placement
from experiments.metahuman.skin_fit import _pinna_pigment, _skye_brow_contrast, apply_skin, skye_arch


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
    def test_auricle_motion_is_bounded_even_with_overlapping_controls(self):
        pinna = [[sign * u, y, z] for sign, u, y, z in
                 product((-1, 1), (6.09, 6.8, 7.54, 8.34), (144.3, 145.2, 146.6, 148.65), (-.7, .5, 1.4))]
        other = [[3., 149., 8.6], [1., 142., 9.], [1.7, 139., 8.8], [6., 137., .2]]
        points = np.asarray(pinna + other + pinna)
        skin = np.arange(len(points)) < len(pinna) + len(other)
        for actor in ("skye", "heartwing"):
            change, keys = auricle(actor, points, skin)
            self.assertGreater(np.linalg.norm(change, axis=1).max(), .1)
            np.testing.assert_array_equal(change[len(pinna):], 0)
            for _, channels, _, diff in keys:
                self.assertFalse(any(name.startswith(("eye", "tongue")) for name in channels))
                np.testing.assert_array_equal(diff[len(pinna):], 0)
            for active in product((0, 1), repeat=len(keys)):
                motion = np.asarray(active) @ np.array([k[-1].reshape(-1) for k in keys])
                distance = np.linalg.norm(motion.reshape(-1, 3), axis=1)
                self.assertLessEqual(distance.max(), .34 + 1e-8)
                self.assertLessEqual(distance[points[:, 1] > 147.7].max(), .22 + 1e-8)

    def test_ear_fit_is_local_and_skin_only(self):
        # Ears, then eye, lips and neck. Off-skin copies must stay put even at the ears.
        head = np.array([[7.4, 146., .5], [-7.4, 146., .5], [3., 149., 8.5],
                         [1., 142.7, 10.], [4., 131., .5]])
        points = np.tile(head, (2, 1))
        skin = np.arange(len(points)) < len(head)
        for actor in ("skye", "heartwing"):
            with self.subTest(actor=actor):
                change = placement(actor, points, skin)
                self.assertTrue(np.all(np.linalg.norm(change[:2], axis=1) > .01))
                np.testing.assert_allclose(change[2:], 0, atol=1e-10)
                hair = clear_hair(actor, head)
                self.assertGreater(abs(hair[:2]).max(), .01)
                np.testing.assert_array_equal(hair[2:], 0)

    def test_ear_pigment_is_bounded_and_stays_on_the_pinna(self):
        ear = [[x, y, z] for x, y, z in product((-7.7, -6.8, 6.8, 7.7),
                                                (144.6, 146.2, 147.6, 149.), (-.4, .75))]
        face = [[3., 149., 8.6], [6.7, 146., 5.2], [7.6, 137., .4]]
        rest = np.array(ear + face + ear)
        skin = np.arange(len(rest)) < len(ear) + len(face)
        for actor in ("heartwing", "skye"):
            with self.subTest(actor=actor):
                rgb = _pinna_pigment(actor, dict(rest=rest, skin=skin))
                self.assertGreater(np.abs(rgb[:len(ear)]).max(), .01)
                self.assertGreaterEqual(rgb.min(), -.35)
                self.assertLessEqual(rgb.max(), .42)
                np.testing.assert_array_equal(rgb[len(ear):], 0)

    def test_non_skin_surfaces_are_unchanged(self):
        for actor in ("heartwing", "skye"):
            with self.subTest(actor=actor):
                fit = sample(actor)
                self.assertTrue(np.any(fit.neutral[:8] != 1))
                np.testing.assert_array_equal(fit.neutral[8:], 1)
                for field in fit.contrast.values():
                    np.testing.assert_array_equal(field[8:], 0)

    def test_skye_brow_shadow_does_not_follow_the_hair_or_tint_other_surfaces(self):
        # Sample both tails across the socket shadow, then duplicate off skin.
        centers = np.array([[3., 149., 8.5], [-3., 149., 8.5]])
        tails = [[sign * x, y, 9.2] for x in (4.7, 4.8, 4.9, 5.0, 5.2)
                 for y in (150.2, 150.3, 150.4, 150.5, 150.62, 150.7) for sign in (1, -1)]
        rest = np.asarray(tails * 2)
        skin = np.arange(len(rest)) < len(tails)
        controls = {
            "Art.Orbit" + muscle + side: np.zeros(len(rest))
            for muscle in ("Smile", "Grin", "Blink", "Wide", "Lift", "Frown", "Knit")
            for side in ("Left", "Right")
        }
        fit = SimpleNamespace(neutral=np.ones_like(rest), contrast=controls)
        pack = dict(rest=rest, skin=skin, eye_centers=centers)
        apply_skin(pack, fit, "skye")
        gains = fit.neutral[skin]
        self.assertGreater(gains.min(), .58)
        self.assertLess(np.abs(gains[::2] - gains[1::2]).max(), .10)
        np.testing.assert_array_equal(fit.neutral[~skin], 1)
        # Isolate the intentional moving brow from the suppressed socket shadow.
        brow = SimpleNamespace(contrast={k: np.zeros(len(rest)) for k in controls})
        _skye_brow_contrast(pack, brow)
        responses = np.abs(list(brow.contrast.values()))
        self.assertGreater(responses.max(), 0)
        self.assertLessEqual(responses.max(), .26)
        self.assertLessEqual(responses.sum(axis=0).max(), .54 + 1e-12)
        for key, field in fit.contrast.items():
            moving = brow.contrast.get(key, np.zeros_like(field))
            self.assertLess(abs(field[skin] - moving[skin]).max(), .04)
            np.testing.assert_array_equal(moving[rest[:, 0] * (1 if key.endswith("Left") else -1) < 0], 0)
            np.testing.assert_array_equal(field[~skin], 0)

    def test_skye_raised_brow_does_not_leave_a_second_shadow_on_the_forehead(self):
        # In the registered surprise the patch was about 6 mm above the arch.
        x = np.array([2.42, 2.58, 2.83, 3.15, 3.4])
        arch = np.column_stack([x, skye_arch(x), np.full(len(x), 9.2)])
        rest = np.vstack([arch, arch + [0., .62, 0.]])
        fields = {
            "Art.Orbit" + muscle + side: np.full(len(rest), -.16)
            for muscle in ("Smile", "Grin", "Blink", "Wide", "Lift", "Frown", "Knit")
            for side in ("Left", "Right")
        }
        fit = SimpleNamespace(contrast=fields)
        _skye_brow_contrast(dict(rest=rest, skin=np.ones(len(rest), bool)), fit)
        for muscle in ("Smile", "Wide", "Lift"):
            gain = fields["Art.Orbit" + muscle + "Left"]
            self.assertGreater(np.max(np.abs(gain[:len(x)])), .04)
            np.testing.assert_allclose(gain[len(x):], 0, atol=1e-6)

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
