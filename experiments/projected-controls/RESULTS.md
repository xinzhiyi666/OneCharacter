# Projected controls experiment

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [Head checks CSV](results/readiness.csv)

## Paper summary

Projections reuse the neutral drawing. Italics show [PBR controls](../../benchmark/RESULTS.md) for comparison only. High image scores do not imply a complete head.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · TPS projection | 27.59 | 22.93 | 1.80 | 0.8463 | 0.6388 | 0.0340 | 0.0594 | 1.59 | +1.06 | 2.78 | 0.00194 | 1.57 | 3/5 |
| Heartwing · 2.5D puppet | 27.85 | 23.41 | 1.87 | 0.8427 | 0.6137 | 0.0357 | 0.0624 | 1.66 | +0.67 | 3.03 | 0.00207 | 1.42 | 0/5 |
| *Heartwing · Manual v02* | *24.15* | *20.85* | *3.05* | *0.7574* | *0.5627* | *0.0530* | *0.0824* | *2.01* | *+0.20* | *2.98* | *1.22089* | *8.39* | *5/5* |
| *Heartwing · MetaHuman MH.6* | *23.77* | *20.88* | *2.31* | *0.7608* | *0.5816* | *0.0593* | *0.0923* | *1.78* | *+0.56* | *2.69* | *0.00196* | *2.06* | *5/5* |
| Skye · TPS projection | 27.65 | 23.01 | 2.64 | 0.8543 | 0.6175 | 0.0363 | 0.0491 | 1.80 | +1.17 | 2.38 | 0.00193 | 1.52 | 3/5 |
| Skye · 2.5D puppet | 28.18 | 23.75 | 2.18 | 0.8493 | 0.6219 | 0.0371 | 0.0572 | 1.73 | +0.54 | 2.79 | 0.00207 | 1.34 | 0/5 |
| *Skye · MetaHuman MH.6* | *23.81* | *20.81* | *3.77* | *0.7739* | *0.5342* | *0.0527* | *0.0676* | *2.16* | *+0.40* | *2.51* | *0.00201* | *2.48* | *5/5* |

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Head checks do not certify engine readiness.

Each strip shows front, side, back, mouth, dark, left light and right light.

## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/heartwing/tps/native/000_+0_+0.png) | 0.985 | 0.986 | 0.984 | 35.12 | 35.02 |
| 2.5D puppet | [01 Neutral](Media/images/heartwing/proxy/native/000_+0_+0.png) | 0.995 | 0.994 | 1.007 | 42.43 | 42.43 |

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

- TPS projection: [measurements](results/heartwing/tps/readiness.json) · [mouth probe](Media/images/heartwing/tps/mouth-probe.png) · [lighting mask](Media/images/heartwing/tps/face-mask.png)
- 2.5D puppet: [measurements](results/heartwing/proxy/readiness.json) · [mouth probe](Media/images/heartwing/proxy/mouth-probe.png) · [lighting mask](Media/images/heartwing/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/heartwing/tps/transitions.csv) | 55/55 | 279/330 | 10 to 06 · jawOpen · 185 |
| [2.5D puppet](results/heartwing/proxy/transitions.csv) | 55/55 | 301/330 | 10 to 08 · jawOpen · 35 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![tps](Media/images/heartwing/tps/01-joint.png)](Media/images/heartwing/tps/01-joint.png) [35.02 dB F0](Media/images/heartwing/tps/native/000_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/01-joint.png)](Media/images/heartwing/proxy/01-joint.png) [42.43 dB F0](Media/images/heartwing/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![tps](Media/images/heartwing/tps/02-joint.png)](Media/images/heartwing/tps/02-joint.png) [29.65 dB F30](Media/images/heartwing/tps/native/030_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/02-joint.png)](Media/images/heartwing/proxy/02-joint.png) [30.06 dB F28](Media/images/heartwing/proxy/native/028_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![tps](Media/images/heartwing/tps/03-joint.png)](Media/images/heartwing/tps/03-joint.png) [24.58 dB F54](Media/images/heartwing/tps/native/054_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/03-joint.png)](Media/images/heartwing/proxy/03-joint.png) [22.82 dB F53](Media/images/heartwing/proxy/native/053_+0_+5.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![tps](Media/images/heartwing/tps/04-joint.png)](Media/images/heartwing/tps/04-joint.png) [27.10 dB F79](Media/images/heartwing/tps/native/079_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/04-joint.png)](Media/images/heartwing/proxy/04-joint.png) [26.59 dB F81](Media/images/heartwing/proxy/native/081_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![tps](Media/images/heartwing/tps/05-joint.png)](Media/images/heartwing/tps/05-joint.png) [26.09 dB F102](Media/images/heartwing/tps/native/102_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/05-joint.png)](Media/images/heartwing/proxy/05-joint.png) [24.85 dB F102](Media/images/heartwing/proxy/native/102_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![tps](Media/images/heartwing/tps/06-joint.png)](Media/images/heartwing/tps/06-joint.png) [27.54 dB F127](Media/images/heartwing/tps/native/127_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/06-joint.png)](Media/images/heartwing/proxy/06-joint.png) [27.50 dB F129](Media/images/heartwing/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![tps](Media/images/heartwing/tps/07-joint.png)](Media/images/heartwing/tps/07-joint.png) [26.94 dB F148](Media/images/heartwing/tps/native/148_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/07-joint.png)](Media/images/heartwing/proxy/07-joint.png) [27.41 dB F148](Media/images/heartwing/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![tps](Media/images/heartwing/tps/08-joint.png)](Media/images/heartwing/tps/08-joint.png) [26.76 dB F175](Media/images/heartwing/tps/native/175_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/08-joint.png)](Media/images/heartwing/proxy/08-joint.png) [25.65 dB F174](Media/images/heartwing/proxy/native/174_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![tps](Media/images/heartwing/tps/09-joint.png)](Media/images/heartwing/tps/09-joint.png) [27.88 dB F201](Media/images/heartwing/tps/native/201_+0_-5.png) | [![proxy](Media/images/heartwing/proxy/09-joint.png)](Media/images/heartwing/proxy/09-joint.png) [28.10 dB F201](Media/images/heartwing/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![tps](Media/images/heartwing/tps/10-joint.png)](Media/images/heartwing/tps/10-joint.png) [25.10 dB F222](Media/images/heartwing/tps/native/222_+0_+5.png) | [![proxy](Media/images/heartwing/proxy/10-joint.png)](Media/images/heartwing/proxy/10-joint.png) [24.55 dB F222](Media/images/heartwing/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![tps](Media/images/heartwing/tps/11-joint.png)](Media/images/heartwing/tps/11-joint.png) [26.82 dB F243](Media/images/heartwing/tps/native/243_+0_+0.png) | [![proxy](Media/images/heartwing/proxy/11-joint.png)](Media/images/heartwing/proxy/11-joint.png) [26.38 dB F243](Media/images/heartwing/proxy/native/243_+0_+0.png) |

</details>

## Skye

[Full-speed playback](Media/videos/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Fit input | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| TPS projection | [01 Neutral](Media/images/skye/tps/native/000_+0_+0.png) | 0.990 | 0.990 | 0.985 | 33.32 | 33.25 |
| 2.5D puppet | [01 Neutral](Media/images/skye/proxy/native/000_+0_+0.png) | 1.000 | 1.000 | 1.000 | 44.40 | 44.40 |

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

- TPS projection: [measurements](results/skye/tps/readiness.json) · [mouth probe](Media/images/skye/tps/mouth-probe.png) · [lighting mask](Media/images/skye/tps/face-mask.png)
- 2.5D puppet: [measurements](results/skye/proxy/readiness.json) · [mouth probe](Media/images/skye/proxy/mouth-probe.png) · [lighting mask](Media/images/skye/proxy/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [TPS projection](results/skye/tps/transitions.csv) | 55/55 | 278/330 | 10 to 06 · jawOpen · 185 |
| [2.5D puppet](results/skye/proxy/transitions.csv) | 55/55 | 301/330 | 10 to 08 · jawOpen · 35 |


</details>

<details><summary>Selected frames and native renders</summary>

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | TPS projection | 2.5D puppet |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![tps](Media/images/skye/tps/01-joint.png)](Media/images/skye/tps/01-joint.png) [33.25 dB F0](Media/images/skye/tps/native/000_+0_+0.png) | [![proxy](Media/images/skye/proxy/01-joint.png)](Media/images/skye/proxy/01-joint.png) [44.40 dB F0](Media/images/skye/proxy/native/000_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![tps](Media/images/skye/tps/02-joint.png)](Media/images/skye/tps/02-joint.png) [28.33 dB F33](Media/images/skye/tps/native/033_+0_+0.png) | [![proxy](Media/images/skye/proxy/02-joint.png)](Media/images/skye/proxy/02-joint.png) [28.90 dB F31](Media/images/skye/proxy/native/031_+0_+0.png) |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![tps](Media/images/skye/tps/03-joint.png)](Media/images/skye/tps/03-joint.png) [25.00 dB F53](Media/images/skye/tps/native/053_+0_+5.png) | [![proxy](Media/images/skye/proxy/03-joint.png)](Media/images/skye/proxy/03-joint.png) [23.07 dB F52](Media/images/skye/proxy/native/052_+0_+0.png) |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![tps](Media/images/skye/tps/04-joint.png)](Media/images/skye/tps/04-joint.png) [29.05 dB F81](Media/images/skye/tps/native/081_+0_+0.png) | [![proxy](Media/images/skye/proxy/04-joint.png)](Media/images/skye/proxy/04-joint.png) [28.21 dB F81](Media/images/skye/proxy/native/081_+0_-5.png) |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![tps](Media/images/skye/tps/05-joint.png)](Media/images/skye/tps/05-joint.png) [27.22 dB F102](Media/images/skye/tps/native/102_+0_+5.png) | [![proxy](Media/images/skye/proxy/05-joint.png)](Media/images/skye/proxy/05-joint.png) [26.94 dB F102](Media/images/skye/proxy/native/102_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![tps](Media/images/skye/tps/06-joint.png)](Media/images/skye/tps/06-joint.png) [27.05 dB F129](Media/images/skye/tps/native/129_+0_+0.png) | [![proxy](Media/images/skye/proxy/06-joint.png)](Media/images/skye/proxy/06-joint.png) [27.42 dB F129](Media/images/skye/proxy/native/129_+0_+0.png) |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![tps](Media/images/skye/tps/07-joint.png)](Media/images/skye/tps/07-joint.png) [27.48 dB F149](Media/images/skye/tps/native/149_+0_+0.png) | [![proxy](Media/images/skye/proxy/07-joint.png)](Media/images/skye/proxy/07-joint.png) [27.60 dB F148](Media/images/skye/proxy/native/148_+0_-5.png) |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![tps](Media/images/skye/tps/08-joint.png)](Media/images/skye/tps/08-joint.png) [27.26 dB F175](Media/images/skye/tps/native/175_+0_-5.png) | [![proxy](Media/images/skye/proxy/08-joint.png)](Media/images/skye/proxy/08-joint.png) [25.17 dB F175](Media/images/skye/proxy/native/175_+0_-5.png) |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![tps](Media/images/skye/tps/09-joint.png)](Media/images/skye/tps/09-joint.png) [29.92 dB F201](Media/images/skye/tps/native/201_+0_-5.png) | [![proxy](Media/images/skye/proxy/09-joint.png)](Media/images/skye/proxy/09-joint.png) [29.91 dB F201](Media/images/skye/proxy/native/201_+0_-5.png) |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![tps](Media/images/skye/tps/10-joint.png)](Media/images/skye/tps/10-joint.png) [24.12 dB F222](Media/images/skye/tps/native/222_+0_+5.png) | [![proxy](Media/images/skye/proxy/10-joint.png)](Media/images/skye/proxy/10-joint.png) [23.41 dB F222](Media/images/skye/proxy/native/222_+0_+0.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![tps](Media/images/skye/tps/11-joint.png)](Media/images/skye/tps/11-joint.png) [25.44 dB F243](Media/images/skye/tps/native/243_+0_+5.png) | [![proxy](Media/images/skye/proxy/11-joint.png)](Media/images/skye/proxy/11-joint.png) [24.93 dB F243](Media/images/skye/proxy/native/243_+0_+5.png) |

</details>
