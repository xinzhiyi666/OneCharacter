"""Fast protocol checks. Run with python -m unittest discover -s tools/tests."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _internal.bench.audit import check_search
from _internal.bench.camera import LIMITS, CameraFit, compose, project, psnr
from _internal.bench.flicker import pairs, residual
from _internal.bench.lighting import LIGHT_BASIS, estimate_clay_weights
from _internal.bench.models import cached_model
from _internal.bench.motion import describe, jerk
from _internal.bench.protocol import FPS, MODELS, RADIUS, SIZE, VIEWS, candidates, controls, sha, targets
from _internal.bench.publish import remove_obsolete_selections
from _internal.bench.readiness import evaluate_gates, relight_metrics, triangle_stretch, uv_anisotropy
from _internal.bench.references import coefficients, oval
from _internal.bench.response import movement_error
from _internal.bench.scores import LANDMARKS, landmark_errors, ssim


class ProtocolTests(unittest.TestCase):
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
            remove_obsolete_selections(root, old, [dict(image=old[0]["image"], render="retained")])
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

    def test_readiness_gates_separate_pbr_baked_tps_and_puppet(self):
        pbr_full = dict(
            head_depth_mm=235.0,
            back_frontface_pct=93.0,
            profile_frontface_pct=95.0,
            uv_anisotropy_p95=3.1,
            uv_smear_pct=2.7,
            oral_cavity_pct=84.0,
            mouth_stretch_p99=9.5,
            teeth_move_mm=22.0,
            eye_move_mm=6.2,
            dark_luma=7.6,
            relight_lr_rms=143.0,
            relight_lr_asym=127.0,
            has_3d_hair=1,
        )
        self.assertEqual(evaluate_gates(pbr_full)["verdict"], "Pass (5/5)")
        self.assertEqual(evaluate_gates({**pbr_full, "has_3d_hair": 0})["verdict"], "Pass · head only (5/5)")
        baked = {**pbr_full, "dark_luma": 75.0, "relight_lr_rms": 12.0, "relight_lr_asym": 7.0}
        self.assertEqual(evaluate_gates(baked)["verdict"], "Baked-lit 3D (4/5)")
        tps = {**baked, "uv_anisotropy_p95": 10.5, "uv_smear_pct": 18.0, "has_3d_hair": 0}
        self.assertEqual(evaluate_gates(tps)["verdict"], "Fail (3/5)")
        puppet = dict(
            head_depth_mm=90.0,
            back_frontface_pct=0.0,
            profile_frontface_pct=50.0,
            uv_anisotropy_p95=5.0,
            uv_smear_pct=9.0,
            oral_cavity_pct=0.0,
            mouth_stretch_p99=150.0,
            teeth_move_mm=0.0,
            eye_move_mm=1.8,
            dark_luma=130.0,
            relight_lr_rms=0.0,
            relight_lr_asym=0.0,
            has_3d_hair=0,
        )
        res = evaluate_gates(puppet)
        self.assertEqual(res["gates_passed"], 0)
        self.assertEqual(res["verdict"], "Fail (0/5)")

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

    def test_paper_summary_markdown_consolidates_five_axes(self):
        import json

        from _internal.bench.markdown import tables_md
        from _internal.bench.protocol import ROOT

        text = (ROOT / "benchmark/data.js").read_text(encoding="utf-8").strip()
        data = json.loads(text.removeprefix("const DATA = ").removesuffix(";"))
        md = tables_md(data)
        self.assertIn("## Paper summary (5 orthogonal axes)", md)
        self.assertIn("PSNR ↑ (dB) | LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Jump ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | 3D Ready", md)
        self.assertEqual(md, (ROOT / "benchmark/RESULTS.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
