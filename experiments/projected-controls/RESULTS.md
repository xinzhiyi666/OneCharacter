# Projected controls experiment

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [Head checks CSV](results/readiness.csv)

## Paper summary

Projections reuse the neutral drawing. Italics show [PBR controls](../../benchmark/RESULTS.md) for comparison only. High image scores do not imply a complete head.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · TPS projection | 27.85 | 23.59 | 1.82 | 0.8486 | 0.6778 | 0.0330 | 0.0576 | 1.29 | +0.56 | 3.04 | 0.00218 | 1.81 | 3/5 |
| Heartwing · 2.5D puppet | 28.11 | 24.20 | 1.52 | 0.8459 | 0.6579 | 0.0362 | 0.0614 | 1.42 | +0.50 | 3.10 | 0.00150 | 1.40 | 0/5 |
| *Heartwing · Manual v02* | *24.15* | *20.85* | *3.05* | *0.7574* | *0.5627* | *0.0530* | *0.0824* | *2.01* | *+0.20* | *2.98* | *1.22089* | *8.39* | *5/5* |
| *Heartwing · MetaHuman MH.6* | *25.86* | *24.04* | *2.97* | *0.7846* | *0.6916* | *0.0492* | *0.0703* | *1.33* | *+0.64* | *2.99* | *0.00218* | *2.48* | *5/5* |
| Skye · TPS projection | 27.85 | 23.10 | 1.98 | 0.8542 | 0.6260 | 0.0348 | 0.0498 | 1.39 | +0.80 | 2.41 | 0.00218 | 1.90 | 3/5 |
| Skye · 2.5D puppet | 28.22 | 23.90 | 1.88 | 0.8485 | 0.6464 | 0.0376 | 0.0551 | 1.65 | +0.35 | 2.68 | 0.00150 | 1.26 | 0/5 |
| *Skye · MetaHuman MH.6* | *26.33* | *24.76* | *3.88* | *0.8198* | *0.7041* | *0.0529* | *0.0438* | *1.31* | *+0.63* | *2.51* | *0.00206* | *2.49* | *5/5* |

<details><summary>Eyes + brows: catchlights, contours and upper-lid peaks</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour: symmetric 2D distance on visible upper and lower edges, excluding hidden and inferred spans. Peak: mean absolute horizontal and vertical errors per measured eye. Closed or unresolved peaks are not zeroes. Coverage counts measured peaks out of two per available view.

| Actor / Method | Catchlight match ↑ | Eye contour (px) ↓ | Brow contour (px) ↓ | Peak ΔX (px) ↓ | Peak ΔY (px) ↓ | Peaks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · 2.5D puppet | 18/20 | 1.90 | 1.10 | 3.22 | 1.79 | 15/22 |
| Heartwing · TPS projection | 20/20 | 1.29 | 0.96 | 2.35 | 0.93 | 18/22 |
| Skye · 2.5D puppet | 17/20 | 1.79 | 1.06 | 4.01 | 1.67 | 16/22 |
| Skye · TPS projection | 20/20 | 1.24 | 0.98 | 2.56 | 0.79 | 20/22 |

</details>

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Head checks do not certify engine readiness.

Each strip shows front, side, back, mouth, dark, left light and right light.

## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/heartwing/tps/native/000_+0_+0.png) | 0.989 | 0.994 | 1.007 | 34.16 | 34.17 |
| 2.5D puppet | [01 Neutral](Media/images/heartwing/proxy/native/000_+0_+0.png) | 1.005 | 1.006 | 1.007 | 42.46 | 42.46 |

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
| TPS projection | 33.0835 | 30.59% | 12.9753 | 16.77% |
| 2.5D puppet | 10.0367 | 15.35% | 4.8670 | 8.96% |

- TPS projection: [measurements](results/heartwing/tps/readiness.json) · [mouth probe](Media/images/heartwing/tps/mouth-probe.png) · [lighting mask](Media/images/heartwing/tps/face-mask.png)
- 2.5D puppet: [measurements](results/heartwing/proxy/readiness.json) · [mouth probe](Media/images/heartwing/proxy/mouth-probe.png) · [lighting mask](Media/images/heartwing/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/heartwing/tps/transitions.csv) | 55/55 | 302/330 | 10 to 03 · mouthSmileRight · 162 |
| [2.5D puppet](results/heartwing/proxy/transitions.csv) | 55/55 | 306/330 | 08 to 05 · browInnerUp · 43 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![tps](Media/images/heartwing/tps/01-joint.png)](Media/images/heartwing/tps/01-joint.png) [34.17 dB F0](Media/images/heartwing/tps/native/000_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/01-joint.png)](Media/images/heartwing/proxy/01-joint.png) [42.46 dB F0](Media/images/heartwing/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![tps](Media/images/heartwing/tps/02-joint.png)](Media/images/heartwing/tps/02-joint.png) [29.54 dB F28](Media/images/heartwing/tps/native/028_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/02-joint.png)](Media/images/heartwing/proxy/02-joint.png) [30.42 dB F28](Media/images/heartwing/proxy/native/028_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![tps](Media/images/heartwing/tps/03-joint.png)](Media/images/heartwing/tps/03-joint.png) [25.59 dB F52](Media/images/heartwing/tps/native/052_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/03-joint.png)](Media/images/heartwing/proxy/03-joint.png) [22.98 dB F52](Media/images/heartwing/proxy/native/052_+0_+5.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![tps](Media/images/heartwing/tps/04-joint.png)](Media/images/heartwing/tps/04-joint.png) [28.03 dB F80](Media/images/heartwing/tps/native/080_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/04-joint.png)](Media/images/heartwing/proxy/04-joint.png) [27.35 dB F81](Media/images/heartwing/proxy/native/081_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![tps](Media/images/heartwing/tps/05-joint.png)](Media/images/heartwing/tps/05-joint.png) [25.96 dB F102](Media/images/heartwing/tps/native/102_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/05-joint.png)](Media/images/heartwing/proxy/05-joint.png) [24.59 dB F102](Media/images/heartwing/proxy/native/102_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![tps](Media/images/heartwing/tps/06-joint.png)](Media/images/heartwing/tps/06-joint.png) [27.91 dB F127](Media/images/heartwing/tps/native/127_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/06-joint.png)](Media/images/heartwing/proxy/06-joint.png) [28.02 dB F129](Media/images/heartwing/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![tps](Media/images/heartwing/tps/07-joint.png)](Media/images/heartwing/tps/07-joint.png) [27.54 dB F148](Media/images/heartwing/tps/native/148_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/07-joint.png)](Media/images/heartwing/proxy/07-joint.png) [28.09 dB F148](Media/images/heartwing/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![tps](Media/images/heartwing/tps/08-joint.png)](Media/images/heartwing/tps/08-joint.png) [27.28 dB F174](Media/images/heartwing/tps/native/174_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/08-joint.png)](Media/images/heartwing/proxy/08-joint.png) [26.18 dB F174](Media/images/heartwing/proxy/native/174_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![tps](Media/images/heartwing/tps/09-joint.png)](Media/images/heartwing/tps/09-joint.png) [28.44 dB F198](Media/images/heartwing/tps/native/198_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/09-joint.png)](Media/images/heartwing/proxy/09-joint.png) [28.56 dB F201](Media/images/heartwing/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![tps](Media/images/heartwing/tps/10-joint.png)](Media/images/heartwing/tps/10-joint.png) [24.91 dB F222](Media/images/heartwing/tps/native/222_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/10-joint.png)](Media/images/heartwing/proxy/10-joint.png) [24.47 dB F222](Media/images/heartwing/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![tps](Media/images/heartwing/tps/11-joint.png)](Media/images/heartwing/tps/11-joint.png) [27.02 dB F243](Media/images/heartwing/tps/native/243_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/11-joint.png)](Media/images/heartwing/proxy/11-joint.png) [26.10 dB F243](Media/images/heartwing/proxy/native/243_+0_+0.png) |

</details>

## Skye

[Full-speed playback](Media/videos/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/skye/tps/native/000_+0_+0.png) | 1.000 | 1.000 | 1.000 | 33.51 | 33.51 |
| 2.5D puppet | [01 Neutral](Media/images/skye/proxy/native/000_+0_+0.png) | 1.000 | 1.000 | 1.000 | 44.19 | 44.19 |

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
| TPS projection | 27.2813 | 30.17% | 11.1073 | 16.93% |
| 2.5D puppet | 8.5581 | 14.00% | 5.8215 | 8.96% |

- TPS projection: [measurements](results/skye/tps/readiness.json) · [mouth probe](Media/images/skye/tps/mouth-probe.png) · [lighting mask](Media/images/skye/tps/face-mask.png)
- 2.5D puppet: [measurements](results/skye/proxy/readiness.json) · [mouth probe](Media/images/skye/proxy/mouth-probe.png) · [lighting mask](Media/images/skye/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/skye/tps/transitions.csv) | 55/55 | 302/330 | 10 to 03 · mouthSmileRight · 162 |
| [2.5D puppet](results/skye/proxy/transitions.csv) | 55/55 | 306/330 | 08 to 05 · browInnerUp · 43 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![tps](Media/images/skye/tps/01-joint.png)](Media/images/skye/tps/01-joint.png) [33.51 dB F0](Media/images/skye/tps/native/000_+0_+0.png) | [![proxy](Media/images/skye/proxy/01-joint.png)](Media/images/skye/proxy/01-joint.png) [44.19 dB F0](Media/images/skye/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![tps](Media/images/skye/tps/02-joint.png)](Media/images/skye/tps/02-joint.png) [27.96 dB F33](Media/images/skye/tps/native/033_+0_+0.png) | [![proxy](Media/images/skye/proxy/02-joint.png)](Media/images/skye/proxy/02-joint.png) [28.62 dB F31](Media/images/skye/proxy/native/031_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![tps](Media/images/skye/tps/03-joint.png)](Media/images/skye/tps/03-joint.png) [25.78 dB F52](Media/images/skye/tps/native/052_+0_+0.png) | [![proxy](Media/images/skye/proxy/03-joint.png)](Media/images/skye/proxy/03-joint.png) [22.90 dB F52](Media/images/skye/proxy/native/052_+0_+5.png) |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![tps](Media/images/skye/tps/04-joint.png)](Media/images/skye/tps/04-joint.png) [29.83 dB F81](Media/images/skye/tps/native/081_+0_+0.png) | [![proxy](Media/images/skye/proxy/04-joint.png)](Media/images/skye/proxy/04-joint.png) [28.85 dB F81](Media/images/skye/proxy/native/081_+0_+0.png) |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![tps](Media/images/skye/tps/05-joint.png)](Media/images/skye/tps/05-joint.png) [26.73 dB F101](Media/images/skye/tps/native/101_+0_+5.png) | [![proxy](Media/images/skye/proxy/05-joint.png)](Media/images/skye/proxy/05-joint.png) [25.98 dB F101](Media/images/skye/proxy/native/101_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![tps](Media/images/skye/tps/06-joint.png)](Media/images/skye/tps/06-joint.png) [27.81 dB F129](Media/images/skye/tps/native/129_+0_+0.png) | [![proxy](Media/images/skye/proxy/06-joint.png)](Media/images/skye/proxy/06-joint.png) [27.99 dB F129](Media/images/skye/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![tps](Media/images/skye/tps/07-joint.png)](Media/images/skye/tps/07-joint.png) [27.76 dB F148](Media/images/skye/tps/native/148_+0_+0.png) | [![proxy](Media/images/skye/proxy/07-joint.png)](Media/images/skye/proxy/07-joint.png) [28.10 dB F148](Media/images/skye/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![tps](Media/images/skye/tps/08-joint.png)](Media/images/skye/tps/08-joint.png) [27.40 dB F176](Media/images/skye/tps/native/176_+0_-5.png) | [![proxy](Media/images/skye/proxy/08-joint.png)](Media/images/skye/proxy/08-joint.png) [25.59 dB F176](Media/images/skye/proxy/native/176_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![tps](Media/images/skye/tps/09-joint.png)](Media/images/skye/tps/09-joint.png) [29.53 dB F198](Media/images/skye/tps/native/198_+0_+0.png) | [![proxy](Media/images/skye/proxy/09-joint.png)](Media/images/skye/proxy/09-joint.png) [30.05 dB F201](Media/images/skye/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![tps](Media/images/skye/tps/10-joint.png)](Media/images/skye/tps/10-joint.png) [24.22 dB F225](Media/images/skye/tps/native/225_+0_+0.png) | [![proxy](Media/images/skye/proxy/10-joint.png)](Media/images/skye/proxy/10-joint.png) [23.25 dB F222](Media/images/skye/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![tps](Media/images/skye/tps/11-joint.png)](Media/images/skye/tps/11-joint.png) [25.85 dB F243](Media/images/skye/tps/native/243_+0_+0.png) | [![proxy](Media/images/skye/proxy/11-joint.png)](Media/images/skye/proxy/11-joint.png) [24.94 dB F243](Media/images/skye/proxy/native/243_+0_+0.png) |

</details>
