# Benchmark evidence

Open [the offline report](index.html) locally to inspect each selection. [Protocol & metric taxonomy](README.md) | [Scores CSV](results/scores.csv) | [Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | [Motion CSV](results/temporal.csv) | [3D readiness CSV](results/readiness.csv) | [Neck CSV](results/neck.csv)

## Paper summary (5 orthogonal axes)

One unified table covering all five paper evaluation axes: **(1) Identity & Appearance** (`PSNR`, `LPIPS`, `NME` over all 11 poses; `source5` for static scans), **(2) Expression Response** (`Gain` vs frozen neutral & `ΔNME` on 9 shared non-neutral poses), **(3) Motion Continuity** (`3D Jump` across threshold ε & `2D Flicker` peak compensated RGB residual), **(4) Neck Continuity** (`Neck Slip` P95 mm across 27 motions, with rigid control in parentheses), and **(5) 3D Asset Readiness** (5 binary hard gates). Auxiliary diagnostics (`SSIM`, lid/lip apertures, 24/192 Hz step convergence, jerk, per-motion neck) remain archived and verified in `results/*.csv`.

| Actor / Method | PSNR ↑ (dB) | LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Jump ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | 3D Ready |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Heartwing · Manual v02 | 23.20 | 0.059 | 2.01 | +0.25 | 3.03 | 2.3033 | 8.16 | 16.60 *(30.54)* | 5/5 |
| *Heartwing · Rodin scans (static, 5)* | *23.87* | *0.054* | *1.63* | — | — | — | — | — | — |

> [!NOTE]
> Joint PSNR uses one bounded frame and camera search per pose (best match, not blind prediction). Response, continuity, and readiness use fixed framing. Compare each rig's `Neck Slip` against its own rigid control in parentheses. See [projected controls](../experiments/projected-controls/README.md).
## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

Sources — **Manual v02**: [heartwing-animation-v02.blend](../baselines/face/heartwing-animation-v02.blend) · **Rodin scans**: [heartwing-rodin-v02-pbr-detail-10.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-pbr-detail-10.glb), [heartwing-laugh-rodin-agentic-detail10-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/laugh/heartwing-laugh-rodin-agentic-detail10-pbr.glb), [heartwing-surprise-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/surprise/heartwing-surprise-rodin-agentic-pbr.glb), [heartwing-tongue-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/tongue/heartwing-tongue-rodin-agentic-pbr.glb), [heartwing-blink-rodin-agentic-pbr.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/blink/heartwing-blink-rodin-agentic-pbr.glb).

### 3D asset readiness (5 hard gates)

| Method | Closure (Back %) ↑ | UV (P95) ↓ | Oral (% / Stretch ↓) | Parts (T / E / Tg mm) | Relight (Dark ↓ / L-R ↑) | Verdict | Proof |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Manual v02 | 94.9% | 1.39 | 45.2% / 10.2× | 16.3 / 6.4 / 28.7 | 0.1 / 116.6 | Pass (5/5) | [7-panel strip](Media/images/heartwing/manual/readiness.png) |

<details><summary>Continuity diagnostics: threshold stress test &amp; peak transition pairs</summary>

**Manual v02 threshold ablation.** At laugh weight 2/3 ± 0.00001, muting only the [laugh relief corrective](results/heartwing/manual/laugh-release.csv) reduces the 3D jump from `2.30333` to `0.00061 mm` (not used for any scored image).

Peaks were detected separately in each clip. Original edits have different timing, framing and lighting; do not treat their [residuals](results/archived.csv) as a matched ranking.

| Method | Clip | Pair | Peak RGB | Before | After |
| --- | --- | --- | ---: | --- | --- |
| Manual v02 | [Original MP4](results/heartwing/manual/mp4-residual.csv) | F74 to F75 | 7.639 | ![Before](Media/images/heartwing/manual/edit-before.png) | ![After](Media/images/heartwing/manual/edit-after.png) |
| Manual v02 | [Controlled](results/heartwing/manual/render-residual.csv) | F74 to F75 | 8.163 | ![Before](Media/images/heartwing/manual/residual-before.png) | ![After](Media/images/heartwing/manual/residual-after.png) |

</details>

### Selected frames

Exact inputs to Joint PSNR (zero-based frame index; open thumbnail for scored PNG or dB link for native Blender render).

| Target | Reference | Manual v02 | Rodin scans |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![manual](Media/images/heartwing/manual/01-joint.png)](Media/images/heartwing/manual/01-joint.png) [23.70 dB F0](Media/images/heartwing/manual/native/000_+0_+0.png) | [![rodin](Media/images/heartwing/rodin/01-scan.png)](Media/images/heartwing/rodin/01-scan.png) [24.27 dB](Media/images/heartwing/rodin/native/001_+0_+0.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![manual](Media/images/heartwing/manual/02-joint.png)](Media/images/heartwing/manual/02-joint.png) [22.71 dB F28](Media/images/heartwing/manual/native/028_+0_+5.png) |  |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![manual](Media/images/heartwing/manual/03-joint.png)](Media/images/heartwing/manual/03-joint.png) [22.89 dB F57](Media/images/heartwing/manual/native/057_+0_+0.png) | [![rodin](Media/images/heartwing/rodin/03-scan.png)](Media/images/heartwing/rodin/03-scan.png) [23.31 dB](Media/images/heartwing/rodin/native/003_+0_+0.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![manual](Media/images/heartwing/manual/04-joint.png)](Media/images/heartwing/manual/04-joint.png) [23.76 dB F81](Media/images/heartwing/manual/native/081_+0_-5.png) |  |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![manual](Media/images/heartwing/manual/05-joint.png)](Media/images/heartwing/manual/05-joint.png) [23.75 dB F105](Media/images/heartwing/manual/native/105_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/05-scan.png)](Media/images/heartwing/rodin/05-scan.png) [24.52 dB](Media/images/heartwing/rodin/native/005_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![manual](Media/images/heartwing/manual/06-joint.png)](Media/images/heartwing/manual/06-joint.png) [23.42 dB F129](Media/images/heartwing/manual/native/129_+0_+0.png) |  |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![manual](Media/images/heartwing/manual/07-joint.png)](Media/images/heartwing/manual/07-joint.png) [23.10 dB F150](Media/images/heartwing/manual/native/150_+0_+0.png) |  |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![manual](Media/images/heartwing/manual/08-joint.png)](Media/images/heartwing/manual/08-joint.png) [23.93 dB F177](Media/images/heartwing/manual/native/177_+0_-5.png) |  |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![manual](Media/images/heartwing/manual/09-joint.png)](Media/images/heartwing/manual/09-joint.png) [24.43 dB F196](Media/images/heartwing/manual/native/196_+0_-5.png) |  |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![manual](Media/images/heartwing/manual/10-joint.png)](Media/images/heartwing/manual/10-joint.png) [21.87 dB F222](Media/images/heartwing/manual/native/222_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/10-scan.png)](Media/images/heartwing/rodin/10-scan.png) [23.97 dB](Media/images/heartwing/rodin/native/010_+0_-5.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![manual](Media/images/heartwing/manual/11-joint.png)](Media/images/heartwing/manual/11-joint.png) [21.65 dB F243](Media/images/heartwing/manual/native/243_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/11-scan.png)](Media/images/heartwing/rodin/11-scan.png) [23.29 dB](Media/images/heartwing/rodin/native/011_+0_+0.png) |
