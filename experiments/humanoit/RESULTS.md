# Humanoit: portrait vs scan

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [Head checks CSV](results/readiness.csv)

## Paper summary

Humanoit 2D fits one neutral portrait. Humanoit 3D fits the face surface of one neutral Rodin bust. Hair Studio uses SAFE-Hair for 2D and Follow mesh on an automatically separated wig for 3D. Italics show [existing rigs](../../benchmark/RESULTS.md) for context, not matched supervision.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Humanoit 2D (numbers only) | 19.97 | 17.51 | 4.15 | 0.7335 | 0.4088 | 0.0954 | 0.1228 | 3.36 | +0.28 | 2.91 | 0.00149 | 1.84 | 5/5 |
| Heartwing · Humanoit 3D | 21.75 | 18.64 | 8.85 | 0.7343 | 0.4691 | 0.0865 | 0.1202 | 3.07 | +0.34 | 2.99 | 0.00151 | 2.30 | 5/5 |
| *Heartwing · Manual v02* | *24.15* | *20.85* | *3.05* | *0.7574* | *0.5627* | *0.0530* | *0.0824* | *2.01* | *+0.20* | *2.98* | *1.22089* | *8.39* | *5/5* |
| *Heartwing · MetaHuman MH.6* | *25.86* | *24.04* | *2.97* | *0.7846* | *0.6916* | *0.0492* | *0.0703* | *1.33* | *+0.64* | *2.99* | *0.00218* | *2.48* | *5/5* |
| Skye · Humanoit 2D (numbers only) | 22.17 | 17.99 | 4.48 | 0.7700 | 0.3594 | 0.0715 | 0.0939 | 2.56 | +0.18 | 2.64 | 0.00148 | 1.85 | 5/5 |
| Skye · Humanoit 3D | 22.13 | 18.19 | 12.40 | 0.7718 | 0.4088 | 0.0857 | 0.1064 | 4.11 | +0.15 | 2.76 | 0.00144 | 2.30 | 5/5 |
| *Skye · MetaHuman MH.6* | *26.33* | *24.76* | *3.88* | *0.8198* | *0.7041* | *0.0529* | *0.0438* | *1.31* | *+0.63* | *2.51* | *0.00206* | *2.49* | *5/5* |

SAFE-Hair is a research-only comparison. Its media stay local. [Portrait scores](results/portrait/scores.csv) | [Checks](results/portrait/readiness.csv) | [Method and attribution](README.md#portrait-hair)

<details><summary>Eyes + brows: catchlights, contours and upper-lid peaks</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour: symmetric 2D distance on visible upper and lower edges, excluding hidden and inferred spans. Peak: mean absolute horizontal and vertical errors per measured eye. Closed or unresolved peaks are not zeroes. Coverage counts measured peaks out of two per available view.

| Actor / Method | Catchlight match ↑ | Eye contour (px) ↓ | Brow contour (px) ↓ | Peak ΔX (px) ↓ | Peak ΔY (px) ↓ | Peaks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · Humanoit 3D | 4/20 | 1.96 | 3.14 | 2.16 | 2.23 | 17/22 |
| Skye · Humanoit 3D | 1/20 | 2.41 | 1.90 | 4.05 | 2.60 | 20/22 |
| Heartwing · Humanoit 2D | 2/20 | 2.61 | 2.84 | 1.81 | 1.89 | 18/22 |
| Skye · Humanoit 2D | 0/20 | 2.21 | 2.01 | 1.97 | 2.17 | 20/22 |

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

[Eye and brow crops from the same selections](Media/images/heartwing-eyes-comparison.png) | [Lower-face outlines](Media/images/heartwing-contours-comparison.png)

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

[Eye and brow crops from the same selections](Media/images/skye-eyes-comparison.png) | [Lower-face outlines](Media/images/skye-contours-comparison.png)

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
