# Humanoit: portrait vs scan

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [Head checks CSV](results/readiness.csv)

## Paper summary

Humanoit 2D fits the original 01 drawing. Humanoit 3D fits the face surface of one neutral Rodin bust. Hair Studio uses SAFE-Hair for 2D and Follow mesh on an automatically separated wig for 3D. Italics show [existing rigs](../../benchmark/RESULTS.md) for context, not matched supervision.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Ears PSNR ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Ears SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | Ears LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Humanoit 2D (numbers only) | 19.58 | 17.64 | 22.71 | 16.04 | 3.89 | 0.7287 | 0.4260 | 0.7278 | 0.2558 | 0.1177 | 0.1219 | 0.0537 | 0.1031 | 3.01 | +0.25 | 2.94 | 0.00149 | 1.77 | 5/5 |
| Heartwing · Humanoit 3D | 20.74 | 18.60 | 22.59 | 15.24 | 11.15 | 0.7250 | 0.4779 | 0.6796 | 0.3348 | 0.1094 | 0.1225 | 0.0483 | 0.0986 | 3.64 | +0.19 | 3.03 | 0.00151 | 2.23 | 5/5 |
| *Heartwing · Manual v02* | *23.67* | *20.70* | *22.58* | *19.85* | *2.71* | *0.7496* | *0.5408* | *0.6007* | *0.5023* | *0.0659* | *0.0810* | *0.0410* | *0.0596* | *2.03* | *+0.22* | *3.01* | *1.22089* | *7.83* | *5/5* |
| *Heartwing · MetaHuman MH.6* | *26.91* | *26.18* | *27.95* | *23.42* | *4.16* | *0.8084* | *0.7433* | *0.7912* | *0.6652* | *0.0528* | *0.0589* | *0.0233* | *0.0452* | *1.37* | *+0.56* | *3.05* | *0.00248* | *2.68* | *5/5* |
| Skye · Humanoit 2D (numbers only) | 21.00 | 17.91 | 20.88 | 15.02 | 5.27 | 0.7416 | 0.3591 | 0.6488 | 0.2251 | 0.0849 | 0.0942 | 0.0587 | 0.0778 | 3.07 | -0.11 | 2.62 | 0.00148 | 1.88 | 5/5 |
| Skye · Humanoit 3D | 20.75 | 18.10 | 21.57 | 13.46 | 11.85 | 0.7566 | 0.4032 | 0.6957 | 0.2193 | 0.0975 | 0.1073 | 0.0559 | 0.0876 | 3.86 | +0.10 | 2.78 | 0.00144 | 2.25 | 5/5 |
| *Skye · MetaHuman MH.6* | *27.40* | *27.01* | *27.76* | *20.98* | *3.97* | *0.8421* | *0.7707* | *0.7659* | *0.4781* | *0.0517* | *0.0356* | *0.0179* | *0.0556* | *1.34* | *+0.59* | *2.57* | *0.00212* | *2.68* | *5/5* |

Humanoit 2D inputs (original 01 crops): [Heartwing](../../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-v02-neutral-source.png) / [Skye](../../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-v02-neutral-source.png). SAFE-Hair is a research-only comparison. Its media stay local. [Portrait scores](results/portrait/scores.csv) | [Checks](results/portrait/readiness.csv) | [Method and attribution](README.md#portrait-hair)

<details><summary>Eyes + brows and ears: catchlights, contours, peaks and lower-lid rolls</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour uses visible upper and lower edges. Roll contour follows the groove below the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the span at each corner before fitting. All distances are in pixels. Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width or visible ear height. A missing render point costs that cap on both axes. Below: uncapped error on matched pairs only, matches / reference points and misses. A missing reference point is not scored.

Ear contour: symmetric outer-rim error per visible reference ear, capped at half its visible height. Ear low: bottom of the visible arc, centred across the contiguous 0.5 px plateau. An undetected render rim costs the cap. Parentheses: matched / visible reference ears.

| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Ear contour ↓ (px) | Ear low ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · Humanoit 3D | 0/20 | 2.17 | 3.54 | n/a (0/22) | 11.72 (22/22) | 7.92 / 9.45<br>Matched: 7.92 / 9.45<br>22/22 · Miss: 0 | 18.77 / 16.62<br>Matched: 12.47 / 1.80<br>5/19 · Miss: 14 | 4.29 / 4.39<br>Matched: 2.00 / 2.12<br>16/18 · Miss: 2 | 1.83 / 1.96<br>Matched: 1.83 / 1.96<br>17/17 · Miss: 0 | 22.12 / 22.12<br>Matched: n/a<br>0/20 · Miss: 20 |
| Skye · Humanoit 3D | 3/20 | 2.24 | 1.97 | 2.85 (4/22) | 24.41 (3/22) | 23.84 / 24.02<br>Matched: 14.77 / 14.34<br>3/22 · Miss: 19 | 8.87 / 1.71<br>Matched: 9.20 / 1.71<br>20/20 · Miss: 0 | 3.81 / 2.42<br>Matched: 3.81 / 2.42<br>20/20 · Miss: 0 | 1.44 / 1.93<br>Matched: 1.44 / 1.93<br>13/13 · Miss: 0 | 19.80 / 19.68<br>Matched: 3.66 / 2.87<br>3/20 · Miss: 17 |
| Heartwing · Humanoit 2D | 0/20 | 2.48 | 2.48 | n/a (0/22) | 6.98 (22/22) | 6.60 / 2.45<br>Matched: 6.60 / 2.45<br>22/22 · Miss: 0 | 14.27 / 12.48<br>Matched: 6.85 / 3.44<br>10/19 · Miss: 9 | 1.49 / 1.89<br>Matched: 1.49 / 1.89<br>18/18 · Miss: 0 | 3.61 / 4.57<br>Matched: 3.61 / 4.57<br>17/17 · Miss: 0 | 22.12 / 22.12<br>Matched: n/a<br>0/20 · Miss: 20 |
| Skye · Humanoit 2D | 0/20 | 2.47 | 1.69 | n/a (0/22) | 6.51 (11/22) | 5.75 / 8.45<br>Matched: 4.29 / 9.69<br>11/22 · Miss: 11 | 6.45 / 1.72<br>Matched: 6.45 / 1.72<br>20/20 · Miss: 0 | 3.67 / 2.02<br>Matched: 3.67 / 2.02<br>20/20 · Miss: 0 | 3.47 / 3.29<br>Matched: 3.47 / 3.29<br>13/13 · Miss: 0 | 22.55 / 22.55<br>Matched: n/a<br>0/20 · Miss: 20 |

</details>

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Head checks do not certify engine readiness.

Each strip shows front, side, back, mouth, dark, left light and right light.

## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Humanoit 3D | [01 Neutral](Media/images/heartwing/humanoit-3d/native/000_+0_+0.png) | 1.848 | 1.492 | 1.404 | 16.85 | 21.00 |

[Raw and balanced images](Media/images/heartwing-calibration.webp)

</details>

The 3D fit passed all five checks and shares the main comparison. [Brow contours and hair-hidden checks](../../benchmark/Media/images/heartwing-brow-contours-comparison.webp)

[![Heartwing reference, animated rigs and available static scans](../../benchmark/Media/images/heartwing-comparison.webp)](../../benchmark/Media/images/heartwing-comparison.webp)

[Eyes + brows](../../benchmark/Media/images/heartwing-eyes-comparison.webp) | [Mouth](../../benchmark/Media/images/heartwing-mouth-comparison.webp) | [Ears](../../benchmark/Media/images/heartwing-ears-comparison.webp) | [Lower-face outlines](../../benchmark/Media/images/heartwing-contours-comparison.webp)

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
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/01-joint.png)](Media/images/heartwing/humanoit-3d/01-joint.png) [21.00 dB F0](Media/images/heartwing/humanoit-3d/native/000_-5_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/02-joint.png)](Media/images/heartwing/humanoit-3d/02-joint.png) [20.97 dB F31](Media/images/heartwing/humanoit-3d/native/031_-5_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/03-joint.png)](Media/images/heartwing/humanoit-3d/03-joint.png) [19.99 dB F53](Media/images/heartwing/humanoit-3d/native/053_+0_-5.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/04-joint.png)](Media/images/heartwing/humanoit-3d/04-joint.png) [21.14 dB F79](Media/images/heartwing/humanoit-3d/native/079_-5_+0.png) |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/05-joint.png)](Media/images/heartwing/humanoit-3d/05-joint.png) [20.56 dB F103](Media/images/heartwing/humanoit-3d/native/103_-5_+0.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/06-joint.png)](Media/images/heartwing/humanoit-3d/06-joint.png) [21.43 dB F129](Media/images/heartwing/humanoit-3d/native/129_-5_+0.png) |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/07-joint.png)](Media/images/heartwing/humanoit-3d/07-joint.png) [21.51 dB F153](Media/images/heartwing/humanoit-3d/native/153_-5_+0.png) |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/08-joint.png)](Media/images/heartwing/humanoit-3d/08-joint.png) [20.91 dB F174](Media/images/heartwing/humanoit-3d/native/174_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/09-joint.png)](Media/images/heartwing/humanoit-3d/09-joint.png) [21.11 dB F199](Media/images/heartwing/humanoit-3d/native/199_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/10-joint.png)](Media/images/heartwing/humanoit-3d/10-joint.png) [19.80 dB F222](Media/images/heartwing/humanoit-3d/native/222_+0_+5.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/11-joint.png)](Media/images/heartwing/humanoit-3d/11-joint.png) [19.75 dB F243](Media/images/heartwing/humanoit-3d/native/243_-5_+0.png) |

</details>

## Skye

[Full-speed playback](Media/videos/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Humanoit 3D | [01 Neutral](Media/images/skye/humanoit-3d/native/000_+0_+0.png) | 1.858 | 1.581 | 1.633 | 16.33 | 21.35 |

[Raw and balanced images](Media/images/skye-calibration.webp)

</details>

The 3D fit passed all five checks and shares the main comparison. [Brow contours and hair-hidden checks](../../benchmark/Media/images/skye-brow-contours-comparison.webp)

[![Skye reference, animated rigs and available static scans](../../benchmark/Media/images/skye-comparison.webp)](../../benchmark/Media/images/skye-comparison.webp)

[Eyes + brows](../../benchmark/Media/images/skye-eyes-comparison.webp) | [Mouth](../../benchmark/Media/images/skye-mouth-comparison.webp) | [Ears](../../benchmark/Media/images/skye-ears-comparison.webp) | [Lower-face outlines](../../benchmark/Media/images/skye-contours-comparison.webp)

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
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/01-joint.png)](Media/images/skye/humanoit-3d/01-joint.png) [21.35 dB F0](Media/images/skye/humanoit-3d/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/02-joint.png)](Media/images/skye/humanoit-3d/02-joint.png) [21.11 dB F30](Media/images/skye/humanoit-3d/native/030_-5_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/03-joint.png)](Media/images/skye/humanoit-3d/03-joint.png) [20.37 dB F53](Media/images/skye/humanoit-3d/native/053_-5_+0.png) |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/04-joint.png)](Media/images/skye/humanoit-3d/04-joint.png) [21.48 dB F81](Media/images/skye/humanoit-3d/native/081_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/05-joint.png)](Media/images/skye/humanoit-3d/05-joint.png) [20.39 dB F102](Media/images/skye/humanoit-3d/native/102_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/06-joint.png)](Media/images/skye/humanoit-3d/06-joint.png) [21.00 dB F129](Media/images/skye/humanoit-3d/native/129_-5_+0.png) |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/07-joint.png)](Media/images/skye/humanoit-3d/07-joint.png) [21.03 dB F152](Media/images/skye/humanoit-3d/native/152_-5_+0.png) |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/08-joint.png)](Media/images/skye/humanoit-3d/08-joint.png) [21.23 dB F176](Media/images/skye/humanoit-3d/native/176_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/09-joint.png)](Media/images/skye/humanoit-3d/09-joint.png) [21.37 dB F198](Media/images/skye/humanoit-3d/native/198_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/10-joint.png)](Media/images/skye/humanoit-3d/10-joint.png) [19.43 dB F222](Media/images/skye/humanoit-3d/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/11-joint.png)](Media/images/skye/humanoit-3d/11-joint.png) [19.51 dB F243](Media/images/skye/humanoit-3d/native/243_+0_+0.png) |

</details>
