# OneCharacter

**OneCharacter: Identity-Preserving Facial Rigging and Head-Body Integration from Separately Generated 3D Assets**

Working title and research hypothesis, not a validated quality claim. The deliverable is one editable, animatable game character. Facial identity under continuous motion and neck continuity under body motion are the primary tasks; generating new locomotion is not.

**License:** the [Python tools](tools/LICENSE) are MIT-licensed. Heartwing and the other [character assets](LICENSE.md) are for personal, noncommercial study only. Do not use them in another game, even a free one, or redistribute them without the owner's express permission. Third-party terms still apply.

## Benchmark

[Offline report](benchmark/index.html) | [GitHub tables and scored images](benchmark/RESULTS.md) | [Protocol and reproduction](benchmark/README.md)

The archived comparison covers Heartwing's Manual v02 rig and the available static Rodin scans.

The [weight manifest](tools/benchmark-models.json) is tracked; third-party inference weights are not. Browsing and `python tools/benchmark.py verify` work without them after Git LFS checkout. To rerun offline, first install the [evaluation requirements](tools/benchmark-requirements.txt) and prefetch the weights once with `python tools/benchmark.py models`.

## Inputs and preparation

- [Approved artwork](inputs/heartwing/raw/), [preparation record](inputs/README.md) and [controls](inputs/controls/README.md).
- [Inventory](inventory.csv): original assets, motion manifest and control curves.

## Get the assets

```sh
git lfs install
git lfs pull
```

### Restore and render body motion

Obtain the [27 Mixamo takes](inputs/controls/README.md#mixamo-takes) separately
and install Rokoko Studio Live for Blender 1.4.4. Rebuild the local motion files with:

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/restore_motions.py -- "path/to/mixamo" --target body
blender -b --factory-startup --python-exit-code 1 -P tools/restore_motions.py -- "path/to/mixamo" --target baseline
blender -b --factory-startup --python-exit-code 1 -P tools/restore_motions.py -- "path/to/mixamo" --target body --actor skye
```

## Historical baselines

- [Face](baselines/face/): `heartwing-animation-v02.blend` is a manually refined visual reference. `expression-review.mp4` is a 288-frame 24 fps render driven by the shared `inputs/controls/face/expressions-24fps.csv` curve.
- [Body](baselines/body/): `heartwing-27-accurig.blend` keeps Manual v02's facial rig, trimmed torso mesh and non-Mixamo authored alternatives while remapping its skeleton and weights onto Heartwing's current AccuRIG bind (`inputs/heartwing/intermediate/accurig/heartwing-accurig-body.blend`, 61-bone torso transfer + same 4-bone neck chain). `heartwing-27-accurig-mixamo.mp4` shows the separate Mixamo review. Restore its timeline locally with `--target baseline`.

## Decision criteria

Hold out baseline renders, the Heartwing replay and unseen motions from blind evaluation. A future joint stress shot should combine walking, turning, blinking, smiling and speech, with synchronized profile and low-angle neck crops, matched lighting and a gray-material geometry pass.

Start with a pretrained or template-based method and nonrigid registration; do not train a network merely to include one. Freeze a set of unseen identities and compound motions. Compare template only, naive registration of the same donors, the proposed identity-aware registration, and a strong adaptable published baseline. Compare the approved static neck fit, a conventionally weight-matched/stitched fit, and the proposed integration on identical geometry budgets. Report temporal identity drift, lid/lip gaps or penetrations, neck gaps and collar clipping; document metric definitions and missing geometry. Report blinded motion preference, uncertainty by character, manual correction time, failure cases and actual Unity performance. Evaluate source-pose image reconstruction separately from motion generalization. No universal image-score cutoff establishes SIGGRAPH quality.
