"""The review overlay traces the observed image, not the scoring mask."""

import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _internal.bench import eyebrows, response
from _internal.bench.protocol import SIZE, dump
from _internal.bench.references import write_image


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
    def test_edge_errors_ignore_hidden_columns_on_either_curve(self):
        def line(dy, hidden):
            shape = [[x, 130 + (dy if x < 100 else 45)] for x in range(60, 120)]
            return dict(top=shape, bottom=shape, hidden=hidden)

        a = line(3, [False] * 60)
        b = line(1, [False] * 40 + [True] * 20)
        self.assertEqual(eyebrows.visible_error([a], [b]), 2)
        self.assertEqual(eyebrows.visible_error([b], [a]), 2)
        b["hidden"] = [True] * 60
        self.assertEqual(eyebrows.visible_error([a], [b]), "")
        self.assertEqual(eyebrows.visible_error([None], [a]), "")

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
