# OneCharacter

**OneCharacter: Identity-Preserving Facial Rigging and Head-Body Integration from Separately Generated 3D Assets**

Working title and research hypothesis, not a validated quality claim. The deliverable is one editable, animatable game character. Facial identity under continuous motion and neck continuity under body motion are the primary tasks; generating new locomotion is not.

**License:** the [Python tools](tools/LICENSE) are MIT-licensed. Heartwing and the other [character assets](LICENSE.md) are for personal, noncommercial study only. Do not use them in another game, even a free one, or redistribute them without the owner's express permission. Third-party terms still apply.

## Benchmark

[Offline report](benchmark/index.html) | [GitHub tables and scored images](benchmark/RESULTS.md) | [Protocol and reproduction](benchmark/README.md)

The public comparison includes every published rig passing **5/5** head checks for that character. Each animated rig uses the same 11 drawings, a bounded camera/frame search and fixed-view motion tests. Heartwing also has [Manual v02](baselines/face/). Rodin rows are static references: five scans for Heartwing and only the neutral for Skye. After shared lighting, the benchmark locks one linear RGB correction per rig using 01. Each static GLB has its own frontal fit against its corresponding drawing; this is not a test of animation or cross-pose generalization. See the [combined CSVs](benchmark/results/comparison/) for the merged results. The [MetaHuman](experiments/metahuman/RESULTS.md) and [Humanoit](experiments/humanoit/RESULTS.md) experiments are scored once, not counted again as baselines. The Humanoit report measures two neutral-only routes before the 5/5 filter. It uses native portrait hair (research-only, [numeric evidence](experiments/humanoit/results/portrait/)) and native mesh-to-strands conversion after automatic crown extraction. It does not use artist-edited hairstyles. [Neutral transfer](experiments/neutral-transfer/README.md) and the [projected controls](experiments/projected-controls/README.md) are separate studies. No proposed-method score is claimed.

After `git lfs pull`, open the report directly or follow the [verification steps](benchmark/README.md). Verification of the published tables does not need Unreal Engine, Blender, a local face template or inference weights. The tracked [weight manifest](tools/benchmark-models.json) pins the optional model downloads for new measurements.

## Character and previews

The default example uses a **MetaHuman MH.6 facial rig on each character's own Rodin and AccuRIG body**. It is a local template transfer, not a stock Unreal body or a finished game export.

| Review at 24 fps | Heartwing | Skye | What moves |
| --- | --- | --- | --- |
| Expressions | [Front + 32 degrees](outputs/face/heartwing-metahuman-expressions.mp4) | [Front + 32 degrees](outputs/face/skye-metahuman-expressions.mp4) | 11 poses and return, 288 frames |
| Isolated controls | [52 inputs](outputs/face/heartwing-metahuman-isolated-52.mp4) | [52 inputs](outputs/face/skye-metahuman-isolated-52.mp4) | 25 frames per channel, including tongue extension |
| Full body | [27 actions](outputs/body/heartwing-metahuman-27-accurig-mixamo.mp4) | [27 actions](outputs/body/skye-metahuman-27-accurig-mixamo.mp4) | Independent binds, neutral face, 2,046 frames |

The six public videos in [outputs](outputs/) are verified copies of the corresponding [experiment previews](experiments/metahuman/Media/videos/). The editable files are **generated locally**, not part of the download. The face CSVs are authored controls, not motion capture or an inverse solution for the drawings.

## What is reproducible?

| Start with | Result | Requirements |
| --- | --- | --- |
| Approved [Heartwing](inputs/heartwing/raw/) and [Skye](inputs/skye/raw/) designs | [Prepared inputs](inputs/README.md) | Rodin 3D Modeling, AccuRIG, Blender and operator choices. Cloud reconstruction is not deterministic. |
| Prepared neutral assets, [controls](inputs/controls/README.md) and the [adapter](experiments/metahuman/) | Local neutral full characters and expression timelines | UE 5.6 with MetaHuman Character, OpenRigLogic, Blender and the [listed dependencies](experiments/metahuman/README.md#reproduce). No baseline or motion download. |
| Local master and two facial CSVs | Facial previews | Blender, Python and FFmpeg. |
| Master, [motion manifest](inputs/controls/README.md#mixamo-takes) and body CSV | Body preview | Also obtain the 27 Mixamo FBXs and retarget onto each actor separately with Rokoko. |

The [inventory](inventory.csv) records archived source and preview digests. Reusing the prepared inputs avoids a cloud rebuild. Filenames and hashes in the inventory identify the checked-in files, not expected hashes of new Blender saves or GPU renders.

## Reproduce previews

Run commands from the repository root after `git lfs install` and `git lfs pull`. Use Blender 5.2 LTS, Python 3.12 and FFmpeg on PATH or supply their full paths. For the exact paired views and captions used above, follow the [experiment reproduction recipe](experiments/metahuman/README.md#reproduce). The shorter commands below let you build, inspect and render individual shots without running the benchmark.

### Build the neutral character

Complete the [one-time UE and Python setup](experiments/metahuman/README.md#reproduce), then run:

```sh
python experiments/metahuman/run.py build --ue "C:/Program Files/Epic Games/UE_5.6"
```

This builds both actors. For just one, add `--actor heartwing` or `--actor skye`. Open `outputs/<actor>-metahuman-fullbody.blend` for the Action-free master or `local/metahuman/outputs/<actor>/<actor>-expressions.blend` for playback. Both are ignored by Git. Body motion and the face rig share the same skeleton. The [assembly](experiments/metahuman/build.py) removes the original head from a working copy, extracts hair, fits the adapted head and blends four spine/neck/head weights. The neck overlaps inside the collar; it is not welded.

After the local bake exists, these optional commands assemble fresh inspection files without rerunning UE or overwriting the masters:

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/build_character.py -- --actor heartwing --output scratch/rebuilt.blend
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/build_character.py -- --actor skye --head-only scratch/skye-head.blend
```

### Render the face

These are single-camera renders of the same controls. Install Pillow for the standalone encoder. For Skye add `--actor skye` to the Blender commands and choose fresh paths. To regenerate the supplied face curves use `python tools/make_curves.py`.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/render.py -- expressions scratch/frames-exp
python tools/encode_video.py scratch/frames-exp scratch/heartwing-expressions.mp4 --clip expressions
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/render.py -- isolated-52 scratch/frames-iso
python tools/encode_video.py scratch/frames-iso scratch/heartwing-isolated-52.mp4 --clip isolated-52
```

### Restore and render body motion

Install [Rokoko Studio Live for Blender 1.4.4](https://github.com/Rokoko/rokoko-studio-live-blender/releases/tag/v1-4-4). Obtain the [27 listed takes](inputs/controls/README.md#mixamo-takes) through your own Mixamo account. Keep the listed filenames in one directory. Public Blends contain no Mixamo Actions; the body CSV is a cut list, not the motion data.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/restore_motions.py -- "path/to/mixamo" --actor heartwing
blender -b --factory-startup --python-exit-code 1 -P tools/restore_motions.py -- "path/to/mixamo" --actor skye
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/render.py -- accurig-mixamo scratch/skye-body --actor skye --save-blend
python tools/encode_video.py scratch/skye-body scratch/skye-actions.mp4 --clip accurig-mixamo
```

The first two commands create independent libraries at `local/<actor>-accurig-body.blend`. The renderer imports only the 27 Actions, not the original head, and uses the local MH.6 character. For Heartwing change the actor and output paths. Use `--replace` only to replace an existing library. The separate `--target baseline` option reads the historical Heartwing body and creates `local/heartwing-27-accurig.blend` for the Manual neck test. It is not used by either default character.

### Render conventions

`render.py` applies a face Action or builds motion strips in memory. CSV frame 0 is Blender frame 1 and PNG 0001. Identical face poses reuse renders; body lights follow head translation. Ascending Stairs and Landing use chapter-specific framing. Use `--optix` on supported NVIDIA hardware to match the review renderer, `--frames 1 13` for spot checks or `--save-blend` for an editable animated copy. Only encode full sequences. The encoder adds labels, writes H.264 video and checks decoding. Repeat GPU renders can vary slightly.

## Historical baselines

- [Face](baselines/face/): `heartwing-animation-v02.blend` is a manually refined visual reference. `expression-review.mp4` is a 288-frame 24 fps render driven by the shared `inputs/controls/face/expressions-24fps.csv` curve.
- [Body](baselines/body/): `heartwing-27-accurig.blend` keeps Manual v02's facial rig, trimmed torso mesh and non-Mixamo authored alternatives while remapping its skeleton and weights onto Heartwing's current AccuRIG bind (`inputs/heartwing/intermediate/accurig/heartwing-accurig-body.blend`, 61-bone torso transfer + same 4-bone neck chain). `heartwing-27-accurig-mixamo.mp4` shows the separate Mixamo review. Restore its timeline locally with `--target baseline`.

## Decision criteria

- [ ] **Prevent gum and tooth penetration.** Check neutral clearance, then test smiles alone and with jaw opening across the full clip, before and after export. Use [Skye's Humanoit scan](experiments/humanoit/README.md#lower-gum-penetration) as a regression case. Test a clearance constraint or pose corrective without damping the expression. Report affected frames and worst protrusion in mm separately from the five head checks.

Hold out baseline renders, the Heartwing replay and unseen motions from blind evaluation. A future joint stress shot should combine walking, turning, blinking, smiling and speech, with synchronized profile and low-angle neck crops, matched lighting and a gray-material geometry pass.

Start with a pretrained or template-based method and nonrigid registration; do not train a network merely to include one. Freeze a set of unseen identities and compound motions. Compare template only, naive registration of the same donors, the proposed identity-aware registration, and a strong adaptable published baseline. Compare the approved static neck fit, a conventionally weight-matched/stitched fit, and the proposed integration on identical geometry budgets. Report temporal identity drift, lid/lip gaps or penetrations, neck gaps and collar clipping; document metric definitions and missing geometry. Report blinded motion preference, uncertainty by character, manual correction time, failure cases and actual Unity performance. Evaluate source-pose image reconstruction separately from motion generalization. No universal image-score cutoff establishes SIGGRAPH quality.
