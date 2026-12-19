"""The review overlay traces the observed image, not the scoring mask."""

import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _internal.bench import brow_review, eyebrows, photometry, response
from _internal.bench.protocol import SIZE, dump, sha
from _internal.bench.references import load_image, write_image


def drawings(*, fringe=False):
    image = np.full((SIZE, SIZE, 3), 190, np.uint8)
    loops = []
    for sign in (-1, 1):
        x = 192 + sign * np.arange(90, 19, -17)
        loops.append([(u, 139) for u in x] + [(u, 129) for u in x[::-1]])
        profile = [(19, 133), (68, 127), (80, 128), (94, 136), (75, 134), (19, 141)]
        pts = np.int32([(192 + sign * dx, y) for dx, y in profile])
        cv2.fillPoly(image, [pts], (72, 65, 58))
        if fringe:
            cv2.line(image, (192 + sign * 73, 111), (192 + sign * 88, 158), (24, 18, 18), 5)
    return image, loops


class BrowContours(unittest.TestCase):
    def test_peak_ignores_clipped_upper_edge(self):
        x = np.linspace(10, 50, 81)
        b = dict(top=np.column_stack((x, (x - 30)**2 / 30)), hidden=x < 14)
        np.testing.assert_allclose(eyebrows._peak(b), (30, 0), atol=0.06)
        self.assertIsNone(eyebrows._peak(dict(b, hidden=x > 29)))
        nearly_flat = np.column_stack((x, 112 - 0.1 * np.exp(-((x - 30) / 2)**2)))
        self.assertIsNone(eyebrows._peak(dict(b, top=nearly_flat)))
        self.assertIsNone(eyebrows._peak(dict(b, hidden=x > 0)))

    def test_crest_does_not_switch_visibility_with_first_rounded_minimum(self):
        x = np.arange(-24, 25) * .75
        y = np.round((x - .375)**2 * .02, 2)
        hidden = x <= -2.25
        samples = []
        for error in (-.01, 0, .01):
            top = np.column_stack((x, y + error * (x == 0)))
            p = eyebrows._peak(dict(top=top, hidden=hidden))
            self.assertIsNotNone(p)
            samples.append(p[0])
            reverse = eyebrows._peak(dict(top=top[::-1], hidden=hidden[::-1]))
            np.testing.assert_allclose(p, reverse, atol=.01)
        self.assertLess(np.ptp(samples), .2)

    def test_wide_plateau_and_separate_high_points_are_not_unique_peaks(self):
        x = np.linspace(-20, 20, 81)
        flat = np.maximum(abs(x) - 8, 0)**2 / 20 + .02 * np.sin(x)
        split = (abs(x) - 3)**2 / 10
        for y in (flat, split):
            brow = dict(top=np.column_stack((x, y)), hidden=x < -19)
            self.assertIsNone(eyebrows._peak(brow))

    @staticmethod
    def line(start=60, stop=120, y=130):
        points = [[x, y] for x in range(start, stop)]
        return dict(top=points, bottom=[[x, y+5] for x in range(start, stop)],
                    hidden=[False] * len(points), tip_clear=True)

    def test_length_and_horizontal_position_count_on_both_sides(self):
        full = self.line()
        short = self.line(stop=110)
        self.assertEqual(eyebrows.distance([full], [full]), 0)
        loss = eyebrows.distance([full], [short])
        self.assertGreater(loss, 0)
        self.assertAlmostEqual(eyebrows.distance([short], [full]), loss)
        self.assertAlmostEqual(eyebrows.distance([self.line(start=70)], [full]), loss)
        self.assertGreater(eyebrows.distance([self.line(70, 130)], [full]), loss)
        for b in (short, full):
            for key in ("top", "bottom", "hidden"):
                b[key].reverse()
        self.assertAlmostEqual(eyebrows.distance([full], [short]), loss)

    def test_shared_segments_ignore_occlusion_and_extrapolation(self):
        a = self.line()
        b = self.line(y=132)
        b["hidden"][-10:] = [True] * 10
        b["tip_clear"] = False
        b["hidden"][18:24] = [True] * 6
        for i in range(18, 24):
            a["top"][i][1] += 30
        self.assertAlmostEqual(eyebrows.distance([a], [b]), 2)
        self.assertAlmostEqual(eyebrows.distance([b], [a]), 2)
        b["hidden"] = [True] * 60
        self.assertEqual(eyebrows.distance([a], [b]), "")
        self.assertEqual(eyebrows.distance([None], [a]), "")
        self.assertEqual(eyebrows.distance([self.line(stop=67)], [a]), "")

    def test_an_inferred_taper_cannot_erase_a_visible_shortfall(self):
        full, short = self.line(), self.line(stop=110)
        inferred = self.line()
        inferred["hidden"][-10:] = [True] * 10
        self.assertAlmostEqual(eyebrows.distance([full], [inferred]), eyebrows.distance([full], [short]))
        inferred["tip_clear"] = False
        self.assertEqual(eyebrows.distance([full], [inferred]), 0)

    def test_nearest_point_distance_includes_both_axes(self):
        a, b = self.line(), self.line(y=132)
        for brow in (a, b):
            for edge in ("top", "bottom"):
                for point in brow[edge]:
                    point[1] += point[0] - 60
        # A vertical offset of two pixels on a diagonal is about sqrt(2) normal to it.
        self.assertAlmostEqual(eyebrows.distance([a], [b]), 2**0.5, delta=.02)

    def test_independent_nose_to_tip_chains(self):
        image, loops = drawings()
        for sign, brow in zip((-1, 1), eyebrows.trace(image, loops), strict=True):
            top, bottom = np.array(brow["top"]), np.array(brow["bottom"])
            np.testing.assert_array_equal(top[[0, -1]], bottom[[0, -1]])
            self.assertTrue(np.all(np.diff(top[:, 0]) * sign > 0))
            gap = bottom[:, 1] - top[:, 1]
            self.assertGreater(gap[len(gap) // 2], 4)
            self.assertLess(gap[-3], gap[-10])
            self.assertTrue(np.all(gap >= 0))
            self.assertLess(abs(top[-1, 0] - (192 + sign * 94)), 6)

    def test_hair_crossing_gets_a_gap_not_a_vertical_brow(self):
        for brow in eyebrows.trace(*drawings(fringe=True)):
            self.assertTrue(any(brow["hidden"][-25:]))
            self.assertFalse(all(brow["hidden"]))
            self.assertLess(np.abs(np.diff(np.array(brow["top"])[:, 1])).max(), 3)

    def test_hidden_view_reuses_winning_projection_and_color(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, dest = Path(tmp) / "fit", Path(tmp) / "report"
            bare, _ = drawings()
            raw = out / "uncovered/057_+0_+0.png"
            write_image(raw, bare)
            index = out / "frames/index.json"
            dump(index, {"asset": "test"})
            dump(raw.parent / "index.json", dict(render=sha(index), files={raw.name: sha(raw)}))
            color = dict(protocol=photometry.PROTOCOL, gain_rgb=[1.1, 1.0, 0.9])
            dump(out / "calibration.json", dict(matrix=[[1, 0, 0], [0, 1, 0]], color=color))
            row = dict(actor="skye", cue="03 Laugh", render=raw.name, dx=3, dy=-4, zoom=0, roll=0)
            rows = [dict(row, method=m) for m in ("humanoit-2d", "humanoit-3d")]
            self.assertNotEqual(*map(brow_review.image, rows))
            brow_review.archive(out, dest, rows)
            expected = np.zeros_like(bare)
            expected[:-4, 3:] = photometry.apply(bare[4:, :-3], photometry.lookup(color))
            for r in rows:
                np.testing.assert_array_equal(load_image(dest / brow_review.image(r)), expected)
            write_image(raw, drawings(fringe=True)[0])
            with self.assertRaisesRegex(ValueError, "stale hair-hidden camera"):
                brow_review.archive(out, dest, rows)

    def test_paired_render_keeps_the_actual_tip_under_hair(self):
        bare, loops = drawings()
        trace = eyebrows.trace(bare, loops)
        self.assertEqual(eyebrows.with_hair(bare, bare, trace), trace)
        scored, _ = drawings(fringe=True)
        pair = eyebrows.with_hair(scored, bare, trace)
        for covered, original in zip(pair, trace, strict=True):
            self.assertEqual(covered["top"], original["top"])
            self.assertEqual(covered["bottom"], original["bottom"])
            self.assertEqual(covered["hidden"][:40], original["hidden"][:40])
            self.assertGreater(sum(covered["hidden"]), sum(original["hidden"]))
        self.assertEqual(trace, eyebrows.trace(bare, loops))
        with self.assertRaises(ValueError):
            eyebrows.with_hair(scored, bare[:-1], trace)

    def test_review_uses_the_rig_pair_only_and_never_changes_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            ref = "Media/images/skye/ref/01.png"
            image, alternative = "scored.png", "bare.png"
            scored, loops = drawings(fringe=True)
            bare, _ = drawings()
            for path, pixels in [(ref, scored), (image, scored), (alternative, bare)]:
                write_image(dest / path, pixels)
            cache = {path: dict(brows=np.asarray(loops).tolist()) for path in (ref, image, alternative)}
            dump(dest / "results/landmarks.json", dict(brows_indices=eyebrows.INDICES, detections=cache))
            row = dict(actor="skye", cue="01 Neutral", image=image, eyes_psnr=21.7)
            view = dict(image=alternative, trace=eyebrows.trace(bare, loops))
            data = dict(scores=[row.copy()], uncovered={image: view})
            data["brows"] = response.brow_outlines(dest, data["scores"], data["uncovered"])
            response.verify_eye_outlines(dest, data)
            self.assertEqual(data["scores"], [row])
            self.assertEqual(data["brows"][ref], eyebrows.trace(scored, loops))
            self.assertEqual(set(data["brows"]), {image, ref})
            self.assertEqual(data["brows"][image][0]["top"], data["uncovered"][image]["trace"][0]["top"])
            data["brows"][image][0]["hidden"][0] = not data["brows"][image][0]["hidden"][0]
            with self.assertRaisesRegex(ValueError, "brow traces"):
                response.verify_eye_outlines(dest, data)

    def test_missing_or_flat_evidence_does_not_invent_a_brow(self):
        image, loops = drawings()
        self.assertIsNone(eyebrows.trace(image, None))
        self.assertEqual(eyebrows.trace(np.zeros_like(image), loops), [None, None])
        loops[1].reverse()
        loops[1][2] = loops[1][7] = loops[1][0]
        left, right = eyebrows.trace(image, loops)
        self.assertIsNotNone(left)
        self.assertIsNone(right)
