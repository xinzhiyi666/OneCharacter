# Benchmark evidence

Open [the offline report](index.html) locally to inspect each selection. [Protocol](README.md) | [Every selected image and camera](results/scores.csv) | [Subset scores](results/summary.csv) | [Motion](results/temporal.csv) | [3D readiness](results/readiness.csv)

Joint PSNR = one bounded frame and camera search per pose, averaged in dB. It measures a best match, not a blind prediction. Video and response checks use fixed framing. Rodin scans use independent geometry and are shown only as still references.

## Heartwing

[Full-speed playback](Media/videos/heartwing-expressions.mp4) | [Quarter-speed laugh release](Media/videos/heartwing-release.mp4) | [BS estimates](results/heartwing/ref/detected.csv)

| Method | Poses | Joint PSNR (dB) | Source |
| --- | ---: | ---: | --- |
| Manual v02 | 11 | 20.02 | [heartwing-animation-v02.blend](../baselines/face/heartwing-animation-v02.blend) |

**Rodin scans (static only):** 19.95 dB on 5 distinct scans.

[heartwing-rodin-v02-shaded-detail-10.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/neutral/heartwing-rodin-v02-shaded-detail-10.glb)<br>[heartwing-laugh-rodin-agentic-detail10-shaded.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/laugh/heartwing-laugh-rodin-agentic-detail10-shaded.glb)<br>[heartwing-surprise-rodin-agentic-shaded.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/surprise/heartwing-surprise-rodin-agentic-shaded.glb)<br>[heartwing-tongue-rodin-agentic-shaded.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/tongue/heartwing-tongue-rodin-agentic-shaded.glb)<br>[heartwing-blink-rodin-agentic-shaded.glb](../inputs/heartwing/intermediate/rodin/3d-modeling/blink/heartwing-blink-rodin-agentic-shaded.glb)

### Driven vs frozen

Fixed camera on the [nine shared non-neutral poses](results/response-poses.csv) (02-09, 11). Positive gain means the driven expression beats the same rig held at neutral. Movement errors compare 29 landmark displacements from neutral, in fractions of outer-eye span.

| Method | Gain dB | Improved | Movement error | Frozen error | Detected |
| --- | ---: | ---: | ---: | ---: | ---: |
| Manual v02 | +0.41 | 8/9 | 2.95% | 3.62% | 9/9 |

### Motion continuity

| Method | Active probes | Peak step 24 / 192 Hz (mm) | Threshold jump (mm) | Worst frame |
| --- | ---: | ---: | ---: | ---: |
| Manual v02 | 287/330 | 4.311 / 2.527 | 2.30333 | 75 |

**Manual v02 stress test.** At laugh weight 2/3 +/- 0.00001, muting only the [laugh relief corrective](results/heartwing/manual/laugh-release.csv) changes the jump from 2.30333 to 0.00061 mm. This ablation is not used for any scored image.

Peak and jump use the left smile probe during laugh release. Worst frame uses motion-compensated RGB residual on the full controlled sequence.

### 3D asset readiness

Objective five-gate check for game-ready 3D character assets: 3D back-head closure, conformal UV unwrap, split-lip oral cavity, articulated teeth/eyes, and relightable PBR skin. See [projected controls](../experiments/projected-controls/README.md).
| Method | Depth (mm) | Back % | UV P95 | Oral % | Stretch P99 | Teeth / Eye / Tongue (mm) | Dark | L-R RMS | Verdict | Proof |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Manual v02 | 246.9 | 94.9% | 1.39 | 45.2% | 10.18x | 16.3 / 6.4 / 28.7 | 75.6 | 12.6 | Baked-lit 3D (4/5) | [7-panel strip](Media/images/heartwing/manual/readiness.png) |

<details><summary>Peak transitions: original edits and controlled rerenders</summary>

Peaks were detected separately in each clip. Original edits have different timing, framing and lighting; do not treat their [residuals](results/archived.csv) as a matched ranking.

| Method | Clip | Pair | Peak RGB | Before | After |
| --- | --- | --- | ---: | --- | --- |
| Manual v02 | [Original MP4](results/heartwing/manual/mp4-residual.csv) | F74 to F75 | 7.639 | ![Before](Media/images/heartwing/manual/edit-before.png) | ![After](Media/images/heartwing/manual/edit-after.png) |
| Manual v02 | [Controlled](results/heartwing/manual/render-residual.csv) | F74 to F75 | 7.748 | ![Before](Media/images/heartwing/manual/residual-before.png) | ![After](Media/images/heartwing/manual/residual-after.png) |

</details>

### Selected frames

These are the exact inputs to PSNR after the joint search. Open a thumbnail for the scored PNG or the dB link for the native Blender frame. The frame numbers are zero-based. Blank entries have no corresponding scan.

| Target | Reference | Manual v02 | Rodin scans |
| --- | --- |  --- | --- |
| 01 Neutral | [![01 Neutral](Media/images/heartwing/ref/01.png)](Media/images/heartwing/ref/01.png) | [![manual](Media/images/heartwing/manual/01-joint.png)](Media/images/heartwing/manual/01-joint.png) [20.44 dB F0](Media/images/heartwing/manual/native/000_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/01-scan.png)](Media/images/heartwing/rodin/01-scan.png) [20.88 dB](Media/images/heartwing/rodin/native/001_+0_+5.png) |
| 02 Smile | [![02 Smile](Media/images/heartwing/ref/02.png)](Media/images/heartwing/ref/02.png) | [![manual](Media/images/heartwing/manual/02-joint.png)](Media/images/heartwing/manual/02-joint.png) [20.65 dB F33](Media/images/heartwing/manual/native/033_+0_+5.png) |  |
| 03 Laugh | [![03 Laugh](Media/images/heartwing/ref/03.png)](Media/images/heartwing/ref/03.png) | [![manual](Media/images/heartwing/manual/03-joint.png)](Media/images/heartwing/manual/03-joint.png) [20.18 dB F53](Media/images/heartwing/manual/native/053_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/03-scan.png)](Media/images/heartwing/rodin/03-scan.png) [19.28 dB](Media/images/heartwing/rodin/native/003_+0_+0.png) |
| 04 Focused | [![04 Focused](Media/images/heartwing/ref/04.png)](Media/images/heartwing/ref/04.png) | [![manual](Media/images/heartwing/manual/04-joint.png)](Media/images/heartwing/manual/04-joint.png) [19.80 dB F79](Media/images/heartwing/manual/native/079_+0_-5.png) |  |
| 05 Surprised | [![05 Surprised](Media/images/heartwing/ref/05.png)](Media/images/heartwing/ref/05.png) | [![manual](Media/images/heartwing/manual/05-joint.png)](Media/images/heartwing/manual/05-joint.png) [20.74 dB F104](Media/images/heartwing/manual/native/104_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/05-scan.png)](Media/images/heartwing/rodin/05-scan.png) [19.96 dB](Media/images/heartwing/rodin/native/005_+0_+5.png) |
| 06 Worried | [![06 Worried](Media/images/heartwing/ref/06.png)](Media/images/heartwing/ref/06.png) | [![manual](Media/images/heartwing/manual/06-joint.png)](Media/images/heartwing/manual/06-joint.png) [20.16 dB F128](Media/images/heartwing/manual/native/128_+0_+5.png) |  |
| 07 Sad | [![07 Sad](Media/images/heartwing/ref/07.png)](Media/images/heartwing/ref/07.png) | [![manual](Media/images/heartwing/manual/07-joint.png)](Media/images/heartwing/manual/07-joint.png) [19.89 dB F148](Media/images/heartwing/manual/native/148_+0_+0.png) |  |
| 08 Angry | [![08 Angry](Media/images/heartwing/ref/08.png)](Media/images/heartwing/ref/08.png) | [![manual](Media/images/heartwing/manual/08-joint.png)](Media/images/heartwing/manual/08-joint.png) [19.62 dB F176](Media/images/heartwing/manual/native/176_+0_-5.png) |  |
| 09 Resolved | [![09 Resolved](Media/images/heartwing/ref/09.png)](Media/images/heartwing/ref/09.png) | [![manual](Media/images/heartwing/manual/09-joint.png)](Media/images/heartwing/manual/09-joint.png) [20.09 dB F197](Media/images/heartwing/manual/native/197_+0_-5.png) |  |
| 10 Tongue extension | [![10 Tongue extension](Media/images/heartwing/ref/10.png)](Media/images/heartwing/ref/10.png) | [![manual](Media/images/heartwing/manual/10-joint.png)](Media/images/heartwing/manual/10-joint.png) [19.12 dB F222](Media/images/heartwing/manual/native/222_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/10-scan.png)](Media/images/heartwing/rodin/10-scan.png) [19.05 dB](Media/images/heartwing/rodin/native/010_+0_-5.png) |
| 11 Relaxed blink | [![11 Relaxed blink](Media/images/heartwing/ref/11.png)](Media/images/heartwing/ref/11.png) | [![manual](Media/images/heartwing/manual/11-joint.png)](Media/images/heartwing/manual/11-joint.png) [19.50 dB F242](Media/images/heartwing/manual/native/242_+0_+5.png) | [![rodin](Media/images/heartwing/rodin/11-scan.png)](Media/images/heartwing/rodin/11-scan.png) [20.58 dB](Media/images/heartwing/rodin/native/011_+0_+0.png) |

## Neck motion

[Per-motion evidence](results/neck.csv)

| Assembly | Frames | Skin slip (mm) | Rigid control (mm) |
| --- | ---: | ---: | ---: |
| Manual v02 | 2046 | 16.60 | 30.54 |

95th percentile over frame-level spatial P95 slip. Different rigs: compare each row with its own rigid control.
