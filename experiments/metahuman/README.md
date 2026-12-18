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
4. **Eyes.** [Sampling](prepare.py) removes globe motion from the skin keys. [Build](build.py) factors `Ry(yaw) Rx(pitch) - I` into eight `Gaze.*` keys per eye. Simple sine/cosine drivers rotate the actual vertices under mixed gaze instead of linearly interpolating deformed eye surfaces. The endpoints are calibrated to the MH.6 joints; the low-amplitude response, smile and blink adjustments are authored. The tear ducts blend across the nasal bridge. On each upper lid we trace cross-sections from the lash edge to the orbit. The same interpolation softens the fold on the neutral mesh and every sampled delta, leaving the lash roots and the top of the strip fixed. Separate live keys shape the inner corner, cheek lift and lower rim. The brow arch fades before the moving lid. Full blink suppresses lid-follow and widening, not the independent look rotation. [Lashes](eyelashes.py) use the actual upper and lower lid loops of the fitted MH.6 head. Each tapered strand follows a point on a skin edge for every sampled key and corrective. The upper fans curl through open, half and closed poses on the existing blink keys. There are 72 upper lashes per eye for Heartwing, 81 for Skye and 32 lower lashes for each. Rim tint and brow hairs are baked into the skin UVs, not the eye surface.
5. **Assembly.** [Build](build.py) trims the old head, places the bust hair, fits the neck inside the collar, blends weights over the spine, neck and head and packs the maps. The neck joint is an overlap, not a welded seam. [Temple strands](fringe.py) are tapered geometry on the head, guided by the neutral hairline, not a screen-space overlay. [Body playback](worker.py) loads only Actions from the locally restored library for the target skeleton. Geometry comes from the assembled local master. Motion clips use a neutral face, independently of facial playback.
6. **Review.** [Animate](animate.py) keys the authored CSVs, renders the alternate camera and saves a playable timeline. [Check](check_rig.py) reopens both packed files without auto-execution, checks that all 52 user controls open at zero, checks globe diameter, axis proportions and center spacing, tests independent rigid gaze, decreasing central lash gaps at quarter-blink steps and closed-lid overrides, casts from the eye surface through skin alone at 0, +/-32 and +/-68 degrees (including a full blink over each of the 11 expressions), checks lash roots against the moving skin within 0.01 mm on sampled frames, checks every control and driver over all 288 frames and compares evaluated samples from the two files. The master has no animation; live correctives need not be zero at rest. [Verify](report.py) replays the archived measurements and [decodes](review.py) every review frame, comparing frontal peaks with lossless evidence. Measurements use the original renders, not H.264.

The adapted neutral character is `outputs/<actor>-metahuman-fullbody.blend`. Use `local/metahuman/outputs/<actor>/<actor>-expressions.blend` for playback (Blender frames 1-288 at 24 fps, Space to play). Select `MetaHuman | Heartwing` or `MetaHuman | Skye` to inspect the controls in Object Data Properties. Use the neutral master to adjust values manually. The expression clips contain 288 frames; the slow release repeats 25 samples four times, the sweep has 1,300 frames and each action reel has 2,046.

### Authoring and evaluation

Both fits used the 11 drawings for development. Rebuilding applies the
accepted character-specific parameters; it does not learn a new identity
or rerun the exploratory solver. No extra per-expression model is needed.

For a new fit, first inspect the same discrepancy across several poses.
Correct persistent errors in the neutral head, pose-dependent errors in
the live controller response, and shading in the material. For local
refinement we held the cameras and neutral gains fixed, rendered small
positive and negative parameter changes, and used their differences to
estimate image derivatives. A bounded, regularized least-squares fit
proposed joint changes across the sampled poses. These were suggestions:
we checked actual renders, including oblique views and transitions,
before keeping a change. Hair guides were authored separately.

Freeze the resulting asset **before** the benchmark camera search. The
reported numbers measure reconstruction on the development drawings,
not transfer to unseen identities or expressions.

### Brow and eyelid fit

The fitted lid cage moves both margins at the canthi; eye width is not a scale control on the globe. The extra lid shapes act on live channel combinations, including a cheek raise, brow tension and widening. Inspect the nasal and temporal corners in profile as well as straight on. Keep both existing tear-duct surfaces and grade the inner lining from the shadowed sclera to the skin, rather than baking the same pink colour across the opening.

For Skye, [LidSweep and LidLevel](finish.py) separate the horizontal position of the crest from how far the lid opens. The first trades height between the two sides of the arch; the second clears the pupil during a deep smile and counteracts the lid compression of a partial brow knit. The latter correction peaks at half tension and fades as the eye widens. The pleat follows the upper-lid loops. These corrections release on a blink. The extra keys do not deform the globes or change gaze. Check both eyes in **Detail > Eye contour**: the hollow rings mark crest estimates, not glints. The [measurement notes](../../benchmark/README.md#face-protocol) explain the signed offsets and missing peaks.

Heartwing's `Art.GrinClearance` prevents cheek lift and squint from closing the eye together. The product of the live smile, cheek and squint controls drives a saturating lift of the upper rim and its attached lashes. Each eye's blink independently turns it off. Do not open the lower lid to compensate or change gaze to reveal a highlight.

**Catchlight check.** Judge the actual image with overlays off. [The iris atlas](materials.py) has one soft accent per eye, fixed in UV space for the entire clip. Check both eyes at rest, through smile and laugh release, with raised brows and at full closure. To isolate occlusion, render the selected frames again with only the painted accent disabled (zero the fleck weight in a temporary atlas, leaving the coat active). Use the same yaw, pitch, crop and frozen color gains; do not run a new camera search. Compare the two renders in the iris region. The accent should remain visible through a squint and disappear behind a closed lid. A bright sliver of sclera beside the iris is not evidence of a glint.

The [catchlight match](../../benchmark/README.md#face-protocol) in the expanded eye table compares visible versus absent per screen-side eye on the scored PNGs. Inspect the full-strength laugh **and its release** separately: a selected frame can precede the hold. For transition QA repeat the accent-off pass for the unique entries of `frames/index.json` and `quarter/index.json` at 0 and 32 degrees, map them back through `first` to the expression timeline and compare each eye separately. Check for lost highlights during unblinking squints and for leakage at full blink. This paired-material check is not part of the image score.

The brow texture follows a tapered arc on the fitted skin. Remove scan hair from the moving crease and limit stray stroke tips to the brow envelope. The return of each lid has a separate vertex mask, tapered toward the nose. Its shading fades with the square of the remaining opening and is reduced when the brow lowers. The opposite side must not fade during a wink. Reopen the packed rig to check both material drivers, the rigid globes and lid coverage. Neither a pose label nor a scored image controls the rig.

**Skye socket diagnosis.** Darkness in the illustration is not a depth measurement.
Use the neutral Rodin bust as a second estimate, not ground truth. Compare it
with the evaluated neutral skin (including driven rest corrections) in head
space, with hair, lashes and eyeballs excluded. For this fit:

1. Use the registration in [prepare](prepare.py) and [orthographic surface
   sampling](surface.py). On the shared visible forehead, nasal bridge and
   cheeks, robustly fit a plane to the depth difference. Subtract only that
   offset and tilt, not a separate correction for each eye.
2. Take the median residual in bands across both eye centres
   (`abs(abs(x) - 2.93) < 0.52`). In template units, the height ranges are
   150.91-151.43 (ridge), 149.92-150.48 (below brow), 149.56-149.85 (upper
   lid) and 147.65-148.16 (lower pad). Convert with the actor's
   `METRES_PER_UNIT`; positive means closer to the camera. Do not estimate
   the eyeball radius from the painted iris.
3. In the scored neutral view, inspect signed brightness differences against
   the same reference regions. Keep camera and colour gains fixed while
   testing the [lid pigment](materials.py), [temple strands](fringe.py)
   and skin relief separately. Restore hair for scoring. A shadowed pixel
   alone is not a reason to move the globe or brighten the entire face.

These are artist-guided fits to the known illustrations, not held-out
predictions. The same geometry, material and continuous drivers must serve
the full clip, including poses between the illustrated expressions.

**Brow review.** On a new report choose **Detail > Brow contour** or append
`?detail=brows` to its viewer URL. Compare the nose, arch and fine temple
tip in the registered 2D and 3D crops. Disable **Regions** to check the
underlying pixels. Gold marks the drawing, teal the render. A dashed
section is uncertain: weak contrast, extrapolation or hair interference.
The 2D drawing has its own trace. We never infer its hidden tips from a rig.

**Hide 3D hair** switches only the MetaHuman brow view. During `review`,
[Blender](worker.py) hides the separate crown and fringe, then renders
the winning frames again without saving the scene. The rig, expression,
camera, lighting, registration and color transform are unchanged. We trace
these exposed brows and use the same arc in the paired views, marking
additional regions affected by hair or shadow with dashes. This is not
a segmentation ground truth. **Brow contours** shows the pair side by
side. The bare renders never replace the scored pixels, masks, camera
search or videos. The brow contour diagnostic measures symmetric 2D
point-to-curve distances on visible edges, not through hair or along
inferred tips. The viewer, archive and sheets are checked by `verify`.

The two identities are development examples. [Brow profiles](materials.py)
are authored in fitted head centimetres; the same height, width and density
splines and seeded strokes are baked once for all frames. A separate temple
falloff preserves the fine ends past the socket mask. [Outer lift](finish.py)
follows the live brow channels above the mobile lid. Inspect [the fringe](fringe.py)
with the brow raised: short tips and the longer crossing locks have different
spacing and taper. Rerun the build and measurement after changing any of
these inputs; a scoring-only replay cannot reproduce a new material.

### Skye smile and closure

[SkyeSculpt](skye_sculpt.py) is an authored fit to the eleven development
drawings, not a held-out reconstruction. It uses one neutral surface and
the same 52 inputs as the other clips. The coefficients are in fitted MH.6
head space. No frame, cue, camera or benchmark image selects a shape or
material at playback.

- Fit the jaw and cheek volume at rest. Compare the chin against the neck
  in profile: a neck edge behind the jaw can look like a wider jaw in front.
  Do not narrow the face on blink to match a differently drawn chin.
- Separate lip stretch from opening. The mouth corners can move independently;
  the incisors follow a shared bilateral response so a one-sided smile cannot
  drag half the teeth. Fade the nasolabial tint near the nose where the
  raised cheek already casts a shadow.
- Fit the inner corner, lid crest, outer corner and brow separately. Let
  the lower pad rise on cheek squeeze and release on blink. The two
  blink-driven skin attributes are independent. Neither scales an eyeball.
- During fitting, perturb the head-space controls in both directions and
  compare trial renders at the same camera and neutral gains. Keep small
  adjustments that also hold up in oblique views and through laugh release.
  Rebuild and rerun the full camera search before reporting final scores.

[Reopen checks](check_rig.py) cover both sides of a wink, closed-lid coverage
during all expression peaks, and the positions of both dental arches at
fixed jaw opening when swapping smile sides. Review the front and quarter
movies too: exact contact tests alone cannot judge a natural transition.

### Heartwing hair and expression fit

[HeartwingSculpt](heartwing_sculpt.py) is also an authored fit to the
eleven development drawings. Re-run preparation before assembly: the
[skin bake](heartwing_surface.py) and the corrective shapes share the
same fitted rest space. The published 52 input channels are unchanged.

- [Hair](heartwing_hair.py) keeps the scanned crown, normal and ORM maps.
  Taper the cut at the nape, layer the temples around the ear rims and
  back the exposed edge behind the left ear with short locks. Check the
  silhouette from behind and at grazing angles, then turn and tilt the
  head on the body rig. A head-only turntable cannot test neck weights.
- Fit the jaw plane in profile and from below. Drive the chin pad from
  jaw opening and lip pressure, not blink. Separate lip stretch, a deep
  open smile and the return of the upper lip over the teeth. Inspect
  the release both at normal speed and at quarter speed.
- Keep the iris accent on the globe. Check the grin at full cheek lift
  and release the lid corrections independently on each blink. Crease
  relief at the eye corners and beside the mouth follows the smile in
  skin UVs. Inspect a neutral frame, a single wink and an oblique grin
  before rerunning the shared camera search.
- Ease tongue compression as the jaw opens. On the reopened rig,
  [check_rig](check_rig.py) sweeps 33 tongueOut values at each of three
  jawOpen/tongueOut ratios (0, 0.36 and 0.5). Check the lips and inner
  cheeks back to 4 cm behind the resting tip, excluding the throat
  junction. Also inspect the withdrawal in the expression clip.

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

If a rescore changes a selected frame or view, or the run predates the
hair toggle, use `python experiments/metahuman/run.py brows --run face01`
before `report`. Use the original Blender version, actor and `--optix`
setting. This refreshes only the unscored second pass, not the videos.

**Optional camera sensitivity check.** After measuring a fresh run with the [eye contours](../../benchmark/README.md#face-protocol), run `python experiments/metahuman/run.py eye-fit --run face01`. For each actor this saves `eye-fit/sensitivity.csv`, three lossless registered views per pose and the overlay plate under `scratch/metahuman/runs/face01/<actor>/metahuman/`. Compare `original` with `same-view` to isolate in-plane adjustment, then `bounded` for the extra effect of considering other candidate frames and views. It does not modify the report.

The [diagnostic](alignment.py) starts with the full-face PSNR winner and the same pose window and views. It keeps near-ties (within 0.10 dB), proposes one whole-frame similarity from the four canthi using robust least squares, and samples four fractions of the proposal. Each step stays within 2 px per axis, 0.8% zoom and 0.5 degrees of its candidate and within the original camera bounds. Reject any trial losing more than 0.10 dB of face PSNR or adding more than 0.25 px of jaw error versus the original winner. Select the smallest eye contour error among the remaining trials, including the original. This is a **best sampled fit**, not a global minimum or an independent score. The gap measures framing sensitivity, not proof that the illustration is inconsistent. The benchmark still selects one PSNR winner for every region.

For an independent [continuity check](eye_check.py) after measurement, run
`python experiments/metahuman/run.py eye-check --run face01`. This does not
change selected views or smooth one frame using its neighbours. It writes
two files under each run's `<actor>/metahuman/eye-check/`:

- `stills.csv`: the strongest local bend in each reference and selected eye.
  On the 384 px grid, sample the visible fold every 0.25 px along its arc.
  `bend_px` is the largest distance to the midpoint of the two neighbours
  2 arc pixels either side. The recorded x/y locate that bend. A natural
  turn at the corner can also score high; inspect the underlying pixels.
- `transitions.csv`: repeat on the fixed frontal render whenever controls
  change. Use forward/backward optical flow (round trip within 1 px).
  `drift_px` is the maximum vertical residual at the transported x where
  both folds sit more than 1 px above their own lash lines. `shared` counts
  comparable samples. Blank means unavailable, not zero. `tip_px` tracks
  the outer endpoint separately: the visible end can retreat when the fold
  merges. Screen left is the character's right. Rows with either frame at
  least 50% blink on that side remain in the CSV but not the console peaks.

Treat peaks as review locations, not a score or a claim of a rig fault.
Check a suspected notch against the image and both neighbouring frames.
A closed aperture can retain a distinct fold in a squint, while a relaxed
blink can have none.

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
