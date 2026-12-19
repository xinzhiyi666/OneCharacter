"""Eye contours use independent registered pixels, never a second camera fit."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _internal.bench import camera, contours, eyelids, response, summary
from _internal.bench.protocol import ROOT, SIZE

sys.path.insert(0, str(ROOT))
from experiments.metahuman import alignment, eye_check


def drawing(*, blink=False, left=False, right=False):
    pixels = np.full((SIZE, SIZE, 3), 182, np.uint8)
    loops = []
    for i, x in enumerate((108, 210)):
        dx = np.linspace(0, 64, 9)
        lower = np.column_stack((x + dx, 159 + (0 if blink else 7) * np.sin(np.pi * dx / 64)))
        upper = np.column_stack((x + dx, np.full(9, 159)))
        loop = np.vstack((lower, upper[-2:0:-1]))
        loops.append(loop)
        cv2.polylines(pixels, [loop.astype(np.int32)], True, (40, 40, 40), 1, cv2.LINE_AA)
        if (left, right)[i]:
            start, end = (x, x + 18) if i == 0 else (x + 64, x + 46)
            cv2.line(pixels, (start, 153), (end, 153), (95, 95, 95), 1, cv2.LINE_AA)
    return pixels, np.array(loops)


TEST_RIMS = [[[118, 160], [162, 160]], [], [[220, 160], [260, 160]], []]


class EyeContours(unittest.TestCase):
    def test_catchlight_is_inside_iris_and_exposed_aperture(self):
        pixels = np.full((SIZE, SIZE, 3), (40, 44, 52), np.uint8)
        iris = np.array([[140, 160], [150, 160], [140, 170], [130, 160], [140, 150]])
        upper = np.array([[120, 156.4], [160, 156.4]])
        lower = upper + [0, 8]

        def state():
            return eyelids._catchlight(pixels, upper, lower, iris)

        pixels[160, 151] = 255  # sclera
        pixels[152, 140] = 255  # above the upper lid
        pixels[160, 144] = (120, 135, 190)  # warm iris
        pixels[156, 138] = 165  # peak on the margin, no continuation inside
        self.assertEqual(state(), "off")
        pixels[157, 138] = 125
        self.assertEqual(state(), "on")
        pixels[156:158, 138] = 42
        pixels[160, 140] = 185
        self.assertEqual(state(), "on")
        # A ten-level change on a brown ridge is not a specular point.
        pixels[:] = (56, 65, 82)
        pixels[160, 140] = (66, 74, 93)
        self.assertEqual(state(), "off")
        pixels[160, 140] = (76, 82, 93)
        self.assertEqual(state(), "on")
        self.assertEqual(eyelids._catchlight(pixels, upper, lower, iris - [139, 0]), "unclear")
        pair = [iris, iris + [102, 0]]
        self.assertEqual(eyelids.trace(*drawing(blink=True), pair)["glints"], ["closed", "closed"])
        with self.assertRaisesRegex(ValueError, "iris"):
            eyelids.trace(*drawing(), pair[:1])

    def test_match_is_per_eye_and_independent_of_peak_coverage(self):
        lids = {}
        rows = []
        for i, (ref, view) in enumerate([
            (["on", "off"], ["on", "off"]), (["off", "on"], ["on", "off"]),
            (["closed", "on"], ["closed", "closed"]), (["on", "off"], None),
        ], 1):
            key = f"{i:02}"
            rows.append(dict(actor="skye", cue=key, image=key))
            lids[f"Media/images/skye/ref/{key}.png"] = dict(glints=ref)
            lids[key] = dict(glints=view) if view else None
        brows = dict.fromkeys(lids)
        response.eye_details(rows, lids, brows)
        self.assertEqual((rows[1]["glint_left"], rows[1]["glint_right"]), ("off/on", "on/off"))
        totals = summary._eye_details(rows)
        self.assertEqual(totals["apex_count"], 0)
        self.assertEqual((totals["glint_matches"], totals["glint_count"]), (2, 5))
        self.assertEqual((totals["glint_closed"], totals["glint_unresolved"]), (1, 2))
        self.assertEqual(summary._eye_details(rows[3:])["glint_count"], 0)
        response.eye_details(rows, lids, brows, verify=True)
        rows[1]["glint_right"] = "on/on"
        with self.assertRaisesRegex(ValueError, "eye detail"):
            response.eye_details(rows, lids, brows, verify=True)

    def test_cubic_peak_is_subpixel_skewed_and_preserves_corners(self):
        x = np.linspace(0, 1, 65)
        y = 153 + 26 * (x - .614)**2 + 2 * (x - .614)**3
        upper = np.column_stack([108 + 52 * x, y])
        upper[28, 1] -= .65
        tips = upper[[0, -1]].copy()
        peak = eyelids._upper_arch(upper)
        np.testing.assert_allclose(peak, [108 + 52 * .614, 153], atol=.15)
        np.testing.assert_array_equal(tips, upper[[0, -1]])
        mirrored = upper[::-1].copy()
        mirrored[:, 0] = 268 - mirrored[:, 0]
        self.assertAlmostEqual(eyelids._upper_arch(mirrored)[0], 268 - peak[0], delta=.02)
        for line in [x, np.zeros_like(x), x**2]:
            self.assertIsNone(eyelids._upper_arch(np.column_stack([x, line])))
        self.assertEqual(eyelids.trace(*drawing(blink=True))["apices"], [None, None])

    def test_lower_low_excludes_both_corners_without_moving_the_contour(self):
        t = np.linspace(0, 1, 65)
        rim = np.column_stack([108 + 52 * t, 164 - 18 * (t - .61)**2])
        rim[(t < .15) | (t > .85), 1] += 9
        before = rim.copy()
        low = eyelids._lower_low(rim)
        np.testing.assert_allclose(low, [108 + 52 * .61, 164], atol=.02)
        np.testing.assert_array_equal(rim, before)
        mirrored = rim[::-1].copy()
        mirrored[:, 0] = 268 - mirrored[:, 0]
        self.assertAlmostEqual(eyelids._lower_low(mirrored)[0], 268 - low[0], delta=.02)
        for y in [t, -t, t * 0, -(t - .12)**2 * 10, (t - .5)**2 * 10]:
            self.assertIsNone(eyelids._lower_low(np.column_stack([t, y])))
        self.assertEqual(eyelids.trace(*drawing(blink=True))["lid_lows"], [None, None])
        self.assertTrue(all(eyelids.trace(*drawing())["lid_lows"]))

    def test_curved_shoulders_do_not_create_a_point_on_a_flat_middle(self):
        x = np.linspace(106, 162, 65)
        shoulders = .012 * np.maximum(abs(x - 134) - 10, 0)**2
        upper = np.column_stack((x, 150 + shoulders))
        before = upper.copy()
        self.assertIsNone(eyelids._upper_arch(upper))
        np.testing.assert_array_equal(upper, before)
        self.assertIsNone(eyelids._lower_low(np.column_stack((x, 162 - shoulders))))
        yy, xx = np.mgrid[:SIZE, :SIZE]
        groove = 176 - .012 * np.maximum(abs(xx - 134) - 10, 0)**2
        gray = (168 - 22 * np.exp(-((yy - groove) / 1.55)**2)).astype(np.float32)
        arc, low = eyelids._roll(gray, np.column_stack((x, np.full_like(x, 164))), False)
        self.assertIsNotNone(arc)
        self.assertIsNone(low)

    def test_lower_low_does_not_use_the_roll_or_require_an_upper_peak(self):
        ref = "Media/images/skye/ref/01.png"
        rows = [dict(actor="skye", cue="01 Neutral", image=k) for k in ("both", "one", "none")]
        lids = {ref: dict(rims=TEST_RIMS, lid_lows=[[140, 165], [240, 164]]),
                "both": dict(lid_lows=[[143, 166], [243, 162]]),
                "one": dict(lid_lows=[[140, 165], None]), "none": None}
        brows = dict.fromkeys(lids)
        response.eye_details(rows, lids, brows)
        self.assertEqual((rows[0]["lid_low_left_dx"], rows[0]["lid_low_right_dx"]), (-3, 3))
        self.assertEqual((rows[0]["lid_low_left_dy"], rows[0]["lid_low_right_dy"]), (1, -2))
        totals = summary._eye_details(rows)
        self.assertEqual((totals["lid_low_count"], totals["lid_low_x_px"], totals["lid_low_y_px"]), (3, 2, 1))
        self.assertEqual((totals["apex_count"], totals["roll_low_count"]), (0, 0))
        self.assertEqual((totals["lid_low_ref_count"], totals["lid_low_misses"]), (6, 3))
        self.assertEqual(totals["lid_low_capped_x_px"], (3 + 3 + 0 + 20 + 22 + 20) / 6)
        self.assertEqual(totals["lid_low_capped_y_px"], (1 + 2 + 0 + 20 + 22 + 20) / 6)
        self.assertEqual(rows[1]["lid_low_right_dx"], "")
        self.assertEqual(rows[1]["lid_low_right_limit_px"], 20)
        self.assertIsNone(summary._eye_details(rows[2:])["lid_low_x_px"])
        response.eye_details(rows, lids, brows, verify=True)
        rows[1]["lid_low_right_dx"] = 0
        with self.assertRaisesRegex(ValueError, "eye detail"):
            response.eye_details(rows, lids, brows, verify=True)

    def test_peak_offsets_use_screen_sides_and_only_count_measured_eyes(self):
        ref = "Media/images/skye/ref/01.png"
        rows = [dict(actor="skye", cue="01 Neutral", image=k) for k in ("both", "one", "none")]
        lids = {ref: dict(rims=TEST_RIMS, apices=[[139, 156], [242, 152]]),
                "both": dict(apices=[[136, 155], [239, 153]]),
                "one": dict(apices=[[139, 156], None]), "none": None}
        brows = dict.fromkeys(lids)
        response.eye_details(rows, lids, brows)
        self.assertEqual((rows[0]["apex_left_dx"], rows[0]["apex_right_dx"]), (3, -3))
        totals = summary._eye_details(rows)
        self.assertEqual((totals["apex_count"], totals["apex_x_px"], totals["apex_y_px"]), (3, 2, 2/3))
        self.assertIsNone(totals["brow_contour_px"])
        self.assertIsNone(summary._eye_details(rows[2:])["apex_x_px"])
        response.eye_details(rows, lids, brows, verify=True)
        rows[0]["apex_left_dx"] = 0
        with self.assertRaisesRegex(ValueError, "eye detail"):
            response.eye_details(rows, lids, brows, verify=True)

    def test_foregoing_a_poor_match_cannot_improve_the_point_score(self):
        ref = "Media/images/skye/ref/01.png"
        rows = [dict(actor="skye", cue="01 Neutral", image=k) for k in ("poor", "missed")]
        lids = {ref: dict(rims=TEST_RIMS, apices=[[137, 153], None]),
                "poor": dict(apices=[[162, 130], [245, 150]]), "missed": None}
        response.eye_details(rows, lids, dict.fromkeys(lids))
        poor, missed = [summary._eye_details([row]) for row in rows]
        self.assertEqual((poor["apex_x_px"], poor["apex_y_px"]), (25, 23))
        self.assertEqual((poor["apex_ref_count"], poor["apex_misses"]), (1, 0))
        self.assertEqual((missed["apex_ref_count"], missed["apex_misses"]), (1, 1))
        self.assertIsNone(missed["apex_x_px"])
        for total in (poor, missed):
            self.assertEqual((total["apex_capped_x_px"], total["apex_capped_y_px"]), (22, 22))
            self.assertIsNone(total["lid_low_capped_x_px"])

    def test_all_four_extrema_charge_flat_rendered_features_at_reference_scale(self):
        ref = "Media/images/skye/ref/01.png"
        rows = [dict(actor="skye", cue="01 Neutral", image="flat")]
        lids = {ref: dict(rims=TEST_RIMS, apices=[[140, 152], None],
                          lid_lows=[[139, 166], [235, 167]], lows=[None, [235, 176]]),
                "flat": dict(apices=[None, [239, 155]], lid_lows=[None, None], lows=[None, None])}
        brows = {ref: [dict(peak=[146, 129]), None], "flat": None}
        response.eye_details(rows, lids, brows)
        result = summary._eye_details(rows)
        # The two drawing eyes have different widths. A render-only peak is irrelevant.
        for part, count, loss in (("apex", 1, 22), ("brow_peak", 1, 22),
                                  ("lid_low", 2, 21), ("roll_low", 1, 20)):
            with self.subTest(part=part):
                self.assertEqual(result[part + "_count"], 0)
                self.assertEqual(result[part + "_ref_count"], count)
                self.assertEqual(result[part + "_misses"], count)
                for axis in ("x", "y"):
                    self.assertIsNone(result[f"{part}_{axis}_px"])
                    self.assertEqual(result[f"{part}_capped_{axis}_px"], loss)

    def test_roll_tracks_a_separate_groove_and_excludes_ambiguous_lows(self):
        dx = np.linspace(0, 56, 65)
        lower = np.column_stack((105 + dx, np.full_like(dx, 164)))
        yy, xx = np.mgrid[:SIZE, :SIZE]
        groove = 176 - 0.009 * (xx - 128.5) ** 2
        gray = (168 - 22 * np.exp(-((yy - groove) / 1.55)**2)).astype(np.float32)
        arc, low = eyelids._roll(gray, lower, False)
        self.assertIsNotNone(arc)
        np.testing.assert_allclose(low, (128.5, 176), atol=0.4)
        self.assertEqual(eyelids._roll(gray, lower, True), (None, None))
        self.assertEqual(eyelids._roll(yy.astype(np.float32), lower, False), (None, None))
        straight = (168 - 22 * np.exp(-((yy - 175) / 1.55)**2)).astype(np.float32)
        self.assertIsNone(eyelids._roll(straight, lower, False)[1])

    def test_lower_roll_coverage_and_error_are_per_matching_eye(self):
        line = [[120, 172], [158, 172]]
        shifted = [[120, 176], [158, 176]]
        p = [138, 172]
        ref = "Media/images/skye/ref/01.png"
        lids = {ref: dict(rims=TEST_RIMS, rolls=[line, line], lows=[p, p]),
                "one": dict(rolls=[shifted, None], lows=[[140, 176], None]),
                "both": dict(rolls=[line, line], lows=[None, [140, 172]])}
        rows = [dict(actor="skye", cue="01 Neutral", image=k) for k in ("one", "both")]
        def brow(x, y):
            return [dict(peak=[x, y], top=[[x - 6, y], [x + 6, y]], bottom=[[x - 6, y + 2], [x + 6, y + 2]],
                         hidden=[False, False], tip_clear=True), None]

        brows = {ref: brow(134, 112), "one": brow(135, 110), "both": None}
        response.eye_details(rows, lids, brows)
        self.assertEqual((rows[0]["roll_low_left_dx"], rows[1]["roll_low_right_dx"]), (-2, 2))
        self.assertEqual(rows[1]["roll_low_left_dy"], "")
        means = summary._eye_details(rows)
        self.assertEqual((means["roll_count"], means["roll_low_count"]), (3, 2))
        self.assertAlmostEqual(means["roll_contour_px"], 4 / 3)
        self.assertEqual((means["roll_low_x_px"], means["roll_low_y_px"]), (2, 2))
        self.assertEqual((means["brow_peak_x_px"], means["brow_peak_y_px"]), (1, 2))
        self.assertEqual((means["brow_peak_ref_count"], means["brow_peak_misses"]), (2, 1))
        self.assertEqual((means["roll_low_ref_count"], means["roll_low_misses"]), (4, 2))
        self.assertEqual(means["brow_peak_capped_x_px"], (1 + 22) / 2)
        self.assertEqual(means["roll_low_capped_x_px"], (2 + 20 + 22 + 2) / 4)
        rows[0]["roll_low_left_dy"] = 0
        with self.assertRaisesRegex(ValueError, "eye detail"):
            response.eye_details(rows, lids, brows, verify=True)

    def test_drawn_temporal_extension_and_blink(self):
        # Archived seeds avoid depending on a new detector run in the tests.
        root = ROOT / "experiments/metahuman"

        def reference(actor, number):
            pixels = root / f"Media/images/{actor}/ref/{number:02}.png"
            plan = json.loads((root / f"results/{actor}/ref/plan.json").read_text(encoding="utf-8"))
            points = np.array(plan["poses"][number - 1]["points"])
            image = cv2.imdecode(np.fromfile(pixels, np.uint8), cv2.IMREAD_COLOR)
            return eyelids.trace(image, eyelids.seeds(points))

        surprise = reference("skye", 5)
        x, y = surprise["folds"][0][0]
        outer_x, outer_y = surprise["rims"][0][0]
        self.assertGreater(outer_x - x, 2)
        self.assertGreater(outer_y - y, 3)
        self.assertLess(outer_x - x, 7)
        self.assertLess(outer_y - y, 8)
        for actor in ("heartwing", "skye"):
            blink = reference(actor, 11)
            self.assertEqual(blink["rims"][::2], blink["folds"])

    def test_trace_outer_fork_without_drawing_a_second_line_across_the_eye(self):
        lines = eyelids.trace(*drawing(left=True, right=True))
        for i in range(2):
            upper, fold = np.array(lines["rims"][2 * i]), np.array(lines["folds"][i])
            gap = upper[:, 1] - np.interp(upper[:, 0], fold[:, 0], fold[:, 1])
            if i:
                gap = gap[::-1]
            self.assertGreater(gap[4:13].min(), 4)
            self.assertTrue(np.all(gap >= 0))
            self.assertTrue(np.all(gap[36:] == 0))
            # The raw crease stops at the drawn tip, not the adjusted seed.
            self.assertLess(abs(fold[0 if i == 0 else -1, 0] - (108 if i == 0 else 274)), 2)

    def test_faint_fork_survives_resampling_but_isolated_lash_does_not_extend(self):
        pixels, loops = drawing()
        cv2.line(pixels, (104, 153), (122, 153), (170,) * 3, 1, cv2.LINE_AA)
        # A stronger mark lies outside the other corner but does not
        # continue inside that eye. It must not lengthen the traced lid.
        cv2.line(pixels, (275, 153), (282, 153), (95,) * 3, 1, cv2.LINE_AA)
        for dx in (-0.5, 0, 0.5):
            for dy in (-0.5, 0, 0.5):
                shift = np.array([[1., 0, dx], [0, 1., dy]])
                image = cv2.warpAffine(pixels, shift, (SIZE, SIZE), borderMode=cv2.BORDER_REPLICATE)
                lines = eyelids.trace(image, loops + [dx, dy])
                x, y = lines["folds"][0][0]
                self.assertLess(x - dx, 107)
                self.assertAlmostEqual(y - dy, 153, delta=1)
                self.assertEqual(lines["folds"][1][-1][0], lines["rims"][2][-1][0])

    def test_short_dip_does_not_split_a_continuous_fold(self):
        pixels, loops = drawing()
        for a, b in ((104, 127), (133, 156)):
            cv2.line(pixels, (a, 153), (b, 153), (130,) * 3, 1, cv2.LINE_AA)
        fold = np.asarray(eyelids.trace(pixels, loops)["folds"][0])
        self.assertAlmostEqual(np.interp(130, *fold.T), 153, delta=1)
        self.assertLess(eye_check.bend(fold)["bend_px"], 0.5)
        # Narrowing the eye to one lash does not erase a visible fold.
        squint = eyelids.trace(*drawing(blink=True, left=True))
        self.assertEqual(squint["rims"][0], squint["rims"][1])
        self.assertNotEqual(squint["folds"][0], squint["rims"][0])

    def test_unresolved_fold_and_blink(self):
        for blink in (False, True):
            lines = eyelids.trace(*drawing(blink=blink))
            self.assertEqual(lines["rims"][::2], lines["folds"])
            self.assertEqual(lines["rims"][::2] == lines["rims"][1::2], blink)
            self.assertEqual(eyelids.distance(lines, lines), 0)
        self.assertIsNone(eyelids.trace(drawing()[0], None))
        self.assertEqual(eyelids.distance(lines, None), "")

    def test_single_missing_branch_counts_and_cannot_swap_eyes(self):
        plain = eyelids.trace(*drawing())
        left = eyelids.trace(*drawing(left=True))
        right = eyelids.trace(*drawing(right=True))
        cost = eyelids.distance(plain, left)
        self.assertGreater(cost, 0)
        self.assertAlmostEqual(cost, eyelids.distance(left, plain))
        self.assertGreater(eyelids.distance(left, right), 1.8 * cost)

    def test_same_symmetric_metric_as_jaw_no_local_translation(self):
        a = dict(rims=[[[1, 8], [31, 8]]] * 4, folds=[[[1, 5], [31, 5]]] * 2)
        b = dict(rims=a["rims"], folds=[[[1, 2], [31, 2]], a["folds"][1]])
        self.assertEqual(eyelids.distance(a, b), contours.distance(a["folds"][0], b["folds"][0]) / 6)
        shifted = {k: (np.array(v) + [0, 3]).tolist() for k, v in a.items()}
        self.assertAlmostEqual(eyelids.distance(a, shifted), 3)

    def test_bend_uses_arc_length_not_sample_density(self):
        line = [[0, 0], [1, 0], [10, 0]]
        self.assertEqual(eye_check.bend(line)["bend_px"], 0)
        corner = eye_check.bend([[0, 0], [5, 0], [5, 5]])
        self.assertEqual((corner["x"], corner["y"]), (5, 0))
        self.assertAlmostEqual(corner["bend_px"], np.sqrt(2))

    def test_crease_motion_excludes_translation_and_missing_support(self):
        def trace(y):
            return dict(rims=[[[4, y + 3], [16, y + 3]]], folds=[[[4, y], [10, y], [16, y]]])

        flow = np.zeros((24, 24, 2), np.float32)
        flow[:, :, 1] = 2
        a, b = trace(6), trace(8)
        row = eye_check.motion(a, b, 0, flow, -flow)
        self.assertEqual(row, dict(shared=3, drift_px=0, tip_px=0))
        b["folds"][0][1][1] -= 2
        self.assertEqual(eye_check.motion(a, b, 0, flow, -flow)["drift_px"], 2)
        self.assertEqual(eye_check.motion(a, b, 0, flow, flow)["drift_px"], "")
        b["folds"] = b["rims"]
        self.assertEqual(eye_check.motion(a, b, 0, flow, -flow)["drift_px"], "")

    def test_sensitivity_moves_entire_frame_and_respects_camera_limits(self):
        base = np.array([[0.75, 0, 0], [0, 0.75, 0]])
        points = np.zeros((478, 2))
        points[alignment.CANTHI] = [[119, 161], [164, 165], [219, 165], [264, 161]]
        initial = np.zeros(4)
        target = points + [1, -1]
        proposed = list(alignment.refine(base, initial, points, target))
        self.assertEqual(len(proposed), 4)
        np.testing.assert_allclose(proposed[-1], [1, -1, 0, 0], atol=0.03)
        # Changes outside the four canthi cannot propose a second eye-local fit.
        target[159] += [18, 7]
        np.testing.assert_allclose(list(alignment.refine(base, initial, points, target)), proposed)
        edge = camera.LIMITS * 0.995
        for step in alignment.refine(base, edge, points, target + [80, -80]):
            self.assertTrue(np.all(abs(step) <= camera.LIMITS))
            self.assertTrue(np.all(abs(step - edge) <= [2, 2, 0.008, 0.5]))

    def test_archive_replay_rejects_bad_scores_curves_and_seed_order(self):
        with tempfile.TemporaryDirectory() as name:
            dest = Path(name)
            (dest / "results").mkdir()
            image = "test.png"
            ref = "Media/images/skye/ref/01.png"
            (dest / ref).parent.mkdir(parents=True)
            detections = {}
            for path in [ref, image]:
                pixels, loops = drawing(left=path == ref)
                cv2.imencode(".png", pixels)[1].tofile(dest / path)
                detections[path] = {"lids": loops.tolist()}
            cache = dest / "results/landmarks.json"
            cache.write_text(json.dumps(dict(lids_indices=eyelids.INDICES, detections=detections)))
            row = dict(actor="skye", cue="01 Neutral", image=image)
            data = dict(scores=[row], eyelids=response.eye_outlines(dest, [row]))
            response.verify_eye_outlines(dest, data)
            row["eye_contour_px"] += 0.1
            with self.assertRaisesRegex(ValueError, "eye_contour_px"):
                response.verify_eye_outlines(dest, data)
            row["eye_contour_px"] -= 0.1
            data["eyelids"][image]["folds"][0][0][1] += 1
            with self.assertRaisesRegex(ValueError, "eye outlines"):
                response.verify_eye_outlines(dest, data)
            cache.write_text(json.dumps(dict(lids_indices=eyelids.INDICES[::-1], detections=detections)))
            with self.assertRaisesRegex(ValueError, "protocol"):
                response.verify_eye_outlines(dest, data)
            cache.write_text(json.dumps(dict(lids_indices=eyelids.INDICES, iris_indices=eyelids.IRIS_INDICES,
                                             detections=detections)))
            with self.assertRaisesRegex(ValueError, "paired iris"):
                response.eye_outlines(dest, [row])
