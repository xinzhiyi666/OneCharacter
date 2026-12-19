# MetaHuman transfer (MH.6)

[Offline viewer](index.html) | [Method](README.md) | [Scores](results/scores.csv) | [Response](results/response.csv) | [Continuity](results/temporal.csv) | [Head checks](results/readiness.csv) | [Neck](results/neck.csv)

Local [UE 5.6.1 export](results/rig-source.json): 870 joints, 263 raw controls. [Rebuild locally](README.md#reproduce) without a shared DNA file.

Development identities only. Comparison rows are read from the [PBR benchmark](../../benchmark/RESULTS.md). They are not pooled with the experimental results.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Manual v02 | 24.15 | 20.85 | 23.02 | 3.05 | 0.7574 | 0.5627 | 0.6312 | 0.0530 | 0.0824 | 0.0394 | 2.01 | +0.20 | 2.98 | 1.22089 | 8.39 | 16.60 (30.54) | 5/5 |
| **Heartwing · MetaHuman MH.6** | 26.54 | 25.94 | 26.18 | 2.90 | 0.7991 | 0.7416 | 0.7570 | 0.0464 | 0.0575 | 0.0273 | 1.20 | +0.77 | 3.01 | 0.00221 | 2.65 | 7.23 (54.32) | 5/5 |
| Heartwing · Rodin scans (static, 5/11) | 24.14 | 21.74 | 22.85 | 2.42 | 0.7757 | 0.6099 | 0.6807 | 0.0527 | 0.0702 | 0.0456 | 1.56 |  |  |  |  |  |  |
| **Skye · MetaHuman MH.6** | 27.23 | 26.85 | 26.56 | 4.24 | 0.8365 | 0.7581 | 0.7429 | 0.0465 | 0.0370 | 0.0237 | 1.37 | +0.77 | 2.58 | 0.00212 | 2.84 | 41.04 (98.62; [62/72](results/skye/metahuman/contact.csv)) | 5/5 |
| Skye · Rodin scans (static, 1/11) | 28.58 | 24.92 | 26.86 | 1.73 | 0.8969 | 0.8058 | 0.8504 | 0.0300 | 0.0304 | 0.0132 | 1.14 |  |  |  |  |  |  |

<details><summary>Eyes + brows: catchlights, contours, peaks and lower-lid rolls</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour uses visible upper and lower edges. Roll contour follows the groove below the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the span at each corner before fitting. All distances are in pixels. Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width. A missing render point costs that cap on both axes. Below: uncapped error on matched pairs only, matches / reference points and misses. A missing reference point is not scored.

| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · MetaHuman MH.6 | 20/20 | 0.76 | 0.66 | 0.83 (20/22) | 5.76 / 4.25<br>Matched: 2.62 / 0.83<br>16/19 · Miss: 3 | 1.45 / 0.66<br>Matched: 1.45 / 0.66<br>18/18 · Miss: 0 | 1.37 / 0.43<br>Matched: 1.37 / 0.43<br>17/17 · Miss: 0 | 1.97 / 0.59<br>Matched: 1.97 / 0.59<br>20/20 · Miss: 0 |
| Skye · MetaHuman MH.6 | 20/20 | 0.71 | 0.56 | 1.16 (20/22) | 12.12 / 10.47<br>Matched: 3.44 / 0.45<br>11/20 · Miss: 9 | 1.25 / 0.72<br>Matched: 1.25 / 0.72<br>20/20 · Miss: 0 | 1.07 / 0.82<br>Matched: 1.07 / 0.82<br>13/13 · Miss: 0 | 3.43 / 1.21<br>Matched: 3.43 / 1.21<br>20/20 · Miss: 0 |

</details>

Rigs cover 11 expressions. Static Rodin rows average only the available poses; unmeasured cells are blank. Contour is a symmetric distance between independent traces. Gain: driven minus frozen on nine common non-neutral expressions with one camera. Motion: P95 of 55 transition peaks at 192 Hz and maximum optical-flow residual over moving pairs at 24 fps. Neck: skinned P95 (rigid P95; coverage if partial), 27 actions. Compare only matching sectors.

52 named inputs, with mouthClose conditional on an open jaw. A head check is not a deployment certification. The same studio and camera search are used for every method. Linear RGB gains are fitted once on 01 per rig, or separately for each static Rodin scan.

## Heartwing

[Front + quarter](Media/videos/heartwing-expressions.mp4) | [Laugh release, 1/4 speed](Media/videos/heartwing-release.mp4) | [52 input sweep](Media/videos/heartwing-isolated-52.mp4) | [27 actions](Media/videos/heartwing-accurig-mixamo.mp4)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MetaHuman MH.6 | [01 Neutral](Media/images/heartwing/metahuman/native/000_+0_+0.png) | 1.221 | 1.193 | 1.124 | 24.15 | 26.90 |

</details>

[Face comparison](Media/images/heartwing-comparison.png) | [Eyes + brows](Media/images/heartwing-eyes-comparison.png) | [Mouth](Media/images/heartwing-mouth-comparison.png) | [Lower-face outlines](Media/images/heartwing-contours-comparison.png) | [Eye contours](Media/images/heartwing-eye-contours-comparison.png) | [Brow contours](Media/images/heartwing-brow-contours-comparison.png)

[Manual vs MetaHuman: all regional scores](Media/images/heartwing-regions.png)

[![Scored comparisons](Media/images/heartwing-comparison.png)](Media/images/heartwing-comparison.png)

[Blink close-ups](Media/images/heartwing-eyes.png) | [Anatomy and relighting](Media/images/heartwing/metahuman/readiness.png) | [Channel audit](results/heartwing/metahuman/channels.csv) | [Search](results/heartwing/metahuman/candidates.csv)

| Cue | Scored | Frame (0-based) | Yaw | Pitch | Native render |
| --- | ---: | ---: | ---: | ---: | --- |
| 01 Neutral | [26.90 dB](Media/images/heartwing/metahuman/01-joint.png) | 0 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/000_+0_+0.png) |
| 02 Smile | [27.30 dB](Media/images/heartwing/metahuman/02-joint.png) | 31 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/031_+0_+0.png) |
| 03 Laugh | [25.84 dB](Media/images/heartwing/metahuman/03-joint.png) | 53 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/053_+0_+5.png) |
| 04 Focused | [26.76 dB](Media/images/heartwing/metahuman/04-joint.png) | 81 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/081_+0_+0.png) |
| 05 Surprised | [26.17 dB](Media/images/heartwing/metahuman/05-joint.png) | 102 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/102_+0_+5.png) |
| 06 Worried | [27.23 dB](Media/images/heartwing/metahuman/06-joint.png) | 128 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/128_+0_+5.png) |
| 07 Sad | [27.31 dB](Media/images/heartwing/metahuman/07-joint.png) | 153 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/153_+0_+0.png) |
| 08 Angry | [26.54 dB](Media/images/heartwing/metahuman/08-joint.png) | 177 | 0 | -5 | [PNG](Media/images/heartwing/metahuman/native/177_+0_-5.png) |
| 09 Resolved | [27.14 dB](Media/images/heartwing/metahuman/09-joint.png) | 199 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/199_+0_+0.png) |
| 10 Tongue extension | [25.08 dB](Media/images/heartwing/metahuman/10-joint.png) | 224 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/224_+0_+5.png) |
| 11 Relaxed blink | [25.69 dB](Media/images/heartwing/metahuman/11-joint.png) | 243 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/243_+0_+0.png) |

## Skye

[Front + quarter](Media/videos/skye-expressions.mp4) | [Laugh release, 1/4 speed](Media/videos/skye-release.mp4) | [52 input sweep](Media/videos/skye-isolated-52.mp4) | [27 actions](Media/videos/skye-accurig-mixamo.mp4)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MetaHuman MH.6 | [01 Neutral](Media/images/skye/metahuman/native/000_+0_+0.png) | 1.220 | 1.201 | 1.210 | 24.23 | 28.28 |

</details>

[Face comparison](Media/images/skye-comparison.png) | [Eyes + brows](Media/images/skye-eyes-comparison.png) | [Mouth](Media/images/skye-mouth-comparison.png) | [Lower-face outlines](Media/images/skye-contours-comparison.png) | [Eye contours](Media/images/skye-eye-contours-comparison.png) | [Brow contours](Media/images/skye-brow-contours-comparison.png)

[![Scored comparisons](Media/images/skye-comparison.png)](Media/images/skye-comparison.png)

[Blink close-ups](Media/images/skye-eyes.png) | [Anatomy and relighting](Media/images/skye/metahuman/readiness.png) | [Channel audit](results/skye/metahuman/channels.csv) | [Search](results/skye/metahuman/candidates.csv)

| Cue | Scored | Frame (0-based) | Yaw | Pitch | Native render |
| --- | ---: | ---: | ---: | ---: | --- |
| 01 Neutral | [28.28 dB](Media/images/skye/metahuman/01-joint.png) | 0 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/000_-5_+0.png) |
| 02 Smile | [28.91 dB](Media/images/skye/metahuman/02-joint.png) | 33 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/033_-5_+0.png) |
| 03 Laugh | [27.35 dB](Media/images/skye/metahuman/03-joint.png) | 56 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/056_-5_+0.png) |
| 04 Focused | [28.39 dB](Media/images/skye/metahuman/04-joint.png) | 81 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/081_-5_+0.png) |
| 05 Surprised | [27.00 dB](Media/images/skye/metahuman/05-joint.png) | 101 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/101_-5_+0.png) |
| 06 Worried | [27.14 dB](Media/images/skye/metahuman/06-joint.png) | 129 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/129_-5_+0.png) |
| 07 Sad | [27.01 dB](Media/images/skye/metahuman/07-joint.png) | 153 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/153_-5_+0.png) |
| 08 Angry | [26.84 dB](Media/images/skye/metahuman/08-joint.png) | 177 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/177_-5_+0.png) |
| 09 Resolved | [27.93 dB](Media/images/skye/metahuman/09-joint.png) | 198 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/198_-5_+0.png) |
| 10 Tongue extension | [24.96 dB](Media/images/skye/metahuman/10-joint.png) | 225 | 0 | 5 | [PNG](Media/images/skye/metahuman/native/225_+0_+5.png) |
| 11 Relaxed blink | [25.75 dB](Media/images/skye/metahuman/11-joint.png) | 243 | 0 | 5 | [PNG](Media/images/skye/metahuman/native/243_+0_+5.png) |
