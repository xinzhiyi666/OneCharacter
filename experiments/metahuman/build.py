"""Build an editable full character. Run via Blender -b -P build.py -- --actor ..."""

import argparse
import json
from itertools import chain
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ACTORS, METRES_PER_UNIT, RIGS, neutral
from eyelashes import RIMS, lashes, lid_quads, upper_sections
from finish import HeadRegions, art_keys, tongue_pose
import ear_fit
from fringe import bangs, fit_skye_hair, hairline_return, strands
import heartwing_hair
from heartwing_sculpt import HeartwingSculpt
from orbit import OrbitFit
from skye_sculpt import SkyeSculpt
from tongue import RoundedTip, contact_delta, dental_guides, exposed_gain, support_delta, sweep_delta
from _internal.assembly import bind_head, load_bind, _remove_original_head
from _internal.characters import BOUND_BODY
from _internal.rodin_hair import _hair_mask, _ramp, extract_surface
from _internal.skye import _crown, _trim_body
from _internal.pbr import convert_scene_to_pbr


def material(name, base, rough, directory):
    mat = bpy.data.materials.new("MH | " + name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = rough
    if isinstance(base, str):
        node = nodes.new("ShaderNodeTexImage")
        node.location = (-445, 250)
        node.image = bpy.data.images.load(str(directory / base), check_existing=False)
        node.image.pack()
        mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
        nodes.active = node
    else:
        shader.inputs["Base Color"].default_value = (*base, 1.0)
        mat.diffuse_color = (*base, 1.0)
    if name in {"Skin", "Tongue"}:
        # Generated coordinates stay fixed to the rest mesh during deformation.
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-780, -90)
        noise.inputs["Scale"].default_value = 183 if name == "Skin" else 460
        noise.inputs["Detail"].default_value = 3
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-300, -140)
        bump.inputs["Strength"].default_value = 0.19 if name == "Skin" else 0.32
        bump.inputs["Distance"].default_value = 0.00061
        mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
        if name == "Tongue":
            ramp = nodes.new("ShaderNodeValToRGB")
            ramp.location = (-456, 240)
            ramp.color_ramp.elements[0].color = (0.30, 0.043, 0.048, 1)
            ramp.color_ramp.elements[1].color = (0.73, 0.23, 0.215, 1)
            mat.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
            mat.node_tree.links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    if name == "Eyes":
        shader.inputs["Coat Weight"].default_value = 0.58
        shader.inputs["Coat Roughness"].default_value = 0.126
        shader.inputs["Coat IOR"].default_value = 1.39
        shader.inputs["Specular IOR Level"].default_value = 0.09
    return mat


SURFACES = [
    ("Skin", "skin.png", 0.63),
    ("Enamel", "enamel.png", 0.41),
    ("Tongue", (0.525, 0.117, 0.119), 0.31),
    ("Palate", (0.097, 0.013, 0.012), 0.52),
    ("Eyes", "iris.png", 0.18),
    ("Lashes", (0.030, 0.014, 0.009), 0.57),
]


def world(p, actor, *, delta=False):
    scale = METRES_PER_UNIT[actor]
    q = p[:, [0, 2, 1]] * [scale, -scale, scale]
    if not delta:
        q += [0, 0.013, (1.745 if actor == "heartwing" else 1.737) - 149 * scale]
    return q


def fit_neck(p, actor):
    x, y, z = p.T
    # Bring only the flared base inside the shirt. The head itself stays rigid.
    w = _ramp(1.609, 1.557, z)
    radius = np.hypot(x, y - 0.012)
    target = 0.048 if actor == "heartwing" else 0.044
    f = 1 + (target / np.maximum(radius, 0.005) - 1) * w
    p[:, 0] *= f
    p[:, 1] = 0.012 + (y - 0.012) * f
    if actor == "heartwing":
        front = _ramp(0.012, -0.024, y) * _ramp(1.54, 1.58, z) * _ramp(1.637, 1.60, z)
        p[:, 1] -= 0.0085 * front
        p[:, 0] *= 1 - 0.09 * _ramp(1.648, 1.591, z) * _ramp(1.54, 1.581, z)
    bib = _ramp(1.575, 1.536, z)
    p[:, 1] -= 0.009 * bib * _ramp(0.009, -0.026, y)
    p[:, 2] = np.maximum(z, 1.522) + np.minimum(z - 1.522, 0) * 0.17


def fit_body(body, actor):
    coords = np.empty((len(body.data.vertices), 3), np.float32)
    body.data.vertices.foreach_get("co", coords.ravel())
    world_mat = np.array(body.matrix_world)
    points = coords @ world_mat[:3, :3].T + world_mat[:3, 3]
    x, y, z = points.T
    if actor == "heartwing":
        # The shirt boundary is retained. Pull the old, cut throat *inside*
        # the new continuous neck, including the sides during head rotation.
        rim = _ramp(1.55, 1.601, z) * _ramp(0.077, 0.058, np.hypot(x, y - 0.012))
        x *= 1 - 0.33 * rim
        y[:] = 0.012 + (y - 0.012) * (1 - 0.35 * rim)
    else:
        # Use just the lower shoulder locks of the body. The neutral bust
        # supplies the complete upper hairstyle including the knot at the back.
        falloff = _ramp(1.572, 1.652, z)
        x *= 1 - 0.29 * falloff
        y -= (y - 0.036) * 0.50 * falloff
        y += 0.030 * falloff * _ramp(0.05, -0.023, y)
        import bmesh

        mesh = bmesh.new()
        mesh.from_mesh(body.data)
        mesh.verts.ensure_lookup_table()
        remove = z > 1.659 + 0.016 * _ramp(0.03, 0.12, y) + 0.004 * np.sin(x * 110)
        inverse = body.matrix_world.inverted()
        for v in mesh.verts:
            v.co = inverse @ Vector(points[v.index])
        bmesh.ops.delete(mesh, geom=[mesh.verts[i] for i in np.flatnonzero(remove)], context="VERTS")
        mesh.to_mesh(body.data)
        mesh.free()
        body.data.update()
        return
    q = (points - world_mat[:3, 3]) @ np.linalg.inv(world_mat[:3, :3]).T
    body.data.vertices.foreach_set("co", q.astype(np.float32).ravel())
    body.data.update()


def drive(target, keys, inputs, expression, prop="value", index=-1):
    d = target.driver_add(prop, index).driver
    for n, label in inputs:
        var = d.variables.new()
        var.name = n
        var.type = "SINGLE_PROP"
        ref = var.targets[0]
        ref.id_type = "KEY"
        ref.id = keys
        ref.data_path = keys.key_blocks[label].path_from_id("value")
    d.expression = expression


def orbit_shading(mesh, fit, tree, color):
    """Pack three moving contrast masks per attribute and reuse the actual lid drivers."""
    def attribute(name, data, x, y):
        values = np.zeros((len(mesh.vertices), 3), np.float32)
        values[:len(data)] = data
        field = mesh.attributes.new(name, "FLOAT_VECTOR", "POINT")
        field.data.foreach_set("vector", values.ravel())
        node = tree.nodes.new("ShaderNodeAttribute")
        node.attribute_name = field.name
        node.location = (x, y)
        return node.outputs["Vector"]

    def vector_math(op, a, b, x, y):
        node = tree.nodes.new("ShaderNodeVectorMath")
        node.operation = op
        node.location = (x, y)
        tree.links.new(a, node.inputs[0])
        if isinstance(b, float):
            node.inputs[1].default_value = (b, b, b)
        else:
            tree.links.new(b, node.inputs[1])
        return node.outputs[0]

    value = attribute("OrbitTone", fit.neutral, -1080, -1460)
    names = list(fit.contrast)
    for i in range(0, len(names), 3):
        group = names[i:i + 3]
        data = np.zeros_like(fit.neutral)
        x = -840 + i * 86
        dot = tree.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.location = (x, -1740)
        dot.inputs[1].default_value = (0, 0, 0)
        for axis, name in enumerate(group):
            data[:, axis] = fit.contrast[name]
            drive(dot.inputs[1], mesh.shape_keys, [("v", name)], "v", prop="default_value", index=axis)
        link = attribute(f"OrbitContrast{i // 3}", data, x, -2050)
        tree.links.new(link, dot.inputs[0])
        value = vector_math("ADD", value, dot.outputs["Value"], x, -1460)
    # Bound the combined contrast even for simultaneous full contractions.
    x = -840 + 258 * ((len(names) + 2) // 3)
    value = vector_math("MAXIMUM", value, 0.55, x, -1460)
    value = vector_math("MINIMUM", value, 1.7, x + 210, -1460)
    return vector_math("MULTIPLY", color, value, x + 420, -1460)


def fold_shading(mesh, pack, actor, sculpt, fit):
    """Modulate the actual lid return. The crease unfolds independently on each side."""
    quads = lid_quads(pack["faces"][pack["material"] == 0])
    tree = mesh.materials[0].node_tree
    base = tree.nodes.get("Principled BSDF").inputs["Base Color"]
    color = base.links[0].from_socket
    for i, (side, (upper, _)) in enumerate(RIMS.items()):
        rows = upper_sections(quads, pack["rest"], upper)
        t = np.linspace(0, 1, len(rows))
        fade = _ramp(0.07, 0.37, t) * _ramp(1.04, 0.88, t)
        fade *= 0.67 + 0.33 * _ramp(0.41, 0.72, t)
        # Soft contact in the depth of the groove; no line at the lash margin.
        weight = np.zeros(len(mesh.vertices), np.float32)
        weight[rows[:, 5:11]] = fade[:, None] * [0.10, 0.55, 1, 0.99, 0.42, 0.11]
        field = mesh.attributes.new("LidFold" + side, "FLOAT", "POINT")
        field.data.foreach_set("value", weight)
        mask = tree.nodes.new("ShaderNodeAttribute")
        mask.attribute_name = field.name
        mask.location = (-980, 680 - i * 230)
        gate = tree.nodes.new("ShaderNodeMath")
        gate.operation = "MULTIPLY"
        gate.location = (-735, 680 - i * 230)
        tree.links.new(mask.outputs["Fac"], gate.inputs[0])
        drive(gate.inputs[1], mesh.shape_keys, [("blink", "eyeBlink" + side), ("down", "browDown" + side)],
              "(1-blink)**2*(.29+.71*(1-down)**4)", prop="default_value")
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.location = (-506 + i * 222, 680 - i * 230)
        mix.inputs[2].default_value = (0.48, 0.33, 0.28, 1.0) if actor == "heartwing" else (0.39, 0.26, 0.22, 1.0)
        tree.links.new(gate.outputs[0], mix.inputs[0])
        tree.links.new(color, mix.inputs[1])
        color = mix.outputs[0]
    for i, (name, tint, channels, expression) in enumerate(sculpt.accents()):
        values = np.ones((len(mesh.vertices), 4), np.float32)
        values[:len(tint), :3] = np.clip(tint, 0.23, 2.7)
        field = mesh.attributes.new("Skin" + name, "FLOAT_COLOR", "POINT")
        field.data.foreach_set("color", values.ravel())
        mask = tree.nodes.new("ShaderNodeAttribute")
        mask.attribute_name = field.name
        mask.location = (-970 + i * 255, -540)
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.label = name
        mix.location = (-970 + i * 255, -270)
        drive(mix.inputs[0], mesh.shape_keys, zip("abcd", channels), expression, prop="default_value")
        tree.links.new(color, mix.inputs[1])
        tree.links.new(mask.outputs["Color"], mix.inputs[2])
        color = mix.outputs[0]
    tree.links.new(orbit_shading(mesh, fit, tree, color), base)


def smile_lines(mesh, directory):
    """Add shallow relief in the native UVs as the cheek rises into a smile."""
    tree = mesh.materials[0].node_tree
    shader = tree.nodes.get("Principled BSDF")
    texture = tree.nodes.new("ShaderNodeTexImage")
    texture.location = (-650, -830)
    texture.image = bpy.data.images.load(str(directory / "relief.png"), check_existing=False)
    texture.image.colorspace_settings.name = "Non-Color"
    texture.image.pack()

    depth = tree.nodes.new("ShaderNodeMath")
    depth.location = (-340, -750)
    depth.operation = "MULTIPLY"
    depth.inputs[1].default_value = 255 / 128
    tree.links.new(texture.outputs["Color"], depth.inputs[0])
    shadow = tree.nodes.new("ShaderNodeMixRGB")
    shadow.location = (840, -270)
    shadow.blend_type = "MULTIPLY"
    color = shader.inputs["Base Color"]
    tree.links.new(color.links[0].from_socket, shadow.inputs[1])
    tree.links.new(depth.outputs[0], shadow.inputs[2])
    tree.links.new(shadow.outputs[0], color)

    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (840, -620)
    bump.inputs["Distance"].default_value = 0.0018
    normal = shader.inputs["Normal"]
    tree.links.new(normal.links[0].from_socket, bump.inputs["Normal"])
    tree.links.new(texture.outputs["Color"], bump.inputs["Height"])
    tree.links.new(bump.outputs[0], normal)
    channels = ("mouthSmileLeft", "mouthSmileRight", "cheekSquintLeft", "cheekSquintRight")
    for socket, scale in ((shadow.inputs[0], 0.46), (bump.inputs["Strength"], 0.205)):
        expression = f"{scale}*(1-(1-(a+b)*(c+d)*.25)**3)"
        drive(socket, mesh.shape_keys, zip("abcd", channels), expression, prop="default_value")


def tongue_shading(mesh, actor, blade, tip):
    """Keep the rear of the blade darker than the exposed tip in the same material."""
    ids, x, _, _, d = blade
    heart = actor == "heartwing"
    shade = 1 - _ramp(0.08, 0.55 if heart else 0.61, d)
    shade += 0.20 * _ramp(0.48, 1.12, abs(x)) * _ramp(1.07, 0.44, d)
    shade += (0.29 if heart else 0.22) * np.exp(-((x / 0.119) ** 2)) * _ramp(1.06, 0.78, d)
    values = np.ones(len(mesh.vertices) - len(tip.edges), np.float32)
    values[ids] = np.maximum(0.20, 1 - (0.78 if heart else 0.77) * shade) * (1.28 if heart else 1.06)
    field = mesh.attributes.new("TongueDepth", "FLOAT", "POINT")
    field.data.foreach_set("value", tip.extend(values))
    tint = np.ones((len(values), 3), np.float32)
    tint[ids] = exposed_gain(x, d, heart)
    exposed = mesh.attributes.new("TongueReach", "FLOAT_VECTOR", "POINT")
    exposed.data.foreach_set("vector", tip.extend(tint).ravel())
    tree = mesh.materials[2].node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = 0.69
    shader.inputs["Coat Roughness"].default_value = 0.17
    shader.inputs["Roughness"].default_value = 0.27 if heart else 0.28
    base = shader.inputs["Base Color"]
    mask = tree.nodes.new("ShaderNodeAttribute")
    mask.attribute_name = "TongueDepth"
    mask.location = (-1180, 520)
    wet = tree.nodes.new("ShaderNodeAttribute")
    wet.attribute_name = exposed.name
    wet.location = (-1180, 230)
    exposure = tree.nodes.new("ShaderNodeMixRGB")
    exposure.location = (-820, 470)
    tree.links.new(mask.outputs["Fac"], exposure.inputs[1])
    tree.links.new(wet.outputs["Vector"], exposure.inputs[2])
    drive(exposure.inputs[0], mesh.shape_keys, [("v", "tongueOut")], "v*v", prop="default_value")

    # Keep the existing open-smile lighting when the tongue is at rest.
    lift = tree.nodes.new("ShaderNodeMixRGB")
    lift.location = (-440, 460)
    tree.links.new(exposure.outputs[0], lift.inputs[1])
    lift.inputs[2].default_value = (1.96, 1.96, 1.96, 1)
    drive(lift.inputs[0], mesh.shape_keys, [("v", "Art.OpenSmile")], "0.66*v", prop="default_value")
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.location = (-190, 290)
    tree.links.new(base.links[0].from_socket, scale.inputs[0])
    tree.links.new(lift.outputs[0], scale.inputs[1])
    tree.links.new(scale.outputs[0], base)


def oral_shading(mesh, head, actor, fit):
    """Soft tissue scattering and occlusion at the dental aperture."""
    heart = actor == "heartwing"
    low = _ramp(-.41, -1.60, head.jaw[:, 1])
    tint = head.lip * (.13 + low * (.19 + .81 * _ramp(2.84, 1.15, head.u)))
    fit.neutral += .014 * tint[:, None] * np.array([.87, 1.61, 1.21])
    fit.neutral += .0448 * (head.span * _ramp(10.26, 9.37, head.z))[:, None]
    skin, teeth, tongue = (mesh.materials[i].node_tree for i in range(3))
    lips, enamel, blade = (tree.nodes["Principled BSDF"] for tree in (skin, teeth, tongue))
    for node, radius, scale in (
        (lips, (1., .55, .41), .0038 if heart else .0062),
        (enamel, (.91, .86, .82), .0016),
        (blade, (1., .64, .56), .006),
    ):
        node.subsurface_method = "BURLEY"
        node.inputs["Subsurface Scale"].default_value = scale
        node.inputs["Subsurface Radius"].default_value = radius

    field = mesh.attributes.new("Mucosa", "FLOAT", "POINT")
    values = np.zeros(len(mesh.vertices), np.float32)
    values[:len(head.span)] = head.span * (.18 if heart else .34) * (.63 + .37 * _ramp(10.84, 9.83, head.z))
    field.data.foreach_set("value", values)
    mask = skin.nodes.new("ShaderNodeAttribute")
    mask.attribute_name = field.name
    mask.location = (-430, -520)
    skin.links.new(mask.outputs["Fac"], lips.inputs["Subsurface Weight"])

    aperture = [("p", "Art.PartLips"), ("s", "Art.Sigh")]
    enamel.inputs["Subsurface Weight"].default_value = .06 if heart else .15
    shade = teeth.nodes.new("ShaderNodeVectorMath")
    shade.operation = "SCALE"
    shade.location = (-205, 250)
    base = enamel.inputs["Base Color"]
    teeth.links.new(base.links[0].from_socket, shade.inputs[0])
    teeth.links.new(shade.outputs[0], base)
    drive(shade.inputs["Scale"], mesh.shape_keys, aperture, "1-.58*(p+s)", prop="default_value")

    tint = tongue.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[2].default_value = (2.20, 3.10, 3.07, 1.)
    tint.location = (-180, -90)
    base = blade.inputs["Base Color"]
    tongue.links.new(base.links[0].from_socket, tint.inputs[1])
    tongue.links.new(tint.outputs[0], base)
    controls = aperture + [("m", "Art.OpenSmile")]
    drive(tint.inputs[0], mesh.shape_keys, controls, ".65*(p+s)+.27*m", prop="default_value")
    drive(blade.inputs["Subsurface Weight"], mesh.shape_keys, controls, ".193*(p+s)+.163*m", prop="default_value")


def gaze(obj, rest, data, pack, actor):
    """Factor Ry(yaw) Rx(pitch) - I into eight linear keys per eye.

    Interpolating Euler endpoints as vertex offsets shrinks a globe mid-turn.
    These simple Blender drivers preserve distances even for diagonal gaze.
    """
    for j, side in enumerate(("Left", "Right")):
        ids = pack["eye_ids"][j]
        relative = data[ids] - pack["eye_centers"][j]
        inputs = [(var, channel + side) for var, channel in (
            ("u", "eyeLookUp"), ("d", "eyeLookDown"), ("i", "eyeLookIn"), ("o", "eyeLookOut"),
            ("b", "eyeBlink"), ("s", "eyeSquint"), ("f", "browDown"), ("w", "eyeWide"),
        )]
        # MH.6 eye-joint endpoints in radians. A small paired lid response is
        # suppressed by explicit vertical gaze and doesn't change the input CSV.
        direction = "-" if j else ""
        if actor == "heartwing":
            yaw = direction + "(.739*o-.656*i+.017*b-.026)+.018"
            follow = ".09*s*f+.018*w-.071*w*(2-w)-.011*f*(2-f)"
        else:
            # A shallow resting gaze. Ease the upward bias in a deep smile,
            # so the upper lid doesn't swallow the small iris reflection.
            inputs.extend([("r", "browInnerUp"), ("h", "cheekSquint" + side)])
            yaw = direction + "(.739*o-.656*i+.017*b-.074*f-.039*w-.031)-.064-.024*r"
            follow = ".09*s*f-.292*w+.054-.047*r+.045*f-.067*h-.058*w*(2-w)+.056*f*(2-f)"
        pitch = f"(.696*d*(.34+.66*d)-.519*u-.035*b-({follow})*(1-u)*(1-d))"
        cy, sy = f"cos({yaw})", f"sin({yaw})"
        cp, sp = f"cos({pitch})", f"sin({pitch})"
        for axis, component, expression in (
            (0, 0, f"{cy}-1"), (0, 1, f"{sy}*{sp}"), (0, 2, f"{sy}*{cp}"),
            (1, 1, f"{cp}-1"), (1, 2, f"-{sp}"),
            (2, 0, f"-{sy}"), (2, 1, f"{cy}*{sp}"), (2, 2, f"{cy}*{cp}-1"),
        ):
            key = obj.shape_key_add(name=f"Gaze.{side}.{axis}{component}", from_mix=False)
            key.slider_min = -2
            key.value = 0
            points = rest.copy()
            change = np.zeros_like(relative)
            change[:, axis] = relative[:, component]
            points[ids] += world(change, actor, delta=True)
            key.data.foreach_set("co", points.astype(np.float32).ravel())
            drive(key, obj.data.shape_keys, inputs, expression)


def tongue_guides(obj, actor, blade, motions, pack):
    """Sample the authored rig once at build time, including the existing jaw correctives."""
    keys = obj.data.shape_keys
    ids, x, y, z, _ = blade
    rest = pack["rest"]

    def sample(amount):
        keys.key_blocks["tongueOut"].value = amount
        keys.key_blocks["jawOpen"].value = .36 * amount
        keys.update_tag()
        bpy.context.view_layer.update()
        pose = motions[None].copy()
        for name, delta in motions.items():
            if name is not None:
                pose += keys.key_blocks[name].value * delta
        return pose

    scale = 1000 * METRES_PER_UNIT[actor]
    source = (x, y, z)
    heart = actor == "heartwing"
    full = sweep_delta(sample(1.), source, scale, heart, full=True)
    mid = sweep_delta(sample(.5) + full * .5**4, source, scale, heart, full=False)
    sample(0.)
    for name, expr, correction in (
        ("Art.TongueSweep", "a**4", full),
        ("Art.TonguePass", "16*a*a*(1-a)**2", mid),
    ):
        diff = np.zeros_like(rest)
        diff[ids] = correction
        yield name, ("tongueOut",), expr, diff
    support = np.zeros_like(rest)
    support[ids] = support_delta(source, scale, heart)
    weight = "a**6*(1-b)" if heart else "a**10*(1-b)**1.42"
    yield "Art.TongueSupport", ("tongueOut", "jawOpen"), weight, support
    # Ease contact away from the lip rims at narrower and wider jaw openings.
    contact = "a**6*(.3+.7*max(0,1-((b-.36)/.115)**2)**2)"
    yield "Art.TongueContact", ("tongueOut", "jawOpen"), contact, contact_delta(pack, blade, scale, heart)

    for name, expr, height, width in dental_guides(source, heart):
        diff = np.zeros_like(rest)
        diff[ids, 1] = height / scale
        if width is not None:
            diff[ids, 0] = width / scale
        yield "Art.Tongue" + name, ("tongueOut", "jawOpen"), expr, diff


def head(actor, pack, directory):
    mesh = bpy.data.meshes.new("MetaHuman | LOD0")
    obj = bpy.data.objects.new("MetaHuman | " + actor.title(), mesh)
    bpy.context.scene.collection.objects.link(obj)
    strips, bind_lashes = lashes(pack, actor)
    sculpt = SkyeSculpt(pack) if actor == "skye" else HeartwingSculpt(pack)
    source = pack["rest"] + sculpt.identity()
    blade = tongue_pose(pack, pack["rest"], dict(zip(pack["names"], pack["delta"], strict=True)))
    ids = blade[0]
    neutral = bind_lashes(source)
    tip = RoundedTip(pack["faces"], ids, blade[3], len(neutral))
    motions = {None: source[ids]}

    def bind(diff, name):
        if np.any(diff[ids]):
            motions[name] = diff[ids]
        return tip.extend(bind_lashes(diff, name))

    data = tip.extend(neutral)
    rest = world(data, actor)
    fit_neck(rest, actor)
    # Apply the same rest displacement to the basis and every relative key.
    ear, ear_keys = ear_fit.auricle(actor, source, pack["skin"])
    rest[:len(source)] += world(ear_fit.placement(actor, source, pack["skin"]) + ear, actor, delta=True)
    mesh.from_pydata(rest.tolist(), [], np.vstack((tip.faces, strips)).tolist())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    uv = mesh.uv_layers.new(name="UVMap", do_init=False)
    uv.uv.foreach_set("vector", np.concatenate((tip.uv(pack["uv"]).ravel(), np.zeros(strips.size * 2, np.float32))))
    for name, base, roughness in SURFACES:
        if actor == "skye" and name == "Skin":
            roughness = 0.68
        if actor == "skye" and name in ("Lashes", "Palate"):
            scale = 1.95 if name == "Lashes" else 1.6
            base = tuple(v * scale for v in base)
        mesh.materials.append(material(name, base, roughness, directory))
    mesh.polygons.foreach_set(
        "material_index", np.concatenate((pack["material"][tip.parents], np.full(len(strips), len(SURFACES) - 1, np.int32)))
    )
    mesh.update()
    obj.shape_key_add(name="Basis", from_mix=False).value = 0
    drivers = json.loads(str(pack["drivers"]))
    for name, diff in zip(pack["names"].tolist(), pack["delta"], strict=True):
        k = obj.shape_key_add(name=name, from_mix=False)
        k.value = 0
        p = rest + world(bind(diff, name), actor, delta=True)
        k.data.foreach_set("co", p.astype(np.float32).ravel())
        if name in drivers:
            a, b = drivers[name]
            inputs = [("a", a), ("b", b)]
            expression = "4*a*(1-a)" if a == b else "a*b"
            # Midpoints and combination shapes follow the same lid gate
            # as the linear terms in finish.art_keys.
            for var, channel in zip("xy", dict.fromkeys((a, b))):
                if channel.startswith(("eyeLook", "eyeWide")):
                    side = "Left" if channel.endswith("Left") else "Right"
                    inputs.append((var, "eyeBlink" + side))
                    expression += f"*(1-{var})"
            drive(k, mesh.shape_keys, inputs, expression)
    fit = OrbitFit(pack, actor)
    keys = chain(art_keys(pack, pack["rest"], pack["delta"], actor), sculpt.keys(), fit.keys, ear_keys)
    for name, operands, expression, diff in chain(keys, tongue_guides(obj, actor, blade, motions, pack)):
        k = obj.shape_key_add(name=name, from_mix=False)
        if name.startswith(("Art.LidSweep", "Art.LidLevel", "Art.LidLower", "Art.OrbitWideArc")):
            k.slider_min = -1
        k.value = 0
        k.data.foreach_set("co", (rest + world(bind(diff, name), actor, delta=True)).astype(np.float32).ravel())
        drive(k, mesh.shape_keys, zip("abcdefg"[:len(operands)], operands, strict=True), expression)
    gaze(obj, rest, data, pack, actor)
    tongue_shading(mesh, actor, blade, tip)
    oral_shading(mesh, HeadRegions(pack), actor, fit)
    fold_shading(mesh, pack, actor, sculpt, fit)
    if actor == "heartwing":
        smile_lines(mesh, directory)
    obj["Rig"] = "UE 5.6 MH.6 joint rig / OpenRigLogic > sampled controls and combination shapes"
    return obj


def full_crown(p, triangles, uv, image):
    from _internal.skye import _red
    from _internal.rodin_hair import _crown_component

    x, y, z = p[triangles].mean(axis=1).T
    shade = _red(uv, image)
    side = abs(x - 0.024)
    keep = _crown(p, triangles, uv, image)
    keep |= (y > 0.105) & (z > 0.48)
    keep |= (z > 0.39) & (y > 0.12) & (shade < 0.52)
    keep |= (side > 0.281) & (z > 0.34) & (y > -0.234) & (shade < 0.43)
    keep |= (side > 0.316) & (z > 0.69) & (z < 1.40) & (y > -0.29) & (shade < 0.61)
    keep |= (z > 1.58) | ((y > -0.24) & (z > 1.29))
    keep &= z > 0.34
    deg = np.bincount(triangles.ravel(), minlength=len(p))
    for _ in range(3):
        votes = np.bincount(triangles[keep].ravel(), minlength=len(p))
        keep = (2 * votes > deg)[triangles].sum(1) >= 2
    # Keep highlights enclosed by the rear locks, not skin or collar connected to the base.
    enclosed = ~_crown_component(triangles[~keep], len(p), p[:, 2].argmin())
    keep[~keep] = enclosed & (y[~keep] > 0.10) & (z[~keep] > 0.34)
    keep[keep] = _crown_component(triangles[keep], len(p), p[:, 2].argmax())
    return keep


def crown(actor, pack):
    def place(p):
        cx, cy = pack["origin"]
        offset = [(cx - 400) * 0.001375, -float(pack["depth"]) * 0.055, 1.56 - cy * 0.001375]
        q = (p - offset) / 0.055
        if actor == "skye":
            fit_skye_hair(q)
        else:
            heartwing_hair.fit(q)
        q[:, 2] += 149
        q[:, 1] *= -1
        return world(q[:, [0, 2, 1]], actor)

    hair = extract_surface(
        neutral(actor), actor.title() + " | Hair", _hair_mask if actor == "heartwing" else full_crown, place
    )
    color = (0.0988929, 0.068202, 0.0579717) if actor == "heartwing" else (0.179114, 0.104248, 0.08466)
    layers = [("Fringe", color, strands(actor))]
    if actor == "heartwing":
        layers.append(("Bangs", (0.1898148, 0.1308711, 0.1112232), bangs()))
        layers.extend(heartwing_hair.finish(hair))
    else:
        points = np.empty((len(hair.data.vertices), 3), np.float32)
        faces = np.empty((len(hair.data.polygons), 3), np.int32)
        hair.data.vertices.foreach_get("co", points.ravel())
        hair.data.loops.foreach_get("vertex_index", faces.ravel())
        local = (points - world(np.zeros((1, 3)), actor)) / METRES_PER_UNIT[actor]
        local = local[:, [0, 2, 1]] * [1, 1, -1]
        roots = hairline_return(local, faces)
        hair.data.vertices.foreach_set("co", world(local, actor).astype(np.float32).ravel())
        hair.data.update()
        layers.append(("Hair roots", (0.089, 0.053, 0.044), roots))
    for name, tint, (vertices, faces) in layers:
        if actor == "heartwing":
            heartwing_hair.fit_layer(name, vertices)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(world(vertices, actor).tolist(), [], faces.tolist())
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
        mesh.materials.append(material(name, tint, 0.54, None))
        fine = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(fine)
        fine.select_set(True)
    bpy.context.view_layer.objects.active = hair
    bpy.ops.object.join()
    points = np.empty((len(hair.data.vertices), 3), np.float32)
    hair.data.vertices.foreach_get("co", points.ravel())
    local = (points - world(np.zeros((1, 3)), actor)) / METRES_PER_UNIT[actor]
    delta = ear_fit.clear_hair(actor, local[:, [0, 2, 1]] * [1, 1, -1])
    points += world(delta, actor, delta=True)
    hair.data.vertices.foreach_set("co", points.ravel())
    hair.data.update()
    return hair


def blend_neck_weights(body, face, skin):
    """Blend the new neck onto the final skinned collar, below the jaw.

    Body points may be shirt, hair, or skin. Transfer only the spine-to-head
    chain and ignore distant points rather than pulling skin into the hair.
    """
    from mathutils.kdtree import KDTree

    names = ("CC_Base_Spine02", "CC_Base_NeckTwist01", "CC_Base_NeckTwist02", "CC_Base_Head")
    source = {body.vertex_groups[n].index: i for i, n in enumerate(names)}
    groups = [face.vertex_groups[n] for n in names]
    tree = KDTree(len(body.data.vertices))
    weights = {}
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        if not 1.49 < p.z < 1.68 or abs(p.x) > 0.12 or abs(p.y) > 0.135:
            continue
        w = np.zeros(len(groups))
        for g in v.groups:
            if g.group in source:
                w[source[g.group]] = g.weight
        if w.sum() > 0.45:
            weights[v.index] = w / w.sum()
            tree.insert(p, v.index)
    tree.balance()
    for i in np.flatnonzero(skin):
        v = face.data.vertices[int(i)]
        p = face.matrix_world @ v.co
        if p.z > 1.66 or (p.y < -0.05 and p.z > 1.604):
            continue
        nearby = tree.find_n(p, 8)
        distance = nearby[0][2]
        if distance > 0.027:
            continue
        # Restrict the stitch to nearby surfaces in the overlap band.
        influence = _ramp(0.027, 0.006, distance) * _ramp(1.657, 1.621, p.z)
        target = sum(weights[j] / (0.003**2 + d * d) for _, j, d in nearby)
        target /= target.sum()
        old = {g.group: g.weight for g in v.groups}
        for slot, group in enumerate(groups):
            w = (1 - influence) * old.get(group.index, 0) + influence * target[slot]
            group.add([v.index], float(w), "REPLACE")


def bind_locks(hair, start=1.70):
    # Ease the lower locks onto the same chain as the neckline.
    head = hair.vertex_groups["CC_Base_Head"]
    neck = hair.vertex_groups.new(name="CC_Base_NeckTwist01")
    torso = hair.vertex_groups.new(name="CC_Base_Spine02")
    for v in hair.data.vertices:
        z = v.co.z
        if z >= start:
            continue
        t = max(0, min(1, (start - z) / 0.129))
        t = t * t * (3 - 2 * t)
        head.add([v.index], (1 - t) ** 2, "REPLACE")
        neck.add([v.index], 2 * t * (1 - t), "REPLACE")
        torso.add([v.index], t * t, "REPLACE")


def build(actor, *, output=None, head_only=False):
    directory = RIGS / actor
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    with np.load(directory / "mesh.npz") as pack:
        face = head(actor, dict(pack), directory)
        face["OC UE export"] = str(pack["export"])
        hair = crown(actor, pack)
        if not head_only:
            rig, body = load_bind(BOUND_BODY[actor])
            if actor == "skye":
                rig.location -= Vector(body["Rodin to bind translation"])
            bpy.context.view_layer.update()
            # Lash strips and new tongue vertices follow the head, never
            # the proximity-based neck weights of the surrounding skin.
            rigid = set(np.flatnonzero(~pack["skin"]))
            rigid.update(range(len(pack["rest"]), len(face.data.vertices)))
            bind_head(rig, body, face, hair, rigid)
            if actor == "heartwing":
                _remove_original_head(body)
                bind_locks(hair, start=1.685)
            else:
                _trim_body(body, neutral(actor).parents[1])
                bind_locks(hair)
            fit_body(body, actor)
            blend_neck_weights(body, face, pack["skin"])
    convert_scene_to_pbr()
    bpy.ops.object.camera_add(location=(0, -4, 1.735), rotation=(math.pi / 2, 0, 0))
    camera = scene.camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.41
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = face
    face.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                v = area.spaces.active
                v.region_3d.view_perspective = "CAMERA"
                v.overlay.show_overlays = False
                v.shading.type = "SOLID"
                v.shading.color_type = "TEXTURE"
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    out = output or directory / "metahuman.blend"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--actor", choices=ACTORS, nargs="+", default=ACTORS)
    for actor in cli.parse_args(sys.argv[sys.argv.index("--") + 1 :]).actor:
        build(actor)
