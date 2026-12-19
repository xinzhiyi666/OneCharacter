# Humanoit: portrait vs scan

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [Head checks CSV](results/readiness.csv)

## Paper summary

Humanoit 2D fits one neutral portrait. Humanoit 3D fits the face surface of one neutral Rodin bust. Hair Studio uses SAFE-Hair for 2D and Follow mesh on an automatically separated wig for 3D. Italics show [existing rigs](../../benchmark/RESULTS.md) for context, not matched supervision.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Humanoit 2D (numbers only) | 19.97 | 17.51 | 22.21 | 4.15 | 0.7335 | 0.4088 | 0.7044 | 0.0954 | 0.1228 | 0.0539 | 3.36 | +0.28 | 2.91 | 0.00149 | 1.84 | 5/5 |
| Heartwing · Humanoit 3D | 21.75 | 18.64 | 23.37 | 8.85 | 0.7343 | 0.4691 | 0.7038 | 0.0865 | 0.1202 | 0.0471 | 3.07 | +0.34 | 2.99 | 0.00151 | 2.30 | 5/5 |
| *Heartwing · Manual v02* | *24.15* | *20.85* | *23.02* | *3.05* | *0.7574* | *0.5627* | *0.6312* | *0.0530* | *0.0824* | *0.0394* | *2.01* | *+0.20* | *2.98* | *1.22089* | *8.39* | *5/5* |
| *Heartwing · MetaHuman MH.6* | *26.54* | *25.94* | *26.18* | *2.90* | *0.7991* | *0.7416* | *0.7570* | *0.0464* | *0.0575* | *0.0273* | *1.20* | *+0.77* | *3.01* | *0.00221* | *2.65* | *5/5* |
| Skye · Humanoit 2D (numbers only) | 22.17 | 17.99 | 22.23 | 4.48 | 0.7700 | 0.3594 | 0.7286 | 0.0715 | 0.0939 | 0.0542 | 2.56 | +0.18 | 2.64 | 0.00148 | 1.85 | 5/5 |
| Skye · Humanoit 3D | 22.13 | 18.19 | 21.67 | 12.40 | 0.7718 | 0.4088 | 0.6907 | 0.0857 | 0.1064 | 0.0544 | 4.11 | +0.15 | 2.76 | 0.00144 | 2.30 | 5/5 |
| *Skye · MetaHuman MH.6* | *27.23* | *26.85* | *26.56* | *4.24* | *0.8365* | *0.7581* | *0.7429* | *0.0465* | *0.0370* | *0.0237* | *1.37* | *+0.77* | *2.58* | *0.00212* | *2.84* | *5/5* |

SAFE-Hair is a research-only comparison. Its media stay local. [Portrait scores](results/portrait/scores.csv) | [Checks](results/portrait/readiness.csv) | [Method and attribution](README.md#portrait-hair)

<details><summary>Eyes + brows: catchlights, contours, peaks and lower-lid rolls</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour uses visible upper and lower edges. Roll contour follows the groove below the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the span at each corner before fitting. All distances are in pixels. Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width. A missing render point costs that cap on both axes. Below: uncapped error on matched pairs only, matches / reference points and misses. A missing reference point is not scored.

| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · Humanoit 3D | 4/20 | 1.96 | 3.14 | n/a (0/22) | 18.99 / 14.48<br>Matched: 22.33 / 1.91<br>7/19 · Miss: 12 | 3.26 / 3.33<br>Matched: 2.16 / 2.23<br>17/18 · Miss: 1 | 5.13 / 3.79<br>Matched: 2.91 / 1.39<br>15/17 · Miss: 2 | 22.12 / 22.12<br>Matched: n/a<br>0/20 · Miss: 20 |
| Skye · Humanoit 3D | 1/20 | 2.41 | 1.90 | 2.90 (5/22) | 9.11 / 1.47<br>Matched: 9.56 / 1.47<br>20/20 · Miss: 0 | 4.05 / 2.60<br>Matched: 4.05 / 2.60<br>20/20 · Miss: 0 | 1.62 / 2.10<br>Matched: 1.62 / 2.10<br>13/13 · Miss: 0 | 19.02 / 17.77<br>Matched: 7.68 / 2.68<br>5/20 · Miss: 15 |
| Heartwing · Humanoit 2D | 2/20 | 2.61 | 2.84 | n/a (0/22) | 15.05 / 12.75<br>Matched: 8.41 / 4.04<br>10/19 · Miss: 9 | 1.81 / 1.89<br>Matched: 1.81 / 1.89<br>18/18 · Miss: 0 | 3.69 / 4.97<br>Matched: 3.69 / 4.97<br>17/17 · Miss: 0 | 22.12 / 22.12<br>Matched: n/a<br>0/20 · Miss: 20 |
| Skye · Humanoit 2D | 0/20 | 2.21 | 2.01 | n/a (0/22) | 8.81 / 3.58<br>Matched: 8.08 / 2.57<br>19/20 · Miss: 1 | 1.97 / 2.17<br>Matched: 1.97 / 2.17<br>20/20 · Miss: 0 | 4.10 / 3.66<br>Matched: 4.10 / 3.66<br>13/13 · Miss: 0 | 22.55 / 22.55<br>Matched: n/a<br>0/20 · Miss: 20 |

</details>

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Head checks do not certify engine readiness.

Each strip shows front, side, back, mouth, dark, left light and right light.

## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Humanoit 3D | [01 Neutral](Media/images/heartwing/humanoit-3d/native/000_+0_+0.png) | 1.848 | 1.511 | 1.404 | 17.16 | 22.00 |

[Raw and balanced images](Media/images/heartwing-calibration.png)

</details>

Plates show unrestricted fits before the 5/5 filter, plus the existing rigs and available static scans. Fractions are passed head checks. [Brow contours and hair-hidden checks](Media/images/heartwing-brow-contours-comparison.png)

[![Heartwing reference, animated rigs and available static scans](Media/images/heartwing-comparison.png)](Media/images/heartwing-comparison.png)

[Eyes + brows](Media/images/heartwing-eyes-comparison.png) | [Mouth](Media/images/heartwing-mouth-comparison.png) | [Lower-face outlines](Media/images/heartwing-contours-comparison.png)

**Humanoit 3D** · 5/5

[![Heartwing Humanoit 3D diagnostic strip](Media/images/heartwing/humanoit-3d/readiness.png)](Media/images/heartwing/humanoit-3d/readiness.png)

<details><summary>Sources and head checks</summary>

**Humanoit 3D**: [heartwing-rodin-v02-pbr-detail-10.glb](../../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-pbr-detail-10.glb), [001_+0_+0.png](../../benchmark/Media/images/heartwing/rodin/native/001_+0_+0.png), [rodin_hair.py](../../tools/_internal/rodin_hair.py), [prepare_wig.py](../../experiments/humanoit/hair-study/prepare_wig.py), [fit.mjs](../../experiments/humanoit/fit.mjs), [adapter.py](../../experiments/humanoit/adapter.py), [experiment_checks.py](../../tools/_internal/bench/experiment_checks.py), [blender_task.py](../../tools/_internal/bench/blender_task.py)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Humanoit 3D | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/heartwing/humanoit-3d/readiness.png) |
| Humanoit 2D | Pass | Pass | Pass | Pass | Pass | [Checks CSV](results/portrait/readiness.csv) |

UV checks use neutral surface area (P95 ≤ 3.5, smear ≤ 15%). The original triangle-count figures are for comparison only.

| Method | UV P95 by area | Smear by area | P95 by count | Smear by count |
| --- | ---: | ---: | ---: | ---: |
| Humanoit 3D | 3.1020 | 2.66% | 4.1502 | 5.50% |
| Humanoit 2D | 2.5470 | 0.55% | 3.4273 | 3.99% |

- Humanoit 3D: UV P95 by triangle count 4.1502 in 4096 x 2048 texel space (6.2381 assuming a square). [Fit receipt](results/heartwing/humanoit-3d/origin.json)
- Humanoit 3D: [measurements](results/heartwing/humanoit-3d/readiness.json) · [mouth probe](Media/images/heartwing/humanoit-3d/mouth-probe.png) · [lighting mask](Media/images/heartwing/humanoit-3d/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [Humanoit 3D](results/heartwing/humanoit-3d/transitions.csv) | 55/55 | 286/330 | 08 to 03 · jawOpen · 149 |
| [Humanoit 2D](results/portrait/temporal.csv) | 55/55 | 273/330 | 08 to 03 · jawOpen · 148 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | Humanoit 3D |
| --- | --- |  --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/01-joint.png)](Media/images/heartwing/humanoit-3d/01-joint.png) [22.00 dB F0](Media/images/heartwing/humanoit-3d/native/000_+0_-5.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/02-joint.png)](Media/images/heartwing/humanoit-3d/02-joint.png) [22.09 dB F32](Media/images/heartwing/humanoit-3d/native/032_+0_-5.png) |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/03-joint.png)](Media/images/heartwing/humanoit-3d/03-joint.png) [21.02 dB F53](Media/images/heartwing/humanoit-3d/native/053_+0_+0.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/04-joint.png)](Media/images/heartwing/humanoit-3d/04-joint.png) [22.06 dB F79](Media/images/heartwing/humanoit-3d/native/079_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/05-joint.png)](Media/images/heartwing/humanoit-3d/05-joint.png) [21.69 dB F103](Media/images/heartwing/humanoit-3d/native/103_+0_+0.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/06-joint.png)](Media/images/heartwing/humanoit-3d/06-joint.png) [22.75 dB F129](Media/images/heartwing/humanoit-3d/native/129_+0_-5.png) |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/07-joint.png)](Media/images/heartwing/humanoit-3d/07-joint.png) [22.78 dB F153](Media/images/heartwing/humanoit-3d/native/153_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/08-joint.png)](Media/images/heartwing/humanoit-3d/08-joint.png) [21.77 dB F174](Media/images/heartwing/humanoit-3d/native/174_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/09-joint.png)](Media/images/heartwing/humanoit-3d/09-joint.png) [22.25 dB F199](Media/images/heartwing/humanoit-3d/native/199_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/10-joint.png)](Media/images/heartwing/humanoit-3d/10-joint.png) [20.47 dB F222](Media/images/heartwing/humanoit-3d/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/11-joint.png)](Media/images/heartwing/humanoit-3d/11-joint.png) [20.34 dB F243](Media/images/heartwing/humanoit-3d/native/243_+0_+0.png) |

</details>

## Skye

[Full-speed playback](Media/videos/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Humanoit 3D | [01 Neutral](Media/images/skye/humanoit-3d/native/000_+0_+0.png) | 1.826 | 1.559 | 1.633 | 16.80 | 22.93 |

[Raw and balanced images](Media/images/skye-calibration.png)

</details>

Plates show unrestricted fits before the 5/5 filter, plus the existing rigs and available static scans. Fractions are passed head checks. [Brow contours and hair-hidden checks](Media/images/skye-brow-contours-comparison.png)

[![Skye reference, animated rigs and available static scans](Media/images/skye-comparison.png)](Media/images/skye-comparison.png)

[Eyes + brows](Media/images/skye-eyes-comparison.png) | [Mouth](Media/images/skye-mouth-comparison.png) | [Lower-face outlines](Media/images/skye-contours-comparison.png)

**Humanoit 3D** · 5/5

[![Skye Humanoit 3D diagnostic strip](Media/images/skye/humanoit-3d/readiness.png)](Media/images/skye/humanoit-3d/readiness.png)

<details><summary>Sources and head checks</summary>

**Humanoit 3D**: [skye-neutral-pbr-detail-10.glb](../../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-pbr-detail-10.glb), [001_+0_+0.png](../../benchmark/Media/images/skye/rodin/native/001_+0_+0.png), [rodin_hair.py](../../tools/_internal/rodin_hair.py), [prepare_wig.py](../../experiments/humanoit/hair-study/prepare_wig.py), [fit.mjs](../../experiments/humanoit/fit.mjs), [adapter.py](../../experiments/humanoit/adapter.py), [experiment_checks.py](../../tools/_internal/bench/experiment_checks.py), [blender_task.py](../../tools/_internal/bench/blender_task.py)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Humanoit 3D | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/skye/humanoit-3d/readiness.png) |
| Humanoit 2D | Pass | Pass | Pass | Pass | Pass | [Checks CSV](results/portrait/readiness.csv) |

UV checks use neutral surface area (P95 ≤ 3.5, smear ≤ 15%). The original triangle-count figures are for comparison only.

| Method | UV P95 by area | Smear by area | P95 by count | Smear by count |
| --- | ---: | ---: | ---: | ---: |
| Humanoit 3D | 3.4002 | 3.05% | 4.4972 | 6.78% |
| Humanoit 2D | 2.5828 | 0.57% | 3.4899 | 4.14% |

- Humanoit 3D: UV P95 by triangle count 4.4972 in 4096 x 2048 texel space (6.8198 assuming a square). [Fit receipt](results/skye/humanoit-3d/origin.json)
- Humanoit 3D: [measurements](results/skye/humanoit-3d/readiness.json) · [mouth probe](Media/images/skye/humanoit-3d/mouth-probe.png) · [lighting mask](Media/images/skye/humanoit-3d/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [Humanoit 3D](results/skye/humanoit-3d/transitions.csv) | 55/55 | 285/330 | 08 to 03 · jawOpen · 37 |
| [Humanoit 2D](results/portrait/temporal.csv) | 55/55 | 273/330 | 08 to 03 · jawOpen · 39 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | Humanoit 3D |
| --- | --- |  --- |
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/01-joint.png)](Media/images/skye/humanoit-3d/01-joint.png) [22.93 dB F0](Media/images/skye/humanoit-3d/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/02-joint.png)](Media/images/skye/humanoit-3d/02-joint.png) [22.50 dB F30](Media/images/skye/humanoit-3d/native/030_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/03-joint.png)](Media/images/skye/humanoit-3d/03-joint.png) [21.63 dB F53](Media/images/skye/humanoit-3d/native/053_+0_+0.png) |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/04-joint.png)](Media/images/skye/humanoit-3d/04-joint.png) [23.20 dB F81](Media/images/skye/humanoit-3d/native/081_+5_+0.png) |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/05-joint.png)](Media/images/skye/humanoit-3d/05-joint.png) [21.57 dB F103](Media/images/skye/humanoit-3d/native/103_-5_+0.png) |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/06-joint.png)](Media/images/skye/humanoit-3d/06-joint.png) [22.69 dB F129](Media/images/skye/humanoit-3d/native/129_-5_+0.png) |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/07-joint.png)](Media/images/skye/humanoit-3d/07-joint.png) [22.56 dB F153](Media/images/skye/humanoit-3d/native/153_+0_+0.png) |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/08-joint.png)](Media/images/skye/humanoit-3d/08-joint.png) [22.73 dB F176](Media/images/skye/humanoit-3d/native/176_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/09-joint.png)](Media/images/skye/humanoit-3d/09-joint.png) [22.95 dB F198](Media/images/skye/humanoit-3d/native/198_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/10-joint.png)](Media/images/skye/humanoit-3d/10-joint.png) [20.20 dB F222](Media/images/skye/humanoit-3d/native/222_+0_+5.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/11-joint.png)](Media/images/skye/humanoit-3d/11-joint.png) [20.51 dB F243](Media/images/skye/humanoit-3d/native/243_+0_+0.png) |

</details>
