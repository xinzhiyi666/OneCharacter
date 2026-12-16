# Upstream input preparation record

The character build starts **after** image generation, vendor reconstruction and native skinning. Body motion is restored separately. For a repeatable run use the archived files here and the [build commands](../README.md#reproduce-previews). Do not regenerate a cloud asset to reproduce an existing measurement. Job links below are provenance for the account owner, not build dependencies.

The creator directed and approved the GPT Image designs. Codex assisted with browser and desktop operation, conversion, scripting and checks for the Heartwing workflow and Skye's facial assembly, native AccuRIG bind and motion review (owner's workflow label: GPT-6.3 Astra). Antigravity (Gemini 4 Neon) assisted with reorganizing `inputs/` into per-character trees (`inputs/heartwing/`, `inputs/skye/`, plus shared `inputs/controls/`) and preparing Skye's AccuRIG body-conversion workflow. These are operator attributions, not logged model identifiers for each call. Rodin generated the meshes; AccuRIG solved the skeleton and skin weights. Exact cloud checkpoints, seeds and full prompt histories were not captured.

Paths in this record are relative to `inputs/<actor>/intermediate/` unless otherwise stated (for Heartwing, `inputs/heartwing/intermediate/`; for Skye, `inputs/skye/intermediate/`). [Inventory](../inventory.csv) gives SHA-256 for the archived assets. Source paths in the separate Art archive are relative to `characters/heartwing/` unless they name the Skye directory.

## 1. Approved images and preparation

Heartwing has five approved PNGs under `inputs/heartwing/raw/`, not the service previews or an extra set of nine independent portraits. `expressions/heartwing-expressions-v02-frontal.png` is a 1199 x 1312 sheet: 01 Neutral, 02 Smile, 03 Laugh, 04 Focused, 05 Surprised, 06 Worried, 07 Sad, 08 Angry and 09 Resolved. The two extra expressions are independent images. Only five facial poses have separate 3D Modeling meshes. The separate `inputs/skye/raw/` images belong to the [benchmark](../benchmark/README.md) and Skye build.

| Target | Source under `inputs/heartwing/raw/` | Preparation before 3D Modeling |
| --- | --- | --- |
| Body v01 | `body/heartwing-front.png`, `body/heartwing-back.png` | 1024 x 1536 each. Two unlabeled A-pose images, no direction labels. The inconsistent side view was excluded. |
| Neutral v02 | Sheet 01 | `(4, 110, 392, 396)`. Exact crop including the label. Use `rodin/3d-modeling/neutral/heartwing-v02-neutral-source.png`. |
| Laugh | Sheet 03 | `(885, 109, 275, 322)`. The top-left label area was changed. Use the archived `rodin/3d-modeling/laugh/rodin-input-03.png`, not a plain crop. |
| Surprise | Sheet 05 | `(400, 509, 400, 400)`. Exact crop including the label. Use `rodin/3d-modeling/surprise/rodin-input-05.png`. |
| Maximum tongue extension | `expressions/10-max-tongue.png` | Approved 887 x 887 image, unchanged. |
| Relaxed bilateral blink | `expressions/11-closed-eyes.png` | Approved 887 x 887 image, unchanged. |

Crop tuples are zero-based **(left, top, width, height)** in the sheet, before any service-side processing. Pixel comparisons show no rescaling in the three archived crops. For Laugh, 2,722 pixels differ, entirely within the first 62 columns and 44 rows of the crop. For the Agentic jobs these files are project references, not a guarantee that every internal view came directly from the upload. The service can prepare further views.

## 2. Rodin / 3D Modeling

Use the Image to 3D modeling workflow. The six selected result cards show **Gen-2.5 / High** for the model and **Native / High** for the material. All six local GLBs contain 500,000 triangles and use native **2K PBR** exports (`base_basic_pbr.glb`, embedding `texture_diffuse`, `texture_metallic-texture_roughness`, and `texture_normal`), exported directly from the same Rodin job cards below with identical geometry and UV topology.

| Directory under `rodin/3d-modeling/` and job | Mode | Budget / reported runtime | Geometry record | PBR detail / Face Restore shown | Embedded map |
| --- | --- | --- | --- | --- | --- |
| [body](https://hyper3d.ai/workspace/rodin/2cc90795-d117-47e2-8832-659b7247cf93) | Standard | n/a | v01, Symmetric + Detailed | 10 / yes | 2048 PNG |
| [neutral](https://hyper3d.ai/workspace/rodin/6c8f3ed2-c36c-4856-ad2a-c741b36c1e47) | Standard | n/a | v02, see below | 10 / not shown | 2048 PNG |
| [laugh](https://hyper3d.ai/workspace/rodin/dc8e355e-c303-4183-a358-8ba3183c049b) | Agentic | unknown / 2.3 min | Manual override not recorded | 10 / yes | 2048 PNG |
| [surprise](https://hyper3d.ai/workspace/rodin/d022774f-4f40-4b88-8572-c0c2bd53e9b8) | Agentic | unknown / 2.4 min | Manual override not recorded | **7** / not shown | 2048 PNG |
| [blink](https://hyper3d.ai/workspace/rodin/8a083856-02a8-4d5f-8f3c-bc51a00293da) | Agentic | 10 min / 2.5 min | v2, +5 | 10 / not shown | 4096 JPEG |
| [tongue](https://hyper3d.ai/workspace/rodin/09adce17-95d1-440d-9633-754ed2c0e695) | Agentic | 10 min / 3.4 min | v1 as generated, no manual override | 10 / not shown | 4096 JPEG |

The body is the final liked version, not the initial detail-7 draft. The neutral geometry came from one front crop, direction Unknown, Agentic off, one result, Keep Quads selected. The [earlier detail-7 neutral](https://hyper3d.ai/workspace/rodin/1826dd0b-b73a-41a7-8b94-fbe9a38d7d61) and selected detail-10 neutral shared positions, normals, UVs and triangle indices. The change was a material revision.

Result cards reviewed 2026-12-12. The text below is what the service displayed, **not necessarily a user-entered instruction**. Runtime is not the budget. Do not infer missing settings from current export defaults.

| Asset | Model caption | Material prompt |
| --- | --- | --- |
| Body | Standing male figure in work attire. | Match the supplied Heartwing references, especially the neutral face. |
| Neutral | Young East Asian man in upper body portrait. | Neutral young East Asian man matching the portrait: natural dark brown eyes with centered, aligned irises and pupils, subtle natural skin, straight dark brown eyebrows, short tousled dark brown hair, no makeup. |
| Laugh | Young smiling man with dark hair. | Same as caption. |
| Surprise | Surprised young man's upper body. | Same as caption. |
| Blink | Young East Asian man with closed eyes. | Same as caption. |
| Tongue | Young man sticking out tongue. | Same as caption. |

All six Heartwing GLBs (`body`, `neutral`, `laugh`, `surprise`, `blink`, and `tongue`) are standard 2K PBR exports (`base_basic_pbr.glb`) downloaded directly from the Hyper3D Rodin export panel on the same six completed jobs, replacing the earlier Shaded-only drafts.

**Segmentation inputs.** The neutral Heartwing bust, Skye neutral bust and Skye body also include `selection-shaded.png`. Each is the original packed 2048-square color image from the same job's Shaded GLB (first embedded image, exports recorded in commit `498438d`). The geometry, UV and index buffers match the PBR exports. These historical pixels define authored hair and collar thresholds and Skye's rear conditioning view; substituting the PBR base color changes which triangles survive. They are never applied to the finished model. Render materials come from the native PBR GLBs.

## 3. Character preparation

The [MH.6 adapter](../experiments/metahuman/README.md#reproduce) builds the expression rig on the local workstation. It uses the approved neutral artwork and PBR bust for each identity. It does not use an online face-rig download. The editor export, control mapping, sampled mesh and fitted Blender characters stay outside version control.

### Second identity: Skye

Crop `inputs/skye/raw/expressions/skye-expressions-v02-frontal.png` at **(4, 110, 392, 396)**, top-left origin, width then height. This gives the [neutral conditioning view](skye/intermediate/rodin/3d-modeling/neutral/skye-v02-neutral-source.png). Use the two approved costume views for the full body.

#### Skye: 3D Modeling and assembly

The front and back A-pose illustrations in `inputs/skye/raw/body/` are the approved stone-jacket and ivory-skirt design for Skye's first appearance. Both private jobs used **Rodin Gen-2.5, High, Manual** (not Agentic), Symmetric + Detailed, automatic view directions (UI: unknown), both input images for the material, Native High with face enhancement and material detail **10**. Both archived files are base-geometry **2K PBR GLBs** (`base_basic_pbr.glb`, 500,000 triangles, embedding 2048 x 2048 `texture_diffuse`, `texture_metallic-texture_roughness`, and `texture_normal`). These are independent static meshes. Detail 10 describes the material control, not a geometry setting.

| Job | Images in upload order | Auto geometry text | Export |
| --- | --- | --- | --- |
| [Body](https://hyper3d.ai/workspace/rodin/67ce3262-2a36-43e5-97f2-85f0b7a7b309) | `skye-front.png`, `skye-back.png` | Female person in fashion outfit. | [Body GLB](skye/intermediate/rodin/3d-modeling/body/skye-body-pbr-detail-10.glb) |
| [Neutral bust](https://hyper3d.ai/workspace/rodin/d2e02126-b3b8-4974-8392-743010a57bc7) | The 01 neutral crop above, then `skye-neutral-back-source.png` | Upper body portrait of a young woman. | [Neutral GLB](skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-pbr-detail-10.glb) |

Body material prompt: `Same woman with dark wavy half-up hair, open stone canvas jacket with hood down, ivory blouse, narrow teal bow, blue flower brooch, layered ivory eyelet skirt, brown ankle boots. Natural face. No text.`

Neutral material prompt: `Same woman as reference, calm open dark brown eyes looking straight ahead, aligned pupils, soft light brown brows, neutral closed lips, natural warm skin, long dark brown half-up hair, light stone jacket, cream blouse. No text.`

The first [single-view trial](https://hyper3d.ai/workspace/rodin/fe3ab23c-ed96-4296-aff5-0d7a26102140) had jacket texture on the back of the head. It is not a source for this build. Generate the second input after obtaining the body but **before** the neutral job. From the repository root:

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/_internal/skye_views.py -- rear-input
```

This renders the back of the body in Blender without extra lighting to `scratch/skye-rear/skye-neutral-back-source.png` at 1024 square. Compare decoded pixels with `inputs/skye/intermediate/rodin/3d-modeling/neutral/skye-neutral-back-source.png`; PNG timestamps can differ. It does not require a second drawing, posed expression or real photo.

[Skye assembly](../experiments/metahuman/build.py) combines the bust's high-detail hair and the lower shoulder locks with the bound body. It trims the original face, fits the local MH.6 transfer inside the collar and blends the neck chain. The [body preview](../outputs/body/skye-metahuman-27-accurig-mixamo.mp4) uses her own retargeted Actions.

Refresh the [five assembled review views](../benchmark/Media/images/skye/assembly/) with `blender -b --factory-startup --python-exit-code 1 -P tools/_internal/skye_views.py -- review` after assembly.

## 4. AccuRIG and motion preparation

The character-specific `.ini` files save **input** markers, finger count, masks and orientation. Load one only when repeating the native solve with its matching unbound FBX. The prepared `.blend` files are **results**: the original mesh and head, solved skeleton, skin weights and packed maps. Neither assembly nor motion restoration reads an INI.

### Heartwing

1. **Convert the whole v01, including the original head.** Import `rodin/3d-modeling/body/heartwing-rodin-v01-pbr.glb` in Blender 5.2.0 LTS with `merge_vertices=True`. The importer yields 361,165 vertices. Weld coincident UV-split positions with `bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)` in metres; keep the corner UVs. Do not decimate or replace the head. Export `Heartwing-v01.fbx` (FBX 7400, Y up, unit scale factor 1, mesh node scale 100). A repeat import and weld matched every vertex coordinate and all triangle indices of the archived unbound FBX: 249,999 positions, 499,998 triangles, height 1.899392 m.
2. **Bind in Reallusion AccuRIG 2.1.1.** Use the same unbound mesh and the body and hand markers in [`inputs/heartwing/controls/body/Heartwing-v01.ini`](heartwing/controls/body/Heartwing-v01.ini) (five fingers per hand). Check the head, neck, wrists and fingers. Export FBX for **Blender / Character Only**, Original with Embed Textures selected. Keep the JSON and `textures/` beside the file: the resulting FBX 7200 contains no embedded images. The JSON reports version `1.10.1822.1` and generation `AccuRig`; this is not the installed app version. This was a fresh native bind, not a transfer from the proxy or the baseline.
3. **Prepare the Blender input.** Import `Heartwing-v01-AccuRIG.fbx` without animation. Preserve the complete native mesh, 61 skin groups and 101 bones. Restore the packed 4-channel PBR material (Base Color, Metallic/Roughness, Normal) from v01 instead of the exporter's Glow assignment. Remove only the duplicate `V_None` morph identical to Basis. Check that all vertices are weighted. Head and neck are skinned; the jaw and eye bone names do not imply a facial rig.
4. **Check the neutral bind.** `accurig/heartwing-accurig-body.blend` keeps the original head and contains no Actions. The reviewed unbound FBX matched the conversion below in positions, triangulation and corner UVs. The existing bind was refreshed with the native PBR material only; its bone matrices, vertex positions, UVs, topology and skin weights were unchanged. Reimporting the archived native bind reproduced the skeleton, mesh and weights of the prepared body. A fresh vendor solve can still differ.

From the repository root, run the first command, complete step 2 in AccuRIG, then run the second command with the actual export path:

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/prepare_body.py -- --to-accurig
blender -b --factory-startup --python-exit-code 1 -P tools/prepare_body.py -- --from-accurig "path/to/Heartwing-v01-AccuRIG.fbx"
```

The files are `scratch/Heartwing-v01.fbx` and `scratch/heartwing-accurig-body.blend` (or `scratch/Skye-v01.fbx` and `scratch/skye-accurig-body.blend` with `--actor skye`). Use `--directory DIR` for a different destination. This does not overwrite the archived input. In a separate study, inspect the new bind before substituting it for `inputs/heartwing/intermediate/accurig/heartwing-accurig-body.blend`.

The FBXs and exporter sidecars are not repository dependencies. The prepared Blend stores the source GLB and native FBX hashes in the mesh and rig object properties `GLB SHA256` and `Rig source SHA256`, respectively. The two FBXs share triangle indices but differ slightly in rest pose. After rigid least-squares alignment on the upper head (Z > 1.635 m) and legs (Z < 0.800 m), the maximum head residual is at most 0.0024 mm, the shoulder reaches 11.15 mm and the whole-mesh 95th percentile is 4.48 mm. Use the **bound** input for matched head-replacement comparisons.

### Skye

1. Convert `skye-body-pbr-detail-10.glb` with the original head, as above: 249,964 welded vertices, 500,000 triangles and 1.905314 m from boot sole to hair. Do not use a headless proxy.
2. In AccuRIG 2.1.1 open `Skye-v01.fbx`, then **Load AccuRIG Data** with [Skye-v01.ini](skye/controls/body/Skye-v01.ini). The approved placement uses a centred model and five fingers per hand. The hip, paired thigh roots, knees and ankles were adjusted under the dress. Check both hands and the side view before Calibrate.
3. From Calibrate use the lower **Add Motions** button to carry the current character into Preview. Verify Skye is visible instead of the mannequin. Choose **Export > Export FBX > Blender / Character only / Original / Embed Texture**. Keep the exporter sidecars if present. The preparer reads the PBR maps from the original GLB. Do not include a motion.
4. Convert the exported FBX 7200 (JSON version `1.10.1822.1`) to a fresh Blend. The archived [native bind](skye/intermediate/accurig/skye-accurig-body.blend) has 101 bones, 61 skin groups, all vertices weighted, original Rodin PBR maps and no Actions.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/prepare_body.py -- --actor skye --to-accurig
# Run steps 2 and 3 in AccuRIG.
blender -b --factory-startup --python-exit-code 1 -P tools/prepare_body.py -- --actor skye --from-accurig "path/to/Skye-v01-AccuRIG.fbx"
```

The FBX and GLB have matching triangle corners. The preparer measures the median offset above Z = 1.635 m and stores it as `Rodin to bind translation` on the body. For this solve the shift is approximately (-0.692, 28.516, -0.002) mm. Assembly moves the **entire rig** back into Rodin space before fitting the collar. The input keeps its native bind; all trimming, additional head weights and skirt adjustments are made on the output copy.

### Motion preparation

Motion is optional for the neutral and face builds. Follow the [take list](controls/README.md#mixamo-takes) and [restoration commands](../README.md#restore-and-render-body-motion) to recreate it locally. The manifest and cut list are under `inputs/controls/body/`. Neither source FBXs nor baked Mixamo Actions are bundled.

1. Obtain the matching takes. The reference FBXs came from the Linzhan/Mixamo-Animations-Characters catalogue and are retained separately in Art. Use your own authorized downloads from [Mixamo](https://www.mixamo.com/). Matching a title alone does not establish matching motion.
2. [Retarget](../tools/_internal/retarget.py) with the Rokoko Studio Live add-on on a temporary copy of the rig. Use current pose and manual scaling by rest hip height. Align upper arms, forearms and wrist-to-middle directions, then palm roll using the index and little-finger bases. The initial Heartwing study used 1.4.3 with a Blender 5 compatibility change. The stock 1.4.4 add-on produced the same 27 sets of keyed values for Heartwing. Skye uses the same takes and cut list, retargeted independently to her bind.
3. Bake at 24 fps. Sample the evaluated pose, keep quaternion signs continuous, match minimum ankle/toe clearance, compensate stance travel for `Standard_Walk` and remove linear horizontal travel. `Unarmed_Jump` is the takeoff excerpt. Each Action has 208 rotation curves and three hip translation curves. The 52 body bones below are unrelated to ARKit's 52 facial channels.
4. Append only the resulting Actions to a fresh local copy of the selected master. The public file remains unchanged. `render.py` maps the body CSV to a timeline of NLA strips; `--save-blend` saves the playable copy beside the PNGs.

### Motion mapping

Use `mixamorig:` on the source and `CC_Base_` on the target. For bilateral rows add `Left` or `Right` on the source and `L_` or `R_` on the target, after those prefixes. Names in each row correspond in order.

| Source | Target | Count |
| --- | --- | --- |
| Hips, Spine, Spine1, Spine2, Neck, Head | Hip, Waist, Spine01, Spine02, NeckTwist01, Head | 6 |
| Shoulder, Arm, ForeArm, Hand | Clavicle, Upperarm, Forearm, Hand | 8 |
| UpLeg, Leg, Foot, ToeBase | Thigh, Calf, Foot, ToeBase | 8 |
| HandThumb, HandIndex, HandMiddle, HandRing, HandPinky | Thumb, Index, Mid, Ring, Pinky | 30; append 1, 2, 3 to each finger |

For example, `mixamorig:LeftHandMiddle1` maps to `CC_Base_L_Mid1`. Turn auto-scaling off and multiply the source scale by target rest-hip height divided by source rest-hip height. The calibration pose is for retargeting only, not the first animation frame. Use the supplied calibration and bake code, not just the add-on defaults.

## 5. What the current example actually reads

The [default build](../experiments/metahuman/README.md#from-inputs-to-a-playable-character) starts with each actor's neutral drawing, neutral PBR GLB and adjacent `selection-shaded.png`, plus local UE 5.6 MetaHuman Character data and OpenRigLogic. The other four Heartwing expression GLBs are static comparison assets, not corrective shapes in the template. Skye also uses the body selection map.

After preparation, [Blender assembly](../tools/build_character.py) reads the actor's local bake and materials, extracts the high-detail hair from that neutral bust and uses `accurig/<actor>-accurig-body.blend` for full builds. There is no separate hair Blend. No marker INI, motion files, baseline, or AccuRIG application is needed to reuse a prepared bind.

[Face playback](../tools/_internal/apply_curves.py) reads the two [control sequences](controls/README.md). Body playback imports only Actions from `local/<actor>-accurig-body.blend` and applies the body cut list. The local source, assembly, and review commands are in [Reproduce previews](../README.md#reproduce-previews).
