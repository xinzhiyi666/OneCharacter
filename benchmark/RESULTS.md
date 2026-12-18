# Benchmark evidence

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/comparison/scores.csv) | [Subsets CSV](results/comparison/summary.csv) | [Response CSV](results/comparison/response.csv) | [Motion CSV](results/comparison/temporal.csv) | [Head checks CSV](results/comparison/readiness.csv) | [Neck CSV](results/comparison/neck.csv)

## Paper summary (5 axes)

Image metrics use the same full-face selections. Rigs cover all 11 expressions; Rodin averages only the available stills (count shown). Blank cells are unmeasured. Contour is the symmetric distance between independently traced lower faces on the 384 px crop.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Manual v02 | 24.15 | 20.85 | 3.05 | 0.7574 | 0.5627 | 0.0530 | 0.0824 | 2.01 | +0.20 | 2.98 | 1.22089 | 8.39 | 16.60 (30.54) | 5/5 |
| [Heartwing · MetaHuman MH.6](../experiments/metahuman/RESULTS.md#heartwing) | 25.86 | 24.04 | 2.97 | 0.7846 | 0.6916 | 0.0492 | 0.0703 | 1.33 | +0.64 | 2.99 | 0.00218 | 2.48 | 7.23 (54.32) | 5/5 |
| Heartwing · Rodin scans (static, 5/11) | 24.14 | 21.74 | 2.42 | 0.7757 | 0.6099 | 0.0527 | 0.0702 | 1.56 |  |  |  |  |  |  |
| [Skye · MetaHuman MH.6](../experiments/metahuman/RESULTS.md#skye) | 26.33 | 24.76 | 3.88 | 0.8198 | 0.7041 | 0.0529 | 0.0438 | 1.31 | +0.63 | 2.51 | 0.00206 | 2.49 | 41.04 (98.62; [62/72](../experiments/metahuman/results/skye/metahuman/contact.csv)) | 5/5 |
| Skye · Rodin scans (static, 1/11) | 28.58 | 24.92 | 1.73 | 0.8969 | 0.8058 | 0.0300 | 0.0304 | 1.14 |  |  |  |  |  |  |

<details><summary>Eyes + brows: catchlights, contours and upper-lid peaks</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow edges: absolute vertical error at mutually observed columns. Peak: mean absolute horizontal and vertical errors per measured eye. Closed or unresolved peaks are not zeroes. Coverage counts measured peaks out of two per available view.

| Actor / Method | Catchlight match ↑ | Eye contour (px) ↓ | Brow edges ΔY (px) ↓ | Peak ΔX (px) ↓ | Peak ΔY (px) ↓ | Peaks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · Manual v02 | 16/20 | 1.30 | 1.92 | 1.08 | 1.26 | 16/22 |
| Heartwing · MetaHuman MH.6 | 20/20 | 1.01 | 0.71 | 1.95 | 0.71 | 18/22 |
| Heartwing · Rodin scans | 7/8 | 1.02 | 1.55 | 2.75 | 1.01 | 8/10 |
| Skye · MetaHuman MH.6 | 20/20 | 0.77 | 0.84 | 0.97 | 0.60 | 20/22 |
| Skye · Rodin scans | 2/2 | 0.89 | 0.32 | 2.57 | 2.82 | 2/2 |

</details>

All published animated rigs passing **5/5** head checks for that character are shown. Linked rows open the originating experiment. Static scans are reference only.

**All 11 expressions:** Heartwing [faces](Media/images/heartwing-comparison.png) / [eyes + brows](Media/images/heartwing-eyes-comparison.png) / [outlines](Media/images/heartwing-contours-comparison.png) / [eye contours](Media/images/heartwing-eye-contours-comparison.png) / [brow contours](Media/images/heartwing-brow-contours-comparison.png) | Skye [faces](Media/images/skye-comparison.png) / [eyes + brows](Media/images/skye-eyes-comparison.png) / [outlines](Media/images/skye-contours-comparison.png) / [eye contours](Media/images/skye-eye-contours-comparison.png) / [brow contours](Media/images/skye-brow-contours-comparison.png)

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Neck slip: skinned P95 (rigid P95; coverage if partial). Only observed sectors count. Compare [measurements](results/comparison/neck.csv) on matching sectors. Head checks do not certify engine readiness.

[Separate projected-controls experiment](../experiments/projected-controls/RESULTS.md).

## Heartwing

[Full-speed playback](Media/videos/comparison/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/comparison/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Manual v02 | [01 Neutral](Media/images/heartwing/manual/native/000_+0_+0.png) | 1.253 | 1.139 | 1.081 | 22.83 | 24.96 |
| MetaHuman MH.6 | [01 Neutral](Media/images/heartwing/metahuman/native/000_+0_+0.png) | 1.219 | 1.194 | 1.144 | 23.83 | 26.31 |
| Rodin scans | [01 Neutral](Media/images/heartwing/rodin/native/001_+0_+0.png) | 1.200 | 1.073 | 1.009 | 23.57 | 25.02 |
| Rodin scans | [03 Laugh](Media/images/heartwing/rodin/native/003_+0_+0.png) | 0.933 | 0.992 | 0.955 | 23.38 | 23.44 |
| Rodin scans | [05 Surprised](Media/images/heartwing/rodin/native/005_+0_+0.png) | 1.017 | 0.991 | 0.989 | 24.41 | 24.46 |
| Rodin scans | [10 Tongue extension](Media/images/heartwing/rodin/native/010_+0_+0.png) | 1.119 | 1.139 | 1.082 | 23.29 | 24.02 |
| Rodin scans | [11 Relaxed blink](Media/images/heartwing/rodin/native/011_+0_+0.png) | 1.155 | 1.071 | 0.985 | 22.71 | 23.76 |

[Raw and balanced images](Media/images/heartwing-calibration.png)

</details>

[![Heartwing reference, animated rigs and available static scans](Media/images/heartwing-comparison.png)](Media/images/heartwing-comparison.png)

[Eye and brow crops from the same selections](Media/images/heartwing-eyes-comparison.png) | [Lower-face outlines](Media/images/heartwing-contours-comparison.png)

<details><summary>Sources and head checks</summary>

**Manual v02**: [heartwing-animation-v02.blend](../baselines/face/heartwing-animation-v02.blend)

**MetaHuman MH.6**: [Experiment](../experiments/metahuman/RESULTS.md#heartwing), [heartwing-expressions-v02-frontal.png](../inputs/heartwing/raw/expressions/heartwing-expressions-v02-frontal.png), [10-max-tongue.png](../inputs/heartwing/raw/expressions/10-max-tongue.png), [11-closed-eyes.png](../inputs/heartwing/raw/expressions/11-closed-eyes.png), [heartwing-rodin-v02-pbr-detail-10.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-pbr-detail-10.glb), [selection-shaded.png](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/selection-shaded.png), [heartwing-accurig-body.blend](../inputs/heartwing/intermediate/accurig/heartwing-accurig-body.blend), [expressions-24fps.csv](../inputs/controls/face/expressions-24fps.csv), [isolated-52-24fps.csv](../inputs/controls/face/isolated-52-24fps.csv), [accurig-mixamo-24fps.csv](../inputs/controls/body/accurig-mixamo-24fps.csv)

**Rodin scans**: [heartwing-rodin-v02-pbr-detail-10.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-pbr-detail-10.glb), [heartwing-laugh-rodin-agentic-detail10-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/laugh/heartwing-laugh-rodin-agentic-detail10-pbr.glb), [heartwing-surprise-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/surprise/heartwing-surprise-rodin-agentic-pbr.glb), [heartwing-tongue-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/tongue/heartwing-tongue-rodin-agentic-pbr.glb), [heartwing-blink-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/blink/heartwing-blink-rodin-agentic-pbr.glb)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Manual v02 | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/heartwing/manual/readiness.png) |
| MetaHuman MH.6 | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/heartwing/metahuman/readiness.png) |

- Manual v02: [measurements](results/heartwing/manual/readiness.json) · [mouth probe](Media/images/heartwing/manual/mouth-probe.png) · [lighting mask](Media/images/heartwing/manual/face-mask.png)
  An overlay covers all 768 samples. 33.85% reach the 8 mm recess; none hits a separate tooth. At peak laugh the available jaw and tongue probes give zero median change in visible depth. The checks do not certify visible articulation.
- MetaHuman MH.6: [measurements](../experiments/metahuman/results/heartwing/metahuman/readiness.json) · [mouth probe](Media/images/heartwing/metahuman/mouth-probe.png) · [lighting mask](Media/images/heartwing/metahuman/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [Manual v02](results/heartwing/manual/transitions.csv) | 55/55 | 287/330 | 05 to 03 · eyeBlinkRight · 113 |
| [MetaHuman MH.6](../experiments/metahuman/results/heartwing/metahuman/transitions.csv) | 55/55 | 302/330 | 10 to 03 · mouthSmileRight · 162 |

**Manual v02 threshold ablation.** At laugh weight 2/3 ± 0.00001, muting only the [laugh relief corrective](results/heartwing/manual/laugh-release.csv) changes the left smile threshold step from `2.30333` to `0.00061 mm` (not used for any scored image).

Peaks were detected separately in each clip. Original edits have different timing, framing and lighting; do not treat their [residuals](results/archived.csv) as a matched ranking.

| Method | Clip | Pair | Peak RGB | Before | After |
| --- | --- | --- | ---: | --- | --- |
| Manual v02 | [Original MP4](results/heartwing/manual/mp4-residual.csv) | F74 to F75 | 7.639 | ![Before](Media/images/heartwing/manual/edit-before.png) | ![After](Media/images/heartwing/manual/edit-after.png) |
| Manual v02 | [Controlled](results/heartwing/manual/render-residual.csv) | F74 to F75 | 8.387 | ![Before](Media/images/heartwing/manual/residual-before.png) | ![After](Media/images/heartwing/manual/residual-after.png) |

</details>

### Selected frames

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | Manual v02 | MetaHuman MH.6 | Rodin scans |
| --- | --- |  --- | --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![manual](Media/images/heartwing/manual/01-joint.png)](Media/images/heartwing/manual/01-joint.png) [24.96 dB F0](Media/images/heartwing/manual/native/000_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/01-joint.png)](Media/images/heartwing/metahuman/01-joint.png) [26.31 dB F0](Media/images/heartwing/metahuman/native/000_+0_+0.png) | [![rodin](Media/images/heartwing/rodin/01-scan.png)](Media/images/heartwing/rodin/01-scan.png) [25.02 dB](Media/images/heartwing/rodin/native/001_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![manual](Media/images/heartwing/manual/02-joint.png)](Media/images/heartwing/manual/02-joint.png) [23.91 dB F28](Media/images/heartwing/manual/native/028_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/02-joint.png)](Media/images/heartwing/metahuman/02-joint.png) [26.55 dB F32](Media/images/heartwing/metahuman/native/032_+0_+0.png) |  |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![manual](Media/images/heartwing/manual/03-joint.png)](Media/images/heartwing/manual/03-joint.png) [23.66 dB F57](Media/images/heartwing/manual/native/057_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/03-joint.png)](Media/images/heartwing/metahuman/03-joint.png) [25.16 dB F53](Media/images/heartwing/metahuman/native/053_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/03-scan.png)](Media/images/heartwing/rodin/03-scan.png) [23.44 dB](Media/images/heartwing/rodin/native/003_+0_+0.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![manual](Media/images/heartwing/manual/04-joint.png)](Media/images/heartwing/manual/04-joint.png) [24.51 dB F80](Media/images/heartwing/manual/native/080_+0_-5.png) | [![metahuman](Media/images/heartwing/metahuman/04-joint.png)](Media/images/heartwing/metahuman/04-joint.png) [26.24 dB F80](Media/images/heartwing/metahuman/native/080_+0_+0.png) |  |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![manual](Media/images/heartwing/manual/05-joint.png)](Media/images/heartwing/manual/05-joint.png) [24.45 dB F103](Media/images/heartwing/manual/native/103_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/05-joint.png)](Media/images/heartwing/metahuman/05-joint.png) [25.68 dB F102](Media/images/heartwing/metahuman/native/102_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/05-scan.png)](Media/images/heartwing/rodin/05-scan.png) [24.46 dB](Media/images/heartwing/rodin/native/005_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![manual](Media/images/heartwing/manual/06-joint.png)](Media/images/heartwing/manual/06-joint.png) [24.47 dB F129](Media/images/heartwing/manual/native/129_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/06-joint.png)](Media/images/heartwing/metahuman/06-joint.png) [26.64 dB F129](Media/images/heartwing/metahuman/native/129_+0_+5.png) |  |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![manual](Media/images/heartwing/manual/07-joint.png)](Media/images/heartwing/manual/07-joint.png) [23.82 dB F148](Media/images/heartwing/manual/native/148_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/07-joint.png)](Media/images/heartwing/metahuman/07-joint.png) [26.50 dB F153](Media/images/heartwing/metahuman/native/153_+0_+0.png) |  |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![manual](Media/images/heartwing/manual/08-joint.png)](Media/images/heartwing/manual/08-joint.png) [24.50 dB F177](Media/images/heartwing/manual/native/177_+0_-5.png) | [![metahuman](Media/images/heartwing/metahuman/08-joint.png)](Media/images/heartwing/metahuman/08-joint.png) [25.84 dB F177](Media/images/heartwing/metahuman/native/177_+0_-5.png) |  |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![manual](Media/images/heartwing/manual/09-joint.png)](Media/images/heartwing/manual/09-joint.png) [25.48 dB F196](Media/images/heartwing/manual/native/196_+0_-5.png) | [![metahuman](Media/images/heartwing/metahuman/09-joint.png)](Media/images/heartwing/metahuman/09-joint.png) [26.55 dB F198](Media/images/heartwing/metahuman/native/198_+0_+0.png) |  |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![manual](Media/images/heartwing/manual/10-joint.png)](Media/images/heartwing/manual/10-joint.png) [22.75 dB F222](Media/images/heartwing/manual/native/222_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/10-joint.png)](Media/images/heartwing/metahuman/10-joint.png) [23.89 dB F225](Media/images/heartwing/metahuman/native/225_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/10-scan.png)](Media/images/heartwing/rodin/10-scan.png) [24.02 dB](Media/images/heartwing/rodin/native/010_+0_-5.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![manual](Media/images/heartwing/manual/11-joint.png)](Media/images/heartwing/manual/11-joint.png) [23.18 dB F243](Media/images/heartwing/manual/native/243_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/11-joint.png)](Media/images/heartwing/metahuman/11-joint.png) [25.05 dB F243](Media/images/heartwing/metahuman/native/243_+0_+0.png) | [![rodin](Media/images/heartwing/rodin/11-scan.png)](Media/images/heartwing/rodin/11-scan.png) [23.76 dB](Media/images/heartwing/rodin/native/011_+0_+0.png) |

## Skye

[Full-speed playback](Media/videos/comparison/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/comparison/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MetaHuman MH.6 | [01 Neutral](Media/images/skye/metahuman/native/000_+0_+0.png) | 1.194 | 1.182 | 1.189 | 24.19 | 27.32 |
| Rodin scans | [01 Neutral](Media/images/skye/rodin/native/001_+0_+0.png) | 1.503 | 1.472 | 1.546 | 19.65 | 28.58 |

[Raw and balanced images](Media/images/skye-calibration.png)

</details>

[![Skye reference, animated rigs and available static scans](Media/images/skye-comparison.png)](Media/images/skye-comparison.png)

[Eye and brow crops from the same selections](Media/images/skye-eyes-comparison.png) | [Lower-face outlines](Media/images/skye-contours-comparison.png)

<details><summary>Sources and head checks</summary>

**MetaHuman MH.6**: [Experiment](../experiments/metahuman/RESULTS.md#skye), [skye-expressions-v02-frontal.png](../inputs/skye/raw/expressions/skye-expressions-v02-frontal.png), [10-max-tongue.png](../inputs/skye/raw/expressions/10-max-tongue.png), [11-closed-eyes.png](../inputs/skye/raw/expressions/11-closed-eyes.png), [skye-neutral-pbr-detail-10.glb](../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-pbr-detail-10.glb), [selection-shaded.png](../inputs/skye/intermediate/rodin/3d-modeling/neutral/selection-shaded.png), [skye-accurig-body.blend](../inputs/skye/intermediate/accurig/skye-accurig-body.blend), [expressions-24fps.csv](../inputs/controls/face/expressions-24fps.csv), [isolated-52-24fps.csv](../inputs/controls/face/isolated-52-24fps.csv), [selection-shaded.png](../inputs/skye/intermediate/rodin/3d-modeling/body/selection-shaded.png), [accurig-mixamo-24fps.csv](../inputs/controls/body/accurig-mixamo-24fps.csv)

**Rodin scans**: [skye-neutral-pbr-detail-10.glb](../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-pbr-detail-10.glb)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| MetaHuman MH.6 | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/skye/metahuman/readiness.png) |

- MetaHuman MH.6: [measurements](../experiments/metahuman/results/skye/metahuman/readiness.json) · [mouth probe](Media/images/skye/metahuman/mouth-probe.png) · [lighting mask](Media/images/skye/metahuman/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [MetaHuman MH.6](../experiments/metahuman/results/skye/metahuman/transitions.csv) | 55/55 | 303/330 | 10 to 06 · jawOpen · 185 |


</details>

### Selected frames

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | MetaHuman MH.6 | Rodin scans |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![metahuman](Media/images/skye/metahuman/01-joint.png)](Media/images/skye/metahuman/01-joint.png) [27.32 dB F0](Media/images/skye/metahuman/native/000_-5_+0.png) | [![rodin](Media/images/skye/rodin/01-scan.png)](Media/images/skye/rodin/01-scan.png) [28.58 dB](Media/images/skye/rodin/native/001_-5_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![metahuman](Media/images/skye/metahuman/02-joint.png)](Media/images/skye/metahuman/02-joint.png) [27.80 dB F33](Media/images/skye/metahuman/native/033_-5_+0.png) |  |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![metahuman](Media/images/skye/metahuman/03-joint.png)](Media/images/skye/metahuman/03-joint.png) [25.99 dB F56](Media/images/skye/metahuman/native/056_-5_+0.png) |  |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![metahuman](Media/images/skye/metahuman/04-joint.png)](Media/images/skye/metahuman/04-joint.png) [27.45 dB F81](Media/images/skye/metahuman/native/081_-5_+0.png) |  |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![metahuman](Media/images/skye/metahuman/05-joint.png)](Media/images/skye/metahuman/05-joint.png) [25.92 dB F101](Media/images/skye/metahuman/native/101_-5_+0.png) |  |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![metahuman](Media/images/skye/metahuman/06-joint.png)](Media/images/skye/metahuman/06-joint.png) [26.18 dB F129](Media/images/skye/metahuman/native/129_-5_+0.png) |  |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![metahuman](Media/images/skye/metahuman/07-joint.png)](Media/images/skye/metahuman/07-joint.png) [26.30 dB F153](Media/images/skye/metahuman/native/153_-5_+0.png) |  |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![metahuman](Media/images/skye/metahuman/08-joint.png)](Media/images/skye/metahuman/08-joint.png) [26.34 dB F177](Media/images/skye/metahuman/native/177_-5_+0.png) |  |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![metahuman](Media/images/skye/metahuman/09-joint.png)](Media/images/skye/metahuman/09-joint.png) [27.13 dB F198](Media/images/skye/metahuman/native/198_-5_+0.png) |  |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![metahuman](Media/images/skye/metahuman/10-joint.png)](Media/images/skye/metahuman/10-joint.png) [24.18 dB F225](Media/images/skye/metahuman/native/225_+0_+5.png) |  |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![metahuman](Media/images/skye/metahuman/11-joint.png)](Media/images/skye/metahuman/11-joint.png) [25.07 dB F243](Media/images/skye/metahuman/native/243_+0_+5.png) |  |
