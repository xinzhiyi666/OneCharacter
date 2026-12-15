"""Bake a Mixamo FBX on a disposable copy of the selected AccuRIG skeleton."""
import importlib
import math
from unittest.mock import patch

import addon_utils
import bpy
from mathutils import Matrix, Vector


HIPS = "mixamorig:Hips"
FEET = [f"mixamorig:{side}{joint}" for side in ("Left", "Right") for joint in ("Foot", "ToeBase")]


def bone_map():
    pairs = dict(Hips="Hip", Spine="Waist", Spine1="Spine01", Spine2="Spine02",
                 Neck="NeckTwist01", Head="Head")
    limbs = dict(Shoulder="Clavicle", Arm="Upperarm", ForeArm="Forearm", Hand="Hand",
                 UpLeg="Thigh", Leg="Calf", Foot="Foot", ToeBase="ToeBase")
    for side, prefix in (("Left", "L_"), ("Right", "R_")):
        for source, target in limbs.items():
            pairs[side + source] = prefix + target
        for finger in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            for joint in "123":
                pairs[side + "Hand" + finger + joint] = prefix + finger.replace("Middle", "Mid") + joint
    return {"mixamorig:" + s: "CC_Base_" + t for s, t in pairs.items()}


MAP = bone_map()


def load_rokoko():
    module = next((m.__name__ for m in addon_utils.modules()
                   if "rokoko" in m.bl_info.get("name", "").lower()), None)
    if not module:
        raise RuntimeError("Install Rokoko Studio Live for Blender (tested with stock 1.4.4) first.")
    if not hasattr(bpy.context.scene, "rsl_retargeting_bone_list"):
        bpy.ops.preferences.addon_enable(module=module)
    return importlib.import_module(module + ".operators.retargeting")


def point(obj, name):
    return obj.matrix_world @ obj.pose.bones[name].head


def rest(obj, name):
    return obj.matrix_world @ obj.data.bones[name].head_local


def rotate_world(obj, name, rotation):
    bone = obj.pose.bones[name]
    world = obj.matrix_world @ bone.matrix
    goal = rotation @ world
    goal.translation = world.translation
    bone.matrix = obj.matrix_world.inverted() @ goal
    bpy.context.view_layer.update()


def calibrate(source, target):
    source.scale *= rest(target, MAP[HIPS]).z / rest(source, HIPS).z
    bpy.context.view_layer.update()
    source.animation_data.action = None
    for bone in source.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    for side in ("Left", "Right"):
        prefix = "mixamorig:" + side
        for a, b in (("Arm", "ForeArm"), ("ForeArm", "Hand"), ("Hand", "HandMiddle1")):
            first, last = prefix + a, prefix + b
            u = (point(source, last) - point(source, first)).normalized()
            v = (point(target, MAP[last]) - point(target, MAP[first])).normalized()
            rotate_world(source, first, u.rotation_difference(v).to_matrix().to_4x4())

        # Resolve palm roll about the wrist-to-middle axis using the knuckles.
        wrist = prefix + "Hand"
        axis = (point(source, wrist + "Middle1") - point(source, wrist)).normalized()
        index, pinky = wrist + "Index1", wrist + "Pinky1"
        src = point(source, index) - point(source, pinky)
        dst = point(target, MAP[index]) - point(target, MAP[pinky])
        x = (src - axis * src.dot(axis)).normalized()
        y = (dst - axis * dst.dot(axis)).normalized()
        angle = math.atan2(axis.dot(x.cross(y)), x.dot(y))
        rotate_world(source, wrist, Matrix.Rotation(angle, 4, axis))

    calibration = bpy.data.actions.new("Calibration")
    source.animation_data.action = calibration
    for bone in source.pose.bones:
        bone.rotation_mode = "QUATERNION"
        bone.keyframe_insert(data_path="rotation_quaternion", frame=1)
    bpy.context.scene.frame_set(1)
    return calibration


def sample_pose(source, target, action, rate, clip):
    first, last = action.frame_range
    count = round((last - first) * 24 / rate) + 1
    if count < 2:
        raise ValueError(f"{clip}: expected animated FBX, not a single pose")
    rows, contacts = [], []
    for i in range(count):
        frame = first + (last - first) * i / (count - 1)
        bpy.context.scene.frame_set(int(frame), subframe=frame - int(frame))
        row = {}
        for name in MAP.values():
            bone = target.pose.bones[name]
            local = bone.bone.convert_local_to_pose(
                bone.matrix, bone.bone.matrix_local, parent_matrix=bone.parent.matrix,
                parent_matrix_local=bone.parent.bone.matrix_local, invert=True)
            row[name] = local.decompose()[:2]
        rows.append(row)
        src = [point(source, b) - rest(source, b) for b in FEET]
        dst = [point(target, MAP[b]) - rest(target, MAP[b]) for b in FEET]
        contacts.append((src, dst))

    if clip == "Unarmed_Jump":
        heights = [min(v.z for v in src) for src, _ in contacts]
        end = next((i + 2 for i, z in enumerate(heights) if z > heights[0] + .045),
                   heights.index(max(heights)))
        rows = rows[:max(3, end)]

    # Match ankle/toe clearance. For walking, integrate the stance foot's travel error.
    delta = Vector((0, 0, 0))
    offsets = []
    for i, (src, dst) in enumerate(contacts[:len(rows)]):
        if i and clip == "Standard_Walk":
            prev_src, prev_dst = contacts[i - 1]
            j = min(range(4), key=lambda k: src[k].z + prev_src[k].z)
            adjust = (src[j] - prev_src[j]) - (dst[j] - prev_dst[j])
            delta.x += adjust.x
            delta.y += adjust.y
        delta.z = min(v.z for v in src) - min(v.z for v in dst)
        offsets.append(delta.copy())
    return rows, offsets


def write_action(target, rows, offsets, units):
    action = bpy.data.actions.new("Mixamo take")
    target.animation_data_create().action = action
    previous = {}
    hip = MAP[HIPS]
    rotation = target.pose.bones[hip].bone.matrix_local.to_quaternion()
    path = [rotation @ row[hip][0] + offset for row, offset in zip(rows, offsets)]
    for i, row in enumerate(rows):
        for name, (_, q) in row.items():
            bone = target.pose.bones[name]
            bone.rotation_mode = "QUATERNION"
            if name in previous:
                q.make_compatible(previous[name])
            previous[name] = q.copy()
            bone.rotation_quaternion = q
            bone.keyframe_insert(data_path="rotation_quaternion", frame=i + 1)
            if name == hip:
                # Remove linear horizontal travel; retain the vertical trajectory.
                world = path[i].copy()
                drift = (path[-1] - path[0]) * i / (len(path) - 1)
                world.x -= path[0].x + drift.x
                world.y -= path[0].y + drift.y
                bone.location = (rotation.inverted() @ world) * units
                bone.keyframe_insert(data_path="location", frame=i + 1)
    return action


def retarget(plugin, template, path):
    scene = bpy.context.scene
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=True)
    source, = [o for o in bpy.context.selected_objects if o.type == "ARMATURE"]
    if not source.animation_data or not source.animation_data.action:
        raise ValueError(f"{path.name}: no skeleton animation found")
    original = source.animation_data.action
    rate = scene.render.fps / scene.render.fps_base
    for obj in list(scene.objects):
        if obj != source:
            bpy.data.objects.remove(obj, do_unlink=True)
    missing = MAP.keys() - set(source.data.bones.keys())
    if missing:
        raise ValueError(f"{path.name}: use the standard Mixamo skeleton. Missing: {sorted(missing)}")

    # Rokoko applies transforms in place. Always use a fresh skeleton, never the master.
    target = template.copy()
    target.data = template.data.copy()
    target.animation_data_clear()
    scene.collection.objects.link(target)
    target.hide_set(False)
    for bone in target.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    units = round(1 / target.scale.x)
    calibration = calibrate(source, target)
    scene.rsl_retargeting_armature_source = source
    scene.rsl_retargeting_armature_target = target
    scene.rsl_retargeting_auto_scaling = False
    poses = scene.bl_rna.properties["rsl_retargeting_use_pose"].enum_items
    scene.rsl_retargeting_use_pose = "POSE" if "POSE" in poses.keys() else "CURRENT"
    scene.rsl_retargeting_bone_list.clear()
    for src, dst in MAP.items():
        pair = scene.rsl_retargeting_bone_list.add()
        pair.bone_name_source, pair.bone_name_target = src, dst

    def bake(operator, helper, armature, roots):
        source.animation_data.action = original
        source.animation_data.action_slot = original.slots[0]
        rows, offsets = sample_pose(source, armature, original, rate, path.stem)
        write_action(armature, rows, offsets, units)
        source.animation_data.action = calibration

    # Keep Rokoko's mapping and constraints, sample at 24 fps without saving a
    # personal mapping preset. Restore both add-on methods after this one operation.
    with patch.object(plugin.custom_schemes_manager, "save_retargeting_to_list", lambda: None), \
            patch.object(plugin.RetargetAnimation, "bake_animation", bake):
        if bpy.ops.rsl.retarget_animation() != {"FINISHED"}:
            raise RuntimeError(f"Rokoko retarget failed: {path.name}")
    action = target.animation_data.action
    action.name = "Mixamo | " + path.stem
    action.slots[0].name_display = template.name
    action.use_fake_user = True
    actor = template.name.partition(" | ")[0]
    action["Retarget"] = f"Mixamo / Rokoko Studio Live / {actor} v01 AccuRIG"
    action["Source"] = path.name
    for obj in (source, target):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    return action
