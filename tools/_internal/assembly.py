"""Fit the prepared head to the original, skinned v01 body in the output scene."""

import math

import bmesh
import bpy
from mathutils import Matrix
from mathutils.kdtree import KDTree


def _smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def _fit_neck(body, face, world, dental, *, fit_shirt):
    # Sample the native skin before the original head is removed. Keep only the
    # spine-to-head chain so lifting an arm cannot pull on the replacement neck.
    source = [v for v in body.data.vertices if 1.49 < v.co.z < 1.69 and abs(v.co.x) < .13]
    tree = KDTree(len(source))
    for v in source:
        tree.insert(body.matrix_world @ v.co, v.index)
    tree.balance()

    chain = ("CC_Base_Spine02", "CC_Base_NeckTwist01", "CC_Base_NeckTwist02", "CC_Base_Head")
    groups = {body.vertex_groups[name].index: face.vertex_groups.new(name=name) for name in chain}
    head = groups[body.vertex_groups["CC_Base_Head"].index]
    inverse = world.inverted()
    for vertex in face.data.vertices:
        p = world @ vertex.co
        # The chin is below the head pivot, but must not bend with the neck.
        chin = min((p.z - 1.58) / .030, (-p.y - .052) / .026)
        rigid = _smooth(max((p.z - 1.60) / .065, chin))
        if vertex.index in dental or rigid == 1:
            head.add([vertex.index], 1, "REPLACE")
            continue

        # Bring the flared bust inside the shirt. Apply the same displacement
        # to every key so the original expression deltas are unchanged.
        if fit_shirt and p.z < 1.603:
            radius = math.hypot(p.x, p.y - .015)
            limit = .022 + .043 * _smooth((p.z - 1.520) / .032)
            scale = 1 + (limit / max(radius, 1e-6) - 1) * _smooth((1.603 - p.z) / .039)
            p.x *= scale
            p.y = .015 + (p.y - .015) * scale
            delta = (inverse @ p) - vertex.co
            vertex.co += delta
            for key in face.data.shape_keys.key_blocks:
                key.data[vertex.index].co += delta

        weights = dict.fromkeys(groups, 0.0)
        for _, index, distance in tree.find_n(p, 8):
            for g in body.data.vertices[index].groups:
                if g.group in weights:
                    weights[g.group] += g.weight / (distance ** 2 + .002 ** 2)
        total = sum(weights.values())
        for index, weight in weights.items():
            group = groups[index]
            w = (1 - rigid) * weight / total
            if group == head:
                w += rigid
            if w:
                group.add([vertex.index], w, "REPLACE")


def _remove_original_head(body):
    # The rear collar is higher than the front. Tuck the retained edge underneath
    # the replacement neck, leaving the complete skinned source file untouched.
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    remove = []
    for v in mesh.verts:
        if v.co.z < 1.56:
            continue
        radius = math.hypot(v.co.x, v.co.y - .015)
        outer = _smooth((radius - .0645) / .004) * _smooth((v.co.y + .05) / .022)
        height = 1.604 + .034 * max(outer, _smooth((v.co.y + .026) / .050))
        # jawOpen draws the throat back; leave extra clearance in front only.
        throat = _smooth((-v.co.y - .02) / .02) * _smooth((.045 - abs(v.co.x)) / .025)
        overlap = .016 + .026 * throat
        if v.co.z > height:
            remove.append(v)
        elif v.co.z > height - overlap:
            taper = 1 - .23 * (1 - outer) * _smooth(1 - (height - v.co.z) / overlap)
            v.co.x *= taper
            v.co.y = .015 + (v.co.y - .015) * taper
    bmesh.ops.delete(mesh, geom=remove, context="VERTS")
    mesh.to_mesh(body.data)
    mesh.free()
    body.data.update()
    body.data.name = "Heartwing v01 | Torso and limbs"


def load_bind(body_template):
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(body_template), relative=True) as (source, data):
        data.objects = source.objects
    body, = [obj for obj in data.objects if obj.type == "MESH"]
    rig = body.find_armature()
    for obj in (rig, body):
        scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return rig, body


def bind_head(rig, body, face, hair, dental, *, fit_shirt):
    for obj in (face, hair):
        world = obj.matrix_world.copy()
        obj.parent = rig
        obj.matrix_world = world
        if obj == hair:
            head = obj.vertex_groups.new(name="CC_Base_Head")
            head.add(list(range(len(obj.data.vertices))), 1, "REPLACE")
        else:
            _fit_neck(body, face, world, dental, fit_shirt=fit_shirt)
        obj.modifiers.new("AccuRIG", "ARMATURE").object = rig
    rig.show_in_front = False
    rig.hide_set(True)


def attach_body(body_template, face, hair, dental):
    scene = bpy.context.scene
    rig, body = load_bind(body_template)
    # Shared similarity fit preserves the face, eye, hair and expression deltas.
    scale = 0.185
    fit = Matrix.Translation((0, 0.012, 1.55)) @ Matrix.Scale(scale, 4)
    for obj in (face, hair):
        obj.matrix_world = fit @ obj.matrix_world
    bind_head(rig, body, face, hair, dental, fit_shirt=True)
    _remove_original_head(body)

    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.location = fit @ obj.location
            obj.data.size *= scale
            obj.data.energy *= scale**2
    camera = scene.camera
    camera.data.ortho_scale = 2.2
    camera.location = (0, -4, 0.95)
    camera.rotation_euler = (math.pi / 2, 0, 0)
    scene.frame_set(1)
