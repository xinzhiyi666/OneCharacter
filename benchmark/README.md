# OneCharacter benchmark v2

[Results and images](RESULTS.md) | [Offline viewer](index.html) | [Scores and cameras](results/comparison/scores.csv) | [Subset means](results/comparison/summary.csv) | [Expression response](results/comparison/response.csv) | [Continuity](results/comparison/temporal.csv) | [Head checks](results/comparison/readiness.csv) | [Neck](results/comparison/neck.csv)

**11-expression comparisons:** Heartwing [faces](Media/images/heartwing-comparison.png) / [eyes + brows](Media/images/heartwing-eyes-comparison.png) | Skye [faces](Media/images/skye-comparison.png) / [eyes + brows](Media/images/skye-eyes-comparison.png). The first column is the registered drawing. The remaining columns follow the animated rows in the table, omitting unavailable rigs. Each eye and brow crop uses the same window of the scored image, not another camera search. An asterisk marks missing tongue control. Both `publish` and `refresh` regenerate these sheets; `verify` checks their pixels against the selections.

This is a two-character development pilot. **Joint PSNR** is the one headline image score. It measures the best observed match within a bounded frame and camera search, not a blind prediction. The fixed-camera response, temporal, readiness, and neck checks measure different aspects of the same rig. A completely frozen mesh can be smooth without being expressive; a 2.5D projection can score high 2D PSNR while failing head diagnostics. No proposed method or generalization claim is included.

## Paper metric taxonomy (5 axes)

The summary shows both characters across **five axes**. Full-face and eye-region fidelity use the same PSNR-selected images.

**Which rigs enter the comparison?** Every published rig passing all five [head checks](results/comparison/readiness.csv) for a character enters that character's tables, pose gallery, motion clips and diagnostics. The [publisher](../tools/_internal/bench/roster.py) rechecks the measurements in the benchmark and `experiments/*/results/readiness.csv` independently per character. A pass says nothing about visual fidelity, tongue coverage or completeness of the neck ring. Static Rodin rows share the table and plates, but cover only the available stills. They are not animated methods and have no motion or head-check scores. The projected controls do not pass; see [their results](../experiments/projected-controls/RESULTS.md).

The [combined CSVs](results/comparison/) preserve the selected scores from each source. The [baseline CSVs](results/) and individual experiments remain independent. No cross-method averaging, rescoring or camera fitting occurs on refresh. The two synchronized comparison clips per actor use the published 24 fps review videos; the native front view is projected through the saved calibration when needed. Only the lossless source images are scored.

| # | Paper Axis | Primary Table Metric(s) | What It Measures |
| :-: | --- | --- | --- |
| 1 | **Identity & Appearance** | `PSNR ↑` (dB), `SSIM ↑` and `LPIPS ↓` for face and eyes + brows; `Contour ↓` (px), `NME ↓` (%) | Pixel, perceptual, outline and 29-point geometric fidelity over all 11 poses for rigs, available poses only for static scans |
| 2 | **Expression Response** | `Resp. Gain ↑` (dB), `ΔNME ↓` (%) | Whether driving the rig beats holding it frozen at neutral (9 shared non-neutral poses, fixed camera) |
| 3 | **Motion continuity** | 3D residual (mm), 2D flicker (peak RGB) | 95th percentile of 55 pair peaks, plus motion-compensated image change |
| 4 | **Neck Continuity** | `Neck Slip ↓` (`Skinned (Rigid)` mm) | P95 over 2,046 frames (27 motions) of per-frame P95 slip across observed sectors; rigid control in parentheses |
| 5 | **Head diagnostics** | Checks passed (k/5) | Head depth and orientation, UV, oral recess, independent part motion and response to light |

Open `index.html` locally with its sibling files, or read `RESULTS.md` on GitHub. No server or model installation is needed to browse. The viewer includes every selected PNG, per-pose masks, a synchronized 24 fps render and a slowed laugh release. The optional Landmarks overlay marks the 29 points used for geometric diagnostics, not the 478 pre-registration points that define the crop. It comes from the tracked results, never from live inference. The two frame pairs in the continuity details show the same driver threshold and that method's largest compensated image residual. Frame numbers are zero-based throughout. All character imagery is subject to the [study-only license](../LICENSE.md).

## Scope and inputs

| Track | Input and construction | Interpretation |
| --- | --- | --- |
| Manual v02 | [Hand-refined Heartwing rig](../baselines/face/heartwing-animation-v02.blend) | 52 controller properties. Head: Basis + 51 named keys + 21 corrective/auxiliary keys. Tongue is a separate driven object. This rig was developed with the reference sheet. |
| MetaHuman MH.6 | [Local UE 5.6 template transfer](../experiments/metahuman/README.md) onto each character's neutral bust. | [Independent measurements](../experiments/metahuman/RESULTS.md); both rigs pass 5/5. No editable Epic template is distributed. |
| Rodin scans | [Independent Rodin GLBs](../inputs/README.md): Heartwing 01, 03, 05, 10, 11; Skye 01 only. Converted at load time to zero-emission Principled PBR (`tools/_internal/pbr.py`). | Separate still references only. Each has its own geometry, frontal color fit and camera calibration, rendered in the same 2D-matched PBR studio as all animated tracks. Not a facial animation rig. |

Skye is a second development identity, not an unseen test subject. Her MH.6 fit uses the neutral illustration and neutral bust. Separate [Rodin 3D Modeling jobs](../inputs/README.md#skye-3d-modeling-and-assembly) supplied her body and hair. Review the assembled [front](Media/images/skye/assembly/assembled-front.png), [back](Media/images/skye/assembly/assembled-back.png), [face](Media/images/skye/assembly/assembled-face.png), [quarter](Media/images/skye/assembly/assembled-quarter.png) and [profile](Media/images/skye/assembly/assembled-profile.png) separately from the scored selections. These review images are not scored.

Each identity has an approved 1199 x 1312 sheet. The nine panels start at (400 x column, 109 + 400 x row), up to 400 square pixels, clipped at the sheet edge. Two more illustrations give 10 maximum tongue extension and 11 relaxed closed eyes. No private photograph is needed. See the [inventory](../inventory.csv).

Both MH.6 identities use the local UE 5.6 facial template fitted to the actor's bust, with rigid eye rotations, fitted oral components, corrective shapes and native AccuRIG bodies. [Registered topology](../inputs/controls/face/anatomy.json) and material slots identify the eye, tooth and tongue surfaces. Only the measured evidence is published. Each assembly is scored once in its originating report.

Use `shared10` to exclude tongue extension when comparing methods with different anatomy, `nonneutral10` to remove the reused neutral input, `source5` for the five explicit 3D donor poses, and `other6` for 02/04/06/07/08/09. The latter six are **not** an unseen test set. For Skye the split names identify the analogous expressions only. All-11 scores retain unsupported cases and flag them, rather than silently removing failures. Named controller coverage is not correctness.

## Face protocol

1. Detect each reference independently in image mode with [MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python). Scale isotropically so the outer eye corners span 144 px, center their midpoint at (192, 161.28) in a 384-square image. Keep the original roll. Rasterize the reference-only face oval and erode by 3 px. The same mask is used for every candidate. No predicted-mask intersection or background score.
2. Record the [detector categories](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/python/vision/face_landmarker.py) in `results/<actor>/ref/detected.csv`. Match by name, discard `_neutral`, subtract the neutral score per channel and clamp negatives to zero. [Apple's tongueOut](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation/tongueout) is **not** inferred: the explicit cue annotation is 1 for pose 10 only. `priors.csv` contains the resulting 52 inputs. Single-image estimates are not measured ARKit coefficients, ground-truth depth or new driving curves.
3. Drive all rigs with the identical [authored CSV](../inputs/controls/README.md). Within the matching cue, project the controls onto the previous-to-target segment. Only the target half is eligible. Minimize squared coefficient distance in the last three frames before full strength through the first full-strength frame. Search up to three frames on either side of that anchor (125 ms each way), still within the eligible segment. Include the actual peak. Neutral is a single sample. Identical controller vectors share a render. `first` is the reused render ID, not necessarily the selected frame.
4. Lock the head at rest. Render 512-square Cycles images with a per-actor **method-independent 2D-matched neutral studio**, Standard color transform, four samples, fixed seed and no motion blur. All animated masters and Rodin static scans use zero-emission Principled PBR (`tools/_internal/pbr.py`). Use a 0.35 m orthographic camera about (0, -0.06, 1.74) m. Real Blender views (yaw, pitch in degrees): (0,0), (-5,0), (+5,0), (0,-5), (0,+5). Do not tune the asset, change light colors, or relight individual methods to fit targets.
5. After lighting, calibrate **one global linear RGB gain triplet per asset** using the registered frontal render and reference face mask as described below. Freeze the gains before any camera or frame search.
6. Initialize the rig's frontal camera by the neutral eye corners. Refine in-plane offset, zoom and roll against neutral PSNR, then freeze this camera across the clip. For adaptive search use the exact orthographic in-plane similarity after each real 3D orbit. Center = (192,192), translation within 12 px per axis, relative zoom within 6%, roll within 3 degrees. Each bounded Powell proposal minimizes RGB MSE on every third pixel per axis (up to 120 evaluations); compare against the unchanged camera and rank using **all** mask pixels. These are best observed values in a bounded search, not guaranteed global optima. `calibration.json` in each method directory records the base matrix. The affine part is `getRotationMatrix2D(center, roll, 1+zoom)` plus (dx,dy), composed after that base.

**Lighting control.** [The lighting solver](../tools/_internal/bench/lighting.py) uses only each actor's registered 01 neutral crop and a shared procedural [clay proxy](../tools/_internal/bench/clay.py), not a candidate mesh. Blender renders five neutral-white lights separately (ambient, front, left, right and top) on a 0.50-linear diffuse ellipsoid with a fixed nose and sockets. The five 384 × 384 bases are recorded in 16-bit linear PNG at **one quarter of unit power**, then divided by 0.25 before fitting. A saturated or empty basis is rejected. Clay and reference frames share the same outer-canthus registration (144 px across, eye line at 42% of the frame). Raw anchor locations, file digests and weights are [tracked](../inputs/controls/lighting/). The fitter excludes the darkest 35% of oval pixels and low-coverage clay pixels, then fits non-negative weights bounded at 5 to the sRGB-encoded luminance. This estimates an approximate shared studio, not ground-truth illumination. For each actor the native rig and scan renders share these weights, the camera-visible gray background and the Blender color transform. The [calibration record](calibration.json) also records both 18% gray-card render checks.

Lighting and scoring start from the same reference oval. The brightness cutoff applies **only to the clay fit**; face PSNR scores the entire oval. The studio does not equalize the finished assets. [MetaHuman's material bake](../experiments/metahuman/materials.py) estimates an identity tint from the original 01 cheeks; [Rodin scans](../tools/_internal/bench/donors.py) retain their source material. The native renders therefore differ in both appearance and geometry.

**Post-light color calibration.** [The solver](../tools/_internal/bench/photometry.py) uses the frontal, zero-orbit render registered by its two outer eye corners, before PSNR camera refinement. Fit on **all** pixels of the corresponding 2D oval, including dark pixels. No model-side intersection or skin selection. The frontal PNG name and SHA-256, reference cue, mask count, initial transform and gains are recorded with the [camera parameters](results/). View the same-camera comparisons for [Heartwing](Media/images/heartwing-calibration.png) and [Skye](Media/images/skye-calibration.png).

- **Animated rigs and projected controls:** use 01 Neutral only. Freeze the triplet for every frame, view, fixed-camera comparison and synchronized playback. There is no expression-dependent or per-region correction.
- **Rodin stills:** one physical GLB per pose, each calibrated on its own drawing. Freeze that triplet across all five views. These per-target, in-sample fits are static references, not a held-out or multi-expression rig comparison. Do not average their gains.
- Decode each 8-bit sRGB channel to linear, multiply by a gain in [0.500, 2.000], clip, re-encode to sRGB and round to the nearest byte. Evaluate the 1,501 gains at 0.001 steps per channel with exact histogram-based masked squared error, breaking ties toward unity. Apply the same lookup table to the whole registered crop after bilinear sampling. No offset, channel mixing, local retouching or gamma fitting. This reduces global exposure and tint differences, not roughness, local shadow, geometric or reflectance errors.
- The no-correction controls in [scores.csv](results/comparison/scores.csv) use the same **selected frame, view and in-plane transform**, not an independently optimized raw camera. Compare `raw_psnr`, `raw_ssim`, `raw_lpips` and their `raw_eyes_*` counterparts with the balanced columns. `gain_r`, `gain_g` and `gain_b` are linear multipliers, not sRGB ratios. Candidate `unadjusted_psnr` instead means balanced PSNR before in-plane adjustment. Native renders, diagnostic light passes, source models and original asset videos are unchanged.

The historical Manual v02 score of 23.20 dB used a studio estimated on a candidate head. The current calibration removes that dependency without changing the PBR assets. Compare scores within a single studio and color protocol.

**One selection per pose.** For an animated track, `joint` selects the highest full-mask PSNR across the eligible frames and five real views with bounded in-plane fitting. A static `scan` has no timeline and searches only cameras. The all-11 headline is the arithmetic mean of eleven per-pose dB values, not an average over frames or a PSNR of pooled pixels. Rodin rows use only the intersection of the requested split and the available scans. `split` names the requested set, `count` is the number actually averaged. In the full table that is **5/11** for Heartwing and **1/11** for Skye (01 Neutral). An empty intersection has no score. Missing poses stay blank, never zero or a repeated neutral. The merged evidence has 33 animated selections and 6 stills.

**Image measurements.** Masked sRGB PSNR = 10 log10(255² / mean RGB squared error). Secondary diagnostics never influence selection. [SSIM](https://ece.uwaterloo.ca/~z70wang/research/ssim/) uses 11 x 11 Gaussian windows (sigma 1.5, population covariance) entirely inside the mask. [LPIPS](https://arxiv.org/abs/1801.03924) uses AlexNet v0.1 with outside-mask pixels set to 127 in both images. NME is mean error over 29 landmarks divided by the reference outer-eye distance. Lid and lip errors are absolute differences of normalized apertures. Failed detections are missing data.

**Local diagnostics.** [Regions](index.html) shows the shared reference mask for `eyes_psnr`, `eyes_ssim` and `eyes_lpips` and the two curves used for `contour_px`. Both reuse the full-face winner on the 384 px crop (reference outer-eye span 144 px). No local refit, frame selection or alignment. The summary averages per-expression values, not pooled pixels.

- **Eyes + brows (cyan):** on the illustration, fill the two 16-point eyelid loops and dilate by an 8 px radius disk, preserving the previous lid and lash support. Close each pair of five-point brow chains into a 10-point polygon and dilate by 4 px to allow for the brow edges without including a broad band of forehead. Compute one RGB MSE over the union, counting overlap only once, then convert to dB. Do not average separate eye and brow PSNRs. For regional SSIM and LPIPS use the same union inside the fixed, unscaled 208 x 92 eye plate (x = 88:296, y = 100:192). Reject masks extending outside the crop. SSIM requires complete windows; LPIPS uses the same gray fill as the face run. Compare LPIPS within a region, not across crop sizes. Earlier eye-only scores are not directly comparable.
- **Contour (gold dashed input, teal prediction):** [independently detect](../tools/_internal/bench/contours.py) the visible lower jaw of each registered image. Start at its own 21 Face Landmarker points from 454 through chin 152 to 234. Refine the open arc along its normals within ±14 px using local colour steps at 1, 2 and 4 px, smoothness and a weak seed prior. Low contrast favours the estimated face oval. Never close the curve across the cheeks.
- Average the nearest point-to-segment distances from 129 uniform arc samples to the other polyline, then average the two directions equally. **Lower is better**, in normalized image pixels. A detection failure is missing, never zero; see `detected` and `count` in the subset CSV. This replaces `contour_psnr`: skin inside the old 12 px reference strip can be identical on a much wider face. Do not compare px with historical dB.
- This is a visible **2D** boundary estimate, not a mesh or anatomical ground truth. Hair, ears, neck shadows and viewing angle can still affect it. Inspect all [Heartwing](Media/images/heartwing-contours-comparison.png) and [Skye](Media/images/skye-contours-comparison.png) overlays, including laughter, before interpreting close rankings.

The verifier rebuilds the [eye mask](../tools/_internal/bench/regions.py) from the reference plan, retraces each jaw from the lossless PNG and the per-image seeds in [landmarks.json](results/landmarks.json), and checks the polylines in `data.js`, both PSNR and SSIM regions, and the contour distance. LPIPS requires the separate model-backed scoring run. Imported rigs keep their own seeds and evidence in their experiment directories.

**Driven vs frozen.** For each rig, compare the fixed-camera render at the authored target to that same rig left in neutral, scoring both against each [non-neutral shared target](results/response-poses.csv) (02-09, 11). Positive gain means driving improves PSNR. Independently, subtract the 29 neutral landmark positions from each posed detection and divide by that image series' neutral eye span. Report the mean Euclidean error between the resulting displacement vectors and those of the drawings. The frozen comparator predicts zero displacement. This is a detector-based expression proxy, not measured 3D motion. No pose-specific realignment is performed. [Landmark coordinates](results/landmarks.json) are archived with the image hashes.

## Head diagnostics

The [fixed thresholds](../tools/_internal/bench/readiness.py) are pilot checks, not a proof of topology, material model, animation quality, or deployment suitability. The [projection experiments](../experiments/projected-controls/RESULTS.md) stay outside this leaderboard.

1. **Closure proxy:** at neutral, sampled depth ≥ 150 mm and outward-facing back and profile coverage ≥ 60%. This is not a watertightness test.
2. **UV:** the skin shader's active UV mapping must have P95 anisotropy ≤ 3.5 and ≤ 15% smeared or out-of-bounds area.
3. **Oral recess:** on the original frontal render at the authored 03 Laugh peak, use MediaPipe 13 and 14 for the upper and lower inner lip edges. Unproject them with the render's orthographic camera. Sample 32 × 24 positions across the central 36 mm between those edges; the median of 13 points 6 mm above and 13 points 8 mm below estimates the rim. The box must fit between landmarks 78 and 308. A closed or too narrow detected opening fails this pilot check with zero samples (red marker). Missing or invalid landmarks instead stop evaluation; the code never switches to a target drawing or a PSNR-selected camera. At least 25% must hit an annotated oral surface or sit ≥ 8 mm behind the rim. Background and hits behind the head origin count as misses, not deep cavities. Mouth-region triangle area stretch P99 must be ≤ 25×.
4. **Parts:** lower teeth P95 displacement ≥ 2 mm (jaw 0.2 → 1.0), and **both** ocular regions ≥ 3 mm (neutral → left-in and neutral → right-out, tested separately). The smaller eye response is used. Tongue displacement is reported separately at jaw 0.36. Use head-local displacement, scaled to mm, on the same visible components. The [versioned annotations](../inputs/controls/face/anatomy.json) specify zero-based, half-open vertex ranges on the component topology. Manual v02 uses neutral 5 mm iris patches on its fused sculpt, not independent eyeballs, and rest-coordinate fingerprints for separate oral meshes. The depth sheet has no separate parts. Unknown annotated topologies fail validation.
5. **Light response:** alpha-aware neutral skin mask, no light and two individual area lights, zero bounces. Dark luma ≤ 25, left/right RMS ≥ 25 and signed asymmetry ≥ 20. This tests direct light response, not whether textures are physically correct.

The [mouth probe](Media/images/heartwing/manual/mouth-probe.png) pairs the unwarped frontal peak with the close-up. Cyan marks the aperture and yellow the rim rows. Cycles depth, object and material passes ignore surfaces below 0.5 alpha. The earlier estimate based on moving lower-jaw vertices placed the Manual v02 box on the lower lip and missed the upper teeth. The corrected probe sees depth on the scan, **not** the separate dental meshes. The parts check measures mesh displacement in isolation. As a separate visibility diagnostic, we also increase `jawOpen` by 0.25 or set `tongueOut` to 1 at peak laugh and record the median absolute depth change on common visible samples. No tongue control means no measurement. Neither perturbation adds a gate.

Each animated track includes a seven-panel lossless strip, a mouth probe, a face mask and a JSON record of geometry, Blender version, inputs and hashes. `run` collects these. To refresh just these panels, run `python tools/check_readiness.py --optix` with the same run directory, suite and device, then publish again. This command does not patch the archived report. Static scans have no such row.

## Continuity and neck

- Test the 52 isolated peaks against rest (0.05 mm minimum response). For tongue, also compare the same 0.36 jaw opening with and without extension. A hidden closed-mouth tongue does not imply a missing controller. The manual mesh moves about 28.73 mm when opened.
- Select six probes from neutral vertices within 4 mm of maximum displacement under the two smile keys, two blink keys, jaw opening and inner brow raise. Measure their actual evaluated centroids in mm. These are **proxies**, not identical anatomical points between meshes. The 11 poses give 55 unordered transitions for memoryless rigs. Run one second each with fraction `10t³ - 15t⁴ + 6t⁵`, sampled at 192 Hz including endpoints. Use every eighth sample for 24 Hz.
- Count active patches (endpoint distance at least 0.5 mm) and list coverage. For aggregate jerk and peak-step ratio, compare the intersection of active supported probe/transition pairs within the identity, excluding transitions involving tongue. Do not compare different intersections as the same sample. [Dimensionless jerk](https://pmc.ncbi.nlm.nih.gov/articles/PMC3470860/) here is the discrete diagnostic `N⁵ sum(||Δ³p||²) / ||p[N]-p[0]||²` for N intervals. Use 24 Hz for reporting; the third difference at 192 Hz is very sensitive to floating-point error. Smaller is smoother, not necessarily more expressive.
- **Headline 3D residual:** for each of 55 unordered pairs take the maximum of `||p[t] - (p[t-1] + p[t+1])/2||` in mm over all six probes and the 191 interior samples at 192 Hz. Report P95 of those 55 maxima, the worst pair/probe/sample, and the 45-pair subset excluding pose 10. This measures local departure from linear motion, including smooth curvature, not just discontinuities. Static areas can score zero; inspect the supported pairs and active probes with it. The former **3D Jump** score (`epsilon_mm` in [the motion table](results/comparison/temporal.csv)) tests only the left smile probe at one laugh threshold. It remains a diagnostic, not a measure of all transitions.
- Check peak-step convergence at 24/48/96/192 Hz. A smooth path tends to a 192:24 ratio near 1/8. The manual laugh-release stress case also evaluates the two sides of `(2/3 ± 0.00001) * laugh`. A separate in-memory ablation mutes just `Corrective | continuous Agentic laugh relief` for this probe. See [the samples](results/heartwing/manual/laugh-release.csv). It does not affect any image score, video or source Blend.
- Each animated method includes `geometry.npz` with world-space probe centroids in millimeters: `traces[55,193,6,3]` and the actual controlled `clip[288,6,3]`. Entries in `pairs` are zero-based (end pose, start pose). The `probes` array gives the six names. Load with `numpy.load(path, allow_pickle=False)`. Verification recomputes per-transition and clip metrics from these coordinates before checking aggregate tables.
- Render residuals: use the locked camera and neutral mask for the entire 288-frame clip. Skip the 183 held pairs, leaving 104 moving pairs. Warp the next RGB image to the previous one with Farneback flow; exclude out-of-frame coordinates and forward/backward inconsistencies above one pixel. Report mean absolute RGB residual (0-255), temporal P95, peak frame and retained area. Flow can hide motion or fail at an opening mouth. It cannot certify smoothness by itself.
- The [archived MP4 diagnostic](results/archived.csv) decodes `baselines/face/expression-review.mp4` separately. This manual review uses the shared 288-frame control curve (104 moving pairs), but differs in lighting and framing. The MH.6 report checks decoded front views against lossless renders and verifies the [default outputs](../outputs/) by hash.
- Neck test (optional): 27 actions, 2,046 frames per assembly. In each of 72 azimuth sectors pair the closest rest vertices between head and torso in the neck band. Compare the animated pair vector against the rest vector rotated with the head. Use the same band for all rigs: 1,570–1,640 mm above the ground, radius 28–100 mm around (0, 15) mm. For each frame take P95 over the sectors with a rest pair, then take P95 over all frames. Use this same rule for the skinned head and the rigid control, which applies the head transform to the same rest head vertices. The table shows `skinned (rigid; observed/72)`, omitting the count for a full ring. Skye's [MetaHuman](../experiments/metahuman/results/skye/metahuman/contact.csv) has 62 observed sectors. Do not fill missing sectors with zeros or directly rank measurements taken on different sectors. The CSV also reports positive increases in pair length. Inspect initial distances in `contact.csv`. Both `MetaHuman MH.6` and `Manual v02` share Heartwing's current AccuRIG skeleton (`inputs/heartwing/intermediate/accurig/heartwing-accurig-body.blend`), the same 4-bone neck weight chain (`CC_Base_Spine02`, `CC_Base_NeckTwist01`, `CC_Base_NeckTwist02`, `CC_Base_Head`), and the same 27 retargeted Mixamo Actions, while each keeps its own trimmed torso/neck geometry. This is a proxy for attachment, **not** a signed collision test or proof of a welded boundary.

## Reproduction

### Review without downloading weights

After Git LFS checkout, open `index.html` directly. The HTML, PNGs, videos, tables, camera settings and landmark detections are versioned. Neither a server nor a neural network is needed to browse. To verify the published data from the repository root with Python 3.12:

```sh
python -m pip install numpy==2.5.5 scipy==1.18.1 opencv-contrib-python==5.1.0.95 scikit-image==0.26.0
python tools/benchmark.py verify
python experiments/metahuman/run.py verify
python tools/benchmark.py verify --projected
```

The verifier checks source hashes and regenerates the crops and masks from [Heartwing's](results/heartwing/ref/plan.json) and [Skye's](results/skye/ref/plan.json) archived 478-point coordinates in registered pixels. It replays the mapping from detector scores to control priors, checks every winning frame/view against the proposals, projects the native PNGs, recomputes PSNR and SSIM, and checks the 29-point errors and response from [normalized-image landmarks](results/landmarks.json). It refits the tracked clay passes and the RGB gains for every asset, checks the registered raw and balanced pixels, checks the recorded geometry traces, summaries, Markdown and playback, and replays all light-response measurements and diagnostic gates from the strips, masks and geometry records. It cannot remeasure the mesh without Blender. It does **not** rerun inference, regenerate unselected renders or independently recompute LPIPS. No `local/` files, Blender installation or source motions are needed.

### Refresh the comparison

Publishing a canonical report refreshes the main comparison. Scratch runs never change it. After adding or replacing an experiment, run this from the repository root to rebuild the views and verify the result without Blender or Unreal Engine:

```sh
python tools/benchmark.py refresh --ffmpeg ffmpeg
```

Use an OC report in `experiments/<name>/`: the normal `data.js`, measurement tables, identical reference plans and color protocol, selected and native PNGs (including the raw frontal calibration frame), head evidence and review clips. Use a unique method ID per character. Reference rows imported by an experiment are not candidates. The viewer uses only the published studies; each experimental row links to its own measurements. The verifier checks the combined CSVs, image hashes and each video column against its source. To replay the full MetaHuman-specific checks separately, run `python experiments/metahuman/run.py verify`.

### Run from the prepared inputs

Tested with Windows, Python 3.12.14, Blender 5.2.0 LTS, a GeForce RTX 4090 Laptop GPU and FFmpeg 9.0.2. See [setup and LFS](../README.md#reproduce-previews). Run from the repository root with your virtual environment activated.

```sh
python -m pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r tools/benchmark-requirements.txt
python tools/benchmark.py models
python -m unittest discover -s tools/tests
```

The following Blender check needs the [locally built neutral masters](../README.md#build-the-neutral-character) **and** their preparation cache. Build both characters before running it.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/tests/blender_regression.py
```

The Blender regression test renames scene objects and materials, misroutes gaze to the jaw, suppresses one eye, changes a material partition and checks that both neutral builds and Skye’s rear input reproduce the archived assets. It uses a temporary directory and never saves over a master.

The tracked [model manifest](../tools/benchmark-models.json) pins both URLs, full SHA-256 digests and cache paths under ignored `local/`. The optional `models` command downloads and verifies these first, so the actual run can be offline. Otherwise each model is fetched on first use. A wrong digest is an error. To use an offline machine, provision the same two files under the cache paths in the manifest. Never commit the cache. All inference is local.

| Cached file | Purpose |
| --- | --- |
| `local/face_landmarker.task` | MediaPipe float16 v1. Landmarks, expression priors, neutral framing and diagnostic measurements. |
| `local/torch/checkpoints/alexnet-owt-7be5be79.pth` | Torchvision AlexNet backbone for LPIPS only. The LPIPS calibration comes with its pinned Python package. |

The main run prepares both identities' reference sets, the manual rig and all available static scans for both characters. It renders the Heartwing MH.6 neutral once for correspondence, so build that local master first. The [MH.6 experiment](../experiments/metahuman/README.md#reproduce) runs the actual MH.6 measurements for both identities; its independently verified rows join the main comparison on publication. For just the Skye neutral scan use `python tools/benchmark.py run --actor skye --method rodin`; for her animated rig use the MH.6 command with `--actor skye`.

For body tests [restore licensed motions](../README.md#restore-and-render-body-motion) into `local/<actor>-accurig-body.blend` for the MH.6 runs and `local/heartwing-27-accurig.blend` (`--target baseline`) for the native Manual run. Without them leave out `--neck` on the main run and use `--face-only` for a scratch MH.6 report. Omit `--optix` for CPU. Adjust `--blender` and `--ffmpeg` if necessary.

```sh
python tools/benchmark.py run --optix --neck
python tools/benchmark.py publish
python tools/benchmark.py verify
```

The tracked studio is sufficient. To regenerate the physical basis and solve from scratch, run `python tools/benchmark.py lighting --blender blender` **before** rendering. The default work area is `scratch/benchmark-v2`. Publishing the main report also calibrates both gray cards and the two neutral guide views; `calibrate` can explicitly refresh them separately. Rebuild the [separate projected experiment](../experiments/projected-controls/README.md) only after the main calibration and neutral crops are current.

Use a new `--run-dir` after changing the rig, renderer, physical lights or reference inputs. Existing frames in a run are a resumable cache. For scoring-only changes, `run --rescore` reuses native renders and geometry, then refits gains, cameras and selections. The [calibration record](calibration.json) stores the gray-card check and eye framing for the neutral [Heartwing template](Media/images/calibration/metahuman.png) and [scan](Media/images/calibration/rodin.png). Each track has its own camera calibration. Use a separate destination to avoid replacing the published report, for example:

```sh
python tools/benchmark.py run --actor heartwing --method manual --run-dir scratch/pilot --optix
python tools/benchmark.py publish --run-dir scratch/pilot --dest scratch/report
python tools/benchmark.py verify --dest scratch/report
```

## Reading the evidence

The offline audit reuses the archived native images and verifies the selected pixels exactly. A new GPU render is a different experiment: small pixel differences can change the winning bounded optimizer path or break a near-tie between frames. Compare aggregate scores and per-pose picks, not Blender file bytes or the identity of every winning camera.

`results/comparison/scores.csv` links each selected 384 px PNG and its native 512 px Blender frame to the method, search settings, file hashes and metrics. Identical source frames share a native PNG. `results/<actor>/<method>/candidates.csv` records each frame/view proposal, its best bounded transform and unadjusted score. The private cache retains unselected intermediate renders; it is not required to audit published PSNR. The synchronized videos are for viewing, never inputs to still-image scoring.

Do not estimate population confidence from frames of one actor. For a confirmatory study, freeze unseen identities and controls, add a strong independent full-rig baseline, independent judgments of expression and identity, and explicit geometry/occlusion tests. Report uncertainty by identity rather than treating views, frames or landmarks as independent people.
