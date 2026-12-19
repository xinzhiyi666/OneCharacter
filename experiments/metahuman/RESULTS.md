# MetaHuman transfer (MH.6)

[Offline viewer](index.html) | [Method](README.md) | [Scores](results/scores.csv) | [Response](results/response.csv) | [Continuity](results/temporal.csv) | [Head checks](results/readiness.csv) | [Neck](results/neck.csv)

Local [UE 5.6.1 export](results/rig-source.json): 870 joints, 263 raw controls. [Rebuild locally](README.md#reproduce) without a shared DNA file.

Development identities only. Comparison rows are read from the [PBR benchmark](../../benchmark/RESULTS.md). They are not pooled with the experimental results.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Ears PSNR ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Ears SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | Ears LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Manual v02 | 23.67 | 20.70 | 22.58 | 19.85 | 2.71 | 0.7496 | 0.5408 | 0.6007 | 0.5023 | 0.0659 | 0.0810 | 0.0410 | 0.0596 | 2.03 | +0.22 | 3.01 | 1.22089 | 7.83 | 16.60 (30.54) | 5/5 |
| **Heartwing · MetaHuman MH.6** | 26.91 | 26.18 | 27.95 | 23.42 | 4.16 | 0.8084 | 0.7433 | 0.7912 | 0.6652 | 0.0528 | 0.0589 | 0.0233 | 0.0452 | 1.37 | +0.56 | 3.05 | 0.00248 | 2.68 | 7.23 (54.32) | 5/5 |
| Heartwing · Rodin scans (static, 5/11) | 23.60 | 21.82 | 22.43 | 19.22 | 2.48 | 0.7666 | 0.6201 | 0.6362 | 0.4856 | 0.0678 | 0.0700 | 0.0454 | 0.0708 | 1.60 |  |  |  |  |  |  |
| **Skye · MetaHuman MH.6** | 27.40 | 27.01 | 27.76 | 20.98 | 3.97 | 0.8421 | 0.7707 | 0.7659 | 0.4781 | 0.0517 | 0.0356 | 0.0179 | 0.0556 | 1.34 | +0.59 | 2.57 | 0.00212 | 2.68 | 41.04 (98.62; [62/72](results/skye/metahuman/contact.csv)) | 5/5 |
| Skye · Rodin scans (static, 1/11) | 26.57 | 23.80 | 26.17 | 20.15 | 3.35 | 0.8579 | 0.7231 | 0.7926 | 0.6585 | 0.0394 | 0.0319 | 0.0138 | 0.0544 | 1.49 |  |  |  |  |  |  |

<details><summary>Eyes + brows and ears: catchlights, contours, peaks and lower-lid rolls</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour uses visible upper and lower edges. Roll contour follows the groove below the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the span at each corner before fitting. All distances are in pixels. Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width or visible ear height. A missing render point costs that cap on both axes. Below: uncapped error on matched pairs only, matches / reference points and misses. A missing reference point is not scored.

Ear contour: symmetric outer-rim error per visible reference ear, capped at half its visible height. Ear low: bottom of the visible arc, centred across the contiguous 0.5 px plateau. An undetected render rim costs the cap. Parentheses: matched / visible reference ears.

| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Ear contour ↓ (px) | Ear low ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · MetaHuman MH.6 | 20/20 | 0.82 | 0.62 | 0.67 (19/22) | 3.07 (22/22) | 2.00 / 2.98<br>Matched: 2.00 / 2.98<br>22/22 · Miss: 0 | 5.88 / 3.21<br>Matched: 3.86 / 0.88<br>17/19 · Miss: 2 | 1.45 / 0.62<br>Matched: 1.45 / 0.62<br>18/18 · Miss: 0 | 2.69 / 1.91<br>Matched: 1.50 / 0.67<br>16/17 · Miss: 1 | 2.43 / 1.56<br>Matched: 1.37 / 0.45<br>19/20 · Miss: 1 |
| Skye · MetaHuman MH.6 | 20/20 | 0.72 | 0.54 | 1.16 (20/22) | 4.72 (22/22) | 3.83 / 5.65<br>Matched: 4.30 / 7.69<br>22/22 · Miss: 0 | 13.53 / 12.71<br>Matched: 2.25 / 0.43<br>9/20 · Miss: 11 | 1.35 / 0.69<br>Matched: 1.35 / 0.69<br>20/20 · Miss: 0 | 1.54 / 0.93<br>Matched: 1.54 / 0.93<br>13/13 · Miss: 0 | 2.20 / 1.07<br>Matched: 2.20 / 1.07<br>20/20 · Miss: 0 |

</details>

Rigs cover 11 expressions. Static Rodin rows average only the available poses; unmeasured cells are blank. Contour is a symmetric distance between independent traces. Gain: driven minus frozen on nine common non-neutral expressions with one camera. Motion: P95 of 55 transition peaks at 192 Hz and maximum optical-flow residual over moving pairs at 24 fps. Neck: skinned P95 (rigid P95; coverage if partial), 27 actions. Compare only matching sectors.

52 named inputs, with mouthClose conditional on an open jaw. A head check is not a deployment certification. The same studio and camera search are used for every method. Linear RGB gains are fitted once on 01 per rig, or separately for each static Rodin scan.

## Heartwing

[Front + quarter](Media/videos/heartwing-expressions.mp4) | [Laugh release, 1/4 speed](Media/videos/heartwing-release.mp4) | [52 input sweep](Media/videos/heartwing-isolated-52.mp4) | [27 actions](Media/videos/heartwing-accurig-mixamo.mp4)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MetaHuman MH.6 | [01 Neutral](Media/images/heartwing/metahuman/native/000_+0_+0.png) | 1.210 | 1.175 | 1.122 | 24.44 | 27.51 |

</details>

[Face comparison](Media/images/heartwing-comparison.webp) | [Eyes + brows](Media/images/heartwing-eyes-comparison.webp) | [Mouth](Media/images/heartwing-mouth-comparison.webp) | [Ears](Media/images/heartwing-ears-comparison.webp) | [Lower-face outlines](Media/images/heartwing-contours-comparison.webp) | [Eye contours](Media/images/heartwing-eye-contours-comparison.webp) | [Brow contours](Media/images/heartwing-brow-contours-comparison.webp)

[Manual vs MetaHuman: all regional scores](Media/images/heartwing-regions.webp)

[![Scored comparisons](Media/images/heartwing-comparison.webp)](Media/images/heartwing-comparison.webp)

[Blink close-ups](Media/images/heartwing-eyes.webp) | [Anatomy and relighting](Media/images/heartwing/metahuman/readiness.png) | [Channel audit](results/heartwing/metahuman/channels.csv) | [Search](results/heartwing/metahuman/candidates.csv)

| Cue | Scored | Frame (0-based) | Yaw | Pitch | Native render |
| --- | ---: | ---: | ---: | ---: | --- |
| 01 Neutral | [27.51 dB](Media/images/heartwing/metahuman/01-joint.png) | 0 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/000_+0_+5.png) |
| 02 Smile | [27.52 dB](Media/images/heartwing/metahuman/02-joint.png) | 32 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/032_+0_+5.png) |
| 03 Laugh | [25.83 dB](Media/images/heartwing/metahuman/03-joint.png) | 53 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/053_+0_+5.png) |
| 04 Focused | [27.45 dB](Media/images/heartwing/metahuman/04-joint.png) | 81 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/081_+0_+0.png) |
| 05 Surprised | [26.40 dB](Media/images/heartwing/metahuman/05-joint.png) | 102 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/102_+0_+5.png) |
| 06 Worried | [28.13 dB](Media/images/heartwing/metahuman/06-joint.png) | 129 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/129_+0_+5.png) |
| 07 Sad | [27.42 dB](Media/images/heartwing/metahuman/07-joint.png) | 153 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/153_+0_+0.png) |
| 08 Angry | [27.15 dB](Media/images/heartwing/metahuman/08-joint.png) | 177 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/177_+0_+0.png) |
| 09 Resolved | [27.96 dB](Media/images/heartwing/metahuman/09-joint.png) | 199 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/199_+0_+0.png) |
| 10 Tongue extension | [25.29 dB](Media/images/heartwing/metahuman/10-joint.png) | 225 | 0 | 5 | [PNG](Media/images/heartwing/metahuman/native/225_+0_+5.png) |
| 11 Relaxed blink | [25.35 dB](Media/images/heartwing/metahuman/11-joint.png) | 243 | 0 | 0 | [PNG](Media/images/heartwing/metahuman/native/243_+0_+0.png) |

## Skye

[Front + quarter](Media/videos/skye-expressions.mp4) | [Laugh release, 1/4 speed](Media/videos/skye-release.mp4) | [52 input sweep](Media/videos/skye-isolated-52.mp4) | [27 actions](Media/videos/skye-accurig-mixamo.mp4)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MetaHuman MH.6 | [01 Neutral](Media/images/skye/metahuman/native/000_+0_+0.png) | 1.257 | 1.245 | 1.273 | 23.52 | 28.95 |

</details>

[Face comparison](Media/images/skye-comparison.webp) | [Eyes + brows](Media/images/skye-eyes-comparison.webp) | [Mouth](Media/images/skye-mouth-comparison.webp) | [Ears](Media/images/skye-ears-comparison.webp) | [Lower-face outlines](Media/images/skye-contours-comparison.webp) | [Eye contours](Media/images/skye-eye-contours-comparison.webp) | [Brow contours](Media/images/skye-brow-contours-comparison.webp)

[![Scored comparisons](Media/images/skye-comparison.webp)](Media/images/skye-comparison.webp)

[Blink close-ups](Media/images/skye-eyes.webp) | [Anatomy and relighting](Media/images/skye/metahuman/readiness.png) | [Channel audit](results/skye/metahuman/channels.csv) | [Search](results/skye/metahuman/candidates.csv)

| Cue | Scored | Frame (0-based) | Yaw | Pitch | Native render |
| --- | ---: | ---: | ---: | ---: | --- |
| 01 Neutral | [28.95 dB](Media/images/skye/metahuman/01-joint.png) | 0 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/000_-5_+0.png) |
| 02 Smile | [29.59 dB](Media/images/skye/metahuman/02-joint.png) | 33 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/033_-5_+0.png) |
| 03 Laugh | [27.81 dB](Media/images/skye/metahuman/03-joint.png) | 56 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/056_-5_+0.png) |
| 04 Focused | [28.59 dB](Media/images/skye/metahuman/04-joint.png) | 81 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/081_-5_+0.png) |
| 05 Surprised | [27.54 dB](Media/images/skye/metahuman/05-joint.png) | 101 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/101_-5_+0.png) |
| 06 Worried | [28.15 dB](Media/images/skye/metahuman/06-joint.png) | 129 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/129_-5_+0.png) |
| 07 Sad | [27.15 dB](Media/images/skye/metahuman/07-joint.png) | 151 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/151_-5_+0.png) |
| 08 Angry | [26.57 dB](Media/images/skye/metahuman/08-joint.png) | 177 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/177_-5_+0.png) |
| 09 Resolved | [27.73 dB](Media/images/skye/metahuman/09-joint.png) | 199 | -5 | 0 | [PNG](Media/images/skye/metahuman/native/199_-5_+0.png) |
| 10 Tongue extension | [24.40 dB](Media/images/skye/metahuman/10-joint.png) | 225 | 0 | 5 | [PNG](Media/images/skye/metahuman/native/225_+0_+5.png) |
| 11 Relaxed blink | [24.88 dB](Media/images/skye/metahuman/11-joint.png) | 243 | 0 | 5 | [PNG](Media/images/skye/metahuman/native/243_+0_+5.png) |
