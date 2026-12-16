# MetaHuman transfer (MH.6)

[Offline viewer](index.html) | [Results, actions and camera evidence](RESULTS.md) | [Rebuild locally](#reproduce) | [OC protocol](../../benchmark/README.md)

Can a production face rig preserve the look of a Rodin bust while staying continuous between expressions? This is an **experimental template fit and rig transfer**, not Epic's cloud Mesh to MetaHuman conversion, a new benchmark baseline, or a claim about an unmodified MetaHuman.

[![Fixed front camera: original art and driven peaks](Media/images/overview.png)](Media/images/overview.png)

These are full-strength frontal poses, not the frame or angle winners in the [score table](results/scores.csv). Both characters were used for development. We inspected the drawings and renders during iteration. Neither identity is a held-out test.

| Character | Fixed front and 32 degrees | Laugh to rest | Channel sweep | Body |
| --- | --- | --- | --- | --- |
| Heartwing | [11 poses](Media/videos/heartwing-expressions.mp4) | [1/4 speed](Media/videos/heartwing-release.mp4) | [52 inputs](Media/videos/heartwing-isolated-52.mp4) | [27 actions](Media/videos/heartwing-accurig-mixamo.mp4) |
| Skye | [11 poses](Media/videos/skye-expressions.mp4) | [1/4 speed](Media/videos/skye-release.mp4) | [52 inputs](Media/videos/skye-isolated-52.mp4) | [27 actions](Media/videos/skye-accurig-mixamo.mp4) |

**Blink close-ups:** [Heartwing](Media/images/heartwing-eyes.png) | [Skye](Media/images/skye-eyes.png). Each sheet shows the same eye at 0%, 50% and 100% bilateral blink, from 0, 32 and 68 degrees. The frame numbers refer to the saved Blender timeline. These high-resolution crops inspect the rig; they are not inputs to the scores.

The canonical report also supplies the six [default videos](../../outputs/). Each output is verified by SHA-256 against its review clip and the [inventory](../../inventory.csv). A scratch reproduction never overwrites those public files.

## From inputs to a playable character

1. **Identity.** Use the actor's neutral PBR bust, neutral illustration (cell 01), segmentation maps and bound AccuRIG body under [inputs](../../inputs/README.md). [Conform](conform.py) uses authored correspondences between neutral 3D projections, a smooth landmark warp and depth samples from the bust. The three mandible anchors follow the depth drop under the chin, not the shadow on its front. A shared 3D map moves the face and internal surfaces across poses. The eyes are the exception: the local lid cage follows the canthi. Fit the globe separately with a uniform diameter of 25.6 mm (Heartwing) or 25.2 mm (Skye) and move its pivot to retain corneal depth. A smooth neutral cheek and mandibular adjustment is shared by every expression. The nonuniform face warp cannot stretch a globe. There is no camera-facing texture card, expression GLB switching or per-pose material. [Materials](materials.py) rebakes the bust albedo into [relaxed UVs](unwrap.py), uses one cheek-based tint per actor from cell 01, and constructs iris maps. The skin bake excludes the painted eyes and attenuates baked lid shadows. Small painted iris accents follow the eyeball UVs; the Principled coat responds to the shared studio.
2. **Motion source.** The [local UE export](Source/RigProbe/RigProbe.cpp) uses the installed MetaHuman Character identity template, changes three face gizmos symmetrically, then calls `StateToDna`. [EpicRig](epic.py) evaluates this MH.6 LOD0 neutral using [Epic OpenRigLogic](https://github.com/EpicGames/OpenRigLogic). This export supplies 870 joints and 263 raw controls, **not native dense blendshape deltas**. The Blender keys below are sampled after skinning. The [UE 5.6 ARKit pose asset](ue_mapping.py) maps 51 named OC inputs; it does not infer controls from the 11 drawings. The remaining `mouthClose` drives four lip-together controls and is **conditional on an open jaw**. A closed neutral mouth is not a meaningful isolated test for it.
3. **Blender bake.** [Sample](prepare.py) neutral, single channels, half strength and selected pairs. Bake 52 controls and additive deviations from linear interpolation as `Mid.*` and `Mix.*` keys. Midpoints use `4a(1-a)`, pairs use `ab`. This is a sparse approximation of the nonlinear solver, not a full DNA runtime. [Finishing](finish.py) adds explicit `Art.*` correctives for the tongue, lips, cheeks, brows and lids. They depend on live channel values, never a frame ID. The hair, neck shape, eye placement, rest lid exposure and bind placement have actor-specific adjustments. No claim of automatic registration.
4. **Eyes.** [Sampling](prepare.py) removes globe motion from the skin keys. [Build](build.py) factors `Ry(yaw) Rx(pitch) - I` into eight `Gaze.*` keys per eye. Simple sine/cosine drivers rotate the actual vertices under mixed gaze instead of linearly interpolating deformed eye surfaces. The endpoints are calibrated to the MH.6 joints; the low-amplitude response, smile and blink adjustments are authored. Smile and cheek squint arch the lower lid and lift the cheek independently of the globe. Full blink suppresses lid-follow and widening, not the independent look rotation. [Lashes](eyelashes.py) use the actual upper and lower lid loops of the fitted MH.6 head. Each tapered strand follows a point on a skin edge for every sampled key and corrective. The upper fans curl through open, half and closed poses on the existing blink keys. There are 72 upper lashes per eye for Heartwing, 81 for Skye and 32 lower lashes for each. Rim tint and brow hairs are baked into the skin UVs, not the eye surface.
5. **Assembly.** [Build](build.py) trims the old head, places the bust hair, fits the neck inside the collar, blends weights over the spine, neck and head and packs the maps. The neck joint is an overlap, not a welded seam. [Temple strands](fringe.py) are tapered geometry on the head, guided by the neutral hairline, not a screen-space overlay. [Body playback](worker.py) loads only Actions from the locally restored library for the target skeleton. Geometry comes from the assembled local master. Motion clips use a neutral face, independently of facial playback.
6. **Review.** [Animate](animate.py) keys the authored CSVs, renders the alternate camera and saves a playable timeline. [Check](check_rig.py) reopens both packed files without auto-execution, checks that all 52 user controls open at zero, checks globe diameter, axis proportions and center spacing, tests independent rigid gaze and closed-lid overrides, casts from the eye surface through skin alone at 0, +/-32 and +/-68 degrees, checks lash roots against the moving skin within 0.01 mm on sampled frames, checks every control and driver over all 288 frames and compares evaluated samples from the two files. The master has no animation; live correctives need not be zero at rest. [Verify](report.py) replays the archived measurements and [decodes](review.py) every review frame, comparing frontal peaks with lossless evidence. Measurements use the original renders, not H.264.

The adapted neutral character is `outputs/<actor>-metahuman-fullbody.blend`. Use `local/metahuman/outputs/<actor>/<actor>-expressions.blend` for playback (Blender frames 1-288 at 24 fps, Space to play). Select `MetaHuman | Heartwing` or `MetaHuman | Skye` to inspect the controls in Object Data Properties. Use the neutral master to adjust values manually. The expression clips contain 288 frames; the slow release repeats 25 samples four times, the sweep has 1,300 frames and each action reel has 2,046.

## Interpretation

The [summary](RESULTS.md) shows full-face and eye + brow PSNR (dB), SSIM (higher is better), LPIPS (lower is better) and symmetric contour distance (px, lower is better). Under **Regions**, cyan is the reference eye mask, gold dashes are the 2D jaw and teal is each render's independently traced lower face. See the [protocol and limitations](../../benchmark/README.md#face-protocol). Manual v02 is available for Heartwing only.

The material bake and the benchmark correction are separate. After the shared studio render, the benchmark fits one set of linear RGB gains to the full 01 face mask and freezes it for all frames and angles. Static Rodin scans each have their own frontal fit on their own reference. The score tables, comparison plates and fixed-camera images are balanced; the original review MP4s and blink close-ups preserve source appearance. The synchronized main benchmark applies the frozen gains to the front video panel.

Joint PSNR averages all 11 illustrations after the same bounded search as the [main suite](../../benchmark/README.md). The fixed-camera [driven vs frozen](results/response-poses.csv) comparison uses the same nine shared poses, excluding neutral and tongue. Neither pose search nor the tint is a blind likeness estimate. The 55 pair transitions use the evaluated Blender rig, not a smoother proxy. The 3D residual is **not** a geometric distance to the original drawings.

The combined eye and brow region uses the full-face winner, not a new camera or time search. A closed lid can score poorly if a small pitch or position change moves the narrow lash line. Inspect the [fixed-view sheet](Media/images/overview.png) and the viewer's **Eyes + brows** detail alongside the scores. Root attachment and corneal coverage are geometric checks, not likeness metrics.

**What the checks do not cover.** The jaw curve is estimated in each image, not the true 3D silhouette. A soft chin shadow or hair can displace the traced edge. Inspect [Heartwing's contours](Media/images/heartwing-contours-comparison.png) and [Skye's contours](Media/images/skye-contours-comparison.png) before interpreting small differences. The globe checks guard against stretching and visible holes at the tested angles. They do not certify every possible control combination or prevent subpixel flicker when a lash moves across the lid.

[Neck slip](results/neck.csv) uses the same P95 calculation for both characters, over measured sectors only. Where coverage is incomplete, different methods may cover different subsets. The head checks do not certify game performance, licensing or absence of mesh intersections.

## Reproduce

Use the **OneCharacter checkout**, not just this folder. The experiment owns its UE probe, rig builder and review scripts. It imports the shared OC renderer, scoring code and character helpers from [tools](../../tools/); the comparison also reads the checked-in [benchmark](../../benchmark/). Run commands from the repository root.

**View or audit only.** After `git lfs pull`, open [index.html](index.html) without a server. With the [benchmark Python environment](../../benchmark/README.md) installed, the following command checks the published source manifest, selected images, CSV tables and decoded review frames. It does not need UE, Blender, an Epic account, downloaded motion, or a local DNA file. It does not redo the camera search or infer scores from the videos.

```powershell
python experiments/metahuman/run.py verify
```

**Rebuild locally.** Tested on Windows x64, CPython 3.12.14, CMake 4.1, Visual Studio 2022 Desktop development with C++ (MSVC 14.44.35207 and the Windows SDK), UE 5.6.1 Launcher build 44394996, Blender 5.2.0 LTS and FFmpeg 9.0.2 with libx264. Install UE with MetaHuman Character, the matching development headers/import libraries and Python Editor Script support. Use a short checkout path. This probe targets the UE 5.6 identity API, not an arbitrary UE minor version.

In an activated CPython 3.12 environment, install the benchmark packages and the three local dependencies, prepare the two pinned scoring models and check out the exact [OpenRigLogic revision](https://github.com/EpicGames/OpenRigLogic/tree/994deb4aca3bd455729b4719b3e2ec91d0b83401). The native build uses that interpreter's headers and libraries.

```powershell
git lfs pull
python -m pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r tools/benchmark-requirements.txt
python -m pip install --target local/metahuman/deps --no-deps swig==4.4.0 trimesh==5.2.5 embreex==4.4.0.post1
python tools/benchmark.py models
git clone https://github.com/EpicGames/OpenRigLogic.git local/metahuman/OpenRigLogic
git -C local/metahuman/OpenRigLogic switch --detach 994deb4aca3bd455729b4719b3e2ec91d0b83401
```

**Just the editable files.** This is the shortest route to a packed, neutral master and the 288-frame expression timeline. It runs the same UE export, fitting, control bake and Blender reopen checks, but skips the camera search, review renders and scoring. No FFmpeg or motion library is needed. Remove `--actor heartwing` to get both characters.

```powershell
python experiments/metahuman/run.py build --ue "C:/Program Files/Epic Games/UE_5.6" --actor heartwing
```

**Face benchmark without Mixamo.** Use the command below. It builds the bindings, exports a new face from your own installation, builds the local Blender files, scores all 11 poses per actor, renders the facial videos and verifies the scratch report. No separately downloaded sample DNA is required. The comparison may display the published body scores of the reference methods; it does not measure a new body score in this mode.

```powershell
python experiments/metahuman/run.py reproduce --ue "C:/Program Files/Epic Games/UE_5.6" --run face01 --face-only
python experiments/metahuman/run.py verify --dest scratch/metahuman/reports/face01
python experiments/metahuman/run.py replay --run face01
```

`rescore --run face01` reuses existing renders and geometry for scoring-only changes. Follow with `report --run face01 --face-only --dest scratch/metahuman/reports/face01` to regenerate that scratch report. `verify` audits files inside the specified report. `replay` instead projects your **new** lossless frames using the published frames, views, calibrations and in-plane parameters. It prints the largest absolute changes in face and eye + brow PSNR (dB) and retraced contour distance (px, archived jaw seeds) over 11 poses, without changing any scores. Use the same `--actor` if you only built one character.

For the **full tables and clips**, first [restore motions](../../README.md#restore-and-render-body-motion) into `local/heartwing-accurig-body.blend` and `local/skye-accurig-body.blend`. These two files supply Actions only. Then run:

```powershell
python experiments/metahuman/run.py reproduce --ue "C:/Program Files/Epic Games/UE_5.6" --run full01 --optix
```

Omit `--optix` for CPU. Add `--actor heartwing` or `--actor skye` for a single character. Use `--blender` and `--ffmpeg` for non-PATH binaries and `--compiler 14.44.35207` to select the tested MSVC version when several are installed.

| Location | Contents |
| --- | --- |
| `local/metahuman/oc-neutral-mh6.dna` and its JSON sidecar | Local export and checksums. Inspect the [published provenance](results/rig-source.json) without the DNA. |
| `outputs/<actor>-metahuman-fullbody.blend` | Packed neutral master, generated locally and ignored by Git. Rebuilding replaces it. |
| `local/metahuman/outputs/<actor>/<actor>-expressions.blend` | Playable expression timeline derived from the same rig. |
| `scratch/metahuman/RigProbe/`, `arkit-ue56.json`, `mh6/<actor>/` under the same scratch root | Disposable editor project, local UE pose mapping and prepared meshes. |
| `scratch/metahuman/runs/<label>/` | Lossless frames, search and motion evidence. |
| `scratch/metahuman/reports/<label>/index.html` | New local viewer, with adjacent Markdown, CSV, PNG and MP4 outputs. |

Each fresh benchmark needs a new label. To resume an interrupted run without rebuilding, use `measure`, `review` and `report` in order from the interrupted stage, preserving `--run`, actor, rendering and face-only options. **Supply `--dest scratch/metahuman/reports/<label>` to review and report**. The advanced `build` (without `--ue`) and `all` stages start from an existing export; [bootstrap.py](bootstrap.py) with no arguments checks it. Only an intentional two-actor full publication with `report` or `all` targeting this experiment refreshes the main comparison. It never replaces a baseline measurement. Each rig passing all five head checks joins the [main comparison](../../benchmark/RESULTS.md), including its eleven selected frames and two synchronized motion clips. Pass `--ffmpeg <executable>` to `report` when FFmpeg is not on PATH.

The published [manifest](results/rig-source.json) ties the source export, neutral rigs and MP4 files to this run. A replay checks those archived artifacts. A fresh build need not be bit-identical: Blender serialization can change, and minor GPU pixel differences can shift landmark calibration or break near ties between candidate cameras. Compare the per-pose selections as well as the averages.

## Asset boundary

The [editor adapter](Source/RigProbe/RigProbe.cpp) uses the installed Creator identity API to edit and export one shared neutral. The [mapping script](ue_mapping.py) reads the installed pose assets in the same headless UE process. [Bootstrap](bootstrap.py) checks the database, rest pose, control responses and open-jaw lip closure before accepting the export. No DNA, UE plugin/source, pose table, fitted mesh, editable character or Mixamo Action is distributed with this experiment. The evidence includes rendered media, hashes and sparse measurements, not a reusable head.

The scripts are for local reproduction under the user's own installation and rights. [OpenRigLogic](https://github.com/EpicGames/OpenRigLogic/blob/994deb4aca3bd455729b4719b3e2ec91d0b83401/LICENSE), [MetaHuman licensing](https://www.metahuman.com/license) and the [Unreal Engine EULA](https://www.unrealengine.com/eula/unrealengine) are separate from the [OC study-only character terms](../../LICENSE.md). No third-party rights are granted by this experiment. Keep third-party content and local editable outputs private. This is a measured Blender transfer, not a deployment or licensing certification.
