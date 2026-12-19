# Humanoit: portrait vs scan

[Offline comparison](index.html) | [Measurements](RESULTS.md) | [Main table](../../benchmark/RESULTS.md)

Can one neutral source produce a recognizable, animated character with the upstream Game exporter? These are two fits of the same unmodified [Humanoit revision](https://github.com/azakhary/humanoit/tree/577032eaa47d7a0e7d3e17f314a07f1b88553ba8), starting from a fresh Epic neutral preset each time. No Unreal Editor upgrade or OC MetaHuman build is needed.

| Actor | 3D route, all 11 poses in the shared comparison | Synchronized playback |
| --- | --- | --- |
| Heartwing | [Face](../../benchmark/Media/images/heartwing-comparison.webp), [eyes and brows](../../benchmark/Media/images/heartwing-eyes-comparison.webp), [mouth](../../benchmark/Media/images/heartwing-mouth-comparison.webp), [ears](../../benchmark/Media/images/heartwing-ears-comparison.webp), [brow contours](../../benchmark/Media/images/heartwing-brow-contours-comparison.webp), [outline](../../benchmark/Media/images/heartwing-contours-comparison.webp) | [Expressions](Media/videos/heartwing-expressions.mp4), [laugh release](Media/videos/heartwing-release.mp4) |
| Skye | [Face](../../benchmark/Media/images/skye-comparison.webp), [eyes and brows](../../benchmark/Media/images/skye-eyes-comparison.webp), [mouth](../../benchmark/Media/images/skye-mouth-comparison.webp), [ears](../../benchmark/Media/images/skye-ears-comparison.webp), [brow contours](../../benchmark/Media/images/skye-brow-contours-comparison.webp), [outline](../../benchmark/Media/images/skye-contours-comparison.webp) | [Expressions](Media/videos/skye-expressions.mp4), [laugh release](Media/videos/skye-release.mp4) |

## What was fitted

- **2D / Auto Align.** Use the original 01 drawing in the [Heartwing](../../inputs/heartwing/raw/expressions/heartwing-expressions-v02-frontal.png) or [Skye](../../inputs/skye/raw/expressions/skye-expressions-v02-frontal.png) sheet. The shared file `inputs/<actor>/intermediate/rodin/3d-modeling/neutral/<actor>-v02-neutral-source.png` is a pixel-exact crop at (4, 110), 392 by 396 px, including the label. It is a **source for** Rodin, not a render **from** Rodin. The 2D route uses no 3D scan. Fit the face from the front, then run the upstream appearance solver on all layers.
- **3D / Custom Mesh.** Use only the neutral Rodin GLB in that folder and its own uncalibrated, frontal [Heartwing](../../benchmark/Media/images/heartwing/rodin/native/001_+0_+0.png) or [Skye](../../benchmark/Media/images/skye/rodin/native/001_+0_+0.png) render. This image supplies landmarks and appearance, not a second identity reference. It is not the image selected by the PSNR search. Use the original 35 cm orthographic frame to cast 19 landmark rays onto the bust. Fit the head, commit the custom face to the editor, register the image in photo-only mode, then solve appearance. No second portrait-driven shape fit.
- **Reusing a 3D fit.** Preserve the exact archived zero-orbit neutral PNG when the GLB, physical lights, camera, renderer and dependency hashes are unchanged. A fresh GPU render can differ by a single level even with identical settings. Check the SHA-256 against the fit receipt before rescoring; if the actual input changes, rebuild the fit. Camera search and region scores are recomputed, not pinned.
- **2D hair.** The unedited neutral portrait goes into the optional [SAFE-Hair workflow](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/docs/companion.md#optional-models-and-solvers). Use the default portrait fit and colour. No manual part, trim, density edits or style selection. The CPU worker produced 27,262 source strands for Heartwing and 28,089 for Skye. Both were reduced to 20,000 by the native editor. The visible scalp near the part was left as exported. [Numbers only](results/portrait/summary.csv) outside the local review.
- **3D hair.** [prepare_wig.py](hair-study/prepare_wig.py) is **OC preprocessing**, not an upstream capability. Humanoit expects a hair-only mesh. The two neutral GLBs each contain a single fused bust. Apply Otsu thresholding to the embedded base colour, open the selection by one triangle ring and retain the dark connected component containing the crown. There is no neck cutoff: the same operation retains the long back and side locks. No landmarks from the scored drawings, actor-specific thresholds or manual masks. This assumes an upright bust with dark hair, and can retain dark skin or garment fragments touching it.
- **Native conversion.** [fit.mjs](fit.mjs) imports that mesh with [Hair Studio](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/hair-studio/import.js) and runs [AnyHair by DSH Studio](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/public/hair-solver/NOTICE.txt) with default placement and Follow mesh. The [native placement search](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/hair-studio/wig-fit.js) and texture-guided flow both require at most 600,000 indices. Automatically collapse meshes above this budget to just under 200,000 triangles, preserving UVs. Both imports used 199,998 triangles and a 1024 x 1024 flow map. Hair Studio estimated a 133% fit for Skye. It returned no placement estimate for Heartwing, so he kept the editor's unmodified 100% top-centred fit. These are the two native outcomes of the same call, not selected presets. The editor generates 20,000 strands in each case and bakes cards during game export. No guide edits or custom hair colours. This is not automatic full-bust segmentation by Humanoit.
- **Both.** No other expressions or manual facial adjustments. Export a Game GLB, not an editor screenshot. The sheets add the existing OC results for context; those rigs had different supervision and hair. In particular, the reference mask can include hair over the forehead.

A whole bust makes the fit interpret hair as scalp and clothing as neck. Body estimation also has no valid torso measurements, and vertex refinement can pull the forehead toward the cut edge. [fit.mjs](fit.mjs) therefore uses the near side of the face oval up to just above the brows, uses [Head Auto Solve](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/src/app/custom-dialog.js#L407) with the upstream weights and no optional per-vertex refinement. Both actors use the same 19 automatically projected pins and native schedule: 22 regions, 1,198 modes and ten face iterations.

| Neutral scan | Kept triangles | Initial to fitted pin error (mm) |
| --- | ---: | ---: |
| Heartwing | 33,544 | 13.64 to 0.86 |
| Skye | 30,590 | 13.96 to 0.92 |

Pin error describes the 19 fitted correspondences only. Distance to a partial scan is not a likeness score. Neither route sees the other ten drawings before evaluation. The hand-shaped hairstyle pilot is not a benchmark entry. The [Heartwing](results/heartwing/humanoit-3d/origin.json) and [Skye](results/skye/humanoit-3d/origin.json) receipts include the native placement parameters. These are **outputs**, never authoring inputs.

## How to read the checks

[adapter.py](adapter.py) verifies all six morph-bearing meshes and the separate baked hair cards, then translates the rest armature as a unit to center the eyes at 1.765 m. No rescaling, eye stretching or replacement materials. The GLBs have Basis and 51 named targets. The missing `mouthClose` is zero on the expression clip, but is not counted as a supported isolated channel. The presence of `tongueOut` and measurable tongue motion do not guarantee visible protrusion. This is a head test, not an AccuRIG neck or body test.

All scores, gates and clips use the exported hair. Cycles allows 80 transparent bounces so overlapping cards do not turn black. After each view wins, [the same review as MH.6](../../tools/_internal/bench/brow_review.py) hides just the hair, renders the selected frame again, and applies its original projection and color transform. The paired image helps trace eyebrows and exclude covered spans. It never enters camera selection or RGB scores.

The [same protocol](../../benchmark/README.md#face-protocol) applies the authored controls, neutral color fit, bounded camera/frame search and fixed-view playback. Each track also gets all 55 pose transitions at 192 Hz. Only rigs passing all [five head checks](../../benchmark/README.md#head-diagnostics) join the main table. The local experiment keeps both routes.

The exporter packs two tiles side by side in a 4096 x 2048 skin atlas. Measuring in a unit square halves the apparent horizontal scale. The [shared UV check](../../benchmark/README.md#head-diagnostics) uses texel distances and neutral 3D surface area. The [portrait](results/portrait/readiness.csv) and [scan](results/readiness.csv) reports retain the old triangle-count measurements. No UVs were edited.

| Actor | Route | Unit square P95 (count) | Texel P95 (count) | Texel P95 (area) |
| --- | --- | ---: | ---: | ---: |
| Heartwing | 2D | 4.6348 | 3.4273 | 2.5470 |
| Heartwing | 3D | 6.2381 | 4.1502 | 3.1020 |
| Skye | 2D | 4.6455 | 3.4899 | 2.5828 |
| Skye | 3D | 6.8198 | 4.4972 | 3.4002 |

Both scan fits failed the count-based 3.5 cutoff and pass it by surface area. This is a change in the evaluation, not an improvement in the fitted assets. As a sensitivity check we also enabled native per-vertex refinement on the same scans and pins. Texel P95 rose to 4.7008 and 4.8222 by area (7.6767 and 6.8046 by count) for Heartwing and Skye respectively. The published fits keep refinement off for both.

## Lower gum penetration

**Regression case, not a sixth gate.** Skye's 3D scan passes 5/5 but the lower gum breaks through the chin in [02 Smile and 03 Laugh](../../benchmark/Media/images/skye-comparison.webp). The native preview already shows it before export. At GLB X = -15.6 mm, Y = 1530.414 mm, the skin recedes 2.47 mm from F0 to F30 while the gum stays fixed, consuming 0.78 mm of clearance. Smile alone reproduces it. No channels were muted for scoring and no teeth were moved.

**Replay.** Sum the original GLB morph deltas at each of the [288 frames](../../inputs/controls/face/expressions-24fps.csv), starting at F0. On a 0.1 mm frontal grid (X = -24 to 24 mm, Y = lowest posed lower gum to 12 mm above it), compare the frontmost Z of the lower gum (`Teeth` vertices 66662–82755) and `Fitted body` where both overlap. Count a frame if gum leads skin by more than 0.01 mm. This measures visible frontal protrusion, not all internal collisions.

Automatic failed on 52/288 frames (F26–77), peaking at 2.03 mm at F33. Running only its ten Face iterations without BODY or AdaptNeck reduced this to 34 frames and 0.13 mm, but UV P95 rose from 3.40 to 3.71. That variant clears F30 and F53 yet still clips between selected poses. Keep the published fit unchanged and [test clearance through motion](../../README.md#decision-criteria).

## Portrait hair

The portrait option is for **internal noncommercial research only**. Review the [package terms](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/public/licenses/SAFE-Hair.txt), [SAFE-Hair checkpoint and curl bank](https://huggingface.co/WANGAndyYucheng/SAFE-Hair) and [Jonathan Dinu's parser](https://huggingface.co/jonathandinu/face-parsing#license-and-citation). [USC-HairSalon](https://huliwenkidkid.github.io/liwenhu.github.io/): Liwen Hu, Chongyang Ma, Linjie Luo and Hao Li, *Single-View Hair Modeling Using a Hairstyle Database* (2015). Credit the work and forward public reports and papers using the data to the principal investigator upon release. The local template and derived strands may retain source data. Do not redistribute them.

The full mixed review, images, diagnostics, videos and editable files remain in ignored local storage. Only [scalar measurements](results/portrait/) and this reproduction code accompany the portrait method. In particular, no other haircut substitutes for SAFE-Hair on the public sheets. Those sheets compare the **scan** route only. The main table applies the same five checks individually to both routes.

## Reproduce

To check the published evidence without downloading character packages, use the [review environment](../../benchmark/README.md#review-without-downloading-weights) and run `python tools/benchmark.py verify --humanoit` from the OC root.

For a fresh run, fetch the repository LFS inputs and prepare the [benchmark environment](../../benchmark/README.md#run-from-the-prepared-inputs). Tested with Python 3.12.14, Node.js 24.22.1, npm, installed Chrome, Blender 5.2.0 LTS and FFmpeg 9.0.2. Put Blender and FFmpeg on PATH or use the corresponding CLI options. The installer needs Python with NumPy and SciPy. Set `HUMANOIT_CHARACTER_PYTHON` to that interpreter's absolute path to reuse it.

```sh
git clone --no-checkout https://github.com/azakhary/humanoit.git local/humanoit/upstream
git -C local/humanoit/upstream switch --detach 577032eaa47d7a0e7d3e17f314a07f1b88553ba8
npm --prefix local/humanoit/upstream ci --ignore-scripts --no-audit --no-fund
```

Read the pinned [license inventory](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/LICENSES.md) and the relevant package and export terms, including [Epic](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/public/licenses/Unreal-Engine.txt), [OpenRigLogic](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/public/licenses/OpenRigLogic.txt) and [MediaPipe](https://github.com/azakhary/humanoit/blob/577032eaa47d7a0e7d3e17f314a07f1b88553ba8/public/licenses/MediaPipe.txt). Only proceed if you accept them: the flag also authorizes the script to confirm the editor's export dialog.

```sh
node experiments/humanoit/fit.mjs setup --accept-epic-terms
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P experiments/humanoit/hair-study/prepare_wig.py
node experiments/humanoit/fit.mjs --route 3d --accept-epic-terms
```

The scan path does not need the portrait package. For the portrait route, read the [additional terms](#portrait-hair) first. Only if you accept them, use the extra flag for installation and export:

```sh
node experiments/humanoit/hair-study/portrait.mjs --accept-safe-hair-terms
node experiments/humanoit/fit.mjs --route 2d --accept-epic-terms --accept-safe-hair-terms
```

The pinned upstream installer prepares Python, checks the model files and builds the template locally. This Windows run used the locked CPU environment. After a network timeout, the same 52 packages were installed offline from hash-verified wheels, then the upstream asset check, template builder and worker probe ran locally. The headless editor is limited to `127.0.0.1:5939`; no drawing or scan is uploaded. GLBs and receipts under `local/humanoit/` record the revision, input and recipe hashes, export hash, solver diagnostics, hair producer, edit count and vertex count. Use a fresh run folder for any changed input:

```sh
python tools/benchmark.py run --humanoit --run-dir scratch/humanoit-native-hair --optix
python tools/benchmark.py publish --humanoit --run-dir scratch/humanoit-native-hair
python tools/benchmark.py verify --humanoit
python tools/benchmark.py verify --humanoit --dest local/humanoit/hair-study/report
python tools/benchmark.py verify
```

Omit `--optix` on unsupported hardware. To run one case, add `--actor skye` to the fit and `--actor skye --method humanoit-3d` to the run. For a subset, publish to a separate ignored folder with `--dest local/humanoit/subset`. A full publication verifies both characters and both routes privately before writing the scan review, portrait measurements and eligible main rows. Public verification recomputes summaries and gate results; reviewing the portrait pixels requires local reproduction.
