# Projected controls experiment

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [Head checks CSV](results/readiness.csv)

## Paper summary

Projections reuse the neutral drawing. Italics show [PBR controls](../../benchmark/RESULTS.md) for comparison only. High image scores do not imply a complete head.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · TPS projection | 27.63 | 23.45 | 28.14 | 1.75 | 0.8434 | 0.6825 | 0.8199 | 0.0319 | 0.0600 | 0.0225 | 1.18 | +0.50 | 3.06 | 0.00221 | 2.11 | 3/5 |
| Heartwing · 2.5D puppet | 27.69 | 23.64 | 26.88 | 1.38 | 0.8311 | 0.6132 | 0.7671 | 0.0377 | 0.0689 | 0.0378 | 1.57 | +0.13 | 3.30 | 0.00231 | 1.48 | 0/5 |
| *Heartwing · Manual v02* | *24.15* | *20.85* | *23.02* | *3.05* | *0.7574* | *0.5627* | *0.6312* | *0.0530* | *0.0824* | *0.0394* | *2.01* | *+0.20* | *2.98* | *1.22089* | *8.39* | *5/5* |
| *Heartwing · MetaHuman MH.6* | *26.54* | *25.94* | *26.18* | *2.90* | *0.7991* | *0.7416* | *0.7570* | *0.0464* | *0.0575* | *0.0273* | *1.20* | *+0.77* | *3.01* | *0.00221* | *2.65* | *5/5* |
| Skye · TPS projection | 27.86 | 22.97 | 28.59 | 1.98 | 0.8516 | 0.6105 | 0.8063 | 0.0345 | 0.0519 | 0.0214 | 1.42 | +0.54 | 2.49 | 0.00221 | 2.06 | 3/5 |
| Skye · 2.5D puppet | 27.90 | 23.30 | 27.66 | 2.13 | 0.8387 | 0.5725 | 0.7529 | 0.0394 | 0.0587 | 0.0336 | 1.96 | +0.08 | 2.84 | 0.00231 | 1.29 | 0/5 |
| *Skye · MetaHuman MH.6* | *27.23* | *26.85* | *26.56* | *4.24* | *0.8365* | *0.7581* | *0.7429* | *0.0465* | *0.0370* | *0.0237* | *1.37* | *+0.77* | *2.58* | *0.00212* | *2.84* | *5/5* |

<details><summary>Eyes + brows: catchlights, contours, peaks and lower-lid rolls</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour uses visible upper and lower edges. Roll contour follows the groove below the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the span at each corner before fitting. All distances are in pixels. Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width. A missing render point costs that cap on both axes. Below: uncapped error on matched pairs only, matches / reference points and misses. A missing reference point is not scored.

| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · 2.5D puppet | 19/20 | 2.03 | 1.24 | 1.10 (20/22) | 15.10 / 7.93<br>Matched: 15.86 / 1.15<br>13/19 · Miss: 6 | 2.32 / 1.41<br>Matched: 2.32 / 1.41<br>18/18 · Miss: 0 | 1.62 / 1.03<br>Matched: 1.62 / 1.03<br>17/17 · Miss: 0 | 1.78 / 0.99<br>Matched: 1.78 / 0.99<br>20/20 · Miss: 0 |
| Heartwing · TPS projection | 19/20 | 1.24 | 1.03 | 1.03 (20/22) | 8.41 / 5.35<br>Matched: 4.71 / 0.84<br>15/19 · Miss: 4 | 2.30 / 0.76<br>Matched: 2.30 / 0.76<br>18/18 · Miss: 0 | 2.40 / 0.56<br>Matched: 2.40 / 0.56<br>17/17 · Miss: 0 | 1.38 / 0.91<br>Matched: 1.38 / 0.91<br>20/20 · Miss: 0 |
| Skye · 2.5D puppet | 17/20 | 2.05 | 1.25 | 2.19 (20/22) | 8.90 / 3.24<br>Matched: 7.28 / 0.99<br>18/20 · Miss: 2 | 3.30 / 1.57<br>Matched: 3.30 / 1.57<br>20/20 · Miss: 0 | 4.26 / 3.30<br>Matched: 2.69 / 1.66<br>12/13 · Miss: 1 | 2.60 / 2.14<br>Matched: 2.60 / 2.14<br>20/20 · Miss: 0 |
| Skye · TPS projection | 19/20 | 1.30 | 1.13 | 1.91 (20/22) | 9.46 / 5.43<br>Matched: 6.01 / 0.98<br>16/20 · Miss: 4 | 4.98 / 3.99<br>Matched: 1.81 / 0.65<br>17/20 · Miss: 3 | 0.69 / 1.31<br>Matched: 0.69 / 1.31<br>13/13 · Miss: 0 | 1.54 / 1.84<br>Matched: 1.54 / 1.84<br>20/20 · Miss: 0 |

</details>

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Head checks do not certify engine readiness.

Each strip shows front, side, back, mouth, dark, left light and right light.

## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/heartwing/tps/native/000_+0_+0.png) | 0.986 | 0.987 | 0.985 | 32.20 | 32.20 |
| 2.5D puppet | [01 Neutral](Media/images/heartwing/proxy/native/000_+0_+0.png) | 0.985 | 1.006 | 1.007 | 42.34 | 41.99 |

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
| TPS projection | 29.7720 | 30.60% | 12.8851 | 16.95% |
| 2.5D puppet | 10.0367 | 15.35% | 4.8669 | 8.96% |

- TPS projection: [measurements](results/heartwing/tps/readiness.json) · [mouth probe](Media/images/heartwing/tps/mouth-probe.png) · [lighting mask](Media/images/heartwing/tps/face-mask.png)
- 2.5D puppet: [measurements](results/heartwing/proxy/readiness.json) · [mouth probe](Media/images/heartwing/proxy/mouth-probe.png) · [lighting mask](Media/images/heartwing/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/heartwing/tps/transitions.csv) | 55/55 | 298/330 | 10 to 03 · mouthSmileRight · 162 |
| [2.5D puppet](results/heartwing/proxy/transitions.csv) | 55/55 | 313/330 | 10 to 08 · jawOpen · 47 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![tps](Media/images/heartwing/tps/01-joint.png)](Media/images/heartwing/tps/01-joint.png) [32.20 dB F0](Media/images/heartwing/tps/native/000_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/01-joint.png)](Media/images/heartwing/proxy/01-joint.png) [41.99 dB F0](Media/images/heartwing/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![tps](Media/images/heartwing/tps/02-joint.png)](Media/images/heartwing/tps/02-joint.png) [28.95 dB F29](Media/images/heartwing/tps/native/029_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/02-joint.png)](Media/images/heartwing/proxy/02-joint.png) [29.50 dB F28](Media/images/heartwing/proxy/native/028_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![tps](Media/images/heartwing/tps/03-joint.png)](Media/images/heartwing/tps/03-joint.png) [25.34 dB F52](Media/images/heartwing/tps/native/052_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/03-joint.png)](Media/images/heartwing/proxy/03-joint.png) [22.61 dB F52](Media/images/heartwing/proxy/native/052_+0_+5.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![tps](Media/images/heartwing/tps/04-joint.png)](Media/images/heartwing/tps/04-joint.png) [27.65 dB F80](Media/images/heartwing/tps/native/080_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/04-joint.png)](Media/images/heartwing/proxy/04-joint.png) [26.74 dB F81](Media/images/heartwing/proxy/native/081_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![tps](Media/images/heartwing/tps/05-joint.png)](Media/images/heartwing/tps/05-joint.png) [26.16 dB F102](Media/images/heartwing/tps/native/102_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/05-joint.png)](Media/images/heartwing/proxy/05-joint.png) [24.46 dB F102](Media/images/heartwing/proxy/native/102_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![tps](Media/images/heartwing/tps/06-joint.png)](Media/images/heartwing/tps/06-joint.png) [27.84 dB F127](Media/images/heartwing/tps/native/127_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/06-joint.png)](Media/images/heartwing/proxy/06-joint.png) [27.67 dB F129](Media/images/heartwing/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![tps](Media/images/heartwing/tps/07-joint.png)](Media/images/heartwing/tps/07-joint.png) [27.88 dB F150](Media/images/heartwing/tps/native/150_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/07-joint.png)](Media/images/heartwing/proxy/07-joint.png) [27.73 dB F148](Media/images/heartwing/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![tps](Media/images/heartwing/tps/08-joint.png)](Media/images/heartwing/tps/08-joint.png) [27.27 dB F174](Media/images/heartwing/tps/native/174_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/08-joint.png)](Media/images/heartwing/proxy/08-joint.png) [25.60 dB F173](Media/images/heartwing/proxy/native/173_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![tps](Media/images/heartwing/tps/09-joint.png)](Media/images/heartwing/tps/09-joint.png) [28.26 dB F198](Media/images/heartwing/tps/native/198_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/09-joint.png)](Media/images/heartwing/proxy/09-joint.png) [28.44 dB F201](Media/images/heartwing/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![tps](Media/images/heartwing/tps/10-joint.png)](Media/images/heartwing/tps/10-joint.png) [25.65 dB F225](Media/images/heartwing/tps/native/225_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/10-joint.png)](Media/images/heartwing/proxy/10-joint.png) [24.12 dB F222](Media/images/heartwing/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![tps](Media/images/heartwing/tps/11-joint.png)](Media/images/heartwing/tps/11-joint.png) [26.77 dB F243](Media/images/heartwing/tps/native/243_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/11-joint.png)](Media/images/heartwing/proxy/11-joint.png) [25.68 dB F243](Media/images/heartwing/proxy/native/243_+0_+0.png) |

</details>

## Skye

[Full-speed playback](Media/videos/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/skye/tps/native/000_+0_+0.png) | 0.991 | 0.990 | 0.989 | 33.02 | 32.99 |
| 2.5D puppet | [01 Neutral](Media/images/skye/proxy/native/000_+0_+0.png) | 1.000 | 1.000 | 1.000 | 44.23 | 44.23 |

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
| TPS projection | 29.9973 | 30.39% | 11.2757 | 17.26% |
| 2.5D puppet | 8.5579 | 14.00% | 5.8215 | 8.96% |

- TPS projection: [measurements](results/skye/tps/readiness.json) · [mouth probe](Media/images/skye/tps/mouth-probe.png) · [lighting mask](Media/images/skye/tps/face-mask.png)
- 2.5D puppet: [measurements](results/skye/proxy/readiness.json) · [mouth probe](Media/images/skye/proxy/mouth-probe.png) · [lighting mask](Media/images/skye/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/skye/tps/transitions.csv) | 55/55 | 298/330 | 10 to 03 · mouthSmileRight · 162 |
| [2.5D puppet](results/skye/proxy/transitions.csv) | 55/55 | 313/330 | 10 to 08 · jawOpen · 47 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![tps](Media/images/skye/tps/01-joint.png)](Media/images/skye/tps/01-joint.png) [32.99 dB F0](Media/images/skye/tps/native/000_+0_+0.png) | [![proxy](Media/images/skye/proxy/01-joint.png)](Media/images/skye/proxy/01-joint.png) [44.23 dB F0](Media/images/skye/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![tps](Media/images/skye/tps/02-joint.png)](Media/images/skye/tps/02-joint.png) [27.82 dB F33](Media/images/skye/tps/native/033_+0_+0.png) | [![proxy](Media/images/skye/proxy/02-joint.png)](Media/images/skye/proxy/02-joint.png) [27.81 dB F30](Media/images/skye/proxy/native/030_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![tps](Media/images/skye/tps/03-joint.png)](Media/images/skye/tps/03-joint.png) [25.65 dB F52](Media/images/skye/tps/native/052_+0_+0.png) | [![proxy](Media/images/skye/proxy/03-joint.png)](Media/images/skye/proxy/03-joint.png) [22.32 dB F52](Media/images/skye/proxy/native/052_+0_+5.png) |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![tps](Media/images/skye/tps/04-joint.png)](Media/images/skye/tps/04-joint.png) [29.63 dB F80](Media/images/skye/tps/native/080_+0_+0.png) | [![proxy](Media/images/skye/proxy/04-joint.png)](Media/images/skye/proxy/04-joint.png) [28.49 dB F81](Media/images/skye/proxy/native/081_+0_+0.png) |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![tps](Media/images/skye/tps/05-joint.png)](Media/images/skye/tps/05-joint.png) [27.14 dB F101](Media/images/skye/tps/native/101_+0_+5.png) | [![proxy](Media/images/skye/proxy/05-joint.png)](Media/images/skye/proxy/05-joint.png) [25.41 dB F101](Media/images/skye/proxy/native/101_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![tps](Media/images/skye/tps/06-joint.png)](Media/images/skye/tps/06-joint.png) [27.77 dB F129](Media/images/skye/tps/native/129_+0_+0.png) | [![proxy](Media/images/skye/proxy/06-joint.png)](Media/images/skye/proxy/06-joint.png) [27.95 dB F129](Media/images/skye/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![tps](Media/images/skye/tps/07-joint.png)](Media/images/skye/tps/07-joint.png) [28.10 dB F151](Media/images/skye/tps/native/151_+0_+0.png) | [![proxy](Media/images/skye/proxy/07-joint.png)](Media/images/skye/proxy/07-joint.png) [27.84 dB F148](Media/images/skye/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![tps](Media/images/skye/tps/08-joint.png)](Media/images/skye/tps/08-joint.png) [27.45 dB F176](Media/images/skye/tps/native/176_+0_-5.png) | [![proxy](Media/images/skye/proxy/08-joint.png)](Media/images/skye/proxy/08-joint.png) [25.26 dB F174](Media/images/skye/proxy/native/174_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![tps](Media/images/skye/tps/09-joint.png)](Media/images/skye/tps/09-joint.png) [29.56 dB F200](Media/images/skye/tps/native/200_+0_-5.png) | [![proxy](Media/images/skye/proxy/09-joint.png)](Media/images/skye/proxy/09-joint.png) [29.83 dB F201](Media/images/skye/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![tps](Media/images/skye/tps/10-joint.png)](Media/images/skye/tps/10-joint.png) [24.70 dB F224](Media/images/skye/tps/native/224_+0_+5.png) | [![proxy](Media/images/skye/proxy/10-joint.png)](Media/images/skye/proxy/10-joint.png) [23.08 dB F222](Media/images/skye/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![tps](Media/images/skye/tps/11-joint.png)](Media/images/skye/tps/11-joint.png) [25.61 dB F243](Media/images/skye/tps/native/243_+0_+0.png) | [![proxy](Media/images/skye/proxy/11-joint.png)](Media/images/skye/proxy/11-joint.png) [24.68 dB F243](Media/images/skye/proxy/native/243_+0_+0.png) |

</details>
