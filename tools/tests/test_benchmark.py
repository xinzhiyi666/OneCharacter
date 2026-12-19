"""Fast protocol checks. Run with python -m unittest discover -s tools/tests."""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _internal.bench import contours, ears, photometry, portrait_scores, regions, roster
from _internal.bench.audit import check_diagnostics, check_search, check_table
from _internal.bench.camera import LIMITS, CameraFit, compose, project, psnr
from _internal.bench.flicker import pairs, residual
from _internal.bench.lighting import BASIS_SCALE, LIGHT_BASIS, STUDIO, decode_basis, estimate_clay_weights
from _internal.bench.markdown import tables_md
from _internal.bench.models import cached_model
from _internal.bench.sheets import write_preview
from _internal.bench.motion import describe, jerk, metrics
from _internal.bench.protocol import (
    DEFAULTS,
    EXPERIMENT,
    FPS,
    HUMANOIT,
    HUMANOIT_ROOT,
    MODELS,
    MOTION,
    NECK_SECTORS,
    RADIUS,
    ROOT,
    SIZE,
    VIEWS,
    candidates,
    check_humanoit,
    controls,
    expression_clip,
    scan_paths,
    sha,
    source_paths,
    suite,
    targets,
)
from _internal.bench.publish import remove_obsolete_selections
from _internal.bench.readiness import (
    evaluate_gates,
    mouth_box,
    oral_metrics,
    relight_metrics,
    triangle_stretch,
    uv_anisotropy,
)
from _internal.bench.references import coefficients, face_mask, oval
from _internal.bench.response import movement_error
from _internal.bench.scores import LANDMARKS, landmark_errors, ssim
from _internal.bench.summary import body_table, continuity, image_table, main_comparison
from _internal.characters import BODY_MOTION, FULL_BODY


class ProtocolTests(unittest.TestCase):
    def test_actor_motion_sources_and_neck_coverage(self):
        skye = ROOT / "experiments/metahuman/results/skye/metahuman"
        heartwing = ROOT / "experiments/metahuman/results/heartwing/metahuman"
        self.assertNotIn(("skye", "manual"), MOTION)
        for actor, folder in [("heartwing", heartwing), ("skye", skye)]:
            self.assertEqual(BODY_MOTION[actor], ROOT / "local" / f"{actor}-accurig-body.blend")
            self.assertEqual(FULL_BODY[actor], ROOT / "outputs" / f"{actor}-metahuman-fullbody.blend")
            self.assertEqual(expression_clip(folder).name, f"{actor}-metahuman-expressions.mp4")
        full = next(body_table(heartwing))
        second = next(body_table(skye))
        self.assertEqual(full["sectors"], NECK_SECTORS)
        self.assertEqual(second["frames"], full["frames"])
        self.assertTrue(0 < second["sectors"] <= NECK_SECTORS)

    def test_cache_validates_fresh_and_existing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            original = root / "weights"
            original.write_bytes(b"pinned")
            mock = dict(url="mock", cache="sub/model.task", sha256=sha(original))
            with patch.dict(MODELS, {"test": mock}), patch("urllib.request.urlretrieve") as fetch:
                fetch.side_effect = lambda _, path: path.write_bytes(b"bad")
                with self.assertRaisesRegex(ValueError, "Wrong SHA"):
                    cached_model("test", root)
                self.assertFalse(list((root / "sub").iterdir()))
                fetch.side_effect = lambda _, path: path.write_bytes(original.read_bytes())
                saved = cached_model("test", root)
                self.assertEqual(saved, cached_model("test", root))
                saved.write_bytes(b"corrupted")
                with self.assertRaisesRegex(ValueError, "Wrong SHA"):
                    cached_model("test", root)
                self.assertEqual(fetch.call_count, 2)

    def test_neutral_subtraction_and_annotated_tongue(self):
        names = ["jawOpen", "browInnerUp", "tongueOut"]
        raw = {"jawOpen": "0.75", "browInnerUp": 0.02, "_neutral": 0.50}
        neutral = {"jawOpen": 0.25, "browInnerUp": 0.10}
        np.testing.assert_array_equal(coefficients(names, 9, raw, neutral), [0.50, 0.0, 1.0])
        np.testing.assert_array_equal(coefficients(names, 10, raw, neutral), [0.50, 0.0, 0.0])

    def test_offline_contour_matches_pinned_mediapipe(self):
        from mediapipe.tasks.python.vision import FaceLandmarksConnections

        ids = [e.start for e in FaceLandmarksConnections.FACE_LANDMARKS_FACE_OVAL]
        xy = np.random.default_rng(19).integers(50, SIZE - 50, (478, 2), dtype=np.int32)
        expected = np.zeros((SIZE, SIZE), dtype=np.uint8)
        cv2.fillPoly(expected, [xy[ids]], 255)
        expected = cv2.erode(expected, np.ones((7, 7), np.uint8))
        np.testing.assert_array_equal(oval(xy), expected)

    def test_candidate_windows_do_not_cross_cues(self):
        names, values, cues, peaks = targets()
        self.assertEqual(len(cues), 11)
        self.assertEqual(len(names), 52)
        for i, peak in enumerate(peaks):
            for estimate in (peaks[0], peak, np.ones_like(peak)):
                anchor, window = candidates(values, i, estimate)
                self.assertIn(anchor, window)
                self.assertTrue(all(abs(j - anchor) <= RADIUS and j // FPS == i for j in window))
                self.assertTrue(any(np.array_equal(values[j], peak) for j in window))

    def test_hold_exclusion(self):
        _, values, cues = controls()
        self.assertEqual(np.any(np.diff(values, axis=0) != 0, axis=1).sum(), 104)
        im = np.zeros((48, 48, 3), np.uint8)
        mask = np.full((48, 48), 255, np.uint8)
        self.assertEqual(list(pairs([im] * 3, values[:3], cues[:3], mask)), [])
        with self.assertRaises(ValueError):
            list(pairs([im] * 2, values[:3], cues[:3], mask))

    def test_single_winner_uses_best_valid_frame_and_view(self):
        proposals = [
            dict(
                frame=f,
                first=f,
                yaw=y,
                pitch=p,
                dx=0,
                dy=0,
                zoom=0,
                roll=0,
                psnr=20 + (f == 33 and y == 5),
                unadjusted_psnr=19,
            )
            for f in (32, 33)
            for y, p in VIEWS
        ]
        pose = {"cue": "02 Smile", "window": [32, 33]}
        chosen = max(proposals, key=lambda r: r["psnr"])
        check_search({"joint": chosen}, proposals, pose, range(48), False)
        with self.assertRaisesRegex(ValueError, "Not the recorded winner"):
            check_search({"joint": proposals[0]}, proposals, pose, range(48), False)
        with self.assertRaisesRegex(ValueError, "Expected one"):
            check_search({"joint": chosen, "extra": chosen}, proposals, pose, range(48), False)

    def test_archive_rejects_missing_view_and_camera_substitution(self):
        row = dict(frame="", first=1, dx=0.0, dy=0.0, roll=0.0, zoom=0.0, psnr=20.0, unadjusted_psnr=19.0)
        proposals = [dict(row, yaw=y, pitch=p) for y, p in VIEWS]
        pose = {"cue": "01 Neutral"}
        winner = dict(proposals[0], frame=None)
        check_search({"scan": winner}, proposals, pose, None, True)
        with self.assertRaisesRegex(ValueError, "Incomplete search"):
            check_search({"scan": winner}, proposals[1:], pose, None, True)
        with self.assertRaisesRegex(ValueError, "Camera not found"):
            check_search({"scan": dict(winner, dx=2.0)}, proposals, pose, None, True)
        proposals[-1]["psnr"] = 20.5
        with self.assertRaisesRegex(ValueError, "Not the recorded winner"):
            check_search({"scan": winner}, proposals, pose, None, True)

    def test_default_previews_are_the_measured_rig_not_a_second_source(self):
        folder = ROOT / "experiments/metahuman/Media/videos"
        for actor in DEFAULTS:
            for suffix, subdir, label in [
                ("expressions", "face", "expressions"),
                ("isolated-52", "face", "isolated-52"),
                ("accurig-mixamo", "body", "27-accurig-mixamo"),
            ]:
                self.assertEqual(sha(ROOT / "outputs" / subdir / f"{actor}-metahuman-{label}.mp4"),
                                 sha(folder / f"{actor}-{suffix}.mp4"))

    def test_eye_psnr_support_is_reference_only(self):
        plan = json.loads((ROOT / "benchmark/results/heartwing/ref/plan.json").read_text(encoding="utf-8"))
        for pose in plan["poses"]:
            xy = np.asarray(pose["points"])
            eyes = regions.eye_mask(xy)
            for i in (33, 133, 159, 145, 263, 362, 386, 374):
                x, y = np.rint(xy[i]).astype(int)
                self.assertEqual(eyes[y, x], 255, pose["cue"])
            self.assertFalse(eyes[:, SIZE // 2].any())  # no bridge across the nose

    def test_eyes_include_reference_brows_without_double_counting_overlap(self):
        disjoint = overlap = False
        for actor in DEFAULTS:
            path = ROOT / "benchmark/results" / actor / "ref/plan.json"
            for pose in json.loads(path.read_text(encoding="utf-8"))["poses"]:
                xy = np.rint(pose["points"]).astype(np.int32)
                mask = regions.eye_mask(xy)
                lids = cv2.fillPoly(np.zeros_like(mask), [xy[loop] for loop in regions.EYES], 255)
                brows = cv2.fillPoly(np.zeros_like(mask), [xy[loop] for loop in regions.BROWS], 255)
                lids, brows = regions._dilate(lids, 8), regions._dilate(brows, 4)
                np.testing.assert_array_equal(mask, lids | brows)
                for idx in (46, 105, 107, 276, 334, 336):
                    x, y = xy[idx]
                    self.assertEqual(mask[y, x], 255)
                overlap |= bool((lids & brows).any())
                disjoint |= not (lids & brows).any()
                ref = np.zeros((SIZE, SIZE, 3), np.uint8)
                pred = np.full_like(ref, 1)
                pred[brows > 0] = 16
                ratio = np.count_nonzero(brows) / np.count_nonzero(mask)
                expected = 10 * np.log10(255**2 / (1 + (16**2 - 1) * ratio))
                self.assertAlmostEqual(regions.measure(ref, pred, pose)["eyes_psnr"], expected)
        self.assertTrue(disjoint and overlap)

    def test_mouth_includes_aperture_and_tongue_without_background_leakage(self):
        for actor in DEFAULTS:
            path = ROOT / "benchmark/results" / actor / "ref/plan.json"
            for pose in json.loads(path.read_text(encoding="utf-8"))["poses"]:
                xy = np.rint(pose["points"]).astype(np.int32)
                mask = regions.mouth_mask(pose)
                self.assertEqual(mask[regions.MOUTH_CROP].sum(), mask.sum())
                self.assertFalse((mask & regions.eye_mask(xy)).any())
                for i in (61, 291, 0, 17, 13, 14):
                    self.assertTrue(mask[tuple(xy[i, ::-1])])
                if pose["cue"].startswith("10"):
                    self.assertTrue(mask[xy[152, 1], xy[17, 0]])
                ref = np.full((SIZE, SIZE, 3), 73, np.uint8)
                pred = ref.copy()
                pred[mask == 0] = 255
                metric = lambda a, b, area: cv2.norm(a, b, cv2.NORM_L1, area)
                values = regions.measure(ref, pred, pose, metric=metric)
                self.assertAlmostEqual(values["mouth_ssim"], 1)
                self.assertEqual(values["mouth_lpips"], 0)
                pred[mask != 0, 1] += 15
                values = regions.measure(ref, pred, pose, metric=metric)
                self.assertAlmostEqual(values["mouth_psnr"], 10 * np.log10(255**2 / (15**2 / 3)))
                self.assertGreater(values["mouth_lpips"], 0)
                self.assertLess(values["mouth_ssim"], 1)

    def test_ear_scores_use_only_visible_reference_ears(self):
        root = ROOT / "benchmark"
        visible = [True, True]
        for actor in DEFAULTS:
            poses = json.loads((root / "results" / actor / "ref/plan.json").read_text(encoding="utf-8"))["poses"]
            for i, pose in enumerate(poses, 1):
                path = root / "Media/images" / actor / f"ref/{i:02}.png"
                ref = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
                arcs, mask = ears.reference(ref, pose)
                self.assertEqual([line is not None for line in arcs], visible, path)
                points = np.asarray(pose["points"])
                np.testing.assert_array_equal(face_mask(ref, points), oval(points) | mask)
                for crop in ears.CROPS:
                    self.assertTrue(mask[crop].any(), path)
                for gain in (0.95, 1.05):
                    adjusted, _ = ears.reference(cv2.convertScaleAbs(ref, alpha=gain), pose)
                    self.assertEqual([arc is not None for arc in adjusted], visible, (path, gain))
                self.assertFalse((mask & regions.eye_mask(pose["points"])).any())
                self.assertFalse((mask & regions.mouth_mask(pose)).any())
                sizes = []

                def distance(a, b, area):
                    sizes.append(cv2.countNonZero(area))
                    return cv2.norm(a, b, cv2.NORM_L1, area)

                pred = ref.copy()
                pred[mask == 0] = 0
                quality = regions.ear_scores(ref, pred, pose, metric=distance)
                self.assertEqual(len(sizes), sum(visible))
                self.assertEqual(sum(sizes), cv2.countNonZero(mask))
                self.assertAlmostEqual(quality["ears_ssim"], 1.)
                self.assertEqual(quality["ears_lpips"], 0)
                pred[mask != 0, 2] -= 20
                quality = regions.ear_scores(ref, pred, pose)
                self.assertAlmostEqual(quality["ears_psnr"], 10 * np.log10(255**2 / (20**2 / 3)))
                self.assertLess(quality["ears_ssim"], 1.)

    def test_ear_contour_miss_has_a_cost_but_occluded_reference_does_not(self):
        a, b = [[10, 15], [10, 65]], [[14, 15], [14, 65]]
        one = ears.details([a, None], [b, a])
        self.assertEqual((one["ear_contour_px"], one["ear_count"], one["ear_ref_count"]), (4., 1, 1))
        self.assertEqual((one["ear_low_left_dx"], one["ear_low_right_limit_px"]), (-4., ""))
        two = ears.details([a, b], [None, b])
        self.assertEqual((two["ear_contour_px"], two["ear_count"], two["ear_ref_count"]), (12.5, 1, 2))
        self.assertEqual((two["ear_low_left_dx"], two["ear_low_left_limit_px"]), ("", 25.))
        self.assertEqual(ears.details([None, None], [a, b])["ear_contour_px"], "")
        self.assertEqual(ears.details([a, None], [[[120, 15], [120, 65]], None])["ear_contour_px"], 25.)

    def test_ear_low_on_a_flat_rim_and_signed_visible_displacements(self):
        from _internal.bench.summary import _ear_details

        a = np.array([[8, 12], [9, 31.5], [10, 32], [11, 32], [12, 31.6], [15, 28], [18, 31.8]])
        self.assertEqual(ears.low_point(a), (10.5, 32))
        b = a + [4, -3]
        one = ears.details([a, a], [b, b])
        self.assertEqual((one["ear_low_left_dx"], one["ear_low_right_dx"], one["ear_low_right_dy"]), (-4, 4, -3))
        two = ears.details([None, a], [b, None])
        scores = _ear_details([one, two])
        self.assertEqual((scores["ear_low_count"], scores["ear_low_ref_count"], scores["ear_low_misses"]), (2, 3, 1))
        self.assertEqual((scores["ear_low_x_px"], scores["ear_low_y_px"]), (4, 3))
        self.assertEqual((scores["ear_low_capped_x_px"], scores["ear_low_capped_y_px"]), (6, 16 / 3))

    def test_ear_low_excludes_the_jaw_return_but_not_a_shallow_ripple(self):
        rim = np.array([[63, 228], [69, 232.8], [70, 233.1], [72, 231.8], [75, 232.2], [77, 235.]])
        self.assertEqual(ears.low_point(rim), (69.5, 233.1))
        self.assertEqual(ears.low_point(rim * [-1, 1]), (-69.5, 233.1))
        rim[3:5, 1] = 232.6
        self.assertEqual(ears.low_point(rim), (77., 235.))

    def test_ear_trace_mirrors_and_does_not_use_the_jaw_as_a_missing_rim(self):
        root = ROOT / "benchmark"
        plan = json.loads((root / "results/skye/ref/plan.json").read_text(encoding="utf-8"))
        jaw = np.asarray(plan["poses"][0]["points"])[contours.JAW]
        ref = cv2.imdecode(np.fromfile(root / "Media/images/skye/ref/01.png", np.uint8), cv2.IMREAD_COLOR)
        left, mask = ears.trace(ref, jaw)
        mirrored = jaw[::-1].copy()
        mirrored[:, 0] = SIZE - 1 - mirrored[:, 0]
        right, flipped = ears.trace(ref[:, ::-1], mirrored)
        np.testing.assert_array_equal(flipped, mask[:, ::-1])
        np.testing.assert_allclose(np.asarray(left[0])[:, 0], SIZE - 1 - np.asarray(right[1])[:, 0], atol=.01)
        hidden, empty = ears.trace(np.full_like(ref, 40), jaw)
        self.assertEqual(hidden, [None, None])
        self.assertFalse(empty.any())
        scores = ears.details(left, hidden)
        self.assertEqual((scores["ear_count"], scores["ear_ref_count"]), (0, 2))
        concealed = ref.copy()
        concealed[ears.CROPS[1]] = 40
        lines, area = ears.trace(concealed, jaw)
        self.assertIsNotNone(lines[0])
        self.assertIsNone(lines[1])
        self.assertFalse(area[ears.CROPS[1]].any())
        self.assertGreater(scores["ear_contour_px"], 0)
        absent = regions.ear_scores(np.full_like(ref, 40), ref, plan["poses"][0],
                                    metric=lambda *_: self.fail("No reference ear to compare"))
        self.assertEqual(absent, dict(ears_psnr="", ears_ssim="", ears_lpips=""))

    def test_ear_summary_uses_visible_sides_for_contour_and_poses_for_appearance(self):
        report = roster.load_report(ROOT / "benchmark")
        scans = [r for r in report["scores"] if roster.key(r) == ("heartwing", "rodin")]
        cases = [
            dict(scans[0], ear_count=1, ear_ref_count=2, ear_contour_px=13., ears_psnr=16.),
            dict(scans[1], ear_count=1, ear_ref_count=1, ear_contour_px=4., ears_psnr=20.),
            dict(scans[2], ear_count=0, ear_ref_count=0, ear_contour_px="", ears_psnr="",
                 ears_ssim="", ears_lpips=""),
        ]
        row = next(r for r in image_table(cases) if r["split"] == "all11")
        self.assertEqual((row["ear_count"], row["ear_ref_count"]), (2, 3))
        self.assertEqual(row["ear_contour_px"], 10.)
        self.assertEqual(row["ears_psnr"], 18.)
        for key in ("ears_ssim", "ears_lpips"):
            self.assertAlmostEqual(row[key], (scans[0][key] + scans[1][key]) / 2)
        hidden = next(r for r in image_table([cases[-1]]) if r["split"] == "all11")
        self.assertEqual((hidden["ear_count"], hidden["ear_ref_count"]), (0, 0))
        for key in ("ears_psnr", "ears_ssim", "ears_lpips", "ear_contour_px"):
            self.assertIsNone(hidden[key])

    def test_local_psnr_ignores_nonregion_pixels_and_counts_three_channels(self):
        plan = json.loads((ROOT / "benchmark/results/skye/ref/plan.json").read_text(encoding="utf-8"))
        points = plan["poses"][-1]["points"]
        eyes = regions.eye_mask(points)
        ref = np.zeros((SIZE, SIZE, 3), np.uint8)
        pred = np.full_like(ref, 255)
        pred[eyes != 0] = (12, 0, 0)
        values = regions.measure(ref, pred, plan["poses"][-1])
        self.assertAlmostEqual(values["eyes_psnr"], 10 * np.log10(255**2 / (12**2 / 3)))
        with self.assertRaises(ValueError):
            regions.eye_mask(np.zeros((478, 2)))
        with self.assertRaises(ValueError):
            regions.measure(ref, pred[:80], plan["poses"][-1])

    def test_eye_quality_uses_only_registered_eyes_and_brows(self):
        plan = json.loads((ROOT / "benchmark/results/skye/ref/plan.json").read_text(encoding="utf-8"))
        points = plan["poses"][0]["points"]
        mask = regions.eye_mask(points)
        ref = np.full((SIZE, SIZE, 3), 100, np.uint8)
        pred = ref.copy()
        pred[mask == 0] = 255

        def check_crop(a, b, area):
            if a.shape == (92, 208, 3):
                np.testing.assert_array_equal(area, mask[regions.EYE_CROP])
            else:
                np.testing.assert_array_equal(area, regions.mouth_mask(plan["poses"][0])[regions.MOUTH_CROP])
            return float(cv2.norm(a, b, cv2.NORM_L1, area))

        quality = regions.measure(ref, pred, plan["poses"][0], metric=check_crop)
        self.assertAlmostEqual(quality["eyes_ssim"], 1)
        self.assertEqual(quality["eyes_lpips"], 0)
        xy = np.rint(points).astype(np.int32)
        cv2.fillPoly(pred, [xy[loop] for loop in regions.BROWS], (10, 10, 10))
        changed = regions.measure(ref, pred, plan["poses"][0], metric=check_crop)
        self.assertLess(changed["eyes_ssim"], quality["eyes_ssim"])
        self.assertGreater(changed["eyes_lpips"], 0)
        with self.assertRaises(ValueError):
            regions.measure(ref, pred, dict(plan["poses"][0], points=xy + (0, 50)))
        with self.assertRaises(ValueError):
            regions.ssim(ref, pred, np.zeros_like(mask))

    def test_jaw_tracks_independent_edges_instead_of_comparing_cheek_colours(self):
        # The model's entire reference band is still skin, even though
        # the visible jaw has moved 8 px. Both traces get identical seeds.
        seeds = np.column_stack((np.linspace(308, 76, 21), np.full(21, 260)))

        def edge(y, value):
            image = np.zeros((SIZE, SIZE, 3), np.uint8)
            image[:y] = value
            return contours.trace(image, seeds)

        a, b = edge(256, 192), edge(264, 192)
        self.assertAlmostEqual(contours.distance(a, b), 8, delta=0.5)
        self.assertAlmostEqual(contours.distance(a, edge(256, 106)), 0, delta=0.5)
        self.assertEqual(contours.distance(a, None), "")
        flat = contours.trace(np.zeros((SIZE, SIZE, 3), np.uint8), seeds)
        np.testing.assert_allclose(np.asarray(flat)[:, 1], 260)
        with self.assertRaises(ValueError):
            contours.trace(np.zeros((SIZE, SIZE, 3), np.uint8), seeds[:5])

    def test_jaw_distance_uses_both_open_curves_without_fitting_or_closing(self):
        short, long = [[0, 0], [10, 0]], [[0, 0], [20, 0]]
        self.assertAlmostEqual(contours.distance(short, long), 1.25, delta=0.025)
        self.assertEqual(contours.distance(short, long), contours.distance(long, short))
        self.assertAlmostEqual(contours.distance(short, [[0, 0], [2, 0], [10, 0]]), 0)
        self.assertAlmostEqual(contours.distance(short, [[0, 4], [10, 4]]), 4)

    def test_every_displayed_jaw_matches_the_aggregate_input(self):
        report = roster.view(roster.load_report(ROOT / "benchmark"))
        for row in report["scores"]:
            ref = f"Media/images/{row['actor']}/ref/{row['cue'][:2]}.png"
            value = contours.distance(report["outlines"][ref], report["outlines"][row["image"]])
            self.assertAlmostEqual(value, row["contour_px"])
            self.assertNotIn("contour_psnr", row)

    def test_mask_not_background(self):
        a = np.zeros((64, 64, 3), np.uint8)
        b = np.full_like(a, 200)
        mask = np.zeros(a.shape[:2], np.uint8)
        mask[16:48, 16:48] = 255
        b[mask > 0] = 10
        self.assertAlmostEqual(psnr(a, b, mask), 20 * np.log10(255 / 10))
        b[mask > 0] = 0
        self.assertAlmostEqual(ssim(a, b, mask), 1)

    def test_camera_recovers_translation_and_never_regresses(self):
        ref = np.zeros((SIZE, SIZE, 3), np.uint8)
        cv2.ellipse(ref, (193, 188), (75, 102), 0, 0, 360, (180, 140, 205), -1)
        cv2.rectangle(ref, (170, 170), (245, 190), (55, 100, 20), -1)
        mask = np.full(ref.shape[:2], 255, np.uint8)
        base = np.eye(2, 3)
        shifted = project(ref, compose(base, (6, -3, 0, 0)))
        score, params, original = CameraFit(ref, mask).search(shifted, base)
        self.assertGreater(score, original + 5.0)
        self.assertTrue(np.all(np.abs(params) <= LIMITS))
        score, _, original = CameraFit(ref, mask).search(ref, base)
        self.assertEqual(score, original)

    def test_visible_lobe_changes_camera_objective_but_not_the_inner_oval(self):
        root = ROOT / "benchmark"
        pose = json.loads((root / "results/skye/ref/plan.json").read_text(encoding="utf-8"))["poses"][0]
        points = np.asarray(pose["points"])
        path = root / "Media/images/skye/ref/01.png"
        ref = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        inner, mask = oval(points), face_mask(ref, points)
        changed = ref.copy()
        right = (inner == 0) & (mask != 0) & (np.arange(SIZE) >= SIZE // 2)
        self.assertTrue(right.any())
        changed[right] = 0
        self.assertEqual(psnr(ref, changed, inner), psnr(ref, ref, inner))
        base = np.eye(2, 3)
        best, params, locked = CameraFit(ref, mask, points=points).search(changed, base)
        self.assertLess(locked, psnr(ref, ref, mask))
        self.assertEqual(locked, psnr(ref, changed, mask))
        self.assertGreaterEqual(best, locked)
        self.assertTrue(np.all(np.abs(params) <= LIMITS))
        self.assertAlmostEqual(best, psnr(ref, project(changed, compose(base, params)), mask))

    def test_photometry_uses_full_mask_linear_rgb_and_bounded_gains(self):
        # A full byte ramp exposes channel reversal, the linear toe and highlight clipping.
        ramp = np.arange(256, dtype=np.uint8)[None, :, None]
        front = np.tile(ramp, (2, 1, 3))
        mask = np.zeros(front.shape[:2], np.uint8)
        mask[0] = 255
        factors = [1.52, 1.082, 0.765]
        rgb = front.astype(float) / 255
        linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        lit = np.minimum(1, linear * factors[::-1])
        ref = np.rint(255 * np.where(lit <= 0.0031308, lit * 12.92, 1.055 * lit ** (1 / 2.4) - 0.055))
        ref = ref.astype(np.uint8)
        ref[1] = 0
        fit = photometry.fit(ref, front, mask)
        self.assertEqual(fit["mask_pixels"], 256)
        self.assertEqual(fit["gain_rgb"], factors)
        balanced = photometry.apply(front, photometry.lookup(fit))
        np.testing.assert_array_equal(balanced[0], ref[0])
        np.testing.assert_array_equal(balanced[0], balanced[1])
        self.assertEqual(photometry.fit(front, front, mask)["gain_rgb"], [1, 1, 1])
        with self.assertRaises(ValueError):
            photometry.lookup(dict(fit, gain_rgb=[1, 0.49, 2.1]))
        with self.assertRaises(ValueError):
            photometry.fit(front, front, mask * 0)

    def test_one_frozen_calibration_per_asset(self):
        report = roster.view(roster.load_report(ROOT / "benchmark"))
        for actor, group in report["actors"].items():
            for method in group["methods"]:
                origin = ROOT / group["reports"][method] if method in group["reports"] else ROOT / "benchmark"
                camera = json.loads((origin / "results" / actor / method / "calibration.json").read_text())
                data = [r for r in report["scores"] if roster.key(r) == (actor, method)]
                if method == "rodin":
                    self.assertEqual(set(camera["colors"]), {str(i) for i in scan_paths(actor)})
                    self.assertNotIn("color", camera)
                else:
                    self.assertNotIn("colors", camera)
                    changed = [dict(data[0], gain_b=data[0]["gain_b"] + 0.001), *data[1:]]
                    with self.assertRaisesRegex(ValueError, "Nonconstant"):
                        list(image_table(changed))
                for r in data:
                    cue = int(r["cue"][:2]) if method == "rodin" else 1
                    fit = camera["colors"][str(cue)] if method == "rodin" else camera["color"]
                    self.assertEqual(fit["cue"], cue)
                    self.assertEqual(fit["gain_rgb"], [r[k] for k in photometry.CHANNELS])
                    self.assertTrue(fit["native"].endswith("_+0_+0.png"))
                    self.assertTrue((origin / "Media/images" / actor / method / "native" / fit["native"]).is_file())

    def test_no_landmark_fallback_score(self):
        result = landmark_errors(np.zeros((478, 2)), None)
        self.assertEqual(result, {"nme": None, "lids_error": None, "lips_error": None})

    def test_driven_against_static(self):
        ref = np.arange(2 * len(LANDMARKS)).reshape(-1, 2)
        pose = ref.copy()
        pose[-1, 1] += 7
        driven, still = movement_error(ref, pose, 2 * ref + 5, 2 * pose + 5)
        self.assertAlmostEqual(driven, 0)
        self.assertGreater(still, 0)
        self.assertAlmostEqual(movement_error(ref, pose, ref, ref)[0], still)
        self.assertAlmostEqual(movement_error(ref, pose, ref, 2 * ref - pose)[0], 2 * still)
        self.assertEqual(movement_error(ref, pose, None, ref), (None, None))

    def test_only_retire_obsolete_unmodified_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "Media/images/heartwing/manual"
            base.mkdir(parents=True)
            old = []
            for name in ("01-locked.png", "02-camera.png", "03-time.png", "my-study.png"):
                path = base / name
                path.write_bytes(b"before")
                old.append(dict(image=path.relative_to(root).as_posix(), sha256=sha(path)))
            (base / "03-time.png").write_bytes(b"revised")
            remove_obsolete_selections(root, old, [dict(method="manual", image=old[0]["image"], render="retained")])
            self.assertEqual(
                sorted(p.name for p in base.iterdir()), ["01-locked.png", "03-time.png", "my-study.png"]
            )

    def test_rgb_flash(self):
        black = np.zeros((80, 80, 3), np.uint8)
        mask = np.full((80, 80), 255, np.uint8)
        self.assertEqual(residual(black, black, mask)["mean"], 0)
        self.assertAlmostEqual(residual(black, black + 70, mask)["mean"], 70)

    def test_motion_guard_and_convergence(self):
        t = np.linspace(0, 1, 193)
        smooth = (t**3 * (10 - 15 * t + 6 * t * t))[:, None]
        still = np.zeros_like(smooth)
        step = (t >= 0.5).astype(float)[:, None]
        self.assertIsNone(jerk(still))
        self.assertIsNone(describe(still, 192)["ratio"])
        self.assertAlmostEqual(jerk(smooth), jerk(smooth * 10), places=6)
        self.assertAlmostEqual(describe(smooth, 192)["ratio"], 0.125, delta=0.005)
        self.assertEqual(describe(step, 192)["ratio"], 1)
        self.assertGreater(jerk(step), jerk(smooth) * 1000)

    def test_uv_anisotropy_flags_grazing_planar_projection(self):
        # Unit right triangle in XY plane -> conformal UV has anisotropy 1.0.
        verts = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
        uv = np.array([[0.1, 0.1], [0.6, 0.1], [0.1, 0.6]])
        tris = np.array([[0, 1, 2]])
        clean = uv_anisotropy(verts, uv, tris)
        self.assertAlmostEqual(clean["p95"], 1.0, places=5)
        self.assertEqual(clean["smear_pct"], 0.0)
        # Grazing 84-degree wall projected onto frontal X-Z plane -> ratio ~ 1 / cos(84 deg) ~ 9.6x.
        grazing = np.array([[0.0, 0.0, 0.0], [0.1, 0.995, 0.0], [0.0, 0.0, 1.0]])
        frontal_uv = np.array([[0.2, 0.2], [0.3, 0.2], [0.2, 1.2]])  # also OOB (> 1.0)
        sheared = uv_anisotropy(grazing, frontal_uv, tris)
        self.assertGreater(sheared["p95"], 9.0)
        self.assertEqual(sheared["smear_pct"], 100.0)
        self.assertEqual(sheared["oob_pct"], 100.0)

    def test_uv_surface_area_is_invariant_to_local_retessellation(self):
        def measure(n):
            # Same two patches, but split only the undistorted triangle into n pieces.
            t = np.linspace(0, 1, n + 1)
            patch = np.vstack(([0, 0], np.column_stack((1 - t, t))))
            xy = np.vstack((patch, [[2, 0], [2.2, 0], [2, .2]]))
            uv = np.vstack((.25 + .5 * patch, [[.05, .05], [.15, .05], [.05, .06]]))
            tris = [[0, k, k + 1] for k in range(1, n + 1)] + [[n + 2, n + 3, n + 4]]
            return uv_anisotropy(np.column_stack((xy, np.zeros(len(xy)))), uv, tris)

        coarse, fine = measure(1), measure(40)
        self.assertGreater(coarse["p95"], 9)
        self.assertLess(fine["p95"], 1.01)
        for sample in (coarse, fine):
            self.assertAlmostEqual(sample["area_p95"], 1, places=5)
            self.assertAlmostEqual(sample["area_smear_pct"], 100 * .04 / 1.04)

    def test_uv_area_follows_short_edge_filter(self):
        xyz = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [5e-10, 0, 0]]
        uv = [[0, 0], [1, 0], [0, 1], [0, 0]]
        # The second triangle clears the area floor, but its first edge cannot
        # form a stable tangent. The weights must match the one remaining face.
        stats = uv_anisotropy(xyz, uv, [[0, 1, 2], [0, 3, 2]])
        self.assertEqual(stats["count"], 1)
        self.assertEqual(stats["area_p95"], 1)
        self.assertEqual(stats["area_smear_pct"], 0)

    def test_collapsed_uv_cannot_hide_a_large_patch(self):
        xyz = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, -3, 0]])
        uv = np.array([[.1, .1], [.7, .1], [.1, .7], [.1, .1]])
        # The middle triangle has no 3D area. The last has zero UV area but
        # covers three quarters of the actual surface.
        stats = uv_anisotropy(xyz, uv, [[0, 1, 2], [0, 0, 1], [1, 0, 3]])
        self.assertEqual(stats["count"], 2)
        self.assertEqual(stats["area_p95"], 100)
        self.assertEqual(stats["area_smear_pct"], 75)
        for empty in ([], [[0, 0, 0]]):
            self.assertEqual(uv_anisotropy(xyz, uv, empty)["area_smear_pct"], 100)

    def test_packing_square_tiles_preserves_texel_stretch_but_not_out_of_bounds(self):
        xyz = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]])
        uv = np.array([[0.1, 0.1], [0.9, 0.1], [0.1, 0.9]])
        tri = [[0, 1, 2]]
        expected = uv_anisotropy(xyz, uv, tri)
        for size in [(4096, 2048), (1024, 2048)]:
            packed = uv * (min(size) / np.asarray(size))
            self.assertEqual(uv_anisotropy(xyz, packed, tri, texture_size=size), expected)
            self.assertAlmostEqual(uv_anisotropy(xyz, packed, tri)["p95"], 2.0)
            outside = uv_anisotropy(xyz, packed + (0.2, 0.2), tri, texture_size=size)
            self.assertEqual(outside["oob_pct"], 100.0)
            self.assertEqual(outside["smear_pct"], 100.0)
            self.assertEqual(outside["area_smear_pct"], 100.0)
        with self.assertRaises(ValueError):
            uv_anisotropy(xyz, uv, tri, texture_size=(0, 0))

    def test_triangle_stretch_and_relight_metrics(self):
        rest = np.array([[0.0, 0.0, 0.0], [0.01, 0.0, 0.0], [0.0, 0.0, 0.001]])
        torn = np.array([[0.0, 0.0, 0.0], [0.01, 0.0, 0.0], [0.0, 0.0, 0.10]])
        st = triangle_stretch(rest, torn, np.array([[0, 1, 2]]))
        self.assertAlmostEqual(st["p99"], 100.0, places=4)

        mask = np.ones((32, 32), dtype=bool)
        unlit = np.full((32, 32, 3), 130, dtype=np.uint8)
        m_unlit = relight_metrics(unlit, unlit, unlit, mask)
        self.assertAlmostEqual(m_unlit["dark_luma"], 130.0, places=3)
        self.assertAlmostEqual(m_unlit["relight_lr_rms"], 0.0, places=5)
        self.assertAlmostEqual(m_unlit["relight_lr_asym"], 0.0, places=5)

        dark = np.zeros((32, 32, 3), dtype=np.uint8)
        left = np.zeros((32, 32, 3), dtype=np.uint8)
        right = np.zeros((32, 32, 3), dtype=np.uint8)
        left[:, :16] = 200
        left[:, 16:] = 30
        right[:, :16] = 30
        right[:, 16:] = 200
        m_pbr = relight_metrics(dark, left, right, mask)
        self.assertEqual(m_pbr["dark_luma"], 0.0)
        self.assertAlmostEqual(m_pbr["relight_lr_rms"], 170.0, places=4)
        self.assertAlmostEqual(m_pbr["relight_lr_asym"], 170.0, places=4)

    def test_mouth_aperture_uses_the_render_not_motion_or_reference_pixels(self):
        view = dict(resolution=500, width_m=0.35, center_m=[0.0, -0.06, 1.74])
        points = {"78": [200, 350], "13": [254, 340], "14": [256, 370], "308": [300, 350]}
        np.testing.assert_allclose(mouth_box(points, view), [0.0035, 1.677, 1.656])
        for missing in ({"14": [250, 338]}, {"308": [260, 350]}):
            _, top, bottom = mouth_box(points | missing, view)
            self.assertEqual(top, bottom)
        with self.assertRaisesRegex(ValueError, "03 Laugh"):
            mouth_box(points | {"13": [np.nan, 340]}, view)

    def test_recess_rejects_holes_and_flat_scans_without_discarding_failed_rays(self):
        rim = np.full((2, 13), 0.90)
        depths = np.full((24, 32), 0.90)
        registered = np.zeros_like(depths, bool)
        layer = ~registered
        self.assertEqual(oral_metrics(rim, depths, registered, layer)["oral_cavity_pct"], 0)
        depths[:6] += 0.009
        depths[6:12] = 1.06  # inner surface of the back of the head
        depths[12:18] = np.inf
        result = oral_metrics(rim, depths, registered, layer)
        self.assertEqual(result["oral_samples"], 768)
        self.assertEqual(result["oral_cavity_pct"], 25)
        registered[-6:] = True
        result = oral_metrics(rim, depths, registered, ~registered)
        self.assertEqual(result["oral_registered_hits"], 192)
        self.assertEqual(result["oral_cavity_pct"], 50)

    def test_readiness_gates_separate_pbr_baked_tps_and_puppet(self):
        pbr_full = dict(
            head_depth_mm=235.0,
            back_frontface_pct=93.0,
            profile_frontface_pct=95.0,
            uv_area_p95=3.1,
            uv_area_smear_pct=2.7,
            oral_cavity_pct=84.0,
            mouth_stretch_p99=9.5,
            teeth_move_mm=22.0,
            eye_move_mm=6.2,
            dark_luma=7.6,
            relight_lr_rms=143.0,
            relight_lr_asym=127.0,
        )
        self.assertEqual(evaluate_gates(pbr_full)["verdict"], "5/5")
        limit = dict(pbr_full, uv_area_p95=3.5, uv_area_smear_pct=15.0)
        self.assertEqual(evaluate_gates(limit)["gate_uv"], 1)
        self.assertEqual(evaluate_gates(dict(limit, uv_area_p95=3.5001))["gate_uv"], 0)
        self.assertEqual(evaluate_gates(dict(limit, uv_area_smear_pct=15.01))["gate_uv"], 0)
        stale = dict(limit, uv_anisotropy_p95=1.0, uv_smear_pct=0.0)
        del stale["uv_area_p95"]
        with self.assertRaisesRegex(ValueError, "surface-weighted"):
            evaluate_gates(stale)
        self.assertEqual(evaluate_gates({**pbr_full, "eye_move_mm": 0})["gate_parts"], 0)
        baked = {**pbr_full, "dark_luma": 75.0, "relight_lr_rms": 12.0, "relight_lr_asym": 7.0}
        self.assertEqual(evaluate_gates(baked)["verdict"], "4/5")
        tps = {**baked, "uv_area_p95": 10.5, "uv_area_smear_pct": 18.0, "has_3d_hair": 0}
        self.assertEqual(evaluate_gates(tps)["verdict"], "3/5")
        puppet = dict(
            head_depth_mm=90.0,
            back_frontface_pct=0.0,
            profile_frontface_pct=50.0,
            uv_area_p95=5.0,
            uv_area_smear_pct=9.0,
            oral_cavity_pct=0.0,
            mouth_stretch_p99=150.0,
            teeth_move_mm=0.0,
            eye_move_mm=1.8,
            dark_luma=130.0,
            relight_lr_rms=0.0,
            relight_lr_asym=0.0,
        )
        res = evaluate_gates(puppet)
        self.assertEqual(res["gates_passed"], 0)
        self.assertEqual(res["verdict"], "0/5")

    def test_clay_storage_preserves_highlights_and_rejects_saturation(self):
        high = np.full((SIZE, SIZE), round(1.45 * BASIS_SCALE * 65535), np.uint16)
        self.assertAlmostEqual(decode_basis(high)[0, 0], 1.45, places=4)
        high[0, 0] = 65535
        with self.assertRaisesRegex(ValueError, "saturated"):
            decode_basis(high)
        peaks = {}
        for name, *_ in LIGHT_BASIS:
            pixels = cv2.imdecode(np.fromfile(STUDIO / f"{name}.png", np.uint8), cv2.IMREAD_UNCHANGED)
            peaks[name] = decode_basis(pixels).max()
        self.assertGreater(min(peaks[k] for k in ("left", "right", "top")), 1.0)

    def test_clay_lighting_estimator_recovers_ground_truth_weights(self):
        rng = np.random.default_rng(7)
        h, w = 32, 32
        basis = rng.uniform(0.06, 0.25, size=(len(LIGHT_BASIS), h, w))
        true_w = np.array([1.5, 0.2, 0.0, 0.15, 0.1])
        ref_luma = np.tensordot(true_w, basis, axes=(0, 0))
        mask = np.ones((h, w), dtype=np.uint8) * 255
        solved = estimate_clay_weights(basis, ref_luma, mask, skin_quantile=20.0)
        for (name, *_), expected in zip(LIGHT_BASIS, true_w, strict=True):
            self.assertAlmostEqual(solved[name], expected, places=3)

    def test_all_pairs_residual_catches_non_smile_discontinuity(self):
        from itertools import combinations

        probes = [
            "mouthSmileLeft",
            "mouthSmileRight",
            "eyeBlinkLeft",
            "eyeBlinkRight",
            "jawOpen",
            "browInnerUp",
        ]
        pairs = np.array(list(combinations(range(11), 2)))
        linear = np.linspace(0, 6, 193)
        traces = np.broadcast_to(linear[None, :, None, None], (55, 193, 6, 3)).copy()
        sample = dict(
            rate=192,
            pairs=pairs,
            probes=probes,
            supported=np.ones(52, bool),
            traces=traces,
            clip=np.zeros((288, 6, 3)),
        )
        self.assertLess(continuity(metrics(sample)[0])["residual_max_mm"], 1e-9)
        traces[-1, 90:, 3, 2] += 4
        peak = continuity(metrics(sample)[0])
        self.assertEqual(peak["residual_probe"], "eyeBlinkRight")
        self.assertEqual(peak["residual_pair"], "11 to 10")
        self.assertAlmostEqual(peak["residual_max_mm"], 2)
        # A single outlier can be outside P95. Repeat on several shared pairs.
        traces[:5, 40:, 5, 1] += 3
        self.assertAlmostEqual(continuity(metrics(sample)[0])["residual_p95_mm"], 1.5)
        pairs[1] = pairs[0]
        with self.assertRaisesRegex(ValueError, "55 cue pairs"):
            metrics(sample)

    def test_diagnostic_coverage_is_exact_even_if_both_views_are_empty(self):
        with tempfile.TemporaryDirectory() as path:
            dest = Path(path)
            expected = {("skye", "metahuman")}
            entry = dict(actor="skye", method="metahuman")
            for rows in ([], [entry, entry], [dict(entry, actor="heartwing")]):
                with self.assertRaisesRegex(ValueError, "diagnostic rows"):
                    check_diagnostics(dest, {"readiness": rows}, expected)
            self.assertEqual(check_diagnostics(dest, {"readiness": []}, {("heartwing", "rodin")}), [])
            (dest / "results").mkdir()
            (dest / "results/readiness.csv").write_text("method\\nmanual\\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "Unexpected table"):
                check_table(dest, "readiness", [])

    def test_committed_diagnostic_inputs_and_mask(self):
        import json

        from _internal.bench.diagnostics import replay
        from _internal.bench.protocol import ROOT

        dest = ROOT / "benchmark"
        folder = dest / "results/heartwing/manual"
        evidence = json.loads((folder / "readiness.json").read_text())
        with patch("_internal.bench.diagnostics.inputs", return_value={}):
            with self.assertRaisesRegex(ValueError, "Stale diagnostic"):
                replay(dest, "heartwing", "manual")
        with patch(
            "_internal.bench.diagnostics.sha",
            side_effect=lambda p: "" if p.name == "face-mask.png" else sha(p),
        ):
            with self.assertRaisesRegex(ValueError, "Changed diagnostic pixels"):
                replay(dest, "heartwing", "manual")
        with patch(
            "_internal.bench.diagnostics.sha",
            side_effect=lambda p: "" if p.name == "mouth-probe.png" else sha(p),
        ):
            with self.assertRaisesRegex(ValueError, "Changed 03 Laugh aperture"):
                replay(dest, "heartwing", "manual")
        self.assertEqual(
            evidence["geometry"]["eye_move_mm"], replay(dest, "heartwing", "manual")["eye_move_mm"]
        )

    def test_paper_summary_markdown_consolidates_five_axes(self):
        text = (ROOT / "benchmark/data.js").read_text(encoding="utf-8").strip()
        data = json.loads(text.removeprefix("const DATA = ").removesuffix(";"))
        md = tables_md(data)
        self.assertIn("## Paper summary", md)
        self.assertIn(
            "Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Ears PSNR ↑ (dB) | Contour ↓ (px) | "
            "Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Ears SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | Ears LPIPS ↓ | NME ↓ (%) | "
            "Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | Head Checks",
            md,
        )
        summary = md.split("## Heartwing")[0]
        for actor, count in (("Heartwing", 5), ("Skye", 1)):
            entry = next(line for line in summary.splitlines() if line.startswith(f"| {actor} · Rodin"))
            self.assertIn(f"Rodin scans (static, {count}/11)", entry)
            self.assertEqual([s.strip() for s in entry.strip("|").split("|")[15:]], [""] * 6)
        self.assertNotIn("metahuman", {row["method"] for row in data["scores"]})
        self.assertEqual(data["comparison"], roster.collect(data))
        for source in (data, data.get("comparison", {})):
            for row in source.get("summary", []):
                if row["split"] != "all11":
                    continue
                actor, method = row["actor"], row["method"]
                label = f"{actor.title()} · {data['names'][method]}"
                if method == "rodin":
                    label += f" (static, {row['count']}/11)"
                origin = data["comparison"]["actors"][actor]["reports"].get(method)
                if origin:
                    label = f"[{label}](../{origin}RESULTS.md#{actor})"
                self.assertIn(
                    f"| {label} | {row['psnr']:.2f} | {row['eyes_psnr']:.2f} | {row['mouth_psnr']:.2f} | {row['ears_psnr']:.2f} | {row['contour_px']:.2f} | "
                    f"{row['ssim']:.4f} | {row['eyes_ssim']:.4f} | {row['mouth_ssim']:.4f} | {row['ears_ssim']:.4f} | "
                    f"{row['lpips']:.4f} | {row['eyes_lpips']:.4f} | {row['mouth_lpips']:.4f} | {row['ears_lpips']:.4f} |",
                    summary,
                )
        self.assertEqual(md, (ROOT / "benchmark/RESULTS.md").read_text(encoding="utf-8"))
        face_only = dict(data, neck=[], comparison=dict(data["comparison"], neck=[]))
        self.assertNotIn("results/neck.csv", tables_md(face_only))

    def test_neck_summary_keeps_both_p95_values_for_partial_coverage(self):
        data = roster.load_report(ROOT / "benchmark")
        full = dict(actor="heartwing", method="manual", action="All", sectors=NECK_SECTORS,
                    skinned_p95_mm=3.25, rigid_p95_mm=17.75)
        partial = dict(full, sectors=NECK_SECTORS - 1)
        self.assertIn("| 3.25 (17.75) |", tables_md(dict(data, neck=[full])))
        self.assertIn(
            f"| 3.25 (17.75; [{partial['sectors']}/{NECK_SECTORS}](results/heartwing/manual/contact.csv)) |",
            tables_md(dict(data, neck=[partial])),
        )

    def test_admission_is_per_asset_and_rechecks_the_measurements(self):
        checks = roster.load_report(ROOT / "benchmark")["readiness"]
        passing = dict(checks[0], actor="heartwing", method="new-rig")
        failing = dict(passing, actor="skye", eye_move_mm=0)
        failing.update(evaluate_gates(failing))
        self.assertEqual(failing["gates_passed"], 4)
        self.assertEqual(roster.eligible([passing, failing]), {("heartwing", "new-rig")})
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            roster.eligible([dict(failing, gates_passed=5)])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            roster.eligible([passing, passing])

    def test_static_averages_only_use_available_scans(self):
        report = roster.view(roster.load_report(ROOT / "benchmark"))
        for actor, expected in (("heartwing", {1, 3, 5, 10, 11}), ("skye", {1})):
            paths = scan_paths(actor)
            self.assertEqual(set(paths), expected)
            self.assertTrue(all(actor in p.parts for p in paths.values()))
            scans = [r for r in report["scores"] if roster.key(r) == (actor, "rodin")]
            self.assertEqual([int(r["cue"][:2]) for r in scans], sorted(expected))
            self.assertTrue(all(r["frame"] is None for r in scans))
            splits = {r["split"]: r for r in image_table(scans)}
            self.assertNotIn("other6", splits)
            self.assertEqual(splits["all11"]["count"], len(expected))
            for key in ("psnr", "raw_psnr", "eyes_psnr", "contour_px", "ssim", "eyes_ssim", "lpips", "eyes_lpips",
                        "mouth_psnr", "mouth_ssim", "mouth_lpips", "ears_psnr", "ears_ssim", "ears_lpips", "ear_contour_px", "nme"):
                self.assertAlmostEqual(splits["all11"][key], np.mean([r[key] for r in scans]))
            if actor == "skye":
                self.assertNotIn("nonneutral10", splits)
                self.assertNotIn("all11", [r["split"] for r in image_table([dict(scans[0], mode="joint")])])
            else:
                self.assertEqual(splits["nonneutral10"]["count"], 4)
                self.assertEqual(splits["shared10"]["count"], 4)

    def test_webp_verification_reencodes_lossless_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.webp"
            source = np.random.default_rng(10).integers(0, 256, (48, 48, 3), dtype=np.uint8)
            write_preview(path, source)
            self.assertEqual(path.read_bytes()[8:12], b"WEBP")
            write_preview(path, source, verify=True)
            with self.assertRaisesRegex(ValueError, "Stale comparison"):
                write_preview(path, 255 - source, verify=True)
            with self.assertRaisesRegex(ValueError, "WebP preview"):
                write_preview(path.with_suffix(".png"), source)

    def test_humanoit_shares_public_plates_but_not_private_or_failed_fits(self):
        data = roster.load_report(HUMANOIT_ROOT)
        md = tables_md(data)
        for actor, info in data["actors"].items():
            self.assertTrue(info["shared_plates"])
            self.assertIn(f"](../../benchmark/Media/images/{actor}-comparison.webp)", md)
            self.assertIn(f"](Media/images/{actor}-calibration.webp)", md)
            self.assertFalse(list((HUMANOIT_ROOT / "Media/images").glob(f"{actor}-*comparison.*")))
        with (tempfile.TemporaryDirectory() as tmp,
              patch("_internal.bench.sheets.comparison_sheets") as plates,
              patch("_internal.bench.sheets.calibration_sheet"),
              patch("_internal.bench.sheets.brow_sheet"),
              patch.object(roster, "sha", return_value="same"),
              patch.object(roster, "eligible", return_value={("heartwing", "humanoit-3d")})):
            dest = Path(tmp)
            gallery = dest / "Media/images"
            gallery.mkdir(parents=True)
            for name in ("heartwing-comparison.webp", "skye-comparison.webp", "heartwing-custom-comparison.webp"):
                (gallery / name).touch()
            with patch.object(roster, "HUMANOIT_ROOT", dest):
                roster.experiment_plates(dest, data)
                self.assertEqual([c.args[1] for c in plates.call_args_list], ["skye"])
                self.assertIn("](Media/images/skye-comparison.webp)", tables_md(data))
                self.assertFalse((gallery / "heartwing-comparison.webp").exists())
                self.assertTrue((gallery / "heartwing-custom-comparison.webp").exists())
                self.assertTrue((gallery / "skye-comparison.webp").exists())
            plates.reset_mock()
            roster.experiment_plates(dest, data)
            self.assertEqual({c.args[1] for c in plates.call_args_list}, set(data["actors"]))

    def test_expression_sheets_follow_the_character_roster(self):
        folder = ROOT / "benchmark"
        data = roster.load_report(folder)
        report = roster.view(data)
        md = tables_md(data)
        self.assertEqual(len(report["cues"]), 11)
        for actor, group in report["actors"].items():
            self.assertNotIn("metahuman", DEFAULTS[actor])
            self.assertEqual(group["animated"].count("metahuman"), 1)
            self.assertEqual(group["animated"][0], "manual" if actor == "heartwing" else "metahuman")
            self.assertEqual("manual" in group["animated"], actor == "heartwing")
            for suffix, width in (("comparison", 304), ("eyes-comparison", 416),
                                  ("mouth-comparison", 288), ("ears-comparison", 290), ("contours-comparison", 316)):
                path = f"Media/images/{actor}-{suffix}.webp"
                self.assertIn(f"]({path})", md)
                image = cv2.imdecode(np.fromfile(folder / path, np.uint8), cv2.IMREAD_COLOR)
                self.assertEqual(group["methods"], [*group["animated"], "rodin"])
                self.assertEqual(image.shape[1], 24 + (width + 8) * (1 + len(group["methods"])))
                x = 16 + (width + 8) * len(group["methods"])
                step = (image.shape[0] - 74) // len(report["cues"])
                available = scan_paths(actor)
                for i, cue in enumerate(report["cues"]):
                    # Measure the image tile itself, not the anti-aliased title of the next row.
                    top = 96 + i * step
                    # Ignore codec ringing along the border of otherwise blank cells.
                    cell = image[top + 12 : top + step - 50, x + 12 : x + width - 12]
                    self.assertEqual(bool(np.ptp(cell, axis=(0, 1)).max() > 8), int(cue[:2]) in available, (actor, cue))

    def test_comparison_rejects_old_masks_on_matching_reference_poses(self):
        data = roster.load_report(ROOT / "benchmark")
        outdated = ROOT / "experiments/metahuman/Media/images/heartwing/ref/regions.png"
        with patch.object(roster, "sha", side_effect=lambda p: "old" if p == outdated else sha(p)):
            with self.assertRaisesRegex(ValueError, "Different regional PSNR masks"):
                roster.collect(data)

    def test_humanoit_tracks_use_only_their_neutral_source(self):
        self.assertEqual(suite(humanoit=True), ("humanoit", HUMANOIT, HUMANOIT_ROOT))
        with self.assertRaises(ValueError):
            suite(projected=True, humanoit=True)
        for actor in DEFAULTS:
            for method, expected in (
                ("humanoit-2d", [f"{actor}-v02-neutral-source.png"]),
                ("humanoit-3d", [scan_paths(actor)[1].name, "001_+0_+0.png"]),
            ):
                paths = source_paths(actor, method)
                self.assertTrue(all("local" not in p.relative_to(ROOT).parts for p in paths))
                self.assertEqual([p.name for p in paths if p.suffix in (".png", ".glb")], expected)
            raw = ROOT / f"inputs/{actor}/raw/expressions/{actor}-expressions-v02-frontal.png"
            original = cv2.imdecode(np.fromfile(raw, np.uint8), cv2.IMREAD_COLOR)
            source = source_paths(actor, "humanoit-2d")[0]
            portrait = cv2.imdecode(np.fromfile(source, np.uint8), cv2.IMREAD_COLOR)
            np.testing.assert_array_equal(portrait, original[110:506, 4:396], err_msg=actor)

    def test_readiness_cli_selects_only_the_requested_track(self):
        import check_readiness

        for flag, name, method in (
            ([], "benchmark", "manual"),
            (["--projected"], "projected", "tps"),
            (["--humanoit"], "humanoit", "humanoit-3d"),
        ):
            args = ["check_readiness.py", *flag, "--actor", "heartwing", "--method", method]
            with patch.object(sys, "argv", args), patch.object(check_readiness, "check_track") as check:
                check_readiness.main()
                check.assert_called_once_with(ROOT / "scratch" / f"{name}-v2" / "heartwing" / method, "blender", False)

    def test_humanoit_working_files_cannot_be_written_to_public_results(self):
        import benchmark
        import contextlib
        import io

        flags = ["benchmark.py", "run", "--humanoit", "--run-dir", str(HUMANOIT_ROOT / "renders")]
        with patch.object(sys, "argv", flags), contextlib.redirect_stderr(io.StringIO()) as output:
            with self.assertRaises(SystemExit):
                benchmark.main()
        self.assertIn("ignored local/ or scratch/", output.getvalue())

    def test_humanoit_scan_receipts_require_automatic_grooming(self):
        method = "humanoit-3d"
        for actor in HUMANOIT:
            folder = HUMANOIT_ROOT / "results" / actor / method
            origin = json.loads((folder / "origin.json").read_text(encoding="utf-8"))
            render = json.loads((folder / "render.json").read_text(encoding="utf-8"))
            check_humanoit(actor, method, origin, render["asset"])
            hair = origin["groom"]
            for mutation in (
                dict(inputs={}), dict(sha256="0" * 64), dict(recipe="stale"), dict(dimension="2d"),
                dict(groom={}), dict(groom=hair | {"kind": "bob"}), dict(groom=hair | {"edits": 1}),
                dict(groom=hair | {"recipe": "wrong"}), dict(groom=hair | {"vertices": 0}),
                dict(scan=origin["scan"] | {"autoSolve": False}),
                dict(groom=hair | {"mesh": hair["mesh"] | {"automaticPlacement": None}}),
                dict(groom=hair | {"mesh": hair["mesh"] | {"automaticPlacement": False},
                                   "fit": hair["fit"] | {"x": 3}}),
                dict(groom=hair | {"fit": hair["fit"] | {"parting": 1}}),
                dict(groom=hair | {"strands": 19_999}),
                dict(groom=hair | {"mesh": hair["mesh"] | {"triangles": 200_001}}),
            ):
                with self.assertRaises(ValueError):
                    check_humanoit(actor, method, origin | mutation, render["asset"])

    def test_portrait_receipt_rejects_manual_offsets_without_private_media(self):
        actor, method = "heartwing", portrait_scores.METHOD
        sample = HUMANOIT_ROOT / "results" / actor / "humanoit-3d" / "origin.json"
        origin = json.loads(sample.read_text(encoding="utf-8"))
        origin.pop("scan")
        origin["dimension"] = "2d"
        origin["inputs"] = {f.name: sha(f) for f in source_paths(actor, method) if f.suffix == ".png"}
        fit = dict(scale=100, height=100, depth=100, x=0, y=0, z=0, pitch=0, yaw=0,
                   parting=0, follow=False, comb=False, bangs=False)
        origin["groom"] = dict(kind="safe-hair", fit=fit, edits=0, strandOnly=True, strands=20_000,
                               vertices=30_000, input="0" * 64,
                               recipe=sha(HUMANOIT_ROOT / "hair-study/portrait.mjs"))
        check_humanoit(actor, method, origin, origin["sha256"])
        for key in ("x", "scale", "parting", "follow"):
            origin["groom"]["fit"] = fit | {key: 1}
            with self.assertRaisesRegex(ValueError, "Non-native"):
                check_humanoit(actor, method, origin, origin["sha256"])

    def test_portrait_hair_is_numbers_only_and_subject_to_the_same_gates(self):
        experiment = roster.load_report(HUMANOIT_ROOT)
        portrait_scores.review(HUMANOIT_ROOT, experiment, verify=True)
        numbers = experiment["numbers"]
        self.assertEqual(len(numbers["scores"]), 22)
        self.assertEqual(numbers, portrait_scores.measurements(numbers))
        sample = numbers["scores"][0]
        decorated = dict(sample, image="private.png", render="pose.png", pixels=[1, 2], geometry={"x": 1})
        self.assertEqual(portrait_scores.measurements(dict(numbers, scores=[decorated]))["scores"], [sample])

        main = roster.load_report(ROOT / "benchmark")
        eligible = roster.eligible(numbers["readiness"])
        report = roster.view(main)
        self.assertEqual({roster.key(r) for r in report.get("numbers", {}).get("readiness", [])}, eligible)
        for folder in (HUMANOIT_ROOT, ROOT / "benchmark"):
            for actor in HUMANOIT:
                self.assertFalse(any((folder / "Media/images" / actor / portrait_scores.METHOD).rglob("*")))
            visible = roster.view(roster.load_report(folder))
            page = (folder / "RESULTS.md").read_text(encoding="utf-8")
            for actor in HUMANOIT:
                self.assertNotIn(portrait_scores.METHOD, visible["actors"][actor]["methods"])
                label = f"{actor.title()} · Humanoit 2D (numbers only)"
                shown = folder == HUMANOIT_ROOT or (actor, portrait_scores.METHOD) in eligible
                self.assertEqual(label in page, shown)
                crop = source_paths(actor, portrait_scores.METHOD)[0]
                rel = crop.relative_to(ROOT).as_posix()
                self.assertEqual(f"]({visible['repo']}{rel})" in page, shown)
                if shown:
                    self.assertEqual(visible["portrait_inputs"][actor][rel], sha(crop))

    def test_published_projections_fail_uv_independently_of_lighting(self):
        checks = roster.load_report(EXPERIMENT)["readiness"]
        self.assertEqual({(r["actor"], r["method"]) for r in checks},
                         {(a, m) for a in ("heartwing", "skye") for m in ("tps", "proxy")})
        for row in checks:
            self.assertEqual(evaluate_gates(row)["gate_uv"], 0)
            self.assertGreater(row["uv_area_p95"], 3.5)

    def test_comparison_includes_every_passing_rig_and_its_images(self):
        folder = ROOT / "benchmark"
        data = roster.load_report(folder)
        report = roster.view(data)
        md = tables_md(data)
        passed = set()
        for source in [folder, *(ROOT / "experiments").iterdir()]:
            if not (source / "results/readiness.csv").exists():
                continue
            for row in roster.load_report(source)["readiness"]:
                if row["gates_passed"] == 5:
                    passed.add((row["actor"], row["method"]))
        self.assertEqual({(a, m) for a, g in report["actors"].items() for m in g["animated"]}, passed)
        self.assertEqual({roster.key(r) for r in report["readiness"]}, passed)
        for actor, method in passed:
            selected = [r for r in report["scores"] if roster.key(r) == (actor, method)]
            self.assertEqual([r["cue"] for r in selected], data["cues"])
            section = md.split(f"## {actor.title()}\n")[1].split("\n## ")[0]
            self.assertIn("| " + report["names"][method] + " |", section.split("### Selected frames")[1])
            for row in selected:
                self.assertIn(f"![{method}]({row['image']})", section)
                self.assertEqual(sha(folder / row["image"]), row["sha256"])
                self.assertEqual(sha(folder / row["render"]), row["render_sha256"])
        for actor, info in report["actors"].items():
            for clip in ("expressions", "release"):
                rel = f"Media/videos/{info['video_dir']}{actor}-{clip}.mp4"
                self.assertIn(f"]({rel})", md)
                self.assertTrue((folder / rel).is_file())
        roster.publish_tables(folder, data, verify=True)

    def test_experiments_show_all_three_psnr_values_in_the_first_table(self):
        for folder in (EXPERIMENT, HUMANOIT_ROOT, ROOT / "experiments/metahuman"):
            if not (folder / "data.js").exists():
                continue
            text = (folder / "data.js").read_text(encoding="utf-8").strip()
            data = json.loads(text.removeprefix("const DATA = ").removesuffix(";"))
            report = (folder / "RESULTS.md").read_text(encoding="utf-8")
            table = report[report.index("| Actor / Method"):].split("\n\n", 1)[0].replace("*", "")
            self.assertTrue(table.startswith("| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Ears PSNR ↑ (dB) | Contour ↓ (px) |"))
            self.assertNotIn("<summary>Regional PSNR", report)
            for source in (data, data["comparison"]):
                for row in source["summary"]:
                    if row["split"] != "all11":
                        continue
                    label = f"{row['actor'].title()} · {data['names'][row['method']]}"
                    if row["method"] == "rodin":
                        label += f" (static, {row['count']}/11)"
                    self.assertIn(
                        f"| {label} | {row['psnr']:.2f} | {row['eyes_psnr']:.2f} | {row['mouth_psnr']:.2f} | {row['ears_psnr']:.2f} | {row['contour_px']:.2f} | "
                        f"{row['ssim']:.4f} | {row['eyes_ssim']:.4f} | {row['mouth_ssim']:.4f} | {row['ears_ssim']:.4f} | "
                        f"{row['lpips']:.4f} | {row['eyes_lpips']:.4f} | {row['mouth_lpips']:.4f} | {row['ears_lpips']:.4f} |",
                        table,
                    )

    def test_auxiliary_tables_are_collapsed_and_comparisons_are_current(self):
        for folder in (ROOT / "benchmark", EXPERIMENT, HUMANOIT_ROOT):
            text = (folder / "data.js").read_text(encoding="utf-8").strip()
            data = json.loads(text.removeprefix("const DATA = ").removesuffix(";"))
            report = tables_md(data)
            self.assertEqual(report.count("<details>"), report.count("</details>"))
            visible = re.sub(r"<details>.*?</details>", "", report, flags=re.DOTALL)
            for label in ("Active probes", "Worst pair", "Teeth & eyes", "7-panel strip", "Regional PSNR"):
                self.assertNotIn(label, visible)
            if folder in (EXPERIMENT, HUMANOIT_ROOT):
                self.assertNotIn("Neck Slip", visible)
                self.assertNotIn("Selected frames", visible)
                self.assertEqual(visible.count("diagnostic strip]"), sum(len(g["animated"]) for g in data["actors"].values()))
                self.assertEqual(data["comparison"], main_comparison(data["actors"]))
                self.assertIn("*Heartwing · Manual v02*", visible)
                self.assertIn("*Skye · MetaHuman MH.6*", visible)
            else:
                self.assertIn("Selected frames", visible)
                self.assertIn("Contour ↓ (px)", visible)
                self.assertNotIn("TPS projection", visible)
            self.assertEqual(report, (folder / "RESULTS.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
