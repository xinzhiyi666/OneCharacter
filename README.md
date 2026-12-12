# OneCharacter

**OneCharacter: Identity-Preserving Facial Rigging and Head-Body Integration from Separately Generated 3D Assets**

Working title and research hypothesis, not a validated quality claim. The deliverable is one editable, animatable game character. Facial identity under continuous motion and neck continuity under body motion are the primary tasks; generating new locomotion is not.

**License:** the [Python tools](tools/LICENSE) are MIT-licensed. Heartwing and the other [character assets](LICENSE.md) are for personal, noncommercial study only. Do not use them in another game, even a free one, or redistribute them without the owner's express permission. Third-party terms still apply.

## Inputs and preparation

- [Approved artwork](inputs/raw/), [preparation record](inputs/intermediate/README.md) and [controls](inputs/controls/README.md).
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
```

## Historical baselines

- [Face](baselines/face/): `heartwing-animation-v02.blend` and `expression-review.mp4` are a manually refined visual reference. The 289-frame edit reused renders from multiple revisions. It is not synchronized with the 288-frame template video. The replay CSV samples the controller, not mesh correctives, material drivers or image edits.
- [Body](baselines/body/): `heartwing-27-accurig.blend` keeps the historical rig and original non-Mixamo alternatives. `heartwing-27-accurig-mixamo.mp4` shows the separate Mixamo review. Restore its timeline locally with `--target baseline`. The new input is a fresh bind, so this compares motion timing, not identical skeletons.

## Decision criteria

Hold out baseline renders, the Heartwing replay and unseen motions from blind evaluation. A future joint stress shot should combine walking, turning, blinking, smiling and speech, with synchronized profile and low-angle neck crops, matched lighting and a gray-material geometry pass.

Start with a pretrained or template-based method and nonrigid registration; do not train a network merely to include one. Freeze a set of unseen identities and compound motions. Compare template only, naive registration of the same donors, the proposed identity-aware registration, and a strong adaptable published baseline. Compare the approved static neck fit, a conventionally weight-matched/stitched fit, and the proposed integration on identical geometry budgets. Report temporal identity drift, lid/lip gaps or penetrations, neck gaps and collar clipping; document metric definitions and missing geometry. Report blinded motion preference, uncertainty by character, manual correction time, failure cases and actual Unity performance. Evaluate source-pose image reconstruction separately from motion generalization. No universal image-score cutoff establishes SIGGRAPH quality.
