# Character controls

The animation curves are independent inputs to the [build and preview workflow](../../README.md#reproduce-previews), not labels inferred from the illustrations. CSVs use an LF line ending, a zero-based `frame` and `seconds = round(frame / 24, 6)`. Add one to get the Blender frame. The two historical exports document the original choices; no baseline is needed to play the three example clips.

## Benchmark inputs

The following records are for evaluation only. Neither is required to build or drive the neutral character.

- [Face regions](face/anatomy.json) bind specific topologies to eye, dental, tongue and skin regions. The [diagnostic protocol](../../benchmark/README.md#head-diagnostics) explains the coordinate system and what is measured. A topology change requires new annotations, not just a new checksum.
- [Studio calibration](lighting/studios.json) is derived from each actor's neutral drawing and five procedural clay passes. Store the bases at 0.25 unit power in 16-bit linear PNG; the fitter restores unit scale and rejects clipped images. Regenerate all six files with `python tools/benchmark.py lighting` before a fresh run. No candidate renders or expression references enter the fit.

## Face

Both face CSVs start with `frame,seconds,cue` and 52 alphabetically ordered ARKit names. A neutral pose is all zeros, not a 53rd control.

| File in `face/` | Frames | Origin and purpose |
| --- | ---: | --- |
| `expressions-24fps.csv` | 288 | 01-11 and a neutral return. Each cue lasts 24 frames, with a smoothstep into its authored target over 10 frames (4 for the held blink). Used for both MH.6 characters and `baselines/face/expression-review.mp4`. |
| `isolated-52-24fps.csv` | 1,300 | For each channel, 25 samples of `1 - abs(i - 12) / 12` with every other weight zero. |

Run `python tools/make_curves.py` to replace both files. The [script](../../tools/make_curves.py) contains the expression weights, including symmetric left/right defaults. The isolated test deliberately includes combinations that are not natural poses, such as full `mouthClose` with the jaw already closed. The template has no `tongueOut` target.

## Body

- [Heartwing-v01.ini](../heartwing/controls/body/Heartwing-v01.ini) and [Skye-v01.ini](../skye/controls/body/Skye-v01.ini) store actor-specific body and hand markers for the [native bind step](../README.md#4-accurig-and-motion-preparation). These are inputs to the AccuRIG solver, not skin weights or motion. Use the prepared Blends directly for assembly and retargeting.
- [mixamo-motions.json](body/mixamo-motions.json) lists each selected take, its reference catalogue ID, local filename, reference frame count at 30 fps and SHA-256. The `existing` field describes the earlier comparison motion, not the filename.
- [accurig-mixamo-24fps.csv](body/accurig-mixamo-24fps.csv) is the 2,046-frame edit. `action` selects a retargeted Action; `source_frame` is a one-based frame in that **24 fps Action**, not a 30 fps FBX sample. There are no bone transforms in this table.

The edit was sampled from the original private review timeline on `Heartwing | AccuRIG`, NLA track `Review | 24 fps`. For each strip, visit integer frames from `frame_start` through `frame_end` inclusive, write `strip.action.name` and `round(strip.fcurves.find("strip_time").evaluate(scene_frame))`. The checked-in CSV is now the source of truth. Sampling the locally restored `--target baseline` timeline checks a round trip, not an independent reconstruction of the edit.

## Mixamo takes

Sign into [Adobe Mixamo](https://www.mixamo.com/) and obtain the animations separately. The links below are title searches, not direct file URLs. Check the description and timing when several results share a name. Use the standard `mixamorig:` skeleton with fingers, FBX binary, without skin, 30 fps, no additional trimming, speed changes or key reduction. The reference FBXs use version 7700 and 65 bones. Do not retarget to the supplied body on the website; the [local retargeter](../../tools/restore_motions.py) handles that step.

Keep all FBXs outside the public tree (for example `local/mixamo/`), named exactly as below. A new export can differ in bytes. The script reports a hash mismatch for inspection, rejects missing files and checks that each take covers the frames used by the edit. If a take is not available, a different clip with the same name is not an exact reproduction. See [local restoration](../../README.md#restore-and-render-body-motion).

| Search | Reference take | Frames at 30 fps | Local filename |
| --- | --- | ---: | --- |
| [Ascending Stairs](https://www.mixamo.com/#/?page=1&query=Ascending%20Stairs) | Walking Up A Set Of Stairs | 42 | `Ascending_Stairs.fbx` |
| [Breathing Idle](https://www.mixamo.com/#/?page=1&query=Breathing%20Idle) | Breathing Idle | 299 | `Breathing_Idle.fbx` |
| [Talking](https://www.mixamo.com/#/?page=1&query=Talking) | Asking A Question | 156 | `Talking.fbx` |
| [Standing To Crouched](https://www.mixamo.com/#/?page=1&query=Standing%20To%20Crouched) | Standing Adventure Idle To Crouched | 20 | `Standing_To_Crouched.fbx` |
| [Crouched Walking](https://www.mixamo.com/#/?page=1&query=Crouched%20Walking) | Crouched Walk | 32 | `Crouched_Walking.fbx` |
| [Crouch Idle](https://www.mixamo.com/#/?page=1&query=Crouch%20Idle) | Crouch Idle | 42 | `Crouch_Idle_2.fbx` |
| [Dodging Right](https://www.mixamo.com/#/?page=1&query=Dodging%20Right) | Dodging To The Right In Place | 44 | `Dodging_Right.fbx` |
| [Jogging](https://www.mixamo.com/#/?page=1&query=Jogging) | Jogging | 78 | `Jogging.fbx` |
| [Falling Idle](https://www.mixamo.com/#/?page=1&query=Falling%20Idle) | Mid-Air Falling Idle | 22 | `Falling_Idle.fbx` |
| [Landing](https://www.mixamo.com/#/?page=1&query=Landing) | Landing From Jump | 64 | `Landing.fbx` |
| [Unarmed Jump](https://www.mixamo.com/#/?page=1&query=Unarmed%20Jump) | Jumping And Landing In Place | 71 | `Unarmed_Jump.fbx` |
| [Picking Up Object](https://www.mixamo.com/#/?page=1&query=Picking%20Up%20Object) | Picking Up An Object With One Hand | 104 | `Picking_Up_Object.fbx` |
| [Pointing Forward](https://www.mixamo.com/#/?page=1&query=Pointing%20Forward) | Looking Down Then Pointing Forward | 142 | `Pointing_Forward.fbx` |
| [Button Pushing](https://www.mixamo.com/#/?page=1&query=Button%20Pushing) | Pushing A Button With The Right Hand | 98 | `Button_Pushing.fbx` |
| [Sitting Idle](https://www.mixamo.com/#/?page=1&query=Sitting%20Idle) | Sitting In Chair Hands Resting On Thighs | 193 | `Sitting_Idle_5.fbx` |
| [Stand To Sit](https://www.mixamo.com/#/?page=1&query=Stand%20To%20Sit) | Standing To Sitting Transition | 68 | `Stand_To_Sit.fbx` |
| [Fast Run](https://www.mixamo.com/#/?page=1&query=Fast%20Run) | Running Fast | 17 | `Fast_Run.fbx` |
| [Crouched To Standing](https://www.mixamo.com/#/?page=1&query=Crouched%20To%20Standing) | Crouch To Stand Transition | 20 | `Crouched_To_Standing.fbx` |
| [Sit To Stand](https://www.mixamo.com/#/?page=1&query=Sit%20To%20Stand) | Sitting To Standing | 69 | `Sit_To_Stand.fbx` |
| [Dodging Back](https://www.mixamo.com/#/?page=1&query=Dodging%20Back) | Jumping Backwards Dodge | 81 | `Dodging_Back.fbx` |
| [Left Strafe Walking](https://www.mixamo.com/#/?page=1&query=Left%20Strafe%20Walking) | Strafe Walking To The Left | 32 | `Left_Strafe_Walking.fbx` |
| [Right Strafe Walking](https://www.mixamo.com/#/?page=1&query=Right%20Strafe%20Walking) | Strafe Walking To The Right | 32 | `Right_Strafe_Walking.fbx` |
| [Unarmed Turn Left 90](https://www.mixamo.com/#/?page=1&query=Unarmed%20Turn%20Left%2090) | Turning 90 Degrees Left | 46 | `Unarmed_Turn_Left_90.fbx` |
| [Unarmed Turn Right 90](https://www.mixamo.com/#/?page=1&query=Unarmed%20Turn%20Right%2090) | Turning 90 Degrees Right | 46 | `Unarmed_Turn_Right_90.fbx` |
| [Standard Walk](https://www.mixamo.com/#/?page=1&query=Standard%20Walk) | Standard Walk | 36 | `Standard_Walk.fbx` |
| [Standing Walk Back](https://www.mixamo.com/#/?page=1&query=Standing%20Walk%20Back) | Walking Backwards | 37 | `Standing_Walk_Back.fbx` |
| [Waving](https://www.mixamo.com/#/?page=1&query=Waving) | Emotional Waving Forward | 143 | `Waving.fbx` |
