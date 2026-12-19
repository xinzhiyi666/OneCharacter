# Projected controls experiment

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [Head checks CSV](results/readiness.csv)

## Paper summary

Projections reuse the neutral drawing. Italics show [PBR controls](../../benchmark/RESULTS.md) for comparison only. High image scores do not imply a complete head.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Ears PSNR ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Ears SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | Ears LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · TPS projection | 26.34 | 23.43 | 27.69 | 19.83 | 1.54 | 0.8375 | 0.6886 | 0.8152 | 0.5964 | 0.0428 | 0.0612 | 0.0243 | 0.0478 | 1.13 | +0.40 | 3.06 | 0.00221 | 2.02 | 3/5 |
| Heartwing · 2.5D puppet | 27.21 | 23.25 | 26.02 | 24.03 | 1.36 | 0.8248 | 0.5921 | 0.7299 | 0.7001 | 0.0446 | 0.0739 | 0.0381 | 0.0308 | 1.65 | +0.09 | 3.31 | 0.00231 | 1.45 | 0/5 |
| *Heartwing · Manual v02* | *23.67* | *20.70* | *22.58* | *19.85* | *2.71* | *0.7496* | *0.5408* | *0.6007* | *0.5023* | *0.0659* | *0.0810* | *0.0410* | *0.0596* | *2.03* | *+0.22* | *3.01* | *1.22089* | *7.83* | *5/5* |
| *Heartwing · MetaHuman MH.6* | *26.91* | *26.18* | *27.95* | *23.42* | *4.16* | *0.8084* | *0.7433* | *0.7912* | *0.6652* | *0.0528* | *0.0589* | *0.0233* | *0.0452* | *1.37* | *+0.56* | *3.05* | *0.00248* | *2.68* | *5/5* |
| Skye · TPS projection | 25.70 | 22.73 | 28.40 | 17.49 | 2.52 | 0.8367 | 0.6001 | 0.8033 | 0.3469 | 0.0475 | 0.0539 | 0.0223 | 0.0641 | 1.48 | +0.44 | 2.49 | 0.00221 | 1.90 | 3/5 |
| Skye · 2.5D puppet | 27.22 | 23.12 | 27.53 | 23.01 | 1.46 | 0.8301 | 0.5641 | 0.7572 | 0.5480 | 0.0446 | 0.0618 | 0.0327 | 0.0345 | 1.95 | +0.00 | 2.86 | 0.00231 | 1.32 | 0/5 |
| *Skye · MetaHuman MH.6* | *27.40* | *27.01* | *27.76* | *20.98* | *3.97* | *0.8421* | *0.7707* | *0.7659* | *0.4781* | *0.0517* | *0.0356* | *0.0179* | *0.0556* | *1.34* | *+0.59* | *2.57* | *0.00212* | *2.68* | *5/5* |

<details><summary>Eyes + brows and ears: catchlights, contours, peaks and lower-lid rolls</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour uses visible upper and lower edges. Roll contour follows the groove below the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the span at each corner before fitting. All distances are in pixels. Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width or visible ear height. A missing render point costs that cap on both axes. Below: uncapped error on matched pairs only, matches / reference points and misses. A missing reference point is not scored.

Ear contour: symmetric outer-rim error per visible reference ear, capped at half its visible height. Ear low: bottom of the visible arc, centred across the contiguous 0.5 px plateau. An undetected render rim costs the cap. Parentheses: matched / visible reference ears.

| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Ear contour ↓ (px) | Ear low ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · 2.5D puppet | 17/20 | 2.17 | 1.35 | 1.08 (20/22) | 1.99 (22/22) | 2.30 / 1.70<br>Matched: 2.30 / 1.70<br>22/22 · Miss: 0 | 14.99 / 8.02<br>Matched: 15.54 / 1.28<br>13/19 · Miss: 6 | 4.05 / 2.81<br>Matched: 3.00 / 1.68<br>17/18 · Miss: 1 | 1.76 / 1.08<br>Matched: 1.76 / 1.08<br>17/17 · Miss: 0 | 1.87 / 0.95<br>Matched: 1.87 / 0.95<br>20/20 · Miss: 0 |
| Heartwing · TPS projection | 19/20 | 1.25 | 1.03 | 1.06 (20/22) | 2.39 (22/22) | 3.64 / 4.04<br>Matched: 3.64 / 4.04<br>22/22 · Miss: 0 | 7.18 / 4.27<br>Matched: 4.42 / 0.96<br>16/19 · Miss: 3 | 4.25 / 3.15<br>Matched: 1.95 / 0.71<br>16/18 · Miss: 2 | 3.26 / 1.86<br>Matched: 2.09 / 0.60<br>16/17 · Miss: 1 | 1.38 / 0.92<br>Matched: 1.38 / 0.92<br>20/20 · Miss: 0 |
| Skye · 2.5D puppet | 14/20 | 2.11 | 1.25 | 2.37 (20/22) | 2.32 (22/22) | 1.96 / 2.52<br>Matched: 1.96 / 2.52<br>22/22 · Miss: 0 | 10.02 / 4.12<br>Matched: 7.75 / 0.81<br>17/20 · Miss: 3 | 5.83 / 3.50<br>Matched: 4.07 / 1.49<br>18/20 · Miss: 2 | 4.08 / 3.36<br>Matched: 2.50 / 1.73<br>12/13 · Miss: 1 | 2.57 / 2.31<br>Matched: 2.57 / 2.31<br>20/20 · Miss: 0 |
| Skye · TPS projection | 20/20 | 1.25 | 1.22 | 1.87 (20/22) | 6.15 (22/22) | 7.22 / 4.32<br>Matched: 7.22 / 4.37<br>22/22 · Miss: 0 | 8.77 / 3.29<br>Matched: 7.14 / 1.04<br>18/20 · Miss: 2 | 4.12 / 2.89<br>Matched: 2.03 / 0.65<br>18/20 · Miss: 2 | 0.70 / 1.10<br>Matched: 0.70 / 1.10<br>13/13 · Miss: 0 | 1.66 / 1.78<br>Matched: 1.66 / 1.78<br>20/20 · Miss: 0 |

</details>

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Head checks do not certify engine readiness.

Each strip shows front, side, back, mouth, dark, left light and right light.

## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/heartwing/tps/native/000_+0_+0.png) | 0.992 | 0.994 | 1.007 | 29.90 | 29.90 |
| 2.5D puppet | [01 Neutral](Media/images/heartwing/proxy/native/000_+0_+0.png) | 1.005 | 1.006 | 1.007 | 41.73 | 41.73 |

</details>

**TPS projection** · 3/5 · UV Unwrap; Direct light response

[![Heartwing TPS projection diagnostic strip](Media/images/heartwing/tps/readiness.png)](Media/images/heartwing/tps/readiness.png)

**2.5D puppet** · 0/5 · 3D Closure; UV Unwrap; Oral Cavity; Teeth & Eyes; Direct light response

[![Heartwing 2.5D puppet diagnostic strip](Media/images/heartwing/proxy/readiness.png)](Media/images/heartwing/proxy/readiness.png)

<details><summary>Sources and head checks</summary>

**TPS projection**: [metahuman.png](../../benchmark/Media/images/calibration/metahuman.png), [calibration.json](../../benchmark/calibration.json), [01.png](../../benchmark/Media/images/heartwing/ref/01.png), [anatomy.json](../../inputs/controls/face/anatomy.json), [anatomy.py](../../tools/_internal/bench/anatomy.py), [surface.py](../../experiments/projected-controls/surface.py), [guide.py](../../tools/_internal/bench/guide.py), [tps_template.py](../../experiments/projected-controls/tps_template.py)

**2.5D puppet**: [metahuman.png](../../benchmark/Media/images/calibration/metahuman.png), [calibration.json](../../benchmark/calibration.json), [01.png](../../benchmark/Media/images/heartwing/ref/01.png), [anatomy.json](../../inputs/controls/face/anatomy.json), [anatomy.py](../../tools/_internal/bench/anatomy.py), [surface.py](../../experiments/projected-controls/surface.py), [guide.py](../../tools/_internal/bench/guide.py), [puppet_25d.py](../../experiments/projected-controls/puppet_25d.py)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| TPS projection | Pass | **Fail** | Pass | Pass | **Fail** | [7-panel strip](Media/images/heartwing/tps/readiness.png) |
| 2.5D puppet | **Fail** | **Fail** | **Fail** | **Fail** | **Fail** | [7-panel strip](Media/images/heartwing/proxy/readiness.png) |

UV checks use neutral surface area (P95 ≤ 3.5, smear ≤ 15%). The original triangle-count figures are for comparison only.

| Method | UV P95 by area | Smear by area | P95 by count | Smear by count |
| --- | ---: | ---: | ---: | ---: |
| TPS projection | 29.0086 | 30.65% | 12.9265 | 16.97% |
| 2.5D puppet | 10.0365 | 15.35% | 4.8669 | 8.96% |

- TPS projection: [measurements](results/heartwing/tps/readiness.json) · [mouth probe](Media/images/heartwing/tps/mouth-probe.png) · [lighting mask](Media/images/heartwing/tps/face-mask.png)
- 2.5D puppet: [measurements](results/heartwing/proxy/readiness.json) · [mouth probe](Media/images/heartwing/proxy/mouth-probe.png) · [lighting mask](Media/images/heartwing/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/heartwing/tps/transitions.csv) | 55/55 | 298/330 | 10 to 03 · mouthSmileRight · 162 |
| [2.5D puppet](results/heartwing/proxy/transitions.csv) | 55/55 | 315/330 | 10 to 08 · jawOpen · 47 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![tps](Media/images/heartwing/tps/01-joint.png)](Media/images/heartwing/tps/01-joint.png) [29.90 dB F0](Media/images/heartwing/tps/native/000_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/01-joint.png)](Media/images/heartwing/proxy/01-joint.png) [41.73 dB F0](Media/images/heartwing/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![tps](Media/images/heartwing/tps/02-joint.png)](Media/images/heartwing/tps/02-joint.png) [27.15 dB F30](Media/images/heartwing/tps/native/030_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/02-joint.png)](Media/images/heartwing/proxy/02-joint.png) [29.06 dB F28](Media/images/heartwing/proxy/native/028_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![tps](Media/images/heartwing/tps/03-joint.png)](Media/images/heartwing/tps/03-joint.png) [24.76 dB F52](Media/images/heartwing/tps/native/052_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/03-joint.png)](Media/images/heartwing/proxy/03-joint.png) [22.55 dB F52](Media/images/heartwing/proxy/native/052_+0_+5.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![tps](Media/images/heartwing/tps/04-joint.png)](Media/images/heartwing/tps/04-joint.png) [26.30 dB F79](Media/images/heartwing/tps/native/079_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/04-joint.png)](Media/images/heartwing/proxy/04-joint.png) [26.12 dB F81](Media/images/heartwing/proxy/native/081_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![tps](Media/images/heartwing/tps/05-joint.png)](Media/images/heartwing/tps/05-joint.png) [25.42 dB F102](Media/images/heartwing/tps/native/102_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/05-joint.png)](Media/images/heartwing/proxy/05-joint.png) [24.39 dB F102](Media/images/heartwing/proxy/native/102_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![tps](Media/images/heartwing/tps/06-joint.png)](Media/images/heartwing/tps/06-joint.png) [26.46 dB F128](Media/images/heartwing/tps/native/128_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/06-joint.png)](Media/images/heartwing/proxy/06-joint.png) [27.35 dB F129](Media/images/heartwing/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![tps](Media/images/heartwing/tps/07-joint.png)](Media/images/heartwing/tps/07-joint.png) [26.71 dB F149](Media/images/heartwing/tps/native/149_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/07-joint.png)](Media/images/heartwing/proxy/07-joint.png) [27.02 dB F148](Media/images/heartwing/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![tps](Media/images/heartwing/tps/08-joint.png)](Media/images/heartwing/tps/08-joint.png) [26.53 dB F174](Media/images/heartwing/tps/native/174_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/08-joint.png)](Media/images/heartwing/proxy/08-joint.png) [25.03 dB F173](Media/images/heartwing/proxy/native/173_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![tps](Media/images/heartwing/tps/09-joint.png)](Media/images/heartwing/tps/09-joint.png) [26.84 dB F200](Media/images/heartwing/tps/native/200_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/09-joint.png)](Media/images/heartwing/proxy/09-joint.png) [27.23 dB F201](Media/images/heartwing/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![tps](Media/images/heartwing/tps/10-joint.png)](Media/images/heartwing/tps/10-joint.png) [24.48 dB F225](Media/images/heartwing/tps/native/225_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/10-joint.png)](Media/images/heartwing/proxy/10-joint.png) [23.80 dB F222](Media/images/heartwing/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![tps](Media/images/heartwing/tps/11-joint.png)](Media/images/heartwing/tps/11-joint.png) [25.24 dB F243](Media/images/heartwing/tps/native/243_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/11-joint.png)](Media/images/heartwing/proxy/11-joint.png) [25.04 dB F243](Media/images/heartwing/proxy/native/243_+0_-5.png) |

</details>

## Skye

[Full-speed playback](Media/videos/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/skye/tps/native/000_+0_+0.png) | 1.015 | 1.000 | 1.000 | 28.26 | 28.29 |
| 2.5D puppet | [01 Neutral](Media/images/skye/proxy/native/000_+0_+0.png) | 1.000 | 1.000 | 1.000 | 43.44 | 43.44 |

</details>

**TPS projection** · 3/5 · UV Unwrap; Direct light response

[![Skye TPS projection diagnostic strip](Media/images/skye/tps/readiness.png)](Media/images/skye/tps/readiness.png)

**2.5D puppet** · 0/5 · 3D Closure; UV Unwrap; Oral Cavity; Teeth & Eyes; Direct light response

[![Skye 2.5D puppet diagnostic strip](Media/images/skye/proxy/readiness.png)](Media/images/skye/proxy/readiness.png)

<details><summary>Sources and head checks</summary>

**TPS projection**: [metahuman.png](../../benchmark/Media/images/calibration/metahuman.png), [calibration.json](../../benchmark/calibration.json), [01.png](../../benchmark/Media/images/skye/ref/01.png), [anatomy.json](../../inputs/controls/face/anatomy.json), [anatomy.py](../../tools/_internal/bench/anatomy.py), [surface.py](../../experiments/projected-controls/surface.py), [guide.py](../../tools/_internal/bench/guide.py), [tps_template.py](../../experiments/projected-controls/tps_template.py)

**2.5D puppet**: [metahuman.png](../../benchmark/Media/images/calibration/metahuman.png), [calibration.json](../../benchmark/calibration.json), [01.png](../../benchmark/Media/images/skye/ref/01.png), [anatomy.json](../../inputs/controls/face/anatomy.json), [anatomy.py](../../tools/_internal/bench/anatomy.py), [surface.py](../../experiments/projected-controls/surface.py), [guide.py](../../tools/_internal/bench/guide.py), [puppet_25d.py](../../experiments/projected-controls/puppet_25d.py)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| TPS projection | Pass | **Fail** | Pass | Pass | **Fail** | [7-panel strip](Media/images/skye/tps/readiness.png) |
| 2.5D puppet | **Fail** | **Fail** | **Fail** | **Fail** | **Fail** | [7-panel strip](Media/images/skye/proxy/readiness.png) |

UV checks use neutral surface area (P95 ≤ 3.5, smear ≤ 15%). The original triangle-count figures are for comparison only.

| Method | UV P95 by area | Smear by area | P95 by count | Smear by count |
| --- | ---: | ---: | ---: | ---: |
| TPS projection | 30.6377 | 30.41% | 11.3941 | 17.28% |
| 2.5D puppet | 8.5580 | 14.00% | 5.8215 | 8.96% |

- TPS projection: [measurements](results/skye/tps/readiness.json) · [mouth probe](Media/images/skye/tps/mouth-probe.png) · [lighting mask](Media/images/skye/tps/face-mask.png)
- 2.5D puppet: [measurements](results/skye/proxy/readiness.json) · [mouth probe](Media/images/skye/proxy/mouth-probe.png) · [lighting mask](Media/images/skye/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/skye/tps/transitions.csv) | 55/55 | 298/330 | 10 to 03 · mouthSmileRight · 162 |
| [2.5D puppet](results/skye/proxy/transitions.csv) | 55/55 | 315/330 | 10 to 08 · jawOpen · 47 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![tps](Media/images/skye/tps/01-joint.png)](Media/images/skye/tps/01-joint.png) [28.29 dB F0](Media/images/skye/tps/native/000_+0_+0.png) | [![proxy](Media/images/skye/proxy/01-joint.png)](Media/images/skye/proxy/01-joint.png) [43.44 dB F0](Media/images/skye/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![tps](Media/images/skye/tps/02-joint.png)](Media/images/skye/tps/02-joint.png) [25.95 dB F33](Media/images/skye/tps/native/033_+0_+0.png) | [![proxy](Media/images/skye/proxy/02-joint.png)](Media/images/skye/proxy/02-joint.png) [27.74 dB F30](Media/images/skye/proxy/native/030_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![tps](Media/images/skye/tps/03-joint.png)](Media/images/skye/tps/03-joint.png) [24.37 dB F52](Media/images/skye/tps/native/052_+0_+5.png) | [![proxy](Media/images/skye/proxy/03-joint.png)](Media/images/skye/proxy/03-joint.png) [22.23 dB F52](Media/images/skye/proxy/native/052_+0_+5.png) |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![tps](Media/images/skye/tps/04-joint.png)](Media/images/skye/tps/04-joint.png) [26.80 dB F81](Media/images/skye/tps/native/081_+0_+0.png) | [![proxy](Media/images/skye/proxy/04-joint.png)](Media/images/skye/proxy/04-joint.png) [27.26 dB F81](Media/images/skye/proxy/native/081_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![tps](Media/images/skye/tps/05-joint.png)](Media/images/skye/tps/05-joint.png) [25.53 dB F101](Media/images/skye/tps/native/101_+0_+5.png) | [![proxy](Media/images/skye/proxy/05-joint.png)](Media/images/skye/proxy/05-joint.png) [25.09 dB F101](Media/images/skye/proxy/native/101_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![tps](Media/images/skye/tps/06-joint.png)](Media/images/skye/tps/06-joint.png) [25.50 dB F129](Media/images/skye/tps/native/129_+0_+0.png) | [![proxy](Media/images/skye/proxy/06-joint.png)](Media/images/skye/proxy/06-joint.png) [27.34 dB F129](Media/images/skye/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![tps](Media/images/skye/tps/07-joint.png)](Media/images/skye/tps/07-joint.png) [25.89 dB F150](Media/images/skye/tps/native/150_+0_+0.png) | [![proxy](Media/images/skye/proxy/07-joint.png)](Media/images/skye/proxy/07-joint.png) [26.73 dB F148](Media/images/skye/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![tps](Media/images/skye/tps/08-joint.png)](Media/images/skye/tps/08-joint.png) [25.70 dB F175](Media/images/skye/tps/native/175_+0_-5.png) | [![proxy](Media/images/skye/proxy/08-joint.png)](Media/images/skye/proxy/08-joint.png) [24.47 dB F174](Media/images/skye/proxy/native/174_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![tps](Media/images/skye/tps/09-joint.png)](Media/images/skye/tps/09-joint.png) [26.83 dB F201](Media/images/skye/tps/native/201_+0_-5.png) | [![proxy](Media/images/skye/proxy/09-joint.png)](Media/images/skye/proxy/09-joint.png) [27.77 dB F201](Media/images/skye/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![tps](Media/images/skye/tps/10-joint.png)](Media/images/skye/tps/10-joint.png) [23.67 dB F224](Media/images/skye/tps/native/224_+0_+5.png) | [![proxy](Media/images/skye/proxy/10-joint.png)](Media/images/skye/proxy/10-joint.png) [22.90 dB F222](Media/images/skye/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![tps](Media/images/skye/tps/11-joint.png)](Media/images/skye/tps/11-joint.png) [24.16 dB F243](Media/images/skye/tps/native/243_+0_+5.png) | [![proxy](Media/images/skye/proxy/11-joint.png)](Media/images/skye/proxy/11-joint.png) [24.43 dB F243](Media/images/skye/proxy/native/243_+0_+0.png) |

</details>
