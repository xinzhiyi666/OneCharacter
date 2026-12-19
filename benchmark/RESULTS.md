# Benchmark evidence

[Offline report](index.html) | [Protocol](README.md) | [Scores CSV](results/comparison/scores.csv) | [Subsets CSV](results/comparison/summary.csv) | [Response CSV](results/comparison/response.csv) | [Motion CSV](results/comparison/temporal.csv) | [Head checks CSV](results/comparison/readiness.csv) | [Neck CSV](results/comparison/neck.csv)

## Paper summary (5 axes)

Image metrics use the same full-face selections. Rigs cover all 11 expressions; Rodin averages only the available stills (count shown). Blank cells are unmeasured. Contour is the symmetric distance between independently traced lower faces on the 384 px crop.

| Actor / Method | Face PSNR ↑ (dB) | Eyes + brows ↑ (dB) | Mouth PSNR ↑ (dB) | Ears PSNR ↑ (dB) | Contour ↓ (px) | Face SSIM ↑ | Eyes + brows SSIM ↑ | Mouth SSIM ↑ | Ears SSIM ↑ | Face LPIPS ↓ | Eyes + brows LPIPS ↓ | Mouth LPIPS ↓ | Ears LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Residual ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | Head Checks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Manual v02 | 23.67 | 20.70 | 22.58 | 19.85 | 2.71 | 0.7496 | 0.5408 | 0.6007 | 0.5023 | 0.0659 | 0.0810 | 0.0410 | 0.0596 | 2.03 | +0.22 | 3.01 | 1.22089 | 7.83 | 16.60 (30.54) | 5/5 |
| [Heartwing · MetaHuman MH.6](../experiments/metahuman/RESULTS.md#heartwing) | 26.91 | 26.18 | 27.95 | 23.42 | 4.16 | 0.8084 | 0.7433 | 0.7912 | 0.6652 | 0.0528 | 0.0589 | 0.0233 | 0.0452 | 1.37 | +0.56 | 3.05 | 0.00248 | 2.68 | 7.23 (54.32) | 5/5 |
| Heartwing · Humanoit 2D (numbers only) | 19.58 | 17.64 | 22.71 | 16.04 | 3.89 | 0.7287 | 0.4260 | 0.7278 | 0.2558 | 0.1177 | 0.1219 | 0.0537 | 0.1031 | 3.01 | +0.25 | 2.94 | 0.00149 | 1.77 | — | 5/5 |
| [Heartwing · Humanoit 3D](../experiments/humanoit/RESULTS.md#heartwing) | 20.74 | 18.60 | 22.59 | 15.24 | 11.15 | 0.7250 | 0.4779 | 0.6796 | 0.3348 | 0.1094 | 0.1225 | 0.0483 | 0.0986 | 3.64 | +0.19 | 3.03 | 0.00151 | 2.23 | — | 5/5 |
| Heartwing · Rodin scans (static, 5/11) | 23.60 | 21.82 | 22.43 | 19.22 | 2.48 | 0.7666 | 0.6201 | 0.6362 | 0.4856 | 0.0678 | 0.0700 | 0.0454 | 0.0708 | 1.60 |  |  |  |  |  |  |
| [Skye · MetaHuman MH.6](../experiments/metahuman/RESULTS.md#skye) | 27.40 | 27.01 | 27.76 | 20.98 | 3.97 | 0.8421 | 0.7707 | 0.7659 | 0.4781 | 0.0517 | 0.0356 | 0.0179 | 0.0556 | 1.34 | +0.59 | 2.57 | 0.00212 | 2.68 | 41.04 (98.62; [62/72](../experiments/metahuman/results/skye/metahuman/contact.csv)) | 5/5 |
| Skye · Humanoit 2D (numbers only) | 21.00 | 17.91 | 20.88 | 15.02 | 5.27 | 0.7416 | 0.3591 | 0.6488 | 0.2251 | 0.0849 | 0.0942 | 0.0587 | 0.0778 | 3.07 | -0.11 | 2.62 | 0.00148 | 1.88 | — | 5/5 |
| [Skye · Humanoit 3D](../experiments/humanoit/RESULTS.md#skye) | 20.75 | 18.10 | 21.57 | 13.46 | 11.85 | 0.7566 | 0.4032 | 0.6957 | 0.2193 | 0.0975 | 0.1073 | 0.0559 | 0.0876 | 3.86 | +0.10 | 2.78 | 0.00144 | 2.25 | — | 5/5 |
| Skye · Rodin scans (static, 1/11) | 26.57 | 23.80 | 26.17 | 20.15 | 3.35 | 0.8579 | 0.7231 | 0.7926 | 0.6585 | 0.0394 | 0.0319 | 0.0138 | 0.0544 | 1.49 |  |  |  |  |  |  |

Humanoit 2D inputs (original 01 crops): [Heartwing](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-v02-neutral-source.png) / [Skye](../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-v02-neutral-source.png). SAFE-Hair is a research-only comparison. Its media stay local. [Portrait scores](../experiments/humanoit/results/portrait/scores.csv) | [Checks](../experiments/humanoit/results/portrait/readiness.csv) | [Method and attribution](../experiments/humanoit/README.md#portrait-hair)

<details><summary>Eyes + brows and ears: catchlights, contours, peaks and lower-lid rolls</summary>

Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' upper and lower margins and visible folds. Where a crease merges or is indistinct its curve follows that image's upper margin. Tinted bands show the separation. No eye-only realignment.

Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness are not scored. Per-eye decisions in scores.csv are drawing/render.

Brow contour uses visible upper and lower edges. Roll contour follows the groove below the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the span at each corner before fitting. All distances are in pixels. Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width or visible ear height. A missing render point costs that cap on both axes. Below: uncapped error on matched pairs only, matches / reference points and misses. A missing reference point is not scored.

Ear contour: symmetric outer-rim error per visible reference ear, capped at half its visible height. Ear low: bottom of the visible arc, centred across the contiguous 0.5 px plateau. An undetected render rim costs the cap. Parentheses: matched / visible reference ears.

| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Ear contour ↓ (px) | Ear low ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Heartwing · Manual v02 | 17/20 | 1.48 | 1.78 | 1.12 (19/22) | 2.56 (22/22) | 3.35 / 3.70<br>Matched: 3.35 / 3.70<br>22/22 · Miss: 0 | 15.10 / 7.95<br>Matched: 13.48 / 1.27<br>13/19 · Miss: 6 | 3.62 / 3.59<br>Matched: 1.20 / 1.17<br>16/18 · Miss: 2 | 2.20 / 1.00<br>Matched: 2.20 / 1.00<br>17/17 · Miss: 0 | 3.23 / 2.21<br>Matched: 2.17 / 1.10<br>19/20 · Miss: 1 |
| Heartwing · MetaHuman MH.6 | 20/20 | 0.82 | 0.62 | 0.67 (19/22) | 3.07 (22/22) | 2.00 / 2.98<br>Matched: 2.00 / 2.98<br>22/22 · Miss: 0 | 5.88 / 3.21<br>Matched: 3.86 / 0.88<br>17/19 · Miss: 2 | 1.45 / 0.62<br>Matched: 1.45 / 0.62<br>18/18 · Miss: 0 | 2.69 / 1.91<br>Matched: 1.50 / 0.67<br>16/17 · Miss: 1 | 2.43 / 1.56<br>Matched: 1.37 / 0.45<br>19/20 · Miss: 1 |
| Heartwing · Humanoit 3D | 0/20 | 2.17 | 3.54 | n/a (0/22) | 11.72 (22/22) | 7.92 / 9.45<br>Matched: 7.92 / 9.45<br>22/22 · Miss: 0 | 18.77 / 16.62<br>Matched: 12.47 / 1.80<br>5/19 · Miss: 14 | 4.29 / 4.39<br>Matched: 2.00 / 2.12<br>16/18 · Miss: 2 | 1.83 / 1.96<br>Matched: 1.83 / 1.96<br>17/17 · Miss: 0 | 22.12 / 22.12<br>Matched: n/a<br>0/20 · Miss: 20 |
| Heartwing · Rodin scans | 6/8 | 1.00 | 1.47 | 0.93 (8/10) | 3.26 (10/10) | 3.32 / 1.99<br>Matched: 3.32 / 1.99<br>10/10 · Miss: 0 | 7.88 / 4.77<br>Matched: 6.34 / 2.11<br>7/8 · Miss: 1 | 2.87 / 0.97<br>Matched: 2.87 / 0.97<br>8/8 · Miss: 0 | 5.45 / 4.26<br>Matched: 2.18 / 0.76<br>5/6 · Miss: 1 | 3.37 / 0.70<br>Matched: 3.37 / 0.70<br>8/8 · Miss: 0 |
| Skye · MetaHuman MH.6 | 20/20 | 0.72 | 0.54 | 1.16 (20/22) | 4.72 (22/22) | 3.83 / 5.65<br>Matched: 4.30 / 7.69<br>22/22 · Miss: 0 | 13.53 / 12.71<br>Matched: 2.25 / 0.43<br>9/20 · Miss: 11 | 1.35 / 0.69<br>Matched: 1.35 / 0.69<br>20/20 · Miss: 0 | 1.54 / 0.93<br>Matched: 1.54 / 0.93<br>13/13 · Miss: 0 | 2.20 / 1.07<br>Matched: 2.20 / 1.07<br>20/20 · Miss: 0 |
| Skye · Humanoit 3D | 3/20 | 2.24 | 1.97 | 2.85 (4/22) | 24.41 (3/22) | 23.84 / 24.02<br>Matched: 14.77 / 14.34<br>3/22 · Miss: 19 | 8.87 / 1.71<br>Matched: 9.20 / 1.71<br>20/20 · Miss: 0 | 3.81 / 2.42<br>Matched: 3.81 / 2.42<br>20/20 · Miss: 0 | 1.44 / 1.93<br>Matched: 1.44 / 1.93<br>13/13 · Miss: 0 | 19.80 / 19.68<br>Matched: 3.66 / 2.87<br>3/20 · Miss: 17 |
| Skye · Rodin scans | 2/2 | 1.04 | 0.49 | 0.59 (2/2) | 3.71 (2/2) | 6.75 / 3.18<br>Matched: 6.75 / 3.18<br>2/2 · Miss: 0 | 14.06 / 12.13<br>Matched: 4.45 / 0.59<br>1/2 · Miss: 1 | 2.19 / 2.81<br>Matched: 2.19 / 2.81<br>2/2 · Miss: 0 | 1.55 / 0.64<br>Matched: 1.55 / 0.64<br>2/2 · Miss: 0 | 1.05 / 0.72<br>Matched: 1.05 / 0.72<br>2/2 · Miss: 0 |
| Heartwing · Humanoit 2D | 0/20 | 2.48 | 2.48 | n/a (0/22) | 6.98 (22/22) | 6.60 / 2.45<br>Matched: 6.60 / 2.45<br>22/22 · Miss: 0 | 14.27 / 12.48<br>Matched: 6.85 / 3.44<br>10/19 · Miss: 9 | 1.49 / 1.89<br>Matched: 1.49 / 1.89<br>18/18 · Miss: 0 | 3.61 / 4.57<br>Matched: 3.61 / 4.57<br>17/17 · Miss: 0 | 22.12 / 22.12<br>Matched: n/a<br>0/20 · Miss: 20 |
| Skye · Humanoit 2D | 0/20 | 2.47 | 1.69 | n/a (0/22) | 6.51 (11/22) | 5.75 / 8.45<br>Matched: 4.29 / 9.69<br>11/22 · Miss: 11 | 6.45 / 1.72<br>Matched: 6.45 / 1.72<br>20/20 · Miss: 0 | 3.67 / 2.02<br>Matched: 3.67 / 2.02<br>20/20 · Miss: 0 | 3.47 / 3.29<br>Matched: 3.47 / 3.29<br>13/13 · Miss: 0 | 22.55 / 22.55<br>Matched: n/a<br>0/20 · Miss: 20 |

</details>

All published animated rigs passing **5/5** head checks for that character are shown. Linked rows open the originating experiment. Static scans are reference only.

**All 11 expressions:** Heartwing [faces](Media/images/heartwing-comparison.webp) / [eyes + brows](Media/images/heartwing-eyes-comparison.webp) / [mouth](Media/images/heartwing-mouth-comparison.webp) / [ears](Media/images/heartwing-ears-comparison.webp) / [outlines](Media/images/heartwing-contours-comparison.webp) / [eye contours](Media/images/heartwing-eye-contours-comparison.webp) / [brow contours](Media/images/heartwing-brow-contours-comparison.webp) | Skye [faces](Media/images/skye-comparison.webp) / [eyes + brows](Media/images/skye-eyes-comparison.webp) / [mouth](Media/images/skye-mouth-comparison.webp) / [ears](Media/images/skye-ears-comparison.webp) / [outlines](Media/images/skye-contours-comparison.webp) / [eye contours](Media/images/skye-eye-contours-comparison.webp) / [brow contours](Media/images/skye-brow-contours-comparison.webp)

Color gains are locked per rig (01) or per independent Rodin GLB (its own target). Static fits are in-sample references, not animated results. PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for response. 3D residual is the P95 of 55 transition peaks at 192 Hz. Neck slip: skinned P95 (rigid P95; coverage if partial). Only observed sectors count. Compare [measurements](results/comparison/neck.csv) on matching sectors. Head checks do not certify engine readiness.

[Humanoit 2D and 3D](../experiments/humanoit/RESULTS.md) | [Projected controls](../experiments/projected-controls/RESULTS.md)

## Heartwing

[Full-speed playback](Media/videos/comparison/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/comparison/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Manual v02 | [01 Neutral](Media/images/heartwing/manual/native/000_+0_+0.png) | 1.263 | 1.155 | 1.081 | 22.49 | 24.37 |
| MetaHuman MH.6 | [01 Neutral](Media/images/heartwing/metahuman/native/000_+0_+0.png) | 1.210 | 1.175 | 1.122 | 24.44 | 27.51 |
| Humanoit 3D | [01 Neutral](Media/images/heartwing/humanoit-3d/native/000_+0_+0.png) | 1.848 | 1.492 | 1.404 | 16.85 | 21.00 |
| Rodin scans | [01 Neutral](Media/images/heartwing/rodin/native/001_+0_+0.png) | 1.213 | 1.088 | 1.027 | 23.11 | 24.43 |
| Rodin scans | [03 Laugh](Media/images/heartwing/rodin/native/003_+0_+0.png) | 0.935 | 0.992 | 0.955 | 22.96 | 23.00 |
| Rodin scans | [05 Surprised](Media/images/heartwing/rodin/native/005_+0_+0.png) | 1.017 | 1.022 | 0.989 | 23.86 | 23.91 |
| Rodin scans | [10 Tongue extension](Media/images/heartwing/rodin/native/010_+0_+0.png) | 1.119 | 1.139 | 1.102 | 22.81 | 23.41 |
| Rodin scans | [11 Relaxed blink](Media/images/heartwing/rodin/native/011_+0_+0.png) | 1.181 | 1.087 | 1.027 | 22.20 | 23.27 |

[Raw and balanced images](Media/images/heartwing-calibration.webp)

</details>

[![Heartwing reference, animated rigs and available static scans](Media/images/heartwing-comparison.webp)](Media/images/heartwing-comparison.webp)

[Eyes + brows](Media/images/heartwing-eyes-comparison.webp) | [Mouth](Media/images/heartwing-mouth-comparison.webp) | [Ears](Media/images/heartwing-ears-comparison.webp) | [Lower-face outlines](Media/images/heartwing-contours-comparison.webp)

<details><summary>Sources and head checks</summary>

**Manual v02**: [heartwing-animation-v02.blend](../baselines/face/heartwing-animation-v02.blend)

**MetaHuman MH.6**: [Experiment](../experiments/metahuman/RESULTS.md#heartwing), [heartwing-expressions-v02-frontal.png](../inputs/heartwing/raw/expressions/heartwing-expressions-v02-frontal.png), [10-max-tongue.png](../inputs/heartwing/raw/expressions/10-max-tongue.png), [11-closed-eyes.png](../inputs/heartwing/raw/expressions/11-closed-eyes.png), [heartwing-rodin-v02-pbr-detail-10.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-pbr-detail-10.glb), [selection-shaded.png](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/selection-shaded.png), [heartwing-accurig-body.blend](../inputs/heartwing/intermediate/accurig/heartwing-accurig-body.blend), [expressions-24fps.csv](../inputs/controls/face/expressions-24fps.csv), [isolated-52-24fps.csv](../inputs/controls/face/isolated-52-24fps.csv), [build.py](../experiments/metahuman/build.py), [materials.py](../experiments/metahuman/materials.py), [ear_fit.py](../experiments/metahuman/ear_fit.py), [portrait.py](../experiments/metahuman/portrait.py), [portrait_rgb.csv](../experiments/metahuman/portrait_rgb.csv), [orbit.py](../experiments/metahuman/orbit.py), [orbit_fit.csv](../experiments/metahuman/orbit_fit.csv), [skin_fit.py](../experiments/metahuman/skin_fit.py), [skin_gain.csv](../experiments/metahuman/skin_gain.csv), [heartwing_skin.csv](../experiments/metahuman/heartwing_skin.csv), [finish.py](../experiments/metahuman/finish.py), [fringe.py](../experiments/metahuman/fringe.py), [tongue.py](../experiments/metahuman/tongue.py), [auricle.csv](../experiments/metahuman/auricle.csv), [accurig-mixamo-24fps.csv](../inputs/controls/body/accurig-mixamo-24fps.csv)

**Humanoit 3D**: [Experiment](../experiments/humanoit/RESULTS.md#heartwing), [heartwing-rodin-v02-pbr-detail-10.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-pbr-detail-10.glb), [001_+0_+0.png](../benchmark/Media/images/heartwing/rodin/native/001_+0_+0.png), [rodin_hair.py](../tools/_internal/rodin_hair.py), [prepare_wig.py](../experiments/humanoit/hair-study/prepare_wig.py), [fit.mjs](../experiments/humanoit/fit.mjs), [adapter.py](../experiments/humanoit/adapter.py), [experiment_checks.py](../tools/_internal/bench/experiment_checks.py), [blender_task.py](../tools/_internal/bench/blender_task.py)

**Rodin scans**: [heartwing-rodin-v02-pbr-detail-10.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-pbr-detail-10.glb), [heartwing-laugh-rodin-agentic-detail10-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/laugh/heartwing-laugh-rodin-agentic-detail10-pbr.glb), [heartwing-surprise-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/surprise/heartwing-surprise-rodin-agentic-pbr.glb), [heartwing-tongue-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/tongue/heartwing-tongue-rodin-agentic-pbr.glb), [heartwing-blink-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/blink/heartwing-blink-rodin-agentic-pbr.glb)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Manual v02 | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/heartwing/manual/readiness.png) |
| MetaHuman MH.6 | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/heartwing/metahuman/readiness.png) |
| Humanoit 3D | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/heartwing/humanoit-3d/readiness.png) |
| Humanoit 2D | Pass | Pass | Pass | Pass | Pass | [Checks CSV](../experiments/humanoit/results/portrait/readiness.csv) |

UV checks use neutral surface area (P95 ≤ 3.5, smear ≤ 15%). The original triangle-count figures are for comparison only.

| Method | UV P95 by area | Smear by area | P95 by count | Smear by count |
| --- | ---: | ---: | ---: | ---: |
| Manual v02 | 1.2730 | 0.20% | 1.3934 | 0.85% |
| MetaHuman MH.6 | 2.3638 | 0.16% | 2.8394 | 2.79% |
| Humanoit 3D | 3.1020 | 2.66% | 4.1502 | 5.50% |
| Humanoit 2D | 2.5470 | 0.55% | 3.4273 | 3.99% |

- Manual v02: [measurements](results/heartwing/manual/readiness.json) · [mouth probe](Media/images/heartwing/manual/mouth-probe.png) · [lighting mask](Media/images/heartwing/manual/face-mask.png)
  An overlay covers all 768 samples. 33.85% reach the 8 mm recess; none hits a separate tooth. At peak laugh the available jaw and tongue probes give zero median change in visible depth. The checks do not certify visible articulation.
- MetaHuman MH.6: [measurements](../experiments/metahuman/results/heartwing/metahuman/readiness.json) · [mouth probe](Media/images/heartwing/metahuman/mouth-probe.png) · [lighting mask](Media/images/heartwing/metahuman/face-mask.png)
- Humanoit 3D: UV P95 by triangle count 4.1502 in 4096 x 2048 texel space (6.2381 assuming a square). [Fit receipt](../experiments/humanoit/results/heartwing/humanoit-3d/origin.json)
- Humanoit 3D: [measurements](../experiments/humanoit/results/heartwing/humanoit-3d/readiness.json) · [mouth probe](Media/images/heartwing/humanoit-3d/mouth-probe.png) · [lighting mask](Media/images/heartwing/humanoit-3d/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [Manual v02](results/heartwing/manual/transitions.csv) | 55/55 | 287/330 | 05 to 03 · eyeBlinkRight · 113 |
| [MetaHuman MH.6](../experiments/metahuman/results/heartwing/metahuman/transitions.csv) | 55/55 | 298/330 | 10 to 05 · mouthSmileRight · 147 |
| [Humanoit 3D](../experiments/humanoit/results/heartwing/humanoit-3d/transitions.csv) | 55/55 | 286/330 | 08 to 03 · jawOpen · 149 |
| [Humanoit 2D](../experiments/humanoit/results/portrait/temporal.csv) | 55/55 | 273/330 | 08 to 03 · jawOpen · 148 |

**Manual v02 threshold ablation.** At laugh weight 2/3 ± 0.00001, muting only the [laugh relief corrective](results/heartwing/manual/laugh-release.csv) changes the left smile threshold step from `2.30333` to `0.00061 mm` (not used for any scored image).

Peaks were detected separately in each clip. Original edits have different timing, framing and lighting; do not treat their [residuals](results/archived.csv) as a matched ranking.

| Method | Clip | Pair | Peak RGB | Before | After |
| --- | --- | --- | ---: | --- | --- |
| Manual v02 | [Original MP4](results/heartwing/manual/mp4-residual.csv) | F74 to F75 | 7.639 | ![Before](Media/images/heartwing/manual/edit-before.png) | ![After](Media/images/heartwing/manual/edit-after.png) |
| Manual v02 | [Controlled](results/heartwing/manual/render-residual.csv) | F74 to F75 | 7.826 | ![Before](Media/images/heartwing/manual/residual-before.png) | ![After](Media/images/heartwing/manual/residual-after.png) |

</details>

### Selected frames

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | Manual v02 | MetaHuman MH.6 | Humanoit 3D | Rodin scans |
| --- | --- |  --- | --- | --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![manual](Media/images/heartwing/manual/01-joint.png)](Media/images/heartwing/manual/01-joint.png) [24.37 dB F0](Media/images/heartwing/manual/native/000_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/01-joint.png)](Media/images/heartwing/metahuman/01-joint.png) [27.51 dB F0](Media/images/heartwing/metahuman/native/000_+0_+5.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/01-joint.png)](Media/images/heartwing/humanoit-3d/01-joint.png) [21.00 dB F0](Media/images/heartwing/humanoit-3d/native/000_-5_+0.png) | [![rodin](Media/images/heartwing/rodin/01-scan.png)](Media/images/heartwing/rodin/01-scan.png) [24.43 dB](Media/images/heartwing/rodin/native/001_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![manual](Media/images/heartwing/manual/02-joint.png)](Media/images/heartwing/manual/02-joint.png) [23.56 dB F28](Media/images/heartwing/manual/native/028_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/02-joint.png)](Media/images/heartwing/metahuman/02-joint.png) [27.52 dB F32](Media/images/heartwing/metahuman/native/032_+0_+5.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/02-joint.png)](Media/images/heartwing/humanoit-3d/02-joint.png) [20.97 dB F31](Media/images/heartwing/humanoit-3d/native/031_-5_+0.png) |  |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![manual](Media/images/heartwing/manual/03-joint.png)](Media/images/heartwing/manual/03-joint.png) [23.11 dB F57](Media/images/heartwing/manual/native/057_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/03-joint.png)](Media/images/heartwing/metahuman/03-joint.png) [25.83 dB F53](Media/images/heartwing/metahuman/native/053_+0_+5.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/03-joint.png)](Media/images/heartwing/humanoit-3d/03-joint.png) [19.99 dB F53](Media/images/heartwing/humanoit-3d/native/053_+0_-5.png) | [![rodin](Media/images/heartwing/rodin/03-scan.png)](Media/images/heartwing/rodin/03-scan.png) [23.00 dB](Media/images/heartwing/rodin/native/003_+0_+0.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![manual](Media/images/heartwing/manual/04-joint.png)](Media/images/heartwing/manual/04-joint.png) [23.80 dB F80](Media/images/heartwing/manual/native/080_+0_-5.png) | [![metahuman](Media/images/heartwing/metahuman/04-joint.png)](Media/images/heartwing/metahuman/04-joint.png) [27.45 dB F81](Media/images/heartwing/metahuman/native/081_+0_+0.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/04-joint.png)](Media/images/heartwing/humanoit-3d/04-joint.png) [21.14 dB F79](Media/images/heartwing/humanoit-3d/native/079_-5_+0.png) |  |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![manual](Media/images/heartwing/manual/05-joint.png)](Media/images/heartwing/manual/05-joint.png) [24.27 dB F103](Media/images/heartwing/manual/native/103_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/05-joint.png)](Media/images/heartwing/metahuman/05-joint.png) [26.40 dB F102](Media/images/heartwing/metahuman/native/102_+0_+5.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/05-joint.png)](Media/images/heartwing/humanoit-3d/05-joint.png) [20.56 dB F103](Media/images/heartwing/humanoit-3d/native/103_-5_+0.png) | [![rodin](Media/images/heartwing/rodin/05-scan.png)](Media/images/heartwing/rodin/05-scan.png) [23.91 dB](Media/images/heartwing/rodin/native/005_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![manual](Media/images/heartwing/manual/06-joint.png)](Media/images/heartwing/manual/06-joint.png) [23.88 dB F129](Media/images/heartwing/manual/native/129_+0_+5.png) | [![metahuman](Media/images/heartwing/metahuman/06-joint.png)](Media/images/heartwing/metahuman/06-joint.png) [28.13 dB F129](Media/images/heartwing/metahuman/native/129_+0_+5.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/06-joint.png)](Media/images/heartwing/humanoit-3d/06-joint.png) [21.43 dB F129](Media/images/heartwing/humanoit-3d/native/129_-5_+0.png) |  |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![manual](Media/images/heartwing/manual/07-joint.png)](Media/images/heartwing/manual/07-joint.png) [23.66 dB F148](Media/images/heartwing/manual/native/148_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/07-joint.png)](Media/images/heartwing/metahuman/07-joint.png) [27.42 dB F153](Media/images/heartwing/metahuman/native/153_+0_+0.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/07-joint.png)](Media/images/heartwing/humanoit-3d/07-joint.png) [21.51 dB F153](Media/images/heartwing/humanoit-3d/native/153_-5_+0.png) |  |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![manual](Media/images/heartwing/manual/08-joint.png)](Media/images/heartwing/manual/08-joint.png) [24.25 dB F177](Media/images/heartwing/manual/native/177_+0_-5.png) | [![metahuman](Media/images/heartwing/metahuman/08-joint.png)](Media/images/heartwing/metahuman/08-joint.png) [27.15 dB F177](Media/images/heartwing/metahuman/native/177_+0_+0.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/08-joint.png)](Media/images/heartwing/humanoit-3d/08-joint.png) [20.91 dB F174](Media/images/heartwing/humanoit-3d/native/174_+0_-5.png) |  |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![manual](Media/images/heartwing/manual/09-joint.png)](Media/images/heartwing/manual/09-joint.png) [24.83 dB F196](Media/images/heartwing/manual/native/196_+0_-5.png) | [![metahuman](Media/images/heartwing/metahuman/09-joint.png)](Media/images/heartwing/metahuman/09-joint.png) [27.96 dB F199](Media/images/heartwing/metahuman/native/199_+0_+0.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/09-joint.png)](Media/images/heartwing/humanoit-3d/09-joint.png) [21.11 dB F199](Media/images/heartwing/humanoit-3d/native/199_+0_-5.png) |  |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![manual](Media/images/heartwing/manual/10-joint.png)](Media/images/heartwing/manual/10-joint.png) [22.20 dB F222](Media/images/heartwing/manual/native/222_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/10-joint.png)](Media/images/heartwing/metahuman/10-joint.png) [25.29 dB F225](Media/images/heartwing/metahuman/native/225_+0_+5.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/10-joint.png)](Media/images/heartwing/humanoit-3d/10-joint.png) [19.80 dB F222](Media/images/heartwing/humanoit-3d/native/222_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/10-scan.png)](Media/images/heartwing/rodin/10-scan.png) [23.41 dB](Media/images/heartwing/rodin/native/010_+0_-5.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![manual](Media/images/heartwing/manual/11-joint.png)](Media/images/heartwing/manual/11-joint.png) [22.48 dB F243](Media/images/heartwing/manual/native/243_+0_+0.png) | [![metahuman](Media/images/heartwing/metahuman/11-joint.png)](Media/images/heartwing/metahuman/11-joint.png) [25.35 dB F243](Media/images/heartwing/metahuman/native/243_+0_+0.png) | [![humanoit-3d](Media/images/heartwing/humanoit-3d/11-joint.png)](Media/images/heartwing/humanoit-3d/11-joint.png) [19.75 dB F243](Media/images/heartwing/humanoit-3d/native/243_-5_+0.png) | [![rodin](Media/images/heartwing/rodin/11-scan.png)](Media/images/heartwing/rodin/11-scan.png) [23.27 dB](Media/images/heartwing/rodin/native/011_+0_+0.png) |

## Skye

[Full-speed playback](Media/videos/comparison/skye-expressions.mp4) | [Quarter-speed laugh release](Media/videos/comparison/skye-release.mp4) | [BS estimates](results/skye/ref/detected.csv)

<details><summary>Color calibration and matched raw scores</summary>

After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB (its own reference). The front render is the fit input. Raw and balanced scores below use the same selected camera for that pose, not necessarily the frontal camera.

| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MetaHuman MH.6 | [01 Neutral](Media/images/skye/metahuman/native/000_+0_+0.png) | 1.257 | 1.245 | 1.273 | 23.52 | 28.95 |
| Humanoit 3D | [01 Neutral](Media/images/skye/humanoit-3d/native/000_+0_+0.png) | 1.858 | 1.581 | 1.633 | 16.33 | 21.35 |
| Rodin scans | [01 Neutral](Media/images/skye/rodin/native/001_+0_+0.png) | 1.519 | 1.476 | 1.546 | 19.49 | 26.57 |

[Raw and balanced images](Media/images/skye-calibration.webp)

</details>

[![Skye reference, animated rigs and available static scans](Media/images/skye-comparison.webp)](Media/images/skye-comparison.webp)

[Eyes + brows](Media/images/skye-eyes-comparison.webp) | [Mouth](Media/images/skye-mouth-comparison.webp) | [Ears](Media/images/skye-ears-comparison.webp) | [Lower-face outlines](Media/images/skye-contours-comparison.webp)

<details><summary>Sources and head checks</summary>

**MetaHuman MH.6**: [Experiment](../experiments/metahuman/RESULTS.md#skye), [skye-expressions-v02-frontal.png](../inputs/skye/raw/expressions/skye-expressions-v02-frontal.png), [10-max-tongue.png](../inputs/skye/raw/expressions/10-max-tongue.png), [11-closed-eyes.png](../inputs/skye/raw/expressions/11-closed-eyes.png), [skye-neutral-pbr-detail-10.glb](../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-pbr-detail-10.glb), [selection-shaded.png](../inputs/skye/intermediate/rodin/3d-modeling/neutral/selection-shaded.png), [skye-accurig-body.blend](../inputs/skye/intermediate/accurig/skye-accurig-body.blend), [expressions-24fps.csv](../inputs/controls/face/expressions-24fps.csv), [isolated-52-24fps.csv](../inputs/controls/face/isolated-52-24fps.csv), [build.py](../experiments/metahuman/build.py), [materials.py](../experiments/metahuman/materials.py), [ear_fit.py](../experiments/metahuman/ear_fit.py), [portrait.py](../experiments/metahuman/portrait.py), [portrait_rgb.csv](../experiments/metahuman/portrait_rgb.csv), [orbit.py](../experiments/metahuman/orbit.py), [orbit_fit.csv](../experiments/metahuman/orbit_fit.csv), [skin_fit.py](../experiments/metahuman/skin_fit.py), [skin_gain.csv](../experiments/metahuman/skin_gain.csv), [skye_skin.csv](../experiments/metahuman/skye_skin.csv), [finish.py](../experiments/metahuman/finish.py), [fringe.py](../experiments/metahuman/fringe.py), [tongue.py](../experiments/metahuman/tongue.py), [auricle.csv](../experiments/metahuman/auricle.csv), [skye_brow_contrast.csv](../experiments/metahuman/skye_brow_contrast.csv), [selection-shaded.png](../inputs/skye/intermediate/rodin/3d-modeling/body/selection-shaded.png), [accurig-mixamo-24fps.csv](../inputs/controls/body/accurig-mixamo-24fps.csv)

**Humanoit 3D**: [Experiment](../experiments/humanoit/RESULTS.md#skye), [skye-neutral-pbr-detail-10.glb](../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-pbr-detail-10.glb), [001_+0_+0.png](../benchmark/Media/images/skye/rodin/native/001_+0_+0.png), [rodin_hair.py](../tools/_internal/rodin_hair.py), [prepare_wig.py](../experiments/humanoit/hair-study/prepare_wig.py), [fit.mjs](../experiments/humanoit/fit.mjs), [adapter.py](../experiments/humanoit/adapter.py), [experiment_checks.py](../tools/_internal/bench/experiment_checks.py), [blender_task.py](../tools/_internal/bench/blender_task.py)

**Rodin scans**: [skye-neutral-pbr-detail-10.glb](../inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-pbr-detail-10.glb)

| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| MetaHuman MH.6 | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/skye/metahuman/readiness.png) |
| Humanoit 3D | Pass | Pass | Pass | Pass | Pass | [7-panel strip](Media/images/skye/humanoit-3d/readiness.png) |
| Humanoit 2D | Pass | Pass | Pass | Pass | Pass | [Checks CSV](../experiments/humanoit/results/portrait/readiness.csv) |

UV checks use neutral surface area (P95 ≤ 3.5, smear ≤ 15%). The original triangle-count figures are for comparison only.

| Method | UV P95 by area | Smear by area | P95 by count | Smear by count |
| --- | ---: | ---: | ---: | ---: |
| MetaHuman MH.6 | 2.5629 | 0.32% | 3.0664 | 3.04% |
| Humanoit 3D | 3.4002 | 3.05% | 4.4972 | 6.78% |
| Humanoit 2D | 2.5828 | 0.57% | 3.4899 | 4.14% |

- MetaHuman MH.6: [measurements](../experiments/metahuman/results/skye/metahuman/readiness.json) · [mouth probe](Media/images/skye/metahuman/mouth-probe.png) · [lighting mask](Media/images/skye/metahuman/face-mask.png)
- Humanoit 3D: UV P95 by triangle count 4.4972 in 4096 x 2048 texel space (6.8198 assuming a square). [Fit receipt](../experiments/humanoit/results/skye/humanoit-3d/origin.json)
- Humanoit 3D: [measurements](../experiments/humanoit/results/skye/humanoit-3d/readiness.json) · [mouth probe](Media/images/skye/humanoit-3d/mouth-probe.png) · [lighting mask](Media/images/skye/humanoit-3d/face-mask.png)

</details>

<details><summary>Continuity diagnostics and transition coverage</summary>

| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |
| --- | ---: | ---: | --- |
| [MetaHuman MH.6](../experiments/metahuman/results/skye/metahuman/transitions.csv) | 55/55 | 304/330 | 10 to 03 · mouthSmileLeft · 162 |
| [Humanoit 3D](../experiments/humanoit/results/skye/humanoit-3d/transitions.csv) | 55/55 | 285/330 | 08 to 03 · jawOpen · 37 |
| [Humanoit 2D](../experiments/humanoit/results/portrait/temporal.csv) | 55/55 | 273/330 | 08 to 03 · jawOpen · 39 |


</details>

### Selected frames

Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).

| Target | Reference | MetaHuman MH.6 | Humanoit 3D | Rodin scans |
| --- | --- |  --- | --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/skye/ref/01.png)](Media/images/skye/ref/01.png) | [![metahuman](Media/images/skye/metahuman/01-joint.png)](Media/images/skye/metahuman/01-joint.png) [28.95 dB F0](Media/images/skye/metahuman/native/000_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/01-joint.png)](Media/images/skye/humanoit-3d/01-joint.png) [21.35 dB F0](Media/images/skye/humanoit-3d/native/000_+0_+0.png) | [![rodin](Media/images/skye/rodin/01-scan.png)](Media/images/skye/rodin/01-scan.png) [26.57 dB](Media/images/skye/rodin/native/001_-5_+0.png) |
| 02 Smile | [![02 Smile](Media/images/skye/ref/02.png)](Media/images/skye/ref/02.png) | [![metahuman](Media/images/skye/metahuman/02-joint.png)](Media/images/skye/metahuman/02-joint.png) [29.59 dB F33](Media/images/skye/metahuman/native/033_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/02-joint.png)](Media/images/skye/humanoit-3d/02-joint.png) [21.11 dB F30](Media/images/skye/humanoit-3d/native/030_-5_+0.png) |  |
| 03 Laugh | [![03 Laugh](Media/images/skye/ref/03.png)](Media/images/skye/ref/03.png) | [![metahuman](Media/images/skye/metahuman/03-joint.png)](Media/images/skye/metahuman/03-joint.png) [27.81 dB F56](Media/images/skye/metahuman/native/056_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/03-joint.png)](Media/images/skye/humanoit-3d/03-joint.png) [20.37 dB F53](Media/images/skye/humanoit-3d/native/053_-5_+0.png) |  |
| 04 Focused | [![04 Focused](Media/images/skye/ref/04.png)](Media/images/skye/ref/04.png) | [![metahuman](Media/images/skye/metahuman/04-joint.png)](Media/images/skye/metahuman/04-joint.png) [28.59 dB F81](Media/images/skye/metahuman/native/081_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/04-joint.png)](Media/images/skye/humanoit-3d/04-joint.png) [21.48 dB F81](Media/images/skye/humanoit-3d/native/081_+0_-5.png) |  |
| 05 Surprised | [![05 Surprised](Media/images/skye/ref/05.png)](Media/images/skye/ref/05.png) | [![metahuman](Media/images/skye/metahuman/05-joint.png)](Media/images/skye/metahuman/05-joint.png) [27.54 dB F101](Media/images/skye/metahuman/native/101_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/05-joint.png)](Media/images/skye/humanoit-3d/05-joint.png) [20.39 dB F102](Media/images/skye/humanoit-3d/native/102_+0_+5.png) |  |
| 06 Worried | [![06 Worried](Media/images/skye/ref/06.png)](Media/images/skye/ref/06.png) | [![metahuman](Media/images/skye/metahuman/06-joint.png)](Media/images/skye/metahuman/06-joint.png) [28.15 dB F129](Media/images/skye/metahuman/native/129_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/06-joint.png)](Media/images/skye/humanoit-3d/06-joint.png) [21.00 dB F129](Media/images/skye/humanoit-3d/native/129_-5_+0.png) |  |
| 07 Sad | [![07 Sad](Media/images/skye/ref/07.png)](Media/images/skye/ref/07.png) | [![metahuman](Media/images/skye/metahuman/07-joint.png)](Media/images/skye/metahuman/07-joint.png) [27.15 dB F151](Media/images/skye/metahuman/native/151_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/07-joint.png)](Media/images/skye/humanoit-3d/07-joint.png) [21.03 dB F152](Media/images/skye/humanoit-3d/native/152_-5_+0.png) |  |
| 08 Angry | [![08 Angry](Media/images/skye/ref/08.png)](Media/images/skye/ref/08.png) | [![metahuman](Media/images/skye/metahuman/08-joint.png)](Media/images/skye/metahuman/08-joint.png) [26.57 dB F177](Media/images/skye/metahuman/native/177_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/08-joint.png)](Media/images/skye/humanoit-3d/08-joint.png) [21.23 dB F176](Media/images/skye/humanoit-3d/native/176_+0_-5.png) |  |
| 09 Resolved | [![09 Resolved](Media/images/skye/ref/09.png)](Media/images/skye/ref/09.png) | [![metahuman](Media/images/skye/metahuman/09-joint.png)](Media/images/skye/metahuman/09-joint.png) [27.73 dB F199](Media/images/skye/metahuman/native/199_-5_+0.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/09-joint.png)](Media/images/skye/humanoit-3d/09-joint.png) [21.37 dB F198](Media/images/skye/humanoit-3d/native/198_+0_-5.png) |  |
| 10 Tongue extension | [![10 Tongue extension](Media/images/skye/ref/10.png)](Media/images/skye/ref/10.png) | [![metahuman](Media/images/skye/metahuman/10-joint.png)](Media/images/skye/metahuman/10-joint.png) [24.40 dB F225](Media/images/skye/metahuman/native/225_+0_+5.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/10-joint.png)](Media/images/skye/humanoit-3d/10-joint.png) [19.43 dB F222](Media/images/skye/humanoit-3d/native/222_+0_+0.png) |  |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/skye/ref/11.png)](Media/images/skye/ref/11.png) | [![metahuman](Media/images/skye/metahuman/11-joint.png)](Media/images/skye/metahuman/11-joint.png) [24.88 dB F243](Media/images/skye/metahuman/native/243_+0_+5.png) | [![humanoit-3d](Media/images/skye/humanoit-3d/11-joint.png)](Media/images/skye/humanoit-3d/11-joint.png) [19.51 dB F243](Media/images/skye/humanoit-3d/native/243_+0_+0.png) |  |
