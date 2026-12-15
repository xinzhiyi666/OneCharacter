# OneCharacter benchmark v2

[Results and images](RESULTS.md) | [Offline viewer](index.html) | [Scores and cameras](results/scores.csv) | [Subset means](results/summary.csv) | [Expression response](results/response.csv) | [Continuity](results/temporal.csv) | [Head checks](results/readiness.csv) | [Neck](results/neck.csv)

This archived pilot contains the independent Heartwing tracks. **Joint PSNR** is the one headline image score. It measures the best observed match within a bounded frame and camera search, not a blind prediction. The fixed-camera response, temporal, readiness, and neck checks measure different aspects of the same rig. A completely frozen mesh can be smooth without being expressive; a 2.5D projection can score high 2D PSNR while failing head diagnostics. No proposed method or generalization claim is included.

## Paper metric taxonomy (5 axes)

The default report shows one table with **five axes and nine measures**. Supporting diagnostics are folded below it and archived under `results/`.

| # | Paper Axis | Primary Table Metric(s) | What It Measures |
| :-: | --- | --- | --- |
| 1 | **Identity & Appearance** | `PSNR ↑` (dB), `LPIPS ↓`, `NME ↓` (%) | Pixel, perceptual, and 29-point geometric fidelity over all 11 poses (`source5` for static scans) |
| 2 | **Expression Response** | `Resp. Gain ↑` (dB), `ΔNME ↓` (%) | Whether driving the rig beats holding it frozen at neutral (9 shared non-neutral poses, fixed camera) |
| 3 | **Motion continuity** | 3D residual (mm), 2D flicker (peak RGB) | 95th percentile of 55 pair peaks, plus motion-compensated image change |
| 4 | **Neck Continuity** | `Neck Slip ↓` (`Skinned (Rigid)` mm) | P95 head-torso slip across 27 body motions (2,046 frames) relative to each rig's rigid control |
| 5 | **Head diagnostics** | Checks passed (k/5) | Head depth and orientation, UV, oral recess, independent part motion and response to light |

Open `index.html` locally with its sibling files, or read `RESULTS.md` on GitHub. No server or model installation is needed to browse. The viewer includes every selected PNG, per-pose masks, a synchronized 24 fps render and a slowed laugh release. The optional Landmarks overlay marks the 29 points used for geometric diagnostics, not the 478 pre-registration points that define the crop. It comes from the tracked results, never from live inference. The two frame pairs in the continuity details show the same driver threshold and that method's largest compensated image residual. Frame numbers are zero-based throughout. All character imagery is subject to the [study-only license](../LICENSE.md).

## Scope and inputs

| Track | Input and construction | Interpretation |
| --- | --- | --- |
| Manual v02 | [Hand-refined Heartwing rig](../baselines/face/heartwing-animation-v02.blend) | 52 controller properties. Head: Basis + 51 named keys + 21 corrective/auxiliary keys. Tongue is a separate driven object. This rig was developed with the reference sheet. |
| Rodin scans | [Five independent Heartwing Rodin GLBs](../inputs/README.md), each made for its own target: 01, 03, 05, 10, 11, converted at load time to zero-emission Principled PBR (`tools/_internal/pbr.py`). | Separate still references only. Each has its own geometry and camera calibration, rendered in the same 2D-matched PBR studio as all animated tracks. Not a facial animation rig. |


Each identity has an approved 1199 x 1312 sheet. The nine panels start at (400 x column, 109 + 400 x row), up to 400 square pixels, clipped at the sheet edge. Two more illustrations give 10 maximum tongue extension and 11 relaxed closed eyes. No private photograph is needed. See the [inventory](../inventory.csv).


Use `shared10` to exclude the tongue pose, `nonneutral10` to remove the reused neutral input, `source5` for the five explicit 3D donor poses, and `other6` for 02/04/06/07/08/09. The latter six are **not** an unseen test set. For Skye the split names identify the analogous expressions only. All-11 scores retain unsupported cases and flag them, rather than silently removing failures. Named controller coverage is not correctness.

## Face protocol

1. Detect each reference independently in image mode with [MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python). Scale isotropically so the outer eye corners span 144 px, center their midpoint at (192, 161.28) in a 384-square image. Keep the original roll. Rasterize the reference-only face oval and erode by 3 px. The same mask is used for every candidate. No predicted-mask intersection or background score.
2. Record the [detector categories](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/python/vision/face_landmarker.py) in `results/<actor>/ref/detected.csv`. Match by name, discard `_neutral`, subtract the neutral score per channel and clamp negatives to zero. [Apple's tongueOut](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation/tongueout) is **not** inferred: the explicit cue annotation is 1 for pose 10 only. `priors.csv` contains the resulting 52 inputs. Single-image estimates are not measured ARKit coefficients, ground-truth depth or new driving curves.
3. Drive all rigs with the identical [authored CSV](../inputs/controls/README.md). Within the matching cue, project the controls onto the previous-to-target segment. Only the target half is eligible. Minimize squared coefficient distance in the last three frames before full strength through the first full-strength frame. Search up to three frames on either side of that anchor (125 ms each way), still within the eligible segment. Include the actual peak. Neutral is a single sample. Identical controller vectors share a render. `first` is the reused render ID, not necessarily the selected frame.
4. Lock the head at rest. Render 512-square Cycles images with a per-actor **method-independent 2D-matched neutral studio**, Standard color transform, four samples, fixed seed and no motion blur. All animated masters and Rodin static scans use zero-emission Principled PBR (`tools/_internal/pbr.py`). Use a 0.35 m orthographic camera about (0, -0.06, 1.74) m. Real Blender views (yaw, pitch in degrees): (0,0), (-5,0), (+5,0), (0,-5), (0,+5). Do not tune shape, albedo, RGB light tint, or per-pose exposure to fit targets.
5. Initialize the frontal camera by the neutral eye corners. Refine in-plane offset, zoom and roll against neutral PSNR, then freeze this camera across the clip. For adaptive search use the exact orthographic in-plane similarity after each real 3D orbit. Center = (192,192), translation within 12 px per axis, relative zoom within 6%, roll within 3 degrees. Each bounded Powell proposal minimizes RGB MSE on every third pixel per axis (up to 120 evaluations); compare against the unchanged camera and rank using **all** mask pixels. These are best observed values in a bounded search, not guaranteed global optima. `calibration.json` in each method directory records the base matrix. The affine part is `getRotationMatrix2D(center, roll, 1+zoom)` plus (dx,dy), composed after that base.

**Lighting control.** [The lighting solver](../tools/_internal/bench/lighting.py) uses only each actor's registered 01 neutral crop and a shared procedural [clay proxy](../tools/_internal/bench/clay.py), not a candidate mesh. Blender renders five neutral-white lights separately (ambient, front, left, right and top) on a 0.50-linear diffuse ellipsoid with a fixed nose and sockets. The five 384 × 384 bases are recorded in 16-bit linear PNG at **one quarter of unit power**, then divided by 0.25 before fitting. A saturated or empty basis is rejected. Clay and reference frames share the same outer-canthus registration (144 px across, eye line at 42% of the frame). Raw anchor locations, file digests and weights are [tracked](../inputs/controls/lighting/). The fitter excludes the darkest 35% of oval pixels and low-coverage clay pixels, then fits non-negative weights bounded at 5 to the sRGB-encoded luminance. This estimates an approximate shared studio, not ground-truth illumination. Each actor's rig and scan renders share its weights, camera-visible gray background and color transform. The [calibration record](calibration.json) also records both 18% gray-card render checks.

The historical Manual v02 score of 23.20 dB used a studio estimated on a candidate head. The current calibration removes that dependency without changing the PBR assets. Compare scores within a single studio, not across lighting protocols.

**One selection per pose.** For an animated track, `joint` selects the highest full-mask PSNR across the eligible frames and five real views with bounded in-plane fitting. A static `scan` has no timeline and searches only cameras. The all-11 headline is the arithmetic mean of eleven per-pose dB values, not an average over frames or a PSNR of pooled pixels. Scans have a separate five-image average. There are 55 animated selections and 5 still references in the published run.

**Image measurements.** Masked sRGB PSNR = 10 log10(255² / mean RGB squared error). Secondary diagnostics never influence selection. SSIM uses 11 x 11 Gaussian windows (sigma 1.5, population covariance) entirely inside the mask. [LPIPS](https://arxiv.org/abs/1801.03924) uses AlexNet v0.1 with outside-mask pixels set to 127 in both images. NME is mean error over 29 landmarks divided by the reference outer-eye distance. Lid and lip errors are absolute differences of normalized apertures. Failed detections are missing data.

**Driven vs frozen.** For each rig, compare the fixed-camera render at the authored target to that same rig left in neutral, scoring both against each [non-neutral shared target](results/response-poses.csv) (02-09, 11). Positive gain means driving improves PSNR. Independently, subtract the 29 neutral landmark positions from each posed detection and divide by that image series' neutral eye span. Report the mean Euclidean error between the resulting displacement vectors and those of the drawings. The frozen comparator predicts zero displacement. This is a detector-based expression proxy, not measured 3D motion. No pose-specific realignment is performed. [Landmark coordinates](results/landmarks.json) are archived with the image hashes.

## Head diagnostics

The [fixed thresholds](../tools/_internal/bench/readiness.py) are pilot checks, not a proof of topology, material model, animation quality, or deployment suitability. A head-only track can pass all five. The [projection experiments](../experiments/projected-controls/README.md) stay outside this leaderboard.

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
- **Headline 3D residual:** for each of 55 unordered pairs take the maximum of `||p[t] - (p[t-1] + p[t+1])/2||` in mm over all six probes and the 191 interior samples at 192 Hz. Report P95 of those 55 maxima, the worst pair/probe/sample, and the 45-pair subset excluding pose 10. This measures local departure from linear motion, including smooth curvature, not just discontinuities. Static areas can score zero; inspect the supported pairs and active probes with it. The laugh test below is a separate, targeted diagnostic.
- Check peak-step convergence at 24/48/96/192 Hz. A smooth path tends to a 192:24 ratio near 1/8. The manual laugh-release stress case also evaluates the two sides of `(2/3 ± 0.00001) * laugh`. A separate in-memory ablation mutes just `Corrective | continuous Agentic laugh relief` for this probe. See [the samples](results/heartwing/manual/laugh-release.csv). It does not affect any image score, video or source Blend.
- Each animated method includes `geometry.npz` with world-space probe centroids in millimeters: `traces[55,193,6,3]` and the actual controlled `clip[288,6,3]`. Entries in `pairs` are zero-based (end pose, start pose). The `probes` array gives the six names. Load with `numpy.load(path, allow_pickle=False)`. Verification recomputes per-transition and clip metrics from these coordinates before checking aggregate tables.
- Render residuals: use the locked camera and neutral mask for the entire 288-frame clip. Skip the 183 held pairs, leaving 104 moving pairs. Warp the next RGB image to the previous one with Farneback flow; exclude out-of-frame coordinates and forward/backward inconsistencies above one pixel. Report mean absolute RGB residual (0-255), temporal P95, peak frame and retained area. Flow can hide motion or fail at an opening mouth. It cannot certify smoothness by itself.
- The [archived video diagnostic](results/archived.csv) uses the separate Manual review.

## Reproduction

### Review without downloading weights

After Git LFS checkout, open `index.html` directly. The HTML, PNGs, videos, tables, camera settings and landmark detections are versioned. Neither a server nor a neural network is needed to browse. To verify the published data from the repository root with Python 3.12:

```sh
python -m pip install numpy==2.5.5 scipy==1.18.1 opencv-contrib-python==5.1.0.95 scikit-image==0.26.0
python tools/benchmark.py verify
```

The verifier checks source hashes and regenerates the crops and masks from [Heartwing's](results/heartwing/ref/plan.json) and [Skye's](results/skye/ref/plan.json) archived 478-point coordinates in registered pixels. It replays the mapping from detector scores to control priors, checks every winning frame/view against the proposals, projects the native PNGs, recomputes PSNR and SSIM, and checks the 29-point errors and response from [normalized-image landmarks](results/landmarks.json). It refits the tracked clay passes, checks the recorded geometry traces, summaries, Markdown and playback, and replays all light-response measurements and diagnostic gates from the strips, masks and geometry records. It cannot remeasure the mesh without Blender. It does **not** rerun inference, regenerate unselected renders or independently recompute LPIPS. No `local/` files, Blender installation or source motions are needed.

### Run from the prepared inputs

Tested with Windows, Python 3.12.14, Blender 5.2.0 LTS, a GeForce RTX 4090 Laptop GPU and FFmpeg 9.0.2. See [setup and LFS](../README.md#reproduce-previews). Run from the repository root with your virtual environment activated.

```sh
python -m pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r tools/benchmark-requirements.txt
python tools/benchmark.py models
python -m unittest discover -s tools/tests
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/tests/blender_regression.py
```

The Blender regression checks cover the retained Manual rig.

The tracked [model manifest](../tools/benchmark-models.json) pins both URLs, full SHA-256 digests and cache paths under ignored `local/`. The optional `models` command downloads and verifies these first, so the actual run can be offline. Otherwise each model is fetched on first use. A wrong digest is an error. To use an offline machine, provision the same two files under the cache paths in the manifest. Never commit the cache. All inference is local.

| Cached file | Purpose |
| --- | --- |
| `local/face_landmarker.task` | MediaPipe float16 v1. Landmarks, expression priors, neutral framing and diagnostic measurements. |
| `local/torch/checkpoints/alexnet-owt-7be5be79.pth` | Torchvision AlexNet backbone for LPIPS only. The LPIPS calibration comes with its pinned Python package. |

For the optional neck test, restore the Manual motion library with `--target baseline`.

```sh
python tools/benchmark.py run --optix --neck
python tools/benchmark.py publish
python tools/benchmark.py verify
```

The tracked studio is sufficient. To regenerate the physical basis and solve from scratch, run `python tools/benchmark.py lighting --blender blender` **before** rendering. The default work area is `scratch/benchmark-v2`. Publishing the main report also calibrates both gray cards and the two neutral guide views; `calibrate` can explicitly refresh them separately. Rebuild the [separate projected experiment](../experiments/projected-controls/README.md) only after the main calibration and neutral crops are current.


```sh
python tools/benchmark.py publish --run-dir scratch/pilot --dest scratch/report
python tools/benchmark.py verify --dest scratch/report
```

## Reading the evidence

The offline audit reuses the archived native images and verifies the selected pixels exactly. A new GPU render is a different experiment: small pixel differences can change the winning bounded optimizer path or break a near-tie between frames. Compare aggregate scores and per-pose picks, not Blender file bytes or the identity of every winning camera.

`results/scores.csv` links each selected 384 px PNG and its native 512 px Blender frame to the method, search settings, file hashes and metrics. Identical source frames share a native PNG. `results/<actor>/<method>/candidates.csv` records each frame/view proposal, its best bounded transform and unadjusted score. The private cache retains unselected intermediate renders; it is not required to audit published PSNR. The synchronized videos are for viewing, never inputs to still-image scoring.

Do not estimate population confidence from frames of one actor. For a confirmatory study, freeze unseen identities and controls, add a strong independent full-rig baseline, independent judgments of expression and identity, and explicit geometry/occlusion tests. Report uncertainty by identity rather than treating views, frames or landmarks as independent people.
